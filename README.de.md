<p align="center">
  <img src="docs/brand-icon.png" alt="Proxy V2Route Logo" width="100" height="100">
</p>
<h1 align="center">Proxy V2Route</h1>
<p align="center"><strong>Eine eigene Route für den Browser</strong><br>Wechsle Profile und lege Routen für einzelne Websites fest, ohne die Hauptroute von v2rayN zu ändern.</p>
<p align="center"><a href="README.md">简体中文</a> · <a href="README.en.md">English</a> · <a href="README.zh-TW.md">繁體中文</a> · <a href="README.ja.md">日本語</a> · <a href="README.es.md">Español</a> · <strong>Deutsch</strong></p>
<p align="center"><a href="https://velumarc.github.io/ProxyV2Route/?lang=en">Website (Chinesisch/Englisch)</a> · <a href="INSTALL.md">Installation</a> · <a href="SOURCES.md#source-map">Quellcode-Übersicht</a> · <a href="https://github.com/VelumArc/ProxyV2Route/issues">Problem melden</a></p>

## In drei Schritten starten

Version **[1.2.77](https://github.com/VelumArc/ProxyV2Route/releases/tag/v1.2.77)** ist für Chrome, Firefox und die Windows-Komponente verfügbar.

| Schritt | Anleitung |
| --- | --- |
| **01** · Erweiterung | **Browser-Erweiterung installieren.** Installiere sie aus dem [Chrome Web Store](https://chromewebstore.google.com/detail/proxy-v2route/mngpdlmiimigbloccmolkjbcagonijlm) oder von [Firefox Add-ons](https://addons.mozilla.org/firefox/addon/proxy-v2route/). Erlaube in den Firefox-Add-on-Einstellungen die Ausführung in privaten Fenstern. Auch in normalen Fenstern ist diese Berechtigung für die Proxy-Einstellungen erforderlich. |
| **02** · Windows-Komponente | **[Windows-Komponente für Knotenverbindungen installieren](https://github.com/VelumArc/ProxyV2Route/blob/main/INSTALL.md#windows-companion)** Eine Installation für Chrome und Firefox enthält Python, Xray und MTR. v2rayN ist optional. Wähle bei der ersten Installation in den **Einstellungen** der Erweiterung **Installationsdatei herunterladen** und führe die Datei nach der Prüfung aus. |
| **03** · Profil | **Verbindung prüfen, importieren und verbinden.** Öffne die Einstellungen der Erweiterung und prüfe die Verbindung erneut. Sobald die Komponente verbunden ist, importiere deine Knoten oder Abonnements, erstelle ein Profil und wende es an. Prüfe anschließend die Ausgangs-IP in den IP-Werkzeugen. |

**Voraussetzungen** · Windows 10/11 x64 · .NET Framework 4.5.2+ · Chrome 120+ / Firefox 140+

> Der Windows-Installer ist derzeit nicht codesigniert. Dieses Projekt stellt keine Proxy-Server oder Abonnements bereit. [Komplettpaket und Quellcode](https://github.com/VelumArc/ProxyV2Route/releases/latest)

### Neuerungen

- Beim Profilwechsel im selben Tab bleiben Entwürfe erhalten. Bei Änderungen in einem anderen Fenster kopieren Sie Ihre Eingaben und wählen **Abbrechen**, um das Profil neu zu laden.
- Mit Erweiterung und Komponente in Version 1.2.77 werden große Knotenlisten in Teilen geladen. Scheitert die erste Aktualisierung eines gespeicherten Abos, können Sie sie in der Aboverwaltung wiederholen.

[Kompatibilität](docs/OUTBOUND-ADAPTER.md) · [Knoten und Abonnements](docs/NODE-IMPORT.md)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/dark/workspace-en.png">
  <img src="docs/assets/workspace-en.png" alt="Profilansicht von Proxy V2Route" width="1280">
</picture>

<sub>Vorschau von 1.2.77 auf Englisch mit fiktiven Profilen.</sub> [Hell](docs/assets/workspace-en.png) · [Dunkel](docs/assets/dark/workspace-en.png)

## Funktionen

- **Profile** · Knotenverbindungen, manuelle HTTP(S)/SOCKS-Proxys, automatische Regeln und PAC. Mit Direktverbindung, System-Proxy oder dem laufenden v2rayN-Endpunkt.
- **Routingregeln** · Ordne Domains, Wildcard-Domains, IP-Adressen oder IP:Port-Paare einem Knoten oder vorhandenen Profil zu. Trenne mehrere Adressen in einer Zeile durch Kommas.
- **Knoten und Abonnements** · importieren, suchen, ausblenden, gruppieren und sortieren. Regelmäßige Abonnement-Aktualisierungen sind optional.
- **Vorgeschaltete Proxys und Ketten** · Basis-, vorgeschalteter Proxy- und Kettenmodus behalten getrennte Einstellungen. Jeder bietet Latenztests für einzelne Pfadabschnitte und eine Stoppfunktion.
- **Netzwerkdiagnose** · Knotenmessungen, Ausgangs-IP, Download/Upload, Ping, TCPing, MTR und Erreichbarkeit von Websites. Lokale Ping-, TCPing- und MTR-Tests benötigen die Windows-Komponente und erreichen das Ziel direkt vom Computer aus.
- **Oberfläche und Umzug** · 55 Sprach-/Regionsoptionen, helle/dunkle Designs und Profilexport mit Knoten und Routen. Einige Übersetzungen der Oberfläche sind maschinell erstellt und noch nicht manuell geprüft.

Direktverbindung und System-Proxy verwenden dieselben gespeicherten Regeln wie ihre Schaltflächen in der Symbolleiste. Zuerst gelten Ausnahmen, dann die erste passende Proxyregel und zuletzt die Standardroute des Profils.

„Speichern“ sichert die Änderungen. „Profil anwenden“ speichert sie und wechselt sofort zur neuen Route.

[Installation, Updates und Sicherungen (Chinesisch/Englisch)](INSTALL.md) · [Aus dem Quellcode bauen (Englisch)](SOURCES.md#en-build) · [Aktuelles Quellcode-ZIP](https://github.com/VelumArc/ProxyV2Route/archive/refs/heads/main.zip)

## Datenschutz und Hilfe

Einstellungen und Zugangsdaten der Knoten bleiben auf deinem Gerät und werden nicht an den Entwickler gesendet. Netzwerkwerkzeuge kontaktieren ihre jeweiligen Anbieter. Beim Öffnen des Popups oder IP-Bereichs und nach einem erfolgreichen Routenwechsel kann die Erweiterung die Ausgangs-IP über ipify prüfen. Profilsicherungen enthalten Zugangsdaten und sind **nicht verschlüsselt**. Bewahre sie sicher auf. Testergebnisse garantieren keinen Zugriff auf Websites, Konten oder regionale Dienste.

[Datenschutz](docs/PRIVACY.md) · [Browser-Berechtigungen](docs/PERMISSIONS.md) · [Probleme melden](https://github.com/VelumArc/ProxyV2Route/issues). Nenne die Version und die Schritte zur Reproduktion. Entferne Zugangsdaten und persönliche Informationen. Vertrauliche Meldungen bitte an **1313333@gmail.com**.

Für den projekteigenen Code, die Dokumentation und die Grafiken in diesem Quellbaum gilt [MIT + NO CLAUDE (MITNC-1.0)](LICENSE). Die Lizenz erlaubt Nutzung, Änderungen, Weitergabe und kommerzielle Nutzung. Abschnitt 2 schließt Anthropic und die dort genannten weiteren Parteien aus.

Für Version 1.2.77 und ältere Veröffentlichungen gelten die ursprünglichen Lizenzen. Die Lizenzen und Urheberhinweise von Drittanbietern bleiben erhalten. Siehe [Quellen und Lizenzen](SOURCES.md).
