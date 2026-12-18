# 运行环境 / Runtime requirements

**Chrome 1.2.75** · **Firefox 1.2.77** · **Windows 配套组件 / Companion 1.2.77**

| 项目 / Component | 要求 / Requirement |
| --- | --- |
| Windows | 10 / 11 x64 |
| .NET Framework | 4.5.2+ |
| Chrome | 120+ · [Chrome Web Store](https://chromewebstore.google.com/detail/proxy-v2route/mngpdlmiimigbloccmolkjbcagonijlm) |
| Firefox | 140+ · [Firefox Add-ons](https://addons.mozilla.org/firefox/addon/proxy-v2route/) |

## Windows 配套组件

完整 Windows 包包含 Python、Xray 和 `local.v2route` Native Messaging 宿主。组件按 Windows 用户注册；扩展身份需与宿主白名单匹配，安装目录需长期保留且可写。

导入节点通过随包核心运行。“跟随 v2rayN”需要它的本地代理正在运行。若手动选择 v2rayN 文件夹，请在扩展「设置」中先点「保存连接设置」，再点「重新扫描 V2rayN 节点」。

两款浏览器共用当前 Windows 用户下的组件。使用 1.2.77 或更新版本的扩展，可在「设置」下载并校验安装器。请手动打开安装器，在 Windows 中确认安装。若 GitHub 接口不可达，可检查现有网络及系统代理，或在其他设备下载安装器后离线安装。

安装、升级、扩展加载与停用见[安装说明](https://github.com/VelumArc/ProxyV2Route/blob/main/INSTALL.md)。权限和数据处理见[权限说明](PERMISSIONS.md)与[隐私说明](PRIVACY.md)。

### 本地端口

组件优先沿用当前绑定。遇到端口被占用或系统保留时，由 Windows 为受影响的线路分配可用回环端口，组件会核对监听进程。绑定期间发生冲突会有限重试，仍然失败时会报错。组件不会结束其他进程，也不会为此更改 v2rayN 主线路。

扩展 1.2.77 会在应用时同步情景和规则使用的端口。使用旧版扩展时，若组件重启后原端口不可用，请重新应用情景并核对出口。

## Windows companion

The complete Windows package includes Python, Xray and the `local.v2route` Native Messaging host. Registration is per Windows account. The extension identity must match the host allowlist, and the installation folder must remain writable and available.

Imported nodes run through the bundled core. Follow v2rayN requires its running local proxy. If you choose a v2rayN folder manually in Settings, select **Save connection settings** before **Rescan v2rayN nodes**.

One installation serves both browsers for the current Windows user. In extension version 1.2.77 or later, open Settings to download and verify the installer. Run the file and confirm installation in Windows. If GitHub is unreachable, check the current network and system proxy or copy the installer from another device.

### Local ports

The companion reuses existing bindings. If a port is occupied or reserved, Windows allocates a new loopback port for the affected route. The companion checks which process owns the listener. It retries bind conflicts a limited number of times and reports persistent failures. It leaves other processes and v2rayN's primary route alone.

Extension 1.2.77 refreshes profile and rule ports on application. If an earlier extension loses its original port after a companion restart, reapply the profile and confirm the exit.

See the [installation guide](https://github.com/VelumArc/ProxyV2Route/blob/main/INSTALL.md) for setup, upgrades, extension loading and removal. See [permissions](PERMISSIONS.md) and [privacy](PRIVACY.md) for access and data handling details.
