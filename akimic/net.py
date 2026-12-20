"""Network helpers: LAN IP discovery, free-port scan and firewall rule (P0)."""

import ipaddress
import socket
import ssl
import subprocess
import sys
import time

PORT_RANGE_START = 5000
PORT_RANGE_END = 5100
FIREWALL_RULE_NAME = "AkiMic"
FIREWALL_RULE_ICE = "AkiMic ICE"
LOCK_PORT = 51999  # single-instance mutex


def _is_usable_lan_ip(ip: str) -> bool:
    """Private IPv4 only, excluding proxy-TUN fake IPs (198.18.0.0/15, used
    by Clash et al.) — advertising one of those in the QR makes the phone
    unable to reach us."""
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return False
    if not isinstance(addr, ipaddress.IPv4Address):
        return False
    if addr.is_loopback or addr.is_link_local or not addr.is_private:
        return False
    return addr not in ipaddress.ip_network("198.18.0.0/15")


def get_lan_ip() -> str:
    """Return this machine's LAN IPv4, robust against TUN adapters.

    The default-route interface is tried first (the one phones on the same
    LAN actually reach), then hostname-resolution candidates; proxy-TUN
    fake IPs (198.18.0.0/15) are excluded throughout.
    """
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
        if _is_usable_lan_ip(ip):
            return ip
    except OSError:
        pass
    finally:
        s.close()
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if _is_usable_lan_ip(ip):
                return ip
    except OSError:
        pass
    return "127.0.0.1"


def wait_server_ready(port: int, timeout: float = 12.0) -> tuple[bool, str]:
    """Poll until OUR signaling server answers /healthz on loopback.

    A plain TLS handshake is not enough — another HTTPS service could own
    the port — so the probe issues a real GET and verifies the response
    identifies AkiMic. Per-attempt failures (server still starting) are
    retried until the deadline.
    """
    deadline = time.time() + timeout
    verify_off = ssl.create_default_context()
    verify_off.check_hostname = False
    verify_off.verify_mode = ssl.CERT_NONE
    while time.time() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=1.5) as raw:
                with verify_off.wrap_socket(raw) as ts:
                    ts.settimeout(2)
                    ts.sendall(b"GET /healthz HTTP/1.1\r\n"
                               b"Host: 127.0.0.1\r\nConnection: close\r\n\r\n")
                    data = b""
                    while len(data) < 8192:
                        chunk = ts.recv(1024)
                        if not chunk:
                            break
                        data += chunk
                    if b'"app": "AkiMic"' in data or b'"app":"AkiMic"' in data:
                        return True, "ready"
                    return False, "port is open but it is not AkiMic (another service?)"
        except (ssl.SSLError, OSError):
            pass
        time.sleep(0.3)
    return False, f"server did not become ready within {timeout:.0f}s"


def _bind_listening_socket(port: int, host: str = "0.0.0.0") -> socket.socket:
    """Create an exclusively-bound listening socket on (host, port).

    On Windows SO_EXCLUSIVEADDRUSE rejects ports already owned by another
    listener (including 0.0.0.0 + SO_REUSEADDR squatters) — a plain bind
    would silently succeed and steal/conflict with the existing socket.
    """
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        s.bind((host, port))
        s.listen(128)
        return s
    except OSError:
        s.close()
        raise


def bind_server_socket(start: int = PORT_RANGE_START, end: int = PORT_RANGE_END,
                       host: str = "0.0.0.0") -> tuple[int, socket.socket]:
    """Exclusively bind the first free port in [start, end] and keep the
    listening socket open. The caller hands the socket straight to the
    server (no close-then-rebind race). Raises RuntimeError if none is free."""
    for port in range(start, end + 1):
        try:
            return port, _bind_listening_socket(port, host)
        except OSError:
            continue
    raise RuntimeError(f"no free port in range {start}-{end}")


def find_free_port(start: int = PORT_RANGE_START, end: int = PORT_RANGE_END) -> int:
    """Probe for a free port (exclusive bind, then close)."""
    for port in range(start, end + 1):
        try:
            s = _bind_listening_socket(port)
        except OSError:
            continue
        s.close()
        return port
    raise RuntimeError(f"no free port in range {start}-{end}")


def acquire_single_instance_lock() -> bool:
    """True if we are the first AkiMic instance; False if one is already running."""
    global _lock_socket
    _lock_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        _lock_socket.bind(("127.0.0.1", LOCK_PORT))
        _lock_socket.listen(1)
        return True
    except OSError:
        _lock_socket.close()
        return False


_lock_socket = None


def get_lock_socket():
    """The listening single-instance socket (None before acquire)."""
    return _lock_socket


def notify_running_instance() -> bool:
    """Ask the already-running AkiMic to show its window. Best effort."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(1.0)
            s.connect(("127.0.0.1", LOCK_PORT))
            s.sendall(b"show")
            return True
    except OSError:
        return False


def _netsh(args: list[str]) -> tuple[int, str]:
    cmd = ["netsh", "advfirewall", "firewall", *args]
    try:
        proc = subprocess.run(
            cmd, capture_output=True, text=True, timeout=15,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        return proc.returncode, proc.stdout + proc.stderr
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, str(e)


def _rule_exists(name: str) -> bool:
    code, out = _netsh(["show", "rule", f"name={name}"])
    return code == 0 and name in out and "No rules match" not in out


_RULE_PROP_KEYS = (
    "Direction", "Action", "Enabled", "Protocol",
    "LocalPort", "RemoteIP", "Description",
)


def _parse_rule_properties(out: str) -> list[dict]:
    """Parse netsh `show rule ... verbose` output into one dict per rule.
    Tolerant of blank lines and multiple rule sections; lines without a
    colon (separators, `Ok.`) are ignored."""
    sections: list[dict] = []
    current: dict | None = None
    for raw in out.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("Rule Name:"):
            current = {}
            sections.append(current)
            continue
        if ":" not in line or current is None:
            continue
        key, _, value = line.partition(":")
        key = key.strip()
        if key in _RULE_PROP_KEYS:
            current[key] = value.strip()
    return sections


def _rule_properties(name: str) -> list[dict] | None:
    """Rule properties from verbose netsh output; None when no such rule
    exists. `show rule name=<name>` is an exact-name match."""
    code, out = _netsh(["show", "rule", f"name={name}", "verbose"])
    if code != 0 or "No rules match" in out:
        return None
    sections = _parse_rule_properties(out)
    return sections or None


def _rule_matches(props: dict, proto: str, port: str, desc: str) -> bool:
    """True only when a rule carries exactly the properties we manage:
    inbound allow, enabled, our protocol/port, LocalSubnet scope and our
    expected description. Missing fields never match."""
    return (
        props.get("Direction", "").lower() == "in"
        and props.get("Action", "").lower() == "allow"
        and props.get("Enabled", "").lower() == "yes"
        and props.get("Protocol", "").lower() == proto.lower()
        and props.get("LocalPort", "") == port
        and props.get("RemoteIP", "").lower() == "localsubnet"
        and props.get("Description", "") == desc
    )


def ensure_firewall_rules() -> tuple[bool, str, tuple[str, ...]]:
    """Allow phone→PC traffic: TCP 5000-5100 for the signaling server and
    UDP ephemeral ports for WebRTC ICE (WebView2 binds them when the phone
    connects — without this Windows pops the security alert on every
    connection, and cancelling it blocks the audio stream entirely).
    Both rules are scoped to the local subnet. Per-rule idempotent, so a
    partial previous run is completed rather than wiped and rebuilt.

    Existing rules are validated by property (direction/action/enabled/
    protocol/port/RemoteIP/description) — a stale rule that does not match
    (e.g. an older RemoteIP=Any build) is replaced so the LAN-only promises
    actually hold. Replaced rules are not reported in created_names.

    Returns (ok, message, created_names) — created_names lets the caller
    roll back ONLY the rules this boot created, never pre-existing ones.
    """
    if sys.platform != "win32":
        return True, "firewall management is Windows-only, skipped", ()

    rules = (
        (FIREWALL_RULE_NAME, "TCP", f"{PORT_RANGE_START}-{PORT_RANGE_END}", "AkiMic LAN signaling"),
        (FIREWALL_RULE_ICE, "UDP", "49152-65535", "AkiMic WebRTC ICE connectivity checks"),
    )
    ok = True
    parts = []
    created: list[str] = []
    for name, proto, port, desc in rules:
        existing = _rule_properties(name)
        if existing is not None and all(_rule_matches(p, proto, port, desc) for p in existing):
            parts.append(f"{proto}: present")
            continue

        migrated = existing is not None
        if migrated:
            code, out = _netsh(["delete", "rule", f"name={name}"])
            if code != 0:
                ok = False
                parts.append(f"{proto}: FAILED ({out.strip()[:80]})")
                continue
        code, out = _netsh([
            "add", "rule", f"name={name}",
            "dir=in", "action=allow", f"protocol={proto}",
            f"localport={port}",
            "remoteip=localsubnet",
            f"description={desc}",
        ])
        if code == 0:
            if not migrated:
                created.append(name)
                parts.append(f"{proto}: added")
            else:
                parts.append(f"{proto}: migrated")
        else:
            ok = False
            parts.append(f"{proto}: FAILED ({out.strip()[:80]})")
    return ok, "; ".join(parts), tuple(created)


def remove_firewall_rules(names: tuple[str, ...] | None = None) -> tuple[bool, str]:
    """Remove the given AkiMic rules (default: both known rules).
    Missing rules count as success (idempotent). Passing an explicit name
    tuple lets the caller roll back only rules it created this boot."""
    if sys.platform != "win32":
        return True, "skipped"
    if names is None:
        names = (FIREWALL_RULE_NAME, FIREWALL_RULE_ICE)
    ok = True
    removed = 0
    for name in names:
        if not _rule_exists(name):
            continue
        code, _out = _netsh(["delete", "rule", f"name={name}"])
        if code == 0:
            removed += 1
        else:
            ok = False
    return ok, (f"removed {removed}" if removed else "none present")
