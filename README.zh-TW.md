<p align="center">
  <img src="docs/brand-icon.png" alt="Proxy V2Route 標誌" width="100" height="100">
</p>
<h1 align="center">Proxy V2Route</h1>
<p align="center"><strong>讓瀏覽器單獨選擇連線路徑</strong><br>切換瀏覽器情境，依網站分流，保留 v2rayN 的主要連線。</p>
<p align="center"><a href="README.md">简体中文</a> · <a href="README.en.md">English</a> · <strong>繁體中文</strong> · <a href="README.ja.md">日本語</a> · <a href="README.es.md">Español</a> · <a href="README.de.md">Deutsch</a></p>
<p align="center"><a href="https://velumarc.github.io/ProxyV2Route/?lang=zh">專案網站（簡中／英文）</a> · <a href="INSTALL.md">安裝說明</a> · <a href="SOURCES.md#source-map">原始碼導覽</a> · <a href="https://github.com/VelumArc/ProxyV2Route/issues">問題回報</a></p>

## 三步開始使用

Chrome 與 Firefox 擴充套件、Windows 配套元件皆已發佈 **[1.2.77](https://github.com/VelumArc/ProxyV2Route/releases/tag/v1.2.77)**。

| 步驟 | 說明 |
| --- | --- |
| **01** · 安裝擴充套件 | **安裝瀏覽器擴充套件。** 從 [Chrome 線上應用程式商店](https://chromewebstore.google.com/detail/proxy-v2route/mngpdlmiimigbloccmolkjbcagonijlm) 或 [Firefox 附加元件商店](https://addons.mozilla.org/firefox/addon/proxy-v2route/) 安裝。請在 Firefox 附加元件詳細資料中允許於隱私視窗執行，一般視窗套用代理也需要這項權限。 |
| **02** · Windows 必備元件 | **[安裝 Windows 元件（節點代理必備）](https://github.com/VelumArc/ProxyV2Route/blob/main/INSTALL.md#windows-companion)** Chrome 與 Firefox 共用一份。安裝程式內含 Python、Xray 和 MTR，無須安裝 v2rayN。尚未安裝時，可在擴充套件的「設定」中點選「下載安裝程式」，驗證完成後手動執行。 |
| **03** · 套用情境 | **檢查連線，匯入並使用。** 在「設定」確認元件已連線，未連線時點選「檢查連接」。在「節點庫」匯入自己的節點或訂閱，再到「情境模式」建立情境，輸入名稱、選擇線路並點選「套用情境」。可在 IP 工具確認出口。 |

**環境需求** · Windows 10/11 x64 · .NET Framework 4.5.2+ · Chrome 120+ / Firefox 140+

> Windows 安裝程式目前未經程式碼簽章。本專案不提供代理伺服器或訂閱。[完整套件與原始碼](https://github.com/VelumArc/ProxyV2Route/releases/latest)

### 新版功能

- 在同一設定頁面切換情境會保留草稿。若其他視窗已修改同一情境，請先複製要保留的內容，再按「取消」載入最新設定。
- 使用 1.2.77 擴充套件與配套元件可分批讀取大型節點清單。已儲存的訂閱首次更新失敗時，可在「管理訂閱」重試。

[掃描相容範圍](docs/OUTBOUND-ADAPTER.md) · [節點與訂閱匯入](docs/NODE-IMPORT.md)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/dark/workspace-zh.png">
  <img src="docs/assets/workspace-zh.png" alt="Proxy V2Route 情境工作區" width="1280">
</picture>

<sub>1.2.77 簡體中文介面預覽，使用虛構情境。</sub> [淺色](docs/assets/workspace-zh.png) · [深色](docs/assets/dark/workspace-zh.png)

## 功能

- **情境切換** · 節點代理、手動 HTTP(S)/SOCKS 代理、自動規則與 PAC。支援直接連線、系統代理及跟隨 v2rayN。
- **位址分流** · 依網域、萬用網域、IP 或 IP:連接埠選擇節點或既有情境。同一列可用逗號分隔多個位址。
- **節點與訂閱** · 匯入、搜尋、隱藏、分組與排序。可視需要啟用訂閱定時更新。
- **前置與代理鏈** · 基礎、前置和鏈式代理分別保留設定，皆支援逐段延遲檢測與停止。
- **網路檢測** · 節點測速、出口 IP、下載／上傳、Ping、TCPing、MTR 與網站連線檢測。 本機 Ping、TCPing 和 MTR 也需要此元件，會由電腦直接連線至目標。
- **介面與移轉** · 55 個語言／地區選項、明暗主題。匯出情境及所用節點與代理鏈。部分介面譯文仍為未經人工校對的機器翻譯。

直連與系統情境、工具列捷徑共用已儲存的規則。分流順序為：不代理的位址 → 第一條符合的策略 → 情境預設路線。

「儲存」只記錄變更。「套用情境」儲存並立即切換。

[安裝、升級與備份（簡中／英文）](INSTALL.md) · [原始碼建置（簡中）](SOURCES.md#zh-build) · [目前原始碼 ZIP](https://github.com/VelumArc/ProxyV2Route/archive/refs/heads/main.zip)

## 隱私與支援

設定和節點憑證保存在本機，不會上傳給開發者。網路工具會連線至各服務提供者。開啟彈出視窗或 IP 工具、成功切換路線時，可能透過 ipify 檢查出口 IP。情境備份包含節點憑證且**未加密**，請妥善保管。檢測結果不保證網站、帳號或地區服務可用。

[隱私說明](docs/PRIVACY.md) · [瀏覽器權限](docs/PERMISSIONS.md) · [問題回報](https://github.com/VelumArc/ProxyV2Route/issues)。回報時請提供版本與重現步驟，移除憑證和個人資料。敏感問題請聯絡 **1313333@gmail.com**。

本儲存庫目前的自有程式碼、文件及介面素材採用 [MIT + NO CLAUDE（MITNC-1.0）](LICENSE)。授權允許使用、修改、散布及商用，第 2 條排除 Anthropic 及該條定義的其他對象。

已發布的 1.2.77 及更早版本保留原有授權。第三方元件沿用各自的授權與署名，詳見[原始碼與授權說明](SOURCES.md)。
