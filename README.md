# AkiMic — Wireless Microphone for Windows

[![Website](https://img.shields.io/badge/site-akiromusic.github.io-6D82FF)](https://akiromusic.github.io/AkiMic/)
[![Release](https://img.shields.io/github/v/release/AkiroMusic/AkiMic?style=flat-square&label=Latest%20Release&color=6C8CFF)](https://github.com/AkiroMusic/AkiMic/releases/latest)
[![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11-2CC5E0?style=flat-square)](https://github.com/AkiroMusic/AkiMic)
[![License](https://img.shields.io/badge/license-GPL--3.0-6C8CFF?style=flat-square)](LICENSE)

**EN** | [中文](#中文)

**AkiMic** turns your phone into a wireless microphone for your Windows PC. Audio streams over LAN WebRTC straight into a virtual audio device — one click to set up, nothing to install on the phone: scan a QR code, tap once, talk.

> **v1.0.3 — Final stable release**
> Last planned release. It rolls up the v1.0.2 / v1.0.3 hardening: supply-chain verification with a pinned Authenticode publisher, reconnect and state-lock race fixes, plus the closing fixes — default-speaker recovery, elevation/uninstall criteria, LAN-only firewall migration, GET authentication, i18n/status display, device default routing, Chinese-hostname certificates and VU reset. No further updates are planned; the code stays open source, downloadable and forkable.

## Download

| Platform | File | Notes |
|----------|------|-------|
| Windows 10/11 x64 | [AkiMic.exe](https://github.com/AkiroMusic/AkiMic/releases/latest/download/AkiMic.exe) | Portable single exe — run as administrator (first run sets up the virtual device) |

Requires the free [VB-CABLE](https://vb-audio.com/Cable/) virtual audio device — AkiMic detects and installs it automatically on first launch.

---

Turn your phone into your PC's wireless microphone — one click, over LAN WebRTC, with an Aurora Dusk UI.

AkiMic is a modified and rewritten personal version based on [ZeroMic](https://github.com/hypixice/ZeroMic) by Hypixice Studio (GPL-3.0); modifications started in 2026-11 and continue through v1.0.3 (2026-12) — see [LICENSE](LICENSE) and [NOTICE](NOTICE). No app needed on the phone: scan a QR code, tap once, talk.

## Features

- **One-click flow** — launch, and everything else is automatic: driver check (silent install on first run), firewall rules (TCP signaling + UDP ICE, LAN-only, no Windows security popups), persistent certificate trusted by the PC, QR pairing, device matching, default-speaker protection.
- **Aurora Dusk UI** — built on the Aki Design System, flat rendering: Aurora Dusk palette, clean panels, 4 switchable color packs, real RMS level meters, round-trip latency readout. Freely resizable window.
- **Auto-reconnect** — the phone page automatically re-negotiates WebRTC when it wakes up (returning from lock screen / background) and after Wi-Fi hiccups; the desktop resets cleanly when the phone leaves. iOS may require bringing the page back to the foreground.
- **Persistent settings** — language, theme, gains and output device are saved next to the exe (`settings.json`), portable-style.
- **System tray** — minimize to tray; mute from the tray; single-instance guard.

## How it works

```
Phone browser (mic) ──WebRTC P2P over LAN──▶ Desktop WebView2 ──Web Audio──▶ "CABLE Input"
                                                                              │
                                              VB-CABLE virtual device ◀──────┘
                                                                              │
Apps (Discord / games) pick "CABLE Output" as microphone ◀──────────────────┘
```

- Python only handles signaling (Socket.IO), the bundled UI, driver management and the window shell — **audio never passes through Python**, which keeps latency at LAN-WebRTC level.
- HTTPS uses a persistent self-signed certificate for the LAN (browsers require a secure context for microphone access). Accept the warning on the phone once; on the PC the certificate is trusted via the Windows Root store.

## Requirements

- Windows 10/11 with WebView2 Runtime (preinstalled on current builds)
- Python **3.12 / 3.13** for development (`pywebview` does not support 3.14 yet)
- Phone and PC on the same Wi-Fi

## Run from source

```bat
py -3.13 -m venv .venv
.venv\Scripts\pip install -r requirements.txt -r requirements-windows.txt
.venv\Scripts\python main.py
```

Note: without admin rights the firewall rules, certificate trust install and first-run driver install are skipped (your machine likely already has VB-CABLE installed, in which case everything else works).

## Build single exe

```bat
build.bat
```

Output: `release\AkiMic.exe` (kept current). PyInstaller work dirs are cleaned up automatically. The exe requests admin via its manifest and bundles the web UI + VB-CABLE setup.

## Testing

Run from the repository root (with `.venv` set up as above; Node.js is only needed for the `node --check` syntax checks):

```bash
.venv/Scripts/python scripts/test_signaling.py
.venv/Scripts/python scripts/smoke_test.py
.venv/Scripts/python scripts/test_authenticode.py
node --check webui/assets/desktop.js
node --check webui/assets/mobile.js
.venv/Scripts/python -m py_compile akimic/*.py akimic/driver/*.py main.py
```

`test_authenticode.py` runs on Windows only. Its real VB-CABLE installer pass path needs the zip locally — set `AKIMIC_VBCABLE_ZIP` or keep `REF-ZeroMic-main/drivers/vbcable.zip` — otherwise that path prints SKIP instead of failing.

## Usage

1. Run AkiMic (as admin).
2. Scan the QR with your phone, accept the certificate warning once.
3. Tap the mic button on the phone.
4. In Discord / your game, set the microphone to **CABLE Output (VB-Audio Virtual Cable)**.

## Troubleshooting

| Symptom | Fix |
|---|---|
| Phone can't open the URL | Same Wi-Fi? Corporate APs isolate clients — use a hotspot if needed. |
| No microphone in apps | Select "CABLE Output (VB-Audio Virtual Cable)" as the input device; restart the app if it was running before. |
| PC lost default speaker after first run | AkiMic restores it automatically; if it still changed, set it back manually once. |
| Cert warning on phone | Expected (self-signed LAN HTTPS) → Advanced → Proceed. |

## Project layout

```
akimic/           Python package (server, driver, tray, settings, net, main, certs)
webui/            desktop + mobile pages, shared tokens.css, lang packs
assets/           vbcable.zip, icon-src.png + generated icon.ico/icon.png
release/          latest packaged AkiMic.exe (mirrored on every build)
scripts/          cleanup_endpoint_name.py, make_icon.py, smoke_test.py, test_authenticode.py, test_signaling.py
```

- `cleanup_endpoint_name.py` — one-off repair for old "AkiMic Output" rename residue (needs an elevated shell to write the registry).
- `make_icon.py` — generates `assets/icon.png` and `assets/icon.ico` from `assets/icon-src.png`.
- `smoke_test.py` — boots the real server in isolation and requests every page and API endpoint.
- `test_signaling.py` — signaling and HTTP auth matrix tests.
- `test_authenticode.py` — Windows driver-signature verification integration test.

## License

GPL-3.0 (see [LICENSE](LICENSE) and [NOTICE](NOTICE)). AkiMic is a modified and rewritten personal version based on ZeroMic by Hypixice Studio (GPL-3.0, https://github.com/hypixice/ZeroMic); modifications began in 2026-11 and run through v1.0.3 (2026-12). VB-CABLE is a separate donationware product by VB-Audio (Vincent Burel), distributed under its own terms.

---

# 中文

**AkiMic** 把手机变成 Windows 电脑的无线麦克风：音频经局域网 WebRTC 直连进虚拟声卡——一键配置，手机无需安装任何 App：扫码、点一下、开说。

> **v1.0.3 —— 最终稳定版**
> 计划中的最后一个版本。汇总 v1.0.2 / v1.0.3 的关键加固：固定 Authenticode 发布者的供应链校验、自动重连与状态锁竞态修复，以及收官修复——默认扬声器恢复、提权/卸载判据、仅限局域网（LAN-only）防火墙迁移、GET 认证、i18n/状态显示、设备默认路由、证书中文主机名与 VU 重置。后续不再更新；代码保持开源、可下载、可 fork。

## 下载

| 平台 | 文件 | 说明 |
|------|------|------|
| Windows 10/11 x64 | [AkiMic.exe](https://github.com/AkiroMusic/AkiMic/releases/latest/download/AkiMic.exe) | 绿色单文件——以管理员运行（首跑自动配置虚拟设备） |

需要免费的 [VB-CABLE](https://vb-audio.com/Cable/) 虚拟声卡——AkiMic 首次启动会自动检测并安装。

---

把手机变成电脑的无线麦克风——一键启动、局域网 WebRTC、Aurora Dusk 界面。

AkiMic 是基于 Hypixice Studio 的 [ZeroMic](https://github.com/hypixice/ZeroMic)（GPL-3.0）修改并重写而来的个人版本，修改始于 2026-11，至 2026-12 v1.0.3，见 [LICENSE](LICENSE) 与 [NOTICE](NOTICE)。手机无需装任何 App：扫码、点一下、开说。

## 特性

- **一键流程**——启动后全自动：驱动检测（首跑静默安装）、防火墙放行（TCP 信令 + UDP ICE，仅限局域网，不再弹安全警报）、持久化证书受电脑信任、扫码配对、设备自动匹配、默认扬声器保护恢复。
- **Aurora Dusk 界面**——基于 Aki 设计系统、平面化渲染：Aurora Dusk 配色、干净面板、4 套可切换配色、真实 RMS 电平表、往返延迟显示。窗口自由缩放。
- **自动重连**——手机页面唤醒（锁屏 / 切后台返回）或 Wi-Fi 抖动后自动重建 WebRTC；手机离开时桌面端干净复位。iOS 可能需要手动切回页面。
- **设置持久化**——语言、主题、增益、输出设备保存在 exe 旁（`settings.json`），绿色便携。
- **系统托盘**——最小化到托盘，托盘可静音，单实例保护。

## 工作原理

```
手机浏览器（麦克风）──局域网 WebRTC 直连──▶ 电脑 WebView2 ──Web Audio──▶ "CABLE Input"
                                                                        │
                                        VB-CABLE 虚拟声卡环回 ◀──────────┘
                                                                        │
游戏 / Discord 选 "CABLE Output" 作为麦克风 ◀───────────────────────────┘
```

- Python 只负责信令（Socket.IO）、内置网页、驱动管理与窗口壳，**音频数据完全不经过 Python**，延迟就是局域网 WebRTC 的延迟。
- HTTPS 使用持久的局域网自签名证书（浏览器要求安全上下文才给麦克风权限）。手机首次需手动信任一次；电脑端证书已通过系统根存储信任。

## 环境要求

- Windows 10/11 + WebView2 Runtime（新版系统自带）
- 开发用 Python **3.12 / 3.13**（`pywebview` 暂不支持 3.14）
- 手机与电脑同一 Wi-Fi

## 源码运行

```bat
py -3.13 -m venv .venv
.venv\Scripts\pip install -r requirements.txt -r requirements-windows.txt
.venv\Scripts\python main.py
```

说明：非管理员运行时会跳过防火墙规则、证书信任安装与首跑驱动安装（本机若已装 VB-CABLE，其余功能不受影响）。

## 打包单文件

```bat
build.bat
```

输出：`release\AkiMic.exe`（保持最新），PyInstaller 中间目录构建后自动清理。exe 的 manifest 自动请求管理员，内嵌网页与 VB-CABLE 安装包。

## 测试

在仓库根目录执行（`.venv` 按上文准备好；Node.js 仅用于 `node --check` 语法检查）：

```bash
.venv/Scripts/python scripts/test_signaling.py
.venv/Scripts/python scripts/smoke_test.py
.venv/Scripts/python scripts/test_authenticode.py
node --check webui/assets/desktop.js
node --check webui/assets/mobile.js
.venv/Scripts/python -m py_compile akimic/*.py akimic/driver/*.py main.py
```

`test_authenticode.py` 仅在 Windows 运行。真实 VB-CABLE 安装包验签通过路径需要本地有安装包：设置环境变量 `AKIMIC_VBCABLE_ZIP`，或保留 `REF-ZeroMic-main/drivers/vbcable.zip`——否则该路径打印 SKIP 而不判失败。

## 使用

1. 以管理员运行 AkiMic。
2. 手机扫二维码，证书警告「高级 → 继续访问」一次。
3. 手机上点按麦克风按钮。
4. 在 Discord / 游戏里把麦克风输入设为 **CABLE Output (VB-Audio Virtual Cable)**。

## 常见问题

| 现象 | 处理 |
|---|---|
| 手机打不开地址 | 确认同一 Wi-Fi；部分公共 AP 开了客户端隔离，可改用手机热点。 |
| 软件里找不到麦克风 | 输入设备选 "CABLE Output (VB-Audio Virtual Cable)"；软件是开着的就重启它。 |
| 首跑后默认扬声器变了 | AkiMic 会自动恢复；若仍变化，手动切回一次即可。 |
| 手机提示证书不安全 | 正常现象（局域网自签名 HTTPS）→ 高级 → 继续访问。 |

## 项目布局

```
akimic/           Python 包（server / driver / tray / settings / net / main / certs）
webui/            桌面端 + 手机端页面、共享 tokens.css、语言包
assets/           vbcable.zip、icon-src.png 及生成的 icon.ico / icon.png
release/          最新打包的 AkiMic.exe（每次构建自动同步）
scripts/          cleanup_endpoint_name.py、make_icon.py、smoke_test.py、test_authenticode.py、test_signaling.py
```

- `cleanup_endpoint_name.py`——一次性修复旧版 "AkiMic Output" 改名残留（需管理员权限写注册表）。
- `make_icon.py`——从 `assets/icon-src.png` 生成 `assets/icon.png` 与 `assets/icon.ico`。
- `smoke_test.py`——隔离启动真实服务器并请求全部页面与 API。
- `test_signaling.py`——信令与 HTTP 鉴权矩阵测试。
- `test_authenticode.py`——Windows 驱动签名校验集成测试。

## 许可

GPL-3.0（见 [LICENSE](LICENSE) 与 [NOTICE](NOTICE)）。AkiMic 是基于 Hypixice Studio 的 ZeroMic（GPL-3.0，https://github.com/hypixice/ZeroMic）修改/重写而来的个人版本，修改始于 2026-11，至 2026-12 v1.0.3。VB-CABLE 为 VB-Audio（Vincent Burel）的独立捐赠软件，按其自身条款分发。

---

## Version history / 版本历史

- v1.0.0 (2026-11-09) — Initial release: phone as a wireless microphone over LAN WebRTC, QR pairing, automatic VB-CABLE setup. / 首个版本：手机经局域网 WebRTC 作为电脑无线麦克风，扫码配对，自动安装 VB-CABLE。
- v1.0.1 (2026-11-10) — Security & reliability hardening: authenticated pairing, loopback-only management APIs, audio lifecycle and ICE queue fixes. / 安全与可靠性加固：扫码配对鉴权、管理接口仅限本机、音频生命周期与 ICE 队列修复。
- v1.0.2 (2026-11-10) — Second hardening round: state locks, dual-token settings auth, per-rule firewall ownership, strict origin checks, Authenticode publisher pin. / 第二轮加固：状态锁、双 token 设置鉴权、防火墙规则逐条归属、严格 Origin 校验、Authenticode 发布者锁定。
- v1.0.3 (2026-12) — Final stable release / 最终稳定版: Authenticode enum + publisher pin, reconnect/state-lock fixes, default-speaker recovery, elevation/uninstall criteria, LAN-only firewall migration, GET auth, i18n/status display, device default routing, Chinese-hostname certificates, VU reset.

Full changelog: [CHANGELOG.md](CHANGELOG.md) · attribution and modification notice: [NOTICE](NOTICE).
