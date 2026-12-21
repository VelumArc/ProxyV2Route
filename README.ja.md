<p align="center">
  <img src="docs/brand-icon.png" alt="Proxy V2Route ロゴ" width="100" height="100">
</p>
<h1 align="center">Proxy V2Route</h1>
<p align="center"><strong>ブラウザー専用の接続経路を選択</strong><br>v2rayN のメイン回線を変えずに、プロファイルの切り替えやサイトごとの経路設定ができます。</p>
<p align="center"><a href="README.md">简体中文</a> · <a href="README.en.md">English</a> · <a href="README.zh-TW.md">繁體中文</a> · <strong>日本語</strong> · <a href="README.es.md">Español</a> · <a href="README.de.md">Deutsch</a></p>
<p align="center"><a href="https://velumarc.github.io/ProxyV2Route/?lang=en">公式サイト（中国語／英語）</a> · <a href="INSTALL.md">インストール</a> · <a href="SOURCES.md#source-map">ソースコード構成</a> · <a href="https://github.com/VelumArc/ProxyV2Route/issues">問題を報告</a></p>

## 3 ステップで使い始める

Chrome・Firefox 拡張機能と Windows コンポーネントの **[1.2.77](https://github.com/VelumArc/ProxyV2Route/releases/tag/v1.2.77)** を公開しました。

| 手順 | 操作 |
| --- | --- |
| **01** · 拡張機能 | **ブラウザー拡張機能をインストール。** [Chrome ウェブストア](https://chromewebstore.google.com/detail/proxy-v2route/mngpdlmiimigbloccmolkjbcagonijlm)または [Firefox Add-ons](https://addons.mozilla.org/firefox/addon/proxy-v2route/)からインストールできます。 Firefox ではアドオンの詳細画面でプライベートウィンドウでの実行を許可してください。通常のウィンドウでプロキシを適用する場合にも必要です。 |
| **02** · Windows コンポーネント | **[ノード接続に必要な Windows コンポーネントをインストール](https://github.com/VelumArc/ProxyV2Route/blob/main/INSTALL.md#windows-companion)** Chrome と Firefox で共用できます。Python、Xray、MTR は同梱されており、v2rayN は任意です。初回は拡張機能の「設定」から「インストーラーをダウンロード」を選び、検証が終わったらファイルを実行してください。 |
| **03** · プロファイル | **接続を確認してインポート・適用。** 拡張機能の設定で接続を再確認します。接続できたら自分のノードやサブスクリプションをインポートし、プロファイルを作成して適用します。最後に IP ツールで出口 IP を確認します。 |

**動作環境** · Windows 10/11 x64 · .NET Framework 4.5.2+ · Chrome 120+ / Firefox 140+

> Windows インストーラーは現在未署名です。このプロジェクトはプロキシサーバーやサブスクリプションを提供しません。[完全パッケージとソースコード](https://github.com/VelumArc/ProxyV2Route/releases/latest)

### 主な変更点

- 同じ設定タブでプロファイルを切り替えても下書きは残ります。別のウィンドウで変更があった場合は、残したい内容をコピーし、**キャンセル**を選んで再読み込みしてください。
- 拡張機能とコンポーネントをともに 1.2.77 にすると、大きなノード一覧を分割して読み込めます。保存済みのサブスクリプションの初回更新に失敗した場合は、管理画面から再試行できます。

[読み込みの互換性](docs/OUTBOUND-ADAPTER.md) · [ノードとサブスクリプション](docs/NODE-IMPORT.md)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/dark/workspace-en.png">
  <img src="docs/assets/workspace-en.png" alt="Proxy V2Route のプロファイル画面" width="1280">
</picture>

<sub>架空のプロファイルを使った 1.2.77 の英語版プレビューです。</sub> [ライト](docs/assets/workspace-en.png) · [ダーク](docs/assets/dark/workspace-en.png)

## 主な機能

- **プロファイル** · ノード経由の接続、手動 HTTP(S)/SOCKS プロキシ、自動ルール、PAC。直接接続、システムプロキシ、v2rayN への追従に対応します。
- **アドレス別ルーティング** · ドメイン、ワイルドカードドメイン、IP アドレス、IP:ポートごとにノードや既存のプロファイルを指定できます。1 行に複数のアドレスをカンマ区切りで入力できます。
- **ノードとサブスクリプション** · インポート、検索、非表示、グループ化、並べ替え。必要に応じてサブスクリプションの定期更新を有効にできます。
- **前段プロキシとチェーン** · 基本・前段プロキシ・チェーンの設定を個別に保持します。どのモードも経路ごとの遅延測定と停止に対応します。
- **ネットワーク診断** · ノードの速度、出口 IP、ダウンロード／アップロード、Ping、TCPing、MTR、サイトへの到達性を確認できます。 ローカルの Ping、TCPing、MTR にもこのコンポーネントが必要です。これらのテストではパソコンから対象に直接接続します。
- **表示と移行** · 55 の言語・地域オプション、ライト／ダークテーマ、ノードと経路を含むプロファイルのエクスポート。一部の UI 翻訳は機械翻訳で、人手による確認がまだ済んでいません。

直接接続とシステムプロキシのプロファイルは、ツールバーのショートカットと保存済みルールを共有します。除外先、最初に一致するルール、プロファイルの既定経路の順に適用します。

「保存」は変更を記録します。「プロファイルを適用」は保存と経路の切り替えを同時に行います。

[インストール・更新・バックアップ（中国語／英語）](INSTALL.md) · [ソースからビルド（英語）](SOURCES.md#en-build) · [現在のソース ZIP](https://github.com/VelumArc/ProxyV2Route/archive/refs/heads/main.zip)

## プライバシーとサポート

設定とノードの認証情報は端末内に保存され、開発者には送信されません。ネットワークツールは各サービス提供者に接続します。ポップアップや IP ツールを開いたとき、または経路の切り替えに成功したときに、ipify を使って出口 IP を確認することがあります。プロファイルのバックアップには認証情報が含まれ、**暗号化されていません**。安全に保管してください。診断結果はサイト、アカウント、地域限定サービスの利用を保証しません。

[プライバシー](docs/PRIVACY.md) · [ブラウザーの権限](docs/PERMISSIONS.md) · [問題の報告](https://github.com/VelumArc/ProxyV2Route/issues)。バージョンと再現手順を添え、認証情報や個人情報を取り除いてください。機密性の高い報告は **1313333@gmail.com** へ。

このソースツリーでプロジェクトが権利を持つコード、文書、画像には [MIT + NO CLAUDE（MITNC-1.0）](LICENSE) が適用されます。利用、変更、再配布、商用利用が許可されますが、第 2 条で定める Anthropic などは許諾の対象外です。

公開済みの 1.2.77 以前のバージョンには従来のライセンスが適用されます。第三者のコンポーネントには各ライセンスと著作権表示が維持されます。詳しくは[ソースとライセンス](SOURCES.md)をご覧ください。
