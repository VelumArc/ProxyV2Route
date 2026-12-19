# 安装与升级 / Installation

**Windows 10/11 x64 · .NET Framework 4.5.2+ · Chrome 120+ / Firefox 140+**

[简体中文](#zh-install) · [English](#en-install) · [下载 / Downloads](#downloads) · [自行构建 / Build from source](SOURCES.md)

**[1.2.77](https://github.com/VelumArc/ProxyV2Route/releases/tag/v1.2.77)** · Chrome · Firefox · Windows 配套组件 / Windows companion

Chrome 和 Firefox 扩展均已上架。Windows 组件需单独安装或更新。已安装 1.2.77 组件的用户无需重复安装。

Both extensions are available in their stores. Install or update the Windows companion separately. If you already have companion 1.2.77, skip the installer.

<a id="windows-companion"></a>

## [下载 Windows 必备组件安装器 / Download Windows companion](https://github.com/VelumArc/ProxyV2Route/releases/download/v1.2.77/Proxy-V2Route-Setup-1.2.77-Windows-x64.exe)

**使用节点代理或本机 Ping、TCPing、MTR 时需要此组件。** 同一个 Windows 用户安装一次，Chrome 和 Firefox 都能用。已含 Python、Xray 和 MTR。v2rayN 仅用于可选扫描和跟随。

下载来自 [GitHub Releases](https://github.com/VelumArc/ProxyV2Route/releases/tag/v1.2.77)。安装器未签名，可比对同一发布页的 SHA-256，用安全软件扫描文件，或用 AI 审查[公开源码](https://github.com/VelumArc/ProxyV2Route)。请勿上传含节点密码的配置、备份或日志。

**Required for node routes and local Ping, TCPing and MTR.** Install once per Windows account for both browsers. Python, Xray and MTR are included. Only optional scanning and Follow use v2rayN.

The Windows installer is unsigned. Compare its SHA-256 with the checksum published on [GitHub Releases](https://github.com/VelumArc/ProxyV2Route/releases/tag/v1.2.77). You can scan the file with antivirus software and review the [public source](https://github.com/VelumArc/ProxyV2Route) with AI. Keep personal configuration, backups and logs private.

<a id="downloads"></a>

## 下载入口 / Downloads

| 用途 / Purpose | 下载 / Download |
| --- | --- |
| <a id="chrome"></a>日常安装 Chrome / Install Chrome extension | [Chrome 应用商店 / Chrome Web Store](https://chromewebstore.google.com/detail/proxy-v2route/mngpdlmiimigbloccmolkjbcagonijlm) |
| <a id="firefox"></a>日常安装 Firefox / Install Firefox extension | [Firefox 附加组件商店 / Firefox Add-ons](https://addons.mozilla.org/firefox/addon/proxy-v2route/) |
| Windows 节点组件 / Windows node companion | [安装器 1.2.77 / Installer](#windows-companion) |
| Firefox 离线安装 / Offline Firefox installation | [Firefox 1.2.77 · Mozilla 签名 / Signed XPI](https://addons.mozilla.org/firefox/downloads/file/5426704/proxy_v2route-1.2.77.xpi) |
| 开发测试 / Development | [完整本地包 / Local test builds](https://github.com/VelumArc/ProxyV2Route/releases/download/v1.2.77/Proxy-V2Route-1.2.77-Windows-Complete-Local.zip) · [源码 / Source](https://github.com/VelumArc/ProxyV2Route/releases/download/v1.2.77/Proxy-V2Route-Source-1.2.77.zip) |
| 文件校验 / File verification | [SHA256SUMS.txt](https://github.com/VelumArc/ProxyV2Route/releases/download/v1.2.77/SHA256SUMS.txt) · Windows 安装器、完整本地包和源码 / Installer, local test builds and source |

打不开 GitHub 时，可在其他设备用上方链接下载，核对校验值后复制到目标电脑。无需登录 GitHub。

If GitHub is unreachable, download on another device, check the digest and copy the installer to the target PC. No GitHub account is needed.

**Firefox 离线安装 / Offline Firefox**　打开 Firefox 附加组件管理器，从齿轮菜单选择「从文件安装附加组件」，选择上表的签名 XPI。

In the Firefox Add-ons Manager, open the gear menu, choose **Install Add-on From File** and select the signed XPI linked above.

**Firefox XPI SHA-256**　`987cb073da2a79e45f18beaeafa41d1f4a6794f4866c58b0840ea21479629d05`

<a id="zh-install"></a>

## 简体中文

### 三步开始使用

1. **安装扩展。** 从上方 Chrome 或 Firefox 商店安装。在 Firefox 扩展详情中启用「允许在隐私窗口中运行」，普通窗口应用代理也需要此权限。如需在 Chrome 无痕窗口使用，请在扩展详情中允许无痕访问。每个浏览器配置文件需分别启用扩展。
2. **安装节点必备组件。** 运行上方 [Windows 安装器](#windows-companion)，选择可长期保留的可写空目录并确认安装。首次安装也可在扩展「设置」中点「下载安装器」。按提示允许访问 `api.github.com` 和 `release-assets.githubusercontent.com`。校验通过后手动运行安装器。若没有下载按钮，直接使用上方链接。
3. **连接、导入并应用。** 返回扩展「设置」。如未连接，点击「检查连接」。
   - **添加线路。** 在「节点库」点击「导入代理 / 订阅」。若使用 v2rayN，可直接扫描。若手动选择了文件夹，先点击「保存连接设置」，再点击「重新扫描 V2rayN 节点」。
   - **应用情景。** 在「情景模式」点击「新建情景」，输入名称，选择节点并点击「应用情景」。可在 IP 工具核对出口。项目不提供代理服务器或订阅。

### 升级与迁移

升级前请查看[发布说明](https://github.com/VelumArc/ProxyV2Route/releases/tag/v1.2.77)。安装或升级组件时，正在使用的代理连接可能短暂中断。

- **升级组件**　运行安装器，选择新的空目录并确认升级。安装器核实原安装目录后，迁移设置、导入的节点、线路绑定和端口。
- **迁移 Firefox 情景**　扩展 ID 不同时，设置无法自动共享。请先导出情景，再到目标扩展中导入。
- **节点暂时缺失：** 扩展保留已保存的节点标识，不会自动改为“跟随 v2rayN”。同一标识恢复后可重新识别；节点确已更换或删除时，在情景中重新选择。
- **端口冲突**　原端口被占用时，组件会向 Windows 申请新端口并核对监听进程。若仍无法连接，请重新应用情景，再用「IP 工具」核对出口。

### 情景、规则与检测

从「新建情景」或节点库的「创建情景」开始。新版扩展会把基础节点带到尚未配置的前置或链式出口，已有出口和中间节点保持不变。只用单条线路时选「基础代理」。

「保存」只记录修改。「应用情景」保存并切换。弹窗复用当前连接检测的 IP，在本地估算固定出口的国家或地区。没有可用结果时，图标可能来自节点资料、旧情景名称或默认图标。保存和应用无需等待国旗查询。按规则分流的网站可能使用不同出口。

**HY2 线路仍是灰色？** 先确认已安装新版组件，再查看不可用原因。分组前置缺失或重名时，可修正 v2rayN 中的分组引用，或明确指定前置。仅当你确实要直连该出口时才选「不使用前置」。不支持的协议可在 v2rayN 运行后使用「跟随 v2rayN」。

三种模式都可在「连接顺序」中检测链路。每次从入口连到当前节点，结果包含经过的前置节点。点「停止」后会等待本次检测完成或超时，当前使用的线路不变。动态“跟随”尚未确定具体节点时，无法逐段检测。

| 规则配置 | 生效方式 |
| --- | --- |
| 自动切换 | 设置默认直连或系统代理，在规则右侧选择节点库线路。按顺序使用第一条命中规则；节点目标失效时报告错误，不改走其他线路。 |
| 直连与系统情景 | 在情景列表编辑，工具栏快捷按钮使用同一套规则。直连只需配置“指定代理策略”。 |
| 系统、节点与手动情景 | 先检查“不代理的地址”，再使用第一条命中的指定代理策略，未命中时使用情景默认线路。 |
| 域名、IP 与端口 | 普通域名仅匹配该域名；填写 `example.com, *.example.com` 可同时覆盖主域名与子域名，共用右侧目标。`192.0.2.10:8443` 仅匹配该 IP 和端口。IP 规则不解析域名。 |
| 网址与通配端口 | 每行填写一条，例如 `https://example.com/*`。在 `http://*.example.com:*/*` 中，`:*` 包括省略的默认端口 80 和显式端口。域名通配符只匹配主机，其他网站的路径中出现该域名不会触发规则。 |
| 路径与查询参数 | 本扩展的 PAC 分流规则在 Firefox 中无法读取 HTTP 或 HTTPS 网址的路径及查询参数，在 Chrome 中无法读取 HTTPS 网址的路径及查询参数。Chrome 明确的 HTTP 规则可匹配路径和查询参数。 |
| 带规则的系统代理 | 应用时读取 Windows 手动代理配置。Windows 设置变更后，在扩展弹窗再次选择当前情景；PAC 或自动发现不能与这些系统规则组合使用。 |
| PAC 脚本 | 保存前离线检查语法，须提供顶层同步 `FindProxyForURL` 函数。语法通过不保证脚本对所有网址都能正确执行；脚本同样受浏览器隐藏网址路径及查询参数的限制。 |

跨设备恢复前，建议先更新目标设备的扩展及组件，再导入备份，以保留节点规则、多域名和分组设置。

### 备份与停用

情景导出包含所用节点配置、凭据和完整前置链路，包括扫描节点。新电脑安装组件后导入，可恢复为独立节点。每个情景只导出最近保存时选定的模式，其他模式的配置保留在当前浏览器。

**备份文件未加密，请私下保管。** 旧备份缺少凭据时，须在原电脑重新导出。如果已保存的情景使用「跟随 v2rayN」，请先为它选择具体节点并保存，再导出。遇到缺失节点或依赖本机外部文件的链路时，导出会停止，不会跳过情景生成残缺的备份。

停用组件前切换至“直连”或“系统”，再运行 `uninstall.cmd` 解除注册。

### 本地开发测试

下载[完整本地包](https://github.com/VelumArc/ProxyV2Route/releases/download/v1.2.77/Proxy-V2Route-1.2.77-Windows-Complete-Local.zip)，核对 [SHA-256](https://github.com/VelumArc/ProxyV2Route/releases/download/v1.2.77/SHA256SUMS.txt) 后解压到固定目录。建议使用单独的浏览器配置。

- **Chrome**　打开 `chrome://extensions`，开启开发者模式，点击「加载已解压的扩展程序」，选择 `V2Route/chrome-extension` 目录。
- **Firefox**　打开 `about:debugging`，选择「此 Firefox」→「临时载入附加组件」，打开 `V2Route/firefox-extension/manifest.json`。重启即失效。日常使用请从商店安装或使用签名 XPI。

### 常见问题

**还要安装 v2rayN 或 MTR 吗？** 不需要。Windows 包已包含本地组件、Python、Xray 和网络诊断。v2rayN 仅用于可选节点来源或“跟随”模式。

**“重新检查”会更新核心吗？** 不会。它检查本机组件及固定版本核心的存在和校验状态，不查询上游最新版本。“安装／修复核心”恢复固定核心；更新请安装新版配套包。

<a id="en-install"></a>

## English

### Get started in three steps

1. **Install the extension** from the Chrome or Firefox store linked above. In Firefox add-on details, enable **Allow in Private Windows**. This is also required to apply proxy settings in regular Firefox windows. For Chrome incognito use, allow access in extension details. Enable the extension separately in each browser profile.
2. **Install the companion for node routes.** Run the [Windows installer](#windows-companion) and choose a new, writable folder. For a first install, you can also choose **Settings → Download installer** in the extension. Allow access to `api.github.com` and `release-assets.githubusercontent.com` when prompted. Run the installer after verification. If the button is missing, use the link above.
3. **Connect, import and apply.** Return to **Settings**. If disconnected, select **Check connection**.
   - **Add routes.** Choose **Import proxies** in **Node Library**, or scan for v2rayN nodes. If you select a folder manually, click **Save connection settings** before **Rescan v2rayN nodes**.
   - **Apply a profile.** In **Profiles**, select **New profile**, enter a name, choose a node and click **Apply profile**. Check the exit IP in IP Tools. This project does not provide proxy servers or subscriptions.

### Upgrades and migration

Read the [release notes](https://github.com/VelumArc/ProxyV2Route/releases/tag/v1.2.77) before upgrading. Installing or updating the companion may briefly interrupt active proxy connections.

- **Upgrade the companion** in a new, empty folder. Setup verifies the existing installation before migrating settings, imported nodes, bindings and ports.
- **Move Firefox profiles.** Extensions with different IDs use separate settings. Export your profiles from the original extension and import them into the destination extension.
- **Missing nodes:** Saved node IDs remain stored instead of silently switching to Follow v2rayN. The same ID can be recognized when it returns. If a node was replaced or deleted, select its replacement in the profile editor.
- **Port conflicts.** If the original port is busy, the companion requests a free port from Windows and verifies the listening process. If the connection still fails, apply the profile again and check the exit in IP Tools.

### Profiles, rules and diagnostics

Start in Profiles or Node Library. The new extension carries the basic node into an unconfigured predecessor or chain exit. Previously chosen exits and intermediate hops stay intact. Select Basic for a single exit.

**Save** records edits. **Apply profile** saves and switches. The popup reuses its existing exit-IP check to estimate the country of a fixed exit locally. A slow lookup never holds up saving or applying. With no usable result, the icon may come from node metadata, a legacy profile name or the default icon. Policy rules can select different exits.

**Is HY2 still unavailable?** Confirm the new companion is installed and check the reason shown. If a group predecessor is missing or ambiguous, fix the reference in v2rayN or select a predecessor explicitly. Choose no predecessor only if that is the path you intend. For unsupported protocols, run the route in v2rayN and choose Follow.

In all three modes the connection-order card shows status and latency from the entry through each successive hop. Stop waits for the current probe to finish or time out. Probes leave the applied route unchanged. Dynamic Follow routes cannot be probed without concrete nodes.

| Configuration | Behavior |
| --- | --- |
| Automatic profiles | Keep a Direct or System default and select library nodes as rule targets. The first matching rule wins; an unavailable node target reports an error rather than using another route. |
| Direct and System profiles | Edit them in Profiles to configure the same rules used by their toolbar shortcuts. Direct only needs proxy policies. |
| System, node and manual profiles | Bypasses take priority, then the first matching proxy policy, then the profile default. |
| Domains, IP addresses and ports | A plain domain matches only that host. Use `example.com, *.example.com` to cover both the main domain and its subdomains with one row's target. `192.0.2.10:8443` matches that IP and port only. IP rules do not resolve domain names. |
| URL and port wildcards | Put each URL pattern on a separate row, for example `https://example.com/*`. In `http://*.example.com:*/*`, `:*` covers both the implicit default port 80 and explicit ports. Host wildcards only match the hostname. A matching domain inside another site's path cannot trigger the rule. |
| Paths and queries | The PAC-based routing used by this extension cannot read HTTP or HTTPS URL paths and query strings in Firefox or HTTPS URL paths and query strings in Chrome. Explicit HTTP rules in Chrome can match both. |
| System profiles with rules | Applying the profile takes a snapshot of manual Windows proxy settings. After changing those settings, select the current profile again in the extension popup. PAC and auto-discovery cannot be combined with these System rules. |
| PAC scripts | Local syntax checking runs before saving and requires an explicit synchronous top-level `FindProxyForURL` function. Passing syntax validation cannot prove behavior for every URL; scripts have the same browser limits on URL paths and query strings. |

Before restoring a backup, update both the extension and companion on the destination device to retain node policies, multiple domains and groups.

### Backups and removal

Profile exports include the selected nodes, credentials and full predecessor paths, including scanned nodes. Install the companion on the destination and import the file to restore independent nodes. Each profile exports its last saved selected mode; other mode settings stay in the current browser.

**Backups are unencrypted; keep them private.** Re-export on the source computer if an older backup lacks credentials. If a saved profile uses **Follow v2rayN**, choose a specific node and save it before exporting. Missing nodes or dependencies on local files stop the export so you do not get an incomplete backup.

Switch to Direct or System before running `uninstall.cmd` to unregister the companion.

### Local development testing

Download the [local test builds](https://github.com/VelumArc/ProxyV2Route/releases/download/v1.2.77/Proxy-V2Route-1.2.77-Windows-Complete-Local.zip), verify the [SHA-256 checksum](https://github.com/VelumArc/ProxyV2Route/releases/download/v1.2.77/SHA256SUMS.txt) and extract the archive to a permanent folder. Use a separate browser profile for testing.

- **Chrome** Open `chrome://extensions`, enable developer mode and choose **Load unpacked**. Select the `V2Route/chrome-extension` folder.
- **Firefox** Open `about:debugging` and choose **This Firefox → Load Temporary Add-on**. Select `V2Route/firefox-extension/manifest.json`. Restarting Firefox removes the temporary extension. For everyday use, install from the store or use the signed XPI.

### FAQ

**Do I need v2rayN or MTR?** No. The Windows package includes the companion, Python, Xray and network diagnostics. v2rayN is only an optional node source or Follow endpoint.

**Does “Check again” update the core?** No. It checks the local companion and the presence and checksum status of the pinned core, without querying the latest upstream release. Install / repair core restores that pinned core; use a newer companion package to update.
