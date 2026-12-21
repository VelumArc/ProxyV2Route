<p align="center">
  <img src="docs/brand-icon.png" alt="Proxy V2Route 标识" width="100" height="100">
</p>
<h1 align="center">Proxy V2Route</h1>
<p align="center"><strong>给浏览器单独选一条线路</strong><br>切换浏览器情景，按网站分流，保留 v2rayN 主线路。</p>
<p align="center"><strong>简体中文</strong> · <a href="README.en.md">English</a> · <a href="README.zh-TW.md">繁體中文</a> · <a href="README.ja.md">日本語</a> · <a href="README.es.md">Español</a> · <a href="README.de.md">Deutsch</a></p>
<p align="center"><a href="https://velumarc.github.io/ProxyV2Route/?lang=zh">项目主页</a> · <a href="INSTALL.md">安装说明</a> · <a href="SOURCES.md#source-map">源码导航</a> · <a href="https://github.com/VelumArc/ProxyV2Route/issues">问题反馈</a></p>

## 三步开始使用

Chrome 和 Firefox 扩展、Windows 配套组件均已发布 **[1.2.77](https://github.com/VelumArc/ProxyV2Route/releases/tag/v1.2.77)**。

| 操作 | 说明 |
| --- | --- |
| **01** · 安装扩展 | **安装浏览器扩展。** 从 [Chrome 应用商店](https://chromewebstore.google.com/detail/proxy-v2route/mngpdlmiimigbloccmolkjbcagonijlm) 或 [Firefox 附加组件商店](https://addons.mozilla.org/firefox/addon/proxy-v2route/) 安装。在 Firefox 的扩展详情中启用「允许在隐私窗口中运行」，普通窗口应用代理也需要这项权限。 |
| **02** · Windows 必备组件 | **[安装 Windows 组件（节点代理必备）](https://github.com/VelumArc/ProxyV2Route/blob/main/INSTALL.md#windows-companion)** Chrome 与 Firefox 共用一份。安装器自带 Python、Xray 和 MTR，无需安装 v2rayN。未安装时，可在扩展「设置」中点「下载安装器」，校验完成后手动运行。 |
| **03** · 应用情景 | **检查连接，导入并使用。** 在「设置」确认组件已连接，未连接时点「检查连接」。在「节点库」导入自己的节点或订阅，再到「情景模式」点「新建情景」，输入名称、选择线路并点「应用情景」。可在 IP 工具核对出口。 |

**环境要求** · Windows 10/11 x64 · .NET Framework 4.5.2+ · Chrome 120+ / Firefox 140+

> Windows 安装器目前未作代码签名。本项目不提供代理服务器或订阅。[完整包与源码](https://github.com/VelumArc/ProxyV2Route/releases/latest)

### 新版变化

- 同一设置页内切换情景会保留草稿。若其他窗口修改了同一情景，请先复制想保留的内容，再点「取消」载入最新设置。
- 使用 1.2.77 扩展和配套组件可分批读取大型节点目录。已保存的订阅首次刷新失败时，在「管理订阅」中重试即可。

[扫描兼容范围](docs/OUTBOUND-ADAPTER.md) · [节点与订阅导入](docs/NODE-IMPORT.md)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/dark/workspace-zh.png">
  <img src="docs/assets/workspace-zh.png" alt="Proxy V2Route 情景工作区" width="1280">
</picture>

<sub>1.2.77 界面预览，使用虚构情景。</sub> [浅色](docs/assets/workspace-zh.png) · [暗色](docs/assets/dark/workspace-zh.png)

## 功能

- **情景切换** · 节点代理、手动 HTTP(S)/SOCKS 代理、自动规则与 PAC。支持直连、系统代理及跟随 v2rayN。
- **地址分流** · 按域名、泛域名、IP 或 IP:端口选择节点或已有情景。同一行可用逗号分隔多个地址。
- **节点与订阅** · 导入、搜索、隐藏、分组和排序。可按需启用订阅定时更新。
- **前置与链路** · 基础、前置和链式代理分别保留配置，均支持逐段延迟检测与停止。
- **网络检测** · 节点测速、出口 IP、下载／上传、Ping、TCPing、MTR 与网站连通检测。本机 Ping、TCPing 和 MTR 也需要此组件，检测从电脑直连目标。
- **界面与迁移** · 55 个语言／地区选项、深浅主题。导出情景及所用节点与链路。部分界面译文仍为未经人工审校的机器翻译。

直连与系统情景、工具栏快捷按钮共用规则。分流顺序为：不代理的地址 → 第一条匹配的策略 → 情景默认线路。

「保存」只记录修改。「应用情景」保存并立即切换。

[安装、升级与备份](INSTALL.md) · [从源码构建](SOURCES.md#zh-build) · [当前源码 ZIP](https://github.com/VelumArc/ProxyV2Route/archive/refs/heads/main.zip)

## 隐私与支持

配置和节点凭据保存在本机，不上传给开发者。网络工具会联系相应服务商。打开弹窗或 IP 工具、成功切换线路时，可能通过 ipify 检测出口 IP。情景备份含节点凭据且**未加密**，请妥善保管。检测结果不保证网站、账号或地区服务可用。

[隐私说明](docs/PRIVACY.md) · [浏览器权限](docs/PERMISSIONS.md) · [问题反馈](https://github.com/VelumArc/ProxyV2Route/issues)。反馈时请提供版本与复现步骤，移除凭据和个人数据。敏感问题联系 **1313333@gmail.com**。

本仓库当前的自有代码、文档与界面素材采用 [MIT + NO CLAUDE（MITNC-1.0）](LICENSE)。许可允许使用、修改、再分发和商用，第 2 条排除 Anthropic 及其定义的其他主体。

已发布的 1.2.77 及更早版本保留原有授权。第三方组件沿用各自许可与署名，详见[源码与许可说明](SOURCES.md)。
