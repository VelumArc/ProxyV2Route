# IP and network tools / IP 与网络工具

The popup uses the existing ipify result and a local country table from the Windows companion. Only the address family is requested. No IP is sent to the companion or DB-IP for this lookup. Browser session storage may cache the public table and, for up to 30 minutes of display, a country code, timestamp and profile revision. Flags are approximate. If no measured country is available, the icon may reflect node metadata or a legacy profile name, or use the default symbol. The check never delays saving or switching.

弹窗复用 ipify 检测结果，在浏览器内查表。向 Windows 组件只请求 IPv4 或 IPv6 地址表，查询时不会把 IP 发给组件或 DB-IP。浏览器会话内可以缓存公开地址表、国家或地区代码、时间与情景修订标识。缓存结果最多沿用 30 分钟，保存和切换无需等待查询。国旗仅供参考。没有可用的实测结果时，可能显示节点资料或旧情景名称中的地区，也可能显示默认图标。

[IP Geolocation by DB-IP](https://db-ip.com/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The companion stores a compact conversion of the December 2026 Lite country data. The result describes the detected exit, not a device location. / 组件使用转换后的轻量国家库。该结果对应出口网络，不代表设备所在地。

- **IP tests / IP 检测**: Globalping supports Ping, Traceroute and MTR from up to three probes, with global, China, Asia, Europe and North America selections. Availability depends on the selected region. Targets default to the current browser exit IP and remain editable.
- **Ping.pe** sends the selected IP to ping.pe for ICMP or the IP and selected port to tcp.ping.pe for TCP when submitted. The form can pre-fill the current browser exit IP.

  表单可预填当前浏览器出口 IP。提交 ICMP 时，目标 IP 会发送给 ping.pe。提交 TCP 时，目标 IP 和端口会发送给 tcp.ping.pe。
- **Local Ping, TCPing and MTR / 本机 Ping、TCPing 与 MTR** run through the Windows companion. They probe the selected target or node endpoint directly from the computer. Use TCPing for IPv6.

  Windows 配套组件从本机直接探测所选目标或节点端点。IPv6 请用 TCPing。
- **Website tests / 网站检测**: GreatFire checks domains. The local catalog covers 52 public websites in AI, development, video/music, social, mainland and common-service categories. Check only selected visible entries; four requests run concurrently at most.
- **Speed / 测速**: one compact Cloudflare dialog offers download + upload or either direction, HTTP latency, live per-second rates and final averages. Each phase has a 10/50/100 MiB limit. FAST.com remains a separate provider.
- **Ping0** may retry in a tab on the original site if the report cannot be read directly. If verification is required, open or switch to the Ping0 tab and complete it yourself.

  若无法直接读取报告，扩展可能在 Ping0 原站标签页重试。若网站要求验证，请切换到该标签页自行完成。

Firefox Ping0 reports also require the optional `locationInfo` data permission for IP-based location, not device geolocation access. / Firefox 的 Ping0 报告还需允许可选的 `locationInfo` 数据许可，用于 IP 归属地，不是设备定位权限。

网络测试是特定时刻、特定测量路径的结果。网站“已响应”不等于地区解锁；远端探针无法单凭一条超时证明 IP 被墙。关闭弹窗停止本地测试。

情景与代理链配置见[安装说明](https://github.com/VelumArc/ProxyV2Route/blob/main/INSTALL.md)，选齐节点后保存并应用。

基础、前置和链式代理都可在连接顺序卡片点击“检测链路”，查看逐段状态和延迟。链路检测使用临时核心测试累计路径，每一段都经过前面的全部代理。红色表示本次路径失败，灰色表示后续未检测；停止后等待当前有时限的探测结束。继承链无法解析时需先修复配置；“跟随 v2rayN”下可先编辑多层链，选择具体落地节点后才能保存或检测。

See the [installation guide](https://github.com/VelumArc/ProxyV2Route/blob/main/INSTALL.md) for profile and chain setup. Save a complete chain before applying it. Basic, predecessor and chain modes all provide Test and Stop controls with per-path status and latency in the connection-order card. Diagnostics test each cumulative path from entry to exit; unresolved inherited chains require configuration repair first.
