# Changelog / 版本历史

All notable changes to AkiMic, newest first. Dates are release dates in 2026.
AkiMic 主要变更记录，按时间倒序排列，日期为 2026 年发布日。

---

## v1.0.3 (2026-12) — Final stable release / 最终稳定版

The closing release of AkiMic. It graduates after the full audit series
(rounds 1–5 plus the closing audit) and is the final stable version.
AkiMic 的收官版本：经过完整审查序列（第 1–5 轮及收官审查）后发布，为最终稳定版。

**Final stable release declaration / 最终稳定版声明**

- No further feature or security updates will be published. This repository
  is archived in spirit: the source code and release binaries remain
  available for download and may be forked under GPL-3.0.
- 不再发布任何功能更新或安全更新；代码与二进制保持可下载、可 fork（GPL-3.0）。

**What changed since v1.0.2 / 相对 v1.0.2 的变更**

Driver & supply chain / 驱动与供应链

- Authenticode check fixed to use `X509NameType::SimpleName` (the previous
  enum made every first-time driver install fail closed); PowerShell output
  is parsed as one strict JSON object, and the signer CN is pinned to the
  exact VB-Audio publisher identity. Installer and uninstaller paths travel
  through environment variables, never interpolated into elevated command
  text.
- 修复 Authenticode 校验使用 `X509NameType::SimpleName`（此前枚举错误导致首次
  安装驱动总是失败）；严格解析 JSON 输出，发布者 CN 精确锁定 VB-Audio；安装/卸载
  路径改用环境变量传递，不再拼接进提权命令文本。
- Elevation outcome is checked: UAC cancellation or `Start-Process` failure
  exits with code 99 instead of reporting silent success.
- 提权结果可判定：UAC 取消或启动失败以退出码 99 返回，不再误报成功。
- Uninstall success is confirmed by the virtual device actually disappearing
  (polled fresh, bypassing the sound-device cache); exit codes are only a
  candidate. Firewall rules are removed only after the device is gone.
- 卸载成功以虚拟声卡真实消失为准（轮询实时探测，绕过声卡缓存），退出码仅作参考；
  仅在设备确实移除后才删除防火墙规则。
- Default-speaker restore passes the device id via the environment, restores
  only the Console/Multimedia roles (0/1) and leaves the Communications
  default untouched; if the previous default cannot be read, the restore is
  skipped with a logged notice instead of guessing.
- 默认扬声器恢复通过环境变量传递设备 ID，仅恢复 Console/Multimedia 角色（0/1），
  不动 Communications 默认设备；读不到原默认设备时记录提示并跳过，不做猜测。
- Tolerates endpoints without an explicit `FriendlyName` registry value;
  the sound-device probe is cached under a lock with a short TTL and
  invalidated after install/uninstall.
- 容忍没有 `FriendlyName` 注册表值的音频端点；声卡探测加锁缓存（短 TTL），
  安装/卸载后主动失效。

Firewall, HTTP auth & signaling / 防火墙、HTTP 鉴权与信令

- LAN-only firewall migration: existing rules are validated by properties
  (direction, action, enabled, protocol, port, `RemoteIP=LocalSubnet`,
  description); a stale rule that does not match is replaced so the
  LAN-only guarantee actually holds.
- 仅限局域网（LAN-only）防火墙迁移：按属性校验已有规则（方向、动作、启用、
  协议、端口、`RemoteIP=LocalSubnet`、描述），不匹配的旧规则会被替换。
- GET authentication: `/api/platform` requires loopback plus the desktop
  session token (403 from the LAN or without a token); an unauthenticated
  or LAN `GET /api/settings` returns only the safe subset (`lang`,
  `mobile_gain`, `persisted`). Full settings need the desktop token.
- GET 认证：`/api/platform` 仅限本机回环 + 桌面会话 token（局域网或无 token
  返回 403）；未鉴权或局域网 `GET /api/settings` 只返回安全子集（`lang`、
  `mobile_gain`、`persisted`），完整设置需要桌面 token。
- Signaling state locks: the duplicate-join check and the `mute_state` role
  read run under the state lock; `mute_state` accepts only JSON booleans —
  no truthy coercion, no default-value leak.
- 信令状态锁：重复 join 检查与 `mute_state` 角色读取纳入状态锁；`mute_state`
  只接受 JSON 布尔值，不做隐式强转、不泄漏默认值。
- Server socket handoff: the listening socket is exclusively bound
  (`SO_EXCLUSIVEADDRUSE`) and passed to the server by file descriptor, closing
  the probe-then-rebind race; startup tries up to 3 candidate ports and
  cleanly stops a failed server before moving on.
- 监听套接字独占绑定（`SO_EXCLUSIVEADDRUSE`）后以文件描述符交给服务器，消除
  “探测—重绑”竞态；启动最多尝试 3 个候选端口，失败时先干净停止再换端口。

Client UI & mobile / 客户端与手机端

- Device default routing: a dedicated sentinel represents "system default
  speaker"; switching back to default clears any previously set explicit
  `sinkId`; legacy `default` saves are migrated.
- 设备默认路由：使用专用哨兵表示“系统默认扬声器”；切回默认时会清除此前设置的
  显式 `sinkId`；兼容迁移旧版 `default` 保存值。
- Reconnect races: mobile retry timers converge on one guarded
  `armRetry`/`retryTick` choke point and are cleared on PC connected, socket
  disconnect, peer left and close; a stale timer can no longer tear down a
  healthy connection.
- 重连竞态：手机端重试计时器统一收敛到带守卫的 `armRetry`/`retryTick`，在电脑
  连接、套接字断开、对端离开与关闭时清理，过期计时器不再破坏健康连接。
- i18n and status display: live status pills follow the selected language;
  the default-device option label refreshes on language switch; new messages
  distinguish "host busy" from "invalid pairing link", and "microphone
  denied" from "microphone failed to start"; SVG class handling fixed.
- i18n 与状态显示：实时状态胶囊随语言切换更新；默认设备选项文案同步刷新；
  新增文案区分“主机被占用”与“配对链接无效”、“麦克风权限被拒”与“麦克风启动
  失败”；修正 SVG class 的设置方式。
- VU meter resets on teardown; overlay retry button retries the last action
  (install or uninstall).
- 连接拆除时 VU 重置；覆盖层重试按钮重试上一次操作（安装或卸载）。

Certificates / 证书

- Certificate generation tolerates non-ASCII hostnames (e.g. Chinese machine
  names): the hostname SAN is IDNA-encoded when possible and omitted
  otherwise, instead of failing the whole certificate.
- 证书生成兼容非 ASCII 主机名（如中文计算机名）：主机名 SAN 尽量 IDNA 编码，
  无法编码时省略，不再导致整张证书生成失败。

Docs, site & repository / 文档、站点与仓库

- README rewritten for the final release: final-version notice, Testing
  section, project layout, bilingual attribution to ZeroMic by Hypixice
  Studio, version history and changelog link.
- README 按最终版重写：最终版声明、测试章节、项目布局、对 Hypixice Studio
  ZeroMic 的双语归属、版本历史与 CHANGELOG 链接。
- New `NOTICE` (modification notice and third-party components), new
  `CHANGELOG.md` (this file), and a GitHub Pages landing site under `docs/`.
- 新增 `NOTICE`（修改声明与第三方组件）、`CHANGELOG.md`（本文件）与 `docs/`
  下的 GitHub Pages 站点。
- `.gitignore` covers runtime certificates/temp files and local tooling.
- `.gitignore` 补充运行期证书/临时文件与本地工具目录。

Tests / 测试

- `scripts/test_signaling.py` and `scripts/smoke_test.py` extended for token
  authentication, the safe settings subset, `/api/platform` 403 paths and
  uninstall firewall-rule ownership; `scripts/test_authenticode.py` covers
  driver signature verification against the real installer.
- 扩充 `scripts/test_signaling.py` 与 `scripts/smoke_test.py`：token 鉴权、
  设置安全子集、`/api/platform` 403 路径与卸载防火墙归属；`test_authenticode.py`
  覆盖真实安装包的驱动签名校验。
- The complete verification suite (`test_signaling`, `smoke_test`,
  `test_authenticode`, JS syntax checks, Python compile, full build) is run
  and its results are recorded at release time.
- 完整验证套件（`test_signaling`、`smoke_test`、`test_authenticode`、JS 语法
  检查、Python 编译检查、完整构建）在发布时运行并记录结果。

**Download / 下载**: `AkiMic.exe` — portable single exe, run as administrator.

**SHA-256**: see the v1.0.3 GitHub Release asset / 见 v1.0.3 Release 资产与 Release notes

---

## v1.0.2 (2026-11-10) — Supply-chain & state hardening / 供应链与状态加固

Fourth audit round over v1.0.1.

- **Command-injection fix** — the driver signature check passes the file path
  via an environment variable instead of interpolating it into the elevated
  PowerShell command; the signer identity is matched exactly and pinned to
  the VB-Audio publisher CN.
- **Firewall ownership** — firewall rules are tracked per rule by name and
  only rules created by this run are removed; pre-existing rules are never
  touched.
- **Reconnect race fixed** — the phone can no longer send an offer before the
  server has accepted its join; the offer is (re)issued once the desktop is
  confirmed online.
- **Dual-token settings API** — the desktop session writes settings with its
  per-run token; a paired phone may only write its own gain, authenticated
  with the QR pairing secret.
- **Locked signaling state** — join/offer/answer/ICE share a single lock so
  concurrent connections cannot race slots.
- Zip-bomb caps on the bundled driver archive; GUI startup rollback when
  window creation fails; settings reject patches where every field is
  invalid.

- **命令注入修复** — 驱动签名校验通过环境变量传递文件路径，不再拼接到提权
  PowerShell 命令；发布者身份精确匹配并锁定 VB-Audio 发布者 CN。
- **防火墙归属** — 防火墙规则按名称逐条跟踪，只删除本轮创建的规则，不触碰既有规则。
- **重连竞态修复** — 服务器接受 join 之前手机不再提前发送 offer，桌面确认在线后
  重新（重）发 offer。
- **双 token 设置接口** — 桌面会话用每轮 token 写设置；已配对手机只能用二维码
  配对密钥写自己的增益。
- **信令状态锁** — join/offer/answer/ICE 共享同一把锁，避免并发连接抢占槽位。
- 驱动压缩包解压上限；窗口创建失败时回滚已完成的启动步骤；设置全部字段非法时
  返回 400。

**Asset SHA-256**: `d6013cf059cb883f869c353ecc1a7c412f35e22a9d8bbd6081a0191e92c6ea9f`

---

## v1.0.1 (2026-11-10) — Security & reliability hardening / 安全与可靠性加固

Security and reliability hardening over v1.0.0.

- **Authenticated pairing** — the QR carries a per-run secret; the desktop
  session uses its own token (loopback-only delivery). LAN clients without
  credentials cannot join or inject signaling.
- **Fixed the "connected but silent" root cause** — the audio pipeline no
  longer tears down the live WebRTC connection on track arrival.
- **Management APIs locked to this machine** — driver install/uninstall and
  exit require a per-run token header; phones may only write their own gain.
- **Hardened startup** — the port is allocated before firewall rules (rolled
  back on any failure); a real `/healthz` readiness probe; firewall rules are
  removed on graceful exit.
- **Driver supply-chain checks** — safe zip extraction and Authenticode
  verification pinned to the VB-Audio publisher.
- **Reliability** — ICE candidate queueing on both ends, EMA-smoothed
  latency and packet loss, settings schema validation with atomic writes,
  auto-reconnect on desktop recovery.

- **扫码配对鉴权** — 二维码携带每轮随机配对密钥；桌面会话使用独立 token（仅本机
  回环下发）；无凭证的局域网客户端无法加入或注入信令。
- **修复“已连接但无音频”根因** — 音轨到达时不再拆除正在工作的 WebRTC 连接。
- **管理接口仅限本机** — 驱动安装/卸载与退出需要每轮 token 请求头；手机只能写
  自身增益。
- **启动加固** — 先分配端口再写防火墙规则（失败回滚）；真实 `/healthz` 就绪
  探针；正常退出时清理防火墙规则。
- **驱动供应链校验** — 安全解压压缩包，Authenticode 验签锁定 VB-Audio 发布者。
- **可靠性** — 两端 ICE 候选排队、EMA 平滑延迟与丢包、设置模式校验与原子写入、
  桌面恢复后自动重连。

**Asset SHA-256**: `45aa8341ca9b3c17dfdaf3517ae4f513e6977802b93f347c023d5bcb9a20f8ff`

---

## v1.0.0 (2026-11-09) — One-click flow / 一键流程

Initial release. Turn your phone into your PC's wireless microphone over LAN
WebRTC: launch, and AkiMic sets everything up automatically.
首个版本：通过局域网 WebRTC 把手机变成电脑的无线麦克风，一键完成全部配置。

- One-click flow: driver check/install, LAN-only firewall rules (no Windows
  security popups), persistent trusted local certificate, QR pairing, device
  matching.
- Auto-reconnect after lock screen / Wi-Fi hiccups.
- Live round-trip latency (RTT→jitter fallback, EMA), packet loss and VU level
  meters.
- Hardened signaling: Origin allow-list, single desktop slot, TUN fake-IP
  filter.
- Bilingual UI (EN/中文), 4 theme packs, tray, portable settings.

- 一键流程：驱动检测/安装、仅限局域网的防火墙规则（无 Windows 安全弹窗）、
  持久可信本地证书、二维码配对、设备匹配。
- 锁屏 / Wi-Fi 波动后自动重连。
- 实时往返延迟（RTT→抖动回退，EMA）、丢包与 VU 音量表。
- 加固信令：Origin 白名单、单桌面槽位、TUN fake-IP 过滤。
- 双语界面（EN/中文）、4 套主题、托盘、便携设置。

**Asset SHA-256**: `a6bb65a45d8707eefd44798b56de479441a2ce3ccb3c26bbad3563ac1bf1e768`

---

## Notes / 说明

- **Testing / 测试**: how to run the verification suite (signaling, smoke,
  Authenticode, JS checks, compile checks, build) is documented in the
  **Testing** section of [README.md](README.md#testing).
  验证套件的运行方式见 [README.md](README.md) 的 **测试** 章节。
- **Attribution / 归属**: AkiMic is a modified and rewritten personal version
  based on ZeroMic by Hypixice Studio (GPL-3.0). See [NOTICE](NOTICE) and
  [LICENSE](LICENSE).
  归属与修改声明见 [NOTICE](NOTICE) 与 [LICENSE](LICENSE)。
- Release asset SHA-256 digests for v1.0.0–v1.0.2 above were verified against
  the GitHub Releases API; the v1.0.3 digest is recorded in its GitHub
  Release notes and asset digest after the final build.
  以上 v1.0.0–v1.0.2 资产的 SHA-256 已通过 GitHub Releases API 只读核对；
  v1.0.3 的哈希在最终构建后记录于其 GitHub Release notes 与资产摘要。
