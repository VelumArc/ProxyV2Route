# Permissions / 权限

## Required permissions / 必需权限

- `proxy`: apply the selected browser route

  应用所选浏览器代理。
- `storage` saves profiles and preferences locally. Session storage caches public address tables and short-lived country codes.

  本地保存情景与偏好。会话存储缓存公开地址表和短期国家或地区代码。
- `nativeMessaging`: connect to the local Windows companion

  连接本机 Windows 配套组件。
- `alarms`: one shared browser alarm refreshes subscriptions only after automatic updates are enabled for a subscription. Custom intervals and disabled state are respected; no system scheduled task is created.

  仅为本人启用自动更新的订阅使用一个共享浏览器定时器，遵循自定义间隔；不创建系统定时任务。

## Chrome cache permission / Chrome 缓存权限

- Chrome-only `browsingData`: clear HTTP cache and CacheStorage for an allowlisted tool origin after its dialog closes. It never clears browser-wide caches, other origins or cookies/login stores. Firefox omits this permission because it cannot safely scope cache removal.

  Chrome 关闭工具弹窗后清理对应来源的缓存，不清其他网站或登录信息；Firefox 无法安全限定范围，因此不使用该权限。

## Optional installer download / 可选安装器下载

- `https://api.github.com/*` and `https://release-assets.githubusercontent.com/*` are requested only after you click **Download installer**. They let the extension read the release record, display transfer progress and check the downloaded bytes against GitHub’s SHA-256. It never executes the file. Denying access leaves a manual release link available.
- 仅点击「下载安装器」时申请以上两个域名的访问权限，用于读取正式发布记录、显示进度并核对 GitHub 公布的 SHA-256。扩展不会执行文件。拒绝授权后仍可手动下载并安装。

## Optional Ping0 access / 可选 Ping0 访问

- Optional `scripting`, `https://ping0.cc/*`: after site permission is granted, a direct report read may fall back to a bounded first-party tab, visible or background, to read report text and original website links. If verification is required, the original page opens for the user; there is no challenge automation, cookie/token export or global cookie-setting change.

  获得站点许可后，报告直接读取失败时可在可见或后台的 Ping0 原站标签页读取有界报告文字和原始官网链接；需要验证时打开原网页由用户处理，不代答验证、不导出 Cookie 或令牌、不改变全局 Cookie 设置。

- Firefox also requires the optional `locationInfo` data permission for IP-based location in Ping0 reports. This is not the device `geolocation` permission.

  Firefox 还需允许可选的 `locationInfo` 数据许可，用于 Ping0 报告中的 IP 归属地；这不是设备定位（`geolocation`）权限。

## Other network tools / 其他网络工具

Other public tools use ordinary browser requests or contained frames, loaded only after user action. No node-list or credential upload is performed by these tools. / 其他公开工具仅在本人操作后发送普通请求或加载嵌入页，不上传节点列表或账密。

Submitting a Ping.pe test opens ping.pe or tcp.ping.pe in a browser tab using the selected target IP and, for TCP, the selected port.

提交 Ping.pe 检测会在浏览器标签页打开 ping.pe 或 tcp.ping.pe，并传入目标 IP。TCP 检测还会传入所选端口。
