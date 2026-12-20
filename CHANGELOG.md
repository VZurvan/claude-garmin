# Changelog

Alle wichtigen Änderungen an garmin-connect-mcp. Format nach [Keep a Changelog](https://keepachangelog.com/de/1.1.0/), Versionen nach [SemVer](https://semver.org/lang/de/). Releases erscheinen als Git-Tag `vX.Y.Z` mit `garmin.mcpb` unter [Releases](https://github.com/VZurvan/garmin-connect-mcp/releases).

## [Unveröffentlicht]

## [1.3.0] – 2026-12-20

### Neu
- `get_activities` kann jetzt Aktivitäten aus einem bestimmten Zeitraum abrufen (`start_date`, `end_date`, Format JJJJ-MM-TT), zum Beispiel „alle Einheiten vom 1. bis 15. Dezember“ für Wochen- oder Monatsbilanzen. Ohne Datum bleibt alles wie bisher (`days`). Funktioniert auch mit dem API-Schlüssel.

### Geändert
- Trainingschronik aufgeteilt: `index.html` enthält nur noch die Seite, das Aussehen liegt in `css/chronik.css`, die Logik in `js/`. Eigene Ziele und den Plan trägst du jetzt in `js/config.js` ein. Ohne Bauschritt, `index.html` öffnet weiter per Doppelklick.

### Behoben
- Trainingschronik: Der Garmin-Abgleich findet die Erweiterung „Garmin Connect“ (Server `Garmin_Connect`) und nimmt nur ersatzweise den alten Servernamen `garmin`. Garmin-Skitouren werden als Skitour erkannt, die Fehlermeldung bei fehlender Erweiterung ist klarer.
- Aktivitätslisten (`get_activities`, `get_recent_load`, `get_progress_summary`, `get_gear`) brachen nach 200 Aktivitäten ab; bei langen Zeiträumen fehlten ältere Einheiten. Jetzt fragt der Server Garmin direkt nach dem Zeitraum.

## [1.2.2] – 2026-12-20

### Geändert
- Das Repo heißt jetzt `garmin-connect-mcp` (vorher `claude-garmin`), weil der Server auch mit anderen MCP-Clients läuft. Alte Links leitet GitHub weiter; die installierte Erweiterung „Garmin Connect“ und ihre Einstellungen bleiben unverändert.
- Interner Umbau: Der Server liegt jetzt als Paket in `src/garmin_connect_mcp/`, aufgeteilt nach Themen (Anmeldung, Helfer, Tools, Prompts). `garmin_mcp.py` bleibt als Startdatei, Tools, Prompts und Einrichtung ändern sich nicht.
- Branch-Regel `main` ← `develop` ← neue Features: Features direkt auf `develop`, nach `main` nur der Release-PR von `develop`. Neue Prüfung `develop-check.yml` für jeden Push auf `develop`; der Release-PR prüft die Version gegen den höchsten Rang aller Commits.
- Release automatisch: Nach dem Merge nach `main` setzt `release.yml` den Tag `vX.Y.Z` selbst, baut `garmin.mcpb` und übernimmt die Release-Notizen aus dem CHANGELOG.

### Entfernt
- Skript-Installer und -Deinstaller (`install.bat`, `install.command`, `uninstall.bat`, `uninstall.command`, `scripts/install.*`, `scripts/uninstall.*`). Installiert wird nur noch über die Erweiterung `garmin.mcpb`. Eine alte Skript-Installation entfernst du von Hand, die Anleitung steht in `docs/SCHNELLSTART.md`; die manuelle Einrichtung (z. B. für Claude Code) in `docs/INSTALLATION.md` für Windows und Mac.
- Slash-Befehl `/activities` für Claude Code (`.claude/commands/`). In Claude Desktop gibt es dafür den fertigen Befehl „Aktivitäten seit Datum“ der Erweiterung (Chatfeld → **+** → **garmin**).

## [1.2.1] – 2026-12-20

### Behoben
- API-Schlüssel-Modus: Status, Erweiterungs-Einstellung und Doku nannten HRV als verfügbar; Garmin liefert HRV über den persönlichen Schlüssel aber nicht.

## [1.2.0] – 2026-12-20

### Neu
- Optionale Anmeldung mit Garmins persönlichem API-Schlüssel (`garmin_personal_api.py`, nur Lesen, deckt einen Teil der Tools ab), Anleitung in `docs/API-SCHLUESSEL.md`.
- KI-Anweisungen für Claude Code nach dem Vorbild von Kilo-Starter: `CLAUDE.md`, Regeln in `.claude/rules/`, Skills `/check`, `/tool`, `/release`, `/doku`, Subagent `reviewer`, Berechtigungen in `.claude/settings.json`.
- Secret-Guard (`.claude/hooks/secret_guard.py`): blockiert Passwörter, Tokens und Schlüssel in Repo-Dateien, mit Unit-Tests ohne Netz (`tests/test_secret_guard.py`).
- Trainingschronik (`chronik/`): Web-App als Trainingstagebuch mit Beispielzielen und Musterplan.
- Installer und Deinstaller für macOS (`install.command`, `uninstall.command`, `scripts/install.sh`), Einsteiger-Anleitung für Windows und Mac.
- Eigene Sportarten Skitour (Skitour, Splitboard) und Wandern/Bergsteigen; `get_recent_load` zählt sie mit Höhenmetern.

### Geändert
- Repo neu geordnet: `docs/`, `scripts/`, `tests/`, kurze README.
- `garminconnect` ≥ 0.3 vorausgesetzt, keine Abhängigkeit von `garth` mehr.
- Neue Prüfung für Pull Requests (`.github/workflows/pr-check.yml`, `scripts/check_version.py`): Ein `feat` oder `fix` muss die Version erhöhen und im CHANGELOG stehen. Jeder PR baut außerdem ein Testpaket `garmin.mcpb` (unter *Actions → Artifacts*).

### Behoben
- API-Schlüssel-Modus: Aktivitäten in 100er-Blöcken, Body-Battery-Werte, Stress ohne Messung; Haken „Use only the personal API key“ und `garmin_status(diagnose=True)`.

## [1.1.0] – 2026-11-29

### Neu
- Slash-Befehl `/activities` für Claude Code, vom Installer nach `~/.claude/commands` kopiert.
- Release-Workflow (GitHub Action) und `scripts/release.ps1`.
- Einsteigerfreundliche Anmeldung über eine lokale Browserseite und fertige Prompts.
- Garmin-Passwort optional, sobald Tokens gespeichert sind.
- Höhenmeter und Training Effect in den Aktivitäten.

### Behoben
- Token-Cache wird erneuert, wenn die Anmeldung fehlschlägt.

## [0.3.0] – 2026-05-19

### Neu
- Sechs weitere Tools: Kraft, Schwimmen, Rad, Achtsamkeit, Intervalle und Komplett-Snapshot.

## [0.2.0] – 2026-05-14

### Neu
- Von 8 auf 20 Tools erweitert, breite Abdeckung der Garmin-Daten.

## [0.1.0] – 2026-05-12

### Neu
- Erste Version: MCP-Server für Claude Desktop mit Garmin-Connect-Anbindung.
