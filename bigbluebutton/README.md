# BigBlueButton-Monitoring für Checkmk (BBB 4.x + coturn)

Checkmk-Erweiterung zur Überwachung von BigBlueButton-Servern ab Version 4.0, inklusive optionaler Überwachung des TURN/STUN-Servers (coturn). Die Idee und die Kennzahlen stammen aus dem Icinga-Plugin [csehvendel/icinga2_bbb_stats](https://github.com/csehvendel/icinga2_bbb_stats). Der Code ist eine Neuimplementierung in Python ohne zusätzliche Abhängigkeiten.

Voraussetzung: **Checkmk 2.3 oder neuer** (APIs `cmk.agent_based.v2`, `cmk.rulesets.v1`, `cmk.graphing.v1`).

## Was überwacht wird

| Service | Inhalt | Standardschwellen |
|---|---|---|
| **BigBlueButton Meetings** | Meetings, Teilnehmer, Moderatoren, Audio-Teilnehmer, Listen-only, Webcams, größtes Meeting, Breakout-Räume, laufende Aufzeichnungen, API-Antwortzeit | API-Fehler → CRIT; Antwortzeit 2 s / 5 s; Zählerschwellen per Regel |
| **BigBlueButton Recording processing** | Verarbeitungs-Pipeline der Aufzeichnungen: wartend, laufend, fehlgeschlagen, Alter des ältesten Jobs (erst ab BBB 4.0.5) | Failed ≥ 1 WARN / ≥ 10 CRIT; ältester wartender Job 1 h / 4 h; ältester laufender Schritt 3 h / 8 h |
| **Coturn TURN/STUN** | systemd-Status, STUN-Binding per UDP und TCP, echte TURN-Allocation mit dem REST-Secret, optional TLS-Port und Restlaufzeit des Zertifikats | Dienst inaktiv → CRIT; Test fehlgeschlagen → CRIT; STUN 0,5 s / 1 s; Zertifikat 30 / 14 Tage |

### Unterschiede zum Icinga-Original

- API-URL und Secret liest das Plugin automatisch über `bbb-conf --secret`. Fallback ist `/etc/bigbluebutton/bbb-web.properties`.
- Die Checksumme wird standardmäßig mit **SHA-256** gebildet statt mit SHA-1. Lehnt der Server sie ab (`checksumError`, z. B. bei eingeschränktem `supportedChecksumAlgorithms`), probiert das Plugin nacheinander sha512, sha384 und sha1.
- **LiveKit** ist in BBB 4 die Standard-Media-Bridge. Damit gibt es kaum noch klassisches „Listen only“: Nutzer treten mit stummem Mikrofon bei. `listenerCount` liegt daher meist bei 0. Das Plugin zählt zusätzlich die Teilnehmer mit `isListeningOnly=true`.
- Neu: `getRecordingProcessingInfo` (BBB ≥ 4.0.5). Der Service wird nur angelegt, wenn der Server diesen Aufruf kennt.
- Neu: coturn-Prüfung. Ab BBB 4 installiert `bbb-install.sh` coturn (`bbb-coturn`) standardmäßig **auf dem BBB-Server selbst** (Port 3478 TCP/UDP).
- Fehler beim Abruf (Verbindung, Zertifikat, falsches Secret) führen zu einem CRIT mit Fehlermeldung. Das Original gab nur „something went wrong“ aus.

## Installation

### 1. Erweiterung auf dem Checkmk-Server

**Kommerzielle Editionen:** *Setup > Maintenance > Extension packages > Upload package* → `bigbluebutton-1.1.1.mkp` hochladen und aktivieren.

**Raw Edition** (als Site-User):

```bash
mkp add bigbluebutton-1.1.1.mkp
mkp enable bigbluebutton 1.1.1
omd restart apache
```

Ohne MKP kannst du die Dateien auch manuell kopieren:

```bash
cp -r cmk_addons_plugins/bbb ~/local/lib/python3/cmk_addons/plugins/
# nur kommerzielle Editionen (Agent Bakery):
mkdir -p ~/local/lib/check_mk/base/cee/plugins/bakery
cp lib/check_mk/base/cee/plugins/bakery/bbb_stats.py ~/local/lib/check_mk/base/cee/plugins/bakery/
cp agents/plugins/bbb_stats ~/local/share/check_mk/agents/plugins/
omd restart apache
```

### 2a. Agent-Plugin verteilen per Agent Bakery (kommerzielle Editionen)

1. *Setup > Agents > Windows, Linux, Solaris, AIX > Agent rules* → Regel **„BigBlueButton & coturn (Linux)“** anlegen.
2. **Deployment: Deploy the BigBlueButton plugin** angehakt lassen und bei Bedarf weitere Optionen setzen. Alles, was du nicht setzt, nutzt die Standardwerte bzw. die automatische Erkennung.
3. Die Regel auf die BBB-Hosts (und ggf. den TURN-Server) einschränken, z. B. über Ordner, Host-Tag oder Label.
4. *Bake agents* und die Agenten verteilen, z. B. per Automatic Updates.

Die Bakery legt das Plugin unter `/usr/lib/check_mk_agent/plugins/` ab und schreibt die Einstellungen nach `/etc/check_mk/bbb_stats.cfg`. Ist in der Regel **Run asynchronously** gesetzt, landet das Plugin in `plugins/<Sekunden>/` und die Ergebnisse werden zwischengespeichert. Für aktuelle Teilnehmerzahlen ist der synchrone Betrieb (Standard) besser.

### 2b. Agent-Plugin manuell installieren (Raw Edition)

Das Plugin muss als **root** laufen, weil `bbb-conf --secret` und `/etc/turnserver.conf` Root-Rechte brauchen. Der Checkmk-Agent läuft standardmäßig als root.

```bash
install -m 0755 agents/plugins/bbb_stats /usr/lib/check_mk_agent/plugins/bbb_stats
# optional:
install -m 0600 agents/cfg_examples/bbb_stats.cfg /etc/check_mk/bbb_stats.cfg

# Test
/usr/lib/check_mk_agent/plugins/bbb_stats
check_mk_agent | grep -A1 '<<<bbb_'
```

Nach Installation der MKP findest du das Plugin auch auf dem Checkmk-Server unter `~/local/share/check_mk/agents/plugins/bbb_stats` bzw. unter *Setup > Agents > Linux > Plugins*.

**Dedizierter TURN-Server:** Dasselbe Plugin dort installieren. Ohne `bbb-conf` wird nur die coturn-Sektion ausgegeben.

### 3. Services erkennen

Service-Erkennung auf dem Host ausführen und die neuen Services übernehmen.

## Konfiguration

Ohne Konfiguration funktioniert alles automatisch. In den kommerziellen Editionen stellst du alles über die Bakery-Regel aus Schritt 2a ein. Manuell stehen die optionalen Einstellungen in `/etc/check_mk/bbb_stats.cfg` (Beispiel: `agents/cfg_examples/bbb_stats.cfg`). Wichtige Einstellungen:

| Variable | Zweck |
|---|---|
| `API_URL=http://127.0.0.1:8090/bigbluebutton/api/` | API direkt bei bbb-web abfragen, ohne nginx/TLS und ohne Hairpin-NAT |
| `COTURN_ENABLED=no` | coturn-Prüfung abschalten |
| `TURN_HOST=` / `TURN_PORT=` | Ziel der STUN/TURN-Tests, wenn coturn nicht auf localhost lauscht |
| `TURN_TLS_TEST=yes` + `TURN_TLS_HOST=turn.example.com` | TLS-Port und Zertifikat prüfen |

Schwellwerte setzt du unter *Setup > Services > Service monitoring rules*:
- **BigBlueButton meetings**
- **BigBlueButton recording processing**
- **Coturn TURN/STUN server**

## Hinweise

- **Summen über alle Meetings:** Wie im Original werden die Teilnehmer aller Meetings addiert, Breakout-Räume eingeschlossen. Wenn du in der Regel „Do not count breakout rooms as meetings“ aktivierst, zählt die Anzahl der Meetings nur Haupträume.
- **TURN-Allocation:** Das Plugin erzeugt mit `static-auth-secret` kurzlebige Zugangsdaten (5 Minuten gültig), genau wie BBB sie an die Clients ausgibt. Es fordert ein Relay an und gibt es sofort wieder frei. Damit wird der komplette Weg geprüft, den die Clients nutzen. Ein offener Port allein reicht nicht.
- **Scalelite:** Das Plugin gehört auf jeden BBB-Node, nicht auf den Scalelite-Container.
- `bbb-conf --secret` gibt das Secret aus. Das Plugin überträgt es **nicht** an Checkmk. In der Agentenausgabe stehen nur URL, Kennzahlen und Fehlermeldungen.

## Dateien

```
agents/plugins/bbb_stats                       Agent-Plugin (Python 3, nur Standardbibliothek)
agents/cfg_examples/bbb_stats.cfg              Beispielkonfiguration
cmk_addons_plugins/bbb/agent_based/bbb.py      Check-Plugins
cmk_addons_plugins/bbb/rulesets/bbb.py         Regelsätze (Schwellwerte)
cmk_addons_plugins/bbb/rulesets/ruleset_bbb_stats_bakery.py   Agent-Regel für die Bakery
lib/check_mk/base/cee/plugins/bakery/bbb_stats.py           Bakery-Plugin (kommerzielle Editionen)
cmk_addons_plugins/bbb/graphing/bbb.py         Metriken, Graphen, Perf-O-Meter
bigbluebutton-1.1.1.mkp                        fertiges Erweiterungspaket (Checkmk >= 2.3)
```
