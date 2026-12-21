# V2Route — notices / 版权与许可声明

Copyright (c) 2026 V2Route contributors. The project’s own frontend, controller and local integration code is distributed under MIT + NO CLAUDE (MITNC-1.0). See LICENSE and COPYING for the terms, including the Anthropic exclusion in Section 2 and the warranty disclaimer. Third-party components retain their own licenses.

V2Route 自有的前端、控制器及本地集成代码采用 MIT + NO CLAUDE（MITNC-1.0）。完整条款见 LICENSE 和 COPYING，包括第 2 条对 Anthropic 等主体的排除及无担保声明。第三方组件沿用各自的许可。

## Local integration / 本地集成
Local interoperability development referenced v2rayN 7.25.6 and the public Xray configuration contracts. See SOURCES.md and docs/OUTBOUND-ADAPTER.md in the matching companion source. / 本地互操作开发参考了 v2rayN 7.25.6 与公开 Xray 配置规范；来源与接口见配套源码的 SOURCES.md 和 docs/OUTBOUND-ADAPTER.md。

## Components / 组件
- [DB-IP Country Lite, December 2026](https://db-ip.com/db/download/ip-to-country-lite) © DB-IP.com · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The Windows companion includes a compressed columnar conversion by Proxy V2Route. The extension queries it locally. / 由 Proxy V2Route 将地址段转换为压缩列式表，随 Windows 组件提供，在扩展本地查询。
- flag-icons 7.6.0: country flags and country-name data, MIT; https://github.com/lipis/flag-icons. Full license: v2route-assets/FLAG-ICONS-LICENSE. / 国旗与国家名称数据，保留 MIT 许可。
- V2Route interface artwork, including the neutral follow-source icon, is supplied under MITNC-1.0. / V2Route 界面图形及通用跟随标识按 MITNC-1.0 提供。
- The separately installed Windows companion includes CPython and Xray-core under their respective licenses, with linked dependency notices and corresponding sources. These executables are not included in the browser extension. / 独立 Windows 组件包含各自许可下的 CPython、Xray-core，附依赖声明与对应源码；浏览器扩展不包含这些程序。

Redistributions must retain applicable notices and provide matching source as required by the licenses. V2Route is independent of v2rayN, Google and Mozilla. / 再分发须按许可保留适用声明并提供对应源码；V2Route 与 v2rayN、Google、Mozilla 无隶属关系。

HTML report parsing: parse5 7.3.0 (MIT) and entities 6.0.1 (BSD-2-Clause). See v2route-ui/vendor/HTML-PARSER-LICENSE.txt and the matching vendor-html build recipe in the source distribution.
