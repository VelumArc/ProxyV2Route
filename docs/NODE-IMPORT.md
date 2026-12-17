# Import proxies / 导入代理

Open **Node Library → Import proxies**. The Windows companion and bundled Xray run imported proxies without an installed or running v2rayN.
从 **节点库 → 导入代理** 开始。Windows 本地组件与随包 Xray 负责连接，无需安装或运行 v2rayN。

| Format / 格式 | Supported input / 支持内容 |
| --- | --- |
| VMess / VLESS | vmess:// Base64 JSON; vless:// UUID links. RAW/TCP, WS, gRPC, HTTPUpgrade, mKCP, XHTTP and applicable TLS/Reality. VLESS URI uses encryption=none; other supported encryption requires Xray JSON. / 其他核心支持的加密参数使用 Xray JSON。 |
| HTTP / HTTPS / SOCKS5 | URI with optional percent-encoded username/password. / 可带 URL 编码账号密码。 |
| Trojan | trojan://password@host:port with supported TLS/Reality and transport parameters. / 支持对应的安全与传输参数。 |
| Shadowsocks | SIP002 or legacy Base64 ss://; cipher checked by Xray. External plugins are not bundled. / 支持 SIP002 与旧 Base64，不含独立插件运行时。 |
| Hysteria 2 (HY2) | `hy2://`, `hysteria2://`, compatible Clash and Xray records. TLS, SHA-256 pins, Salamander or Gecko, multi-port hopping (minimum 5 seconds) and whole Mbps rates. / 支持分享链接、兼容的 Clash 与 Xray 配置、TLS 指纹、Salamander 或 Gecko、端口跳跃（至少 5 秒）和整数 Mbps 带宽。 |
| WireGuard | wireguard:// / wg:// or Xray outbound JSON. Userspace, no system TUN. / 用户态核心，不创建系统 TUN。 |
| MASQUE | Xray outbound JSON with protocol masque and corresponding transport/TLS. / 核心出站 JSON。 |
| Account lines / 账密行 | host:port:user:password, user:password@host:port, or host:port defaults to HTTP; explicitly use socks5:// for SOCKS. / 无前缀默认 HTTP，SOCKS 请明确填写协议。 |
| JSON / Base64 | One outbound, arrays, outbounds/proxies arrays, simple HTTP/SOCKS5 account JSON, or a Base64 link list. / 单出站、数组、常见账密对象或 Base64 链接列表。 |

```text
http://user:password@proxy.example:8080#Office
https://user:password@proxy.example:443
socks5://user:password@proxy.example:1080
proxy.example:8080:user:password
trojan://password@proxy.example:443?sni=proxy.example
hy2://password@proxy.example:443?sni=proxy.example
```

Use brackets for an IPv6 address, for example `[2001:db8::1]:8080`. In links and account lines, encode special characters in the username and password once. For example, use `%40` for `@` and `%25` for a literal percent sign. In a four-field line the first two fields always identify the server and port. In JSON use the actual credential strings and booleans for `tls` and `skip-cert-verify`.

IPv6 地址用方括号包住，例如 `[2001:db8::1]:8080`。链接和账密行中的特殊字符只需编码一次，例如 `@` 写成 `%40`，百分号写成 `%25`。四段式账密行的前两段始终是服务器和端口。使用 JSON 时直接填写账号密码原文，`tls` 和 `skip-cert-verify` 使用布尔值。

Each import accepts up to 500 proxies and 256 KiB. Xray checks the whole batch before saving. Use the Node Library to test whether a server is online.

每次最多导入 500 个代理，内容上限为 256 KiB。整批配置通过 Xray 校验后才会保存。若要确认服务器是否在线，请在节点库中测试连接。

SOCKS4 is available as a browser manual proxy without authentication; the bundled core uses SOCKS5. TUIC, AnyTLS, Naive and separate plugin runtimes are not bundled. Imports are node data, not full system configuration. Local file/external outbound references and unsupported account/security fields are rejected. Independent import support differs from v2rayN database-record compatibility; see [adapter scope](OUTBOUND-ADAPTER.md).
SOCKS4 可作为无认证浏览器手动代理，随包核心使用 SOCKS5。不包含 TUIC、AnyTLS、Naive 或外部插件运行时。导入节点不接受完整系统配置、本地文件或外部线路引用；不支持的账密、安全字段明确报错。独立导入与 v2rayN 数据库记录适配是不同入口，范围见适配说明。

## When a local node is unavailable / 本地节点不可用时

| What you see / 情况 | What to do / 建议 |
| --- | --- |
| HY2 is unavailable / HY2 灰色 | Update the Windows companion and rescan. Check TLS, the certificate pin and any hopping settings. / 先更新 Windows 组件并重新扫描，再检查 TLS、证书指纹和端口跳跃参数。 |
| Missing or duplicate pre-proxy / 分组前置缺失或重名 | Pick the intended pre-proxy explicitly. Choose the base route only if that is your intended connection. / 手动指定前置。只有确认无需前置才改用基础代理。 |
| Unsupported record format / 来源格式无法读取 | If you have a compatible link or an independent Xray outbound, import it as a separate node. This copy does not track future changes in v2rayN. / 有兼容分享链接或独立 Xray 出站时可以单独导入。导入的副本不会随 v2rayN 更新。 |
| Protocol unavailable in the bundled core / 随包核心不支持 | Start the target route in v2rayN and select **Follow v2rayN**. Converting the same node to JSON does not add a missing protocol. / 在 v2rayN 启用目标线路，再选择「跟随 v2rayN」。转换为 JSON 无法增加核心的协议支持。 |

## Subscriptions and groups / 订阅与分组

Use the separate **Subscription link** tab to fetch an HTTP/HTTPS subscription URL; paste ordinary HTTP proxy links in the proxy-content tab. Create a local group before importing or choose a group when saving the subscription. Supported subscription bodies include plain/Base64 proxy lists, Xray outbound JSON, SIP008 and supported Clash/Mihomo `proxies` entries. Unsupported protocols or fields fail the whole update with a clear result, preserving the previous nodes.

订阅链接使用独立的“订阅链接”入口，HTTP 代理链接仍在“代理内容”中粘贴。可先新建本地分组，或保存订阅时选择分组。兼容明文／Base64 节点列表、Xray 出站 JSON、SIP008 和已适配的 Clash/Mihomo `proxies` 节点；不支持的协议、字段会使整次更新失败，保留上次有效节点。

After saving your first subscription, open **Node Library → Manage subscriptions**. If the first refresh failed, retry it here. You only need to save the subscription once. Choose **Refresh** to update now. Use the checkbox to enable or stop automatic updates, or **Edit** to change the interval or group. Leave the URL blank to keep the current address. After changing it, choose **Refresh**. Nodes from the previous source remain available and are marked separately until the new source updates successfully. **Remove** stops updates and keeps imported nodes.

Automatic refresh is optional and off by default. Set an interval from 5 minutes to 30 days. **Proxy first** uses the current browser route; a successful fetch, parse and validation ends the update. Only failure triggers a direct attempt. Proxy-only and direct-only are also available. Inline PAC scripts cannot be resolved by this fetcher: proxy-only reports unavailable, while proxy-first may fall back to direct. The browser and Windows companion must be available; the next browser session resumes overdue enabled subscriptions.

保存首个订阅后，打开「节点库 → 管理订阅」。如果首次刷新失败，可在这里重试，无需重新添加订阅。点击「刷新」立即更新，勾选或取消「启用自动更新」控制定时更新。点击「编辑」可修改间隔和分组，链接留空会沿用原地址。更换链接后，请点「刷新」。新来源更新成功前，旧节点仍可用，列表会标为「旧订阅保留节点」。移除订阅会停止更新，保留已导入的节点。

自动更新默认关闭，间隔可设为 5 分钟至 30 天。“优先通过代理”按当前浏览器线路请求，获取、解析及校验成功后立即结束；失败才直连重试，也可选择只走代理或只直连。内联 PAC 无法由此下载器求值：仅代理时提示不可用，代理优先时可回退直连。更新需要浏览器及本地组件可用，下次浏览器会话会继续处理已启用的到期订阅。

Subscription responses are bounded to 1 MiB and validated before an atomic commit. URLs, tokens and credentials stay in the private companion store. Node identities remain stable across group renames and refreshes. Nodes still referenced by saved profiles or chains are retained when a provider removes them. Removing a subscription through the UI keeps its nodes.

订阅响应上限 1 MiB，校验通过后才整批写入。链接、令牌和账密仅存于本地组件私有库。改分组名及刷新保持节点标识稳定；服务商删掉但仍被已保存情景或链路引用的节点会保留。界面删除订阅时保留其节点。

### Keeping references intact / 避免节点引用丢失

With the extension and Windows companion at 1.2.77 or later, even a profile saved without applying can protect its local exit, pre-proxy, chain and rule targets. An earlier route still carrying traffic stays protected too. Open each updated browser profile with the companion connected before refreshing subscriptions in another browser. Offline edits sync when the extension reconnects. If you are retiring a browser profile, first remove or reassign its node routes and apply the change while the companion is connected. Otherwise its local references may remain.

Use **Export profiles** and **Import profiles** to move routes. Copying a running browser profile may leave both copies with the same reference ID.

If a discarded browser profile still blocks removal, check whether another saved route, rule or active path uses that node. Back up profiles, pause scheduled subscription refreshes and close all browsers sharing this companion. Rename only `private/saved-node-refs.json` in the companion folder to a new backup name. Keep the node library, settings and keys intact. Open each remaining browser profile and verify its updated extension is connected to the updated companion before resuming refreshes.

扩展和 Windows 组件都升级到 1.2.77 或更高版本后，只保存、未应用的情景也会保护本地出口、前置、链路与分流规则用到的节点。还在使用的旧线路也会受到保护。多个浏览器配置共用组件时，请先分别打开新版扩展并确认组件已连接，再刷新订阅。离线编辑会在重新连接后同步。永久停用某个浏览器配置前，建议在组件连接时先改用其他线路或删除相应情景并应用，以免本机保留旧引用。

迁移时请用「导出情景」和「导入情景」。直接复制正在使用的浏览器配置可能使两个副本共用同一个引用编号。

如果某个浏览器配置已被删除，节点却一直提示被占用，请先确认其他情景、分流规则和仍在使用的线路都没有引用它。备份情景，暂停自动刷新订阅，关闭共用组件的浏览器。只把组件目录下的 `private/saved-node-refs.json` 重命名为一个新的备份文件，保留原始内容。不要改动节点库、连接设置或密钥。逐个打开保留的浏览器配置，确认新版扩展与组件都已连接，再恢复自动刷新。

## Node measurements / 节点测速

The library measures individual nodes, selected nodes or the current group. Quick tests measure HTTP latency. Full tests add download and upload with separate live rates and completed averages. Tests run through each selected node and its inherited group predecessor chain using temporary authenticated local cores. They do not apply a browser profile or change v2rayN's active route. Quick and full tests use the selected concurrency (1–3 nodes). The displayed traffic budget is per direction and includes all selected targets; extra latency requests are small. Stop, page closure and native-session loss cancel the owned test cores.

节点库支持单节点、已选节点和当前分组检测。快速检测测 HTTP 延迟，完整测速增加下载、上传实时速率及完成后的平均值。每个节点经其自身及继承的分组前置链路测试，使用临时认证本地核心，不切换浏览器情景或 v2rayN 主线路。快速检测与完整测速均按所选并发数执行（1–3 个节点）。流量预算按每个方向和全部目标计算，另有少量延迟请求；停止、关闭页面或本地会话断开会取消所属测试核心。

## Private storage / 私有存储

Imported credentials stay in the companion's private node database, restricted to the Windows user and SYSTEM. Browser catalogs expose labels and route metadata, not passwords or raw links. An explicit profile export includes credentials and runtime configurations for the nodes used by those profiles and their predecessor paths, including scanned nodes. Import restores them as independent local nodes. Manual proxy credentials are also saved in browser-local profiles. Protect the unencrypted export file. The developer receives none of these credentials. [Privacy](PRIVACY.md).
导入凭据保存在组件私有节点库，仅限当前 Windows 用户与 SYSTEM 访问；节点列表不返回密码或原始链接。主动导出情景时，会包含所用节点及前置链路的凭据和运行配置，包括扫描节点，导入后恢复为独立本地节点。手动代理账密也保存于浏览器本地情景。请妥善保管未加密的导出文件。开发者不接收这些凭据。

Reassign all bindings before deleting an imported node. Removing a profile releases its own port without changing v2rayN’s main route.
删除导入节点前须解除所有绑定；删除情景只释放自己的端口，不改变 v2rayN 主线路。

SOCKS URI userinfo accepts plain percent-encoded user:password or Base64(user:password), including URL-safe encoding and omitted padding. URI schemes are case-insensitive. In Base64 form the first colon separates user and password; use percent-encoded plain userinfo for a username containing a colon. / SOCKS 链接支持转义后的明文账密或 Base64 账密，兼容 URL-safe 和省略补位。协议名不区分大小写。Base64 以第一个冒号分隔账号与密码；账号本身含冒号时应使用百分号转义的明文链接。

## Large libraries / 大型节点库

Use extension and Windows companion 1.2.77 together for large catalogs. Import up to 500 links per batch and keep up to 2,000 locally imported nodes. Transferring a catalog in parts does not raise the limit on subscription downloads. If the connection drops during import, check the destination group before retrying.

节点较多时，请将扩展和 Windows 组件都更新到 1.2.77。每次最多导入 500 条链接，本地导入的节点总数上限为 2,000。目录分批传输不会改变订阅下载上限。导入时如果连接中断，请先在目标分组核对是否已经保存，再决定是否重试。
