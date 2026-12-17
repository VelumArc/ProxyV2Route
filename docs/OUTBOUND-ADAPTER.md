# Outbound adapter / 出站配置适配器

`outbound_adapter.py` converts supported node records into Xray outbound configuration. It separates record normalization from protocol, transport and security compilation. The caller handles database access, process startup and route-chain assembly.

`outbound_adapter.py` 将支持的节点记录转换为 Xray 出站配置，将记录规范化与协议、传输、安全配置生成分离。数据库访问、进程启动及线路链组装由调用方处理。

## Structure / 结构

- `normalize_record()` produces the internal `Node`, `Transport` and `Security` models. / 将外部记录转换为内部节点、传输及安全模型。
- Supported v2rayN records include VMess, VLESS, Shadowsocks, HTTP(S), SOCKS5, Trojan, Hysteria 2 (HY2), userspace WireGuard and MASQUE. See [node imports](NODE-IMPORT.md) for share links and standalone formats.
- 扫描支持以上九类协议。单条节点仍需通过参数、传输与证书校验。独立导入格式见[节点导入](NODE-IMPORT.md)。
- Transport builders support RAW/TCP, WebSocket, HTTPUpgrade, gRPC, mKCP and XHTTP, with separate TLS and Reality builders. / 支持 RAW/TCP、WebSocket、HTTPUpgrade、gRPC、mKCP、XHTTP，TLS 与 Reality 单独生成。
- v2rayN Xray single-outbound records (type 13, core 2) use the same validator as JSON imports. The companion reads a GUID-named `.json` or `.txt` file up to 256 KiB inside `guiConfigs`. It retains the source ID and ignores the original outbound tag. It rejects paths, external references, chained arrays, dynamic templates and whole core configurations.
- 读取 v2rayN 的 Xray 单出站记录时，组件只在该应用的 `guiConfigs` 中查找以 GUID 命名的 JSON 或 TXT 文件，最大 256 KiB。使用与导入相同的校验逻辑，保留原节点 ID 并由组件生成线路标签。目录路径、外部引用、数组链、动态模板和整套配置不适用。
- `routes.build_choice()` assembles supported group predecessor chains, including the XHTTP download leg. / 组装支持的分组前置链，包括 XHTTP 下载侧前置。

Credentials enter the private core configuration, not the browser catalog. Default model representations omit credentials and option objects. / 凭据仅进入私有核心配置，不返回浏览器节点目录；模型默认调试表示省略凭据及参数对象。

## Compatibility rules / 兼容规则

- External fields such as `ConfigType`, `ProtoExtra` and `TransportExtra` are treated as a versioned input contract. / `ConfigType`、`ProtoExtra`、`TransportExtra` 等外部字段作为输入兼容契约。
- Known inactive defaults are tolerated: VMess `auto`, VLESS `none`, WireGuard MTU `1280`, RAW/KCP header `none`, gRPC `gun`, XHTTP `auto`, and the inactive XDrive editor presets `google-drive` or `s3/auto/path-style`. Custom options and active XDrive transports remain unsupported. / 未启用的 XDrive 编辑器预设不会影响常规线路。自定义参数和实际使用 XDrive 的线路仍会提示不支持。
- Explicit `Sni` takes precedence. If absent, the saved HTTP authority is used as a TLS server-name compatibility fallback; otherwise Xray uses its endpoint-domain fallback. Node addresses are not inferred from country names. / 显式 `Sni` 优先，否则以已保存的 HTTP authority 兼容作为 TLS 服务器名，再由 Xray 使用地址域名回退；不会按国家名猜测节点地址。
- Supported gRPC keepalive and application fields use validated numeric or boolean values, including `0` and `False`. / 支持的 gRPC 保活与应用字段验证数字、布尔类型，保留 `0` 与 `False`。
- XHTTP `extra` supports the pinned core’s documented top-level, multiplexing and supported download TLS/Reality/socket fields. Unknown fields, custom `h2Params` and unsupported nested internals are rejected. Xray `-test` also validates generated configurations before startup. / XHTTP `extra` 支持固定核心的顶层、复用及规定的下载侧字段；未知字段、自定义 `h2Params` 和不支持的嵌套结构会报错，启动前另由 Xray 校验配置。
- Arbitrary extra and final-mask settings, custom certificate files, disabled certificate checks, per-node Mux and nonzero legacy VMess AlterId are unsupported. The adapter builds HY2 and mKCP masks from validated fields. A legacy insecure flag is ignored only with a valid, enforced SHA-256 pin.
- 不接受任意额外配置、任意 final-mask、自定义证书文件、跳过证书校验、节点 Mux 或非零旧 VMess AlterId。仅按已校验字段生成 HY2 混淆、端口跳跃和 mKCP 兼容设置。遇到旧版跳过校验标记时，仅在有合法且强制执行的 SHA-256 指纹时忽略该标记。
- TLS `echConfigList` is preserved; `echForceQuery` is not emitted because it is absent from the pinned core schema. / 保留 TLS `echConfigList`，固定核心结构不存在的 `echForceQuery` 不输出。
- Unresolved predecessors are separate from unsupported nodes. Repair the group reference, select a predecessor or explicitly disable inheritance for that profile. A chain has to support every hop. The adapter never chooses between duplicate names or switches protocols silently.
- 分组前置缺失或重名时，可修正引用、指定前置，或在确认路径后为当前情景取消前置。链式代理要求每一跳都兼容。不会按重名猜测节点，也不会静默改协议。
- TUIC and policy groups are not standalone Xray nodes here. Use Follow only when v2rayN already runs the intended path. / TUIC、策略组等无法作为当前核心的独立节点使用，可在 v2rayN 运行目标线路后选择「跟随」。

## References and provenance / 参考与来源

- [Hysteria 2](https://xtls.github.io/config/outbounds/hysteria.html), [mKCP](https://xtls.github.io/config/transports/mkcp.html), [FinalMask](https://xtls.github.io/config/transports/finalmask.html), [URI scheme](https://v2.hysteria.network/docs/developers/URI-Scheme/), [Mihomo HY2](https://wiki.metacubex.one/config/proxies/hysteria2/).

An earlier translator referenced v2rayN 7.25.6 `V2rayOutboundService.cs`. Current dependency and source notices are in [SOURCES.md](https://github.com/VelumArc/ProxyV2Route/blob/main/SOURCES.md).

此前转换器曾参考 v2rayN 7.25.6 的 `V2rayOutboundService.cs`；依赖与来源声明见 [SOURCES.md](https://github.com/VelumArc/ProxyV2Route/blob/main/SOURCES.md)。

Official configuration references / 官方配置参考：

- [VMess](https://xtls.github.io/en/config/outbounds/vmess.html), [VLESS](https://xtls.github.io/en/config/outbounds/vless.html), [Shadowsocks](https://xtls.github.io/en/config/outbounds/shadowsocks.html), [SOCKS](https://xtls.github.io/en/config/outbounds/socks.html), [Trojan](https://xtls.github.io/en/config/outbounds/trojan.html).
- [Transport](https://xtls.github.io/en/config/transport.html), [TLS](https://xtls.github.io/en/config/transports/tls.html), [Reality](https://xtls.github.io/en/config/transports/reality.html).
- [WebSocket](https://xtls.github.io/en/config/transports/websocket.html), [HTTPUpgrade](https://xtls.github.io/en/config/transports/httpupgrade.html), [gRPC](https://xtls.github.io/en/config/transports/grpc.html), [XHTTP](https://github.com/XTLS/Xray-core/discussions/4113).

The target schema is Xray v26.10.31, including `infra/conf/transport_method.go`, `transport_security.go`, `transport_internet.go` and `transport_sockopt.go`. Xray remains a separately licensed third-party core.

目标结构为 Xray v26.10.31，包括上述配置定义文件。Xray 作为独立许可的第三方核心使用。
