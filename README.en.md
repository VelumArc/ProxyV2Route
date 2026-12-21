<p align="center">
  <img src="docs/brand-icon.png" alt="Proxy V2Route logo" width="100" height="100">
</p>
<h1 align="center">Proxy V2Route</h1>
<p align="center"><strong>Choose a separate route for your browser</strong><br>Switch profiles and route individual sites without changing the main v2rayN connection.</p>
<p align="center"><a href="README.md">简体中文</a> · <strong>English</strong> · <a href="README.zh-TW.md">繁體中文</a> · <a href="README.ja.md">日本語</a> · <a href="README.es.md">Español</a> · <a href="README.de.md">Deutsch</a></p>
<p align="center"><a href="https://velumarc.github.io/ProxyV2Route/?lang=en">Project website</a> · <a href="INSTALL.md">Installation</a> · <a href="SOURCES.md#source-map">Source map</a> · <a href="https://github.com/VelumArc/ProxyV2Route/issues">Report an issue</a></p>

## Get started in three steps

Version **[1.2.77](https://github.com/VelumArc/ProxyV2Route/releases/tag/v1.2.77)** is available for Chrome, Firefox and the Windows companion.

| Step | Instructions |
| --- | --- |
| **01** · Add the extension | **Install the browser extension.** Get it from the [Chrome Web Store](https://chromewebstore.google.com/detail/proxy-v2route/mngpdlmiimigbloccmolkjbcagonijlm) or [Firefox Add-ons](https://addons.mozilla.org/firefox/addon/proxy-v2route/). In Firefox, enable **Allow in Private Windows** in the add-on details. Firefox requires this even in regular windows to apply proxy settings. |
| **02** · Windows companion | **[Install the Windows companion for node routes](https://github.com/VelumArc/ProxyV2Route/blob/main/INSTALL.md#windows-companion)** One installation serves Chrome and Firefox. It includes Python, Xray and MTR. v2rayN is optional. For a first install, open **Settings** in the extension, choose **Download installer** and run the file after verification. |
| **03** · Apply a profile | **Check the connection, import and connect.** Open **Settings**. If the companion is disconnected, select **Check connection**. Import your nodes or subscriptions in **Node Library**. In **Profiles**, select **New profile**, enter a name, pick a route and select **Apply profile**. Check the exit IP in IP Tools. |

**Requirements** · Windows 10/11 x64 · .NET Framework 4.5.2+ · Chrome 120+ / Firefox 140+

> The Windows installer is currently unsigned. This project does not provide proxy servers or subscriptions. [Complete package and source](https://github.com/VelumArc/ProxyV2Route/releases/latest)

### What changed

- Switch profiles in the same settings tab without losing your draft. If another window edits the same profile, copy any changes you want to keep and choose **Cancel** to reload.
- Use both 1.2.77 builds to read large node libraries in chunks. If the first refresh fails after saving a subscription, retry it in **Manage subscriptions**.

[Scan compatibility](docs/OUTBOUND-ADAPTER.md) · [Nodes and subscriptions](docs/NODE-IMPORT.md)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/dark/workspace-en.png">
  <img src="docs/assets/workspace-en.png" alt="Proxy V2Route profiles workspace" width="1280">
</picture>

<sub>Preview of 1.2.77 with synthetic profiles.</sub> [Light](docs/assets/workspace-en.png) · [Dark](docs/assets/dark/workspace-en.png)

## Features

- **Profiles** · node routes, manual HTTP(S)/SOCKS proxies, automatic rules and PAC, with Direct, System and Follow v2rayN modes.
- **Routing rules** · assign domains, wildcard domains, IP addresses or IP:port pairs to a node or existing profile. Separate multiple addresses with commas in one row.
- **Nodes and subscriptions** · import, search, hide, group and reorder nodes. Optionally schedule subscription updates.
- **Predecessors and chains** · basic, predecessor and chain modes retain separate configurations, with per-path latency checks and cancellation.
- **Network checks** · node measurements, exit IP, download/upload, Ping, TCPing, MTR and website reachability. Local Ping, TCPing and MTR also require this companion and connect directly from your computer.
- **Interface and portability** · 55 language/region options, light/dark themes and profile exports with their nodes and paths. Some interface translations remain machine-generated and have not been reviewed by a person.

Direct and System profiles share their saved rules with the toolbar shortcuts. Routing checks bypass addresses first, then the first matching policy, then the profile’s default route.

Save records edits. Apply profile saves and switches immediately.

[Installation, upgrades and backups](INSTALL.md) · [Build from source](SOURCES.md#en-build) · [Current source ZIP](https://github.com/VelumArc/ProxyV2Route/archive/refs/heads/main.zip)

## Privacy and support

Settings and node credentials stay on your device and are not sent to the developer. Network tools contact their providers. Opening the popup or IP Tools, or successfully switching routes, may trigger a limited number of exit-IP checks through ipify. Profile backups contain node credentials and are **not encrypted**. Keep them private. Diagnostic results do not guarantee website, account or regional-service access.

[Privacy](docs/PRIVACY.md) · [Browser permissions](docs/PERMISSIONS.md) · [Issues](https://github.com/VelumArc/ProxyV2Route/issues). Include your version and reproduction steps, and remove credentials and personal data. Send sensitive reports to **1313333@gmail.com**.

The project’s own code, documentation and artwork in this source tree are available under [MIT + NO CLAUDE (MITNC-1.0)](LICENSE). It permits use, modification, redistribution and commercial use, subject to its terms. Section 2 excludes Anthropic and the other parties defined there.

Release 1.2.77 and earlier releases retain their original licenses. Third-party components retain their own licenses and attribution. See [Sources and licenses](SOURCES.md).
