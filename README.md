# garmin-connect-mcp

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Platform: Windows | macOS](https://img.shields.io/badge/platform-Windows%20%7C%20macOS-lightgrey.svg)](#)
[![MCP](https://img.shields.io/badge/MCP-compatible-purple.svg)](https://modelcontextprotocol.io/)

Deine Garmin-Daten in Claude, plus eine Trainingschronik, die daraus lebt.

- **Garmin-MCP-Server** (Paket `src/garmin_connect_mcp/`, gestartet über `garmin_mcp.py`): ein Connector für Claude Desktop. Claude liest damit Erholung, Fitness, Belastung, Aktivitäten und Trainingspläne direkt aus Garmin Connect, 28 Tools und 6 fertige Prompts.
- **Trainingschronik** (`chronik/`): eine Web-App als Trainingstagebuch für Laufen, Trail, Skitour, Rad und Kraft. Sie holt Aktivitäten über den Garmin-Connector, zeigt Wochenumfänge, einen Wettkampfplan mit Soll und Ist, Bergtempo, Zonen und Jahresbilanz.

## So hängt es zusammen

```
Garmin-Uhr ─► Garmin Connect ─► garmin_mcp.py ─► Claude Desktop ─► du im Chat
                                     │
                                     └──────────► Trainingschronik (chronik/index.html)
```

Der Server läuft nur lokal auf deinem Computer (Windows-PC oder Mac), solange Claude Desktop offen ist. Dein Garmin-Passwort gibst du nur auf einer lokalen Anmeldeseite ein, nie im Chat.

## Schnellstart

Gleich auf Windows und Mac, kostenlos, ohne Python, Terminal oder API-Schlüssel:

1. [Claude Desktop](https://claude.ai/download) installieren und anmelden.
2. **[garmin.mcpb herunterladen](https://github.com/VZurvan/garmin-connect-mcp/releases/latest/download/garmin.mcpb)** und doppelklicken, dann in Claude Desktop auf **Installieren** klicken.
3. Im Chat schreiben: *„Verbinde mich mit Garmin“*. Danach im Chatfeld **+ → garmin** einen fertigen Befehl wählen.

Ausführlich auf Deutsch, mit Hinweisen für Windows und Mac: [docs/SCHNELLSTART.md](docs/SCHNELLSTART.md).

Ohne Erweiterung (Claude Code, ChatGPT-Desktop oder von Hand): [docs/INSTALLATION.md](docs/INSTALLATION.md).

Die Trainingschronik einrichten: [chronik/README.md](chronik/README.md).

## Was liegt wo?

| Pfad | Inhalt |
|---|---|
| `garmin_mcp.py` | Startdatei des MCP-Servers (für die Erweiterung und die manuelle Einrichtung) |
| `src/garmin_connect_mcp/` | der MCP-Server: Anmeldung, Tools nach Themen in `tools/`, Prompts, optionaler API-Schlüssel (`personal_api.py`) |
| `manifest.json`, `pyproject.toml`, `requirements.txt` | Paket-Infos und Abhängigkeiten, auch für das `.mcpb`-Paket |
| `chronik/` | Trainingschronik-App: `index.html` zum Öffnen, eigene Ziele und Plan in `js/config.js`, Aussehen in `css/`, Logik in `js/`; dazu die Anleitung |
| `docs/` | Anleitungen: Schnellstart, Installation, Tools, Fehlerhilfe, Entwicklung |
| `scripts/` | Entwickler-Skripte: `.mcpb` bauen, Versions-Check, Release |
| `tests/` | `smoke_tools.py`: Rauchtest gegen dein echtes Garmin-Konto; `test_*.py`: Offline-Tests (`python -m pytest tests`) |
| `AGENTS.md`, `CLAUDE.md`, `.claude/` | Anweisungen für KI-Assistenten beim Weiterentwickeln: Regeln, Skills, Reviewer, Secret-Guard |
| `CHANGELOG.md` | was sich in welcher Version geändert hat |
| `.github/workflows/` | prüft jeden Push auf `develop` und den Release-PR (Version, Tests, Testpaket) und baut nach dem Merge nach `main` automatisch das Release |

## Dokumentation

| Datei | Wofür |
|---|---|
| [docs/SCHNELLSTART.md](docs/SCHNELLSTART.md) | Einstieg in 5 Schritten für Windows und Mac (Deutsch) |
| [docs/API-SCHLUESSEL.md](docs/API-SCHLUESSEL.md) | optional: Anmeldung mit Garmins persönlichem API-Schlüssel, was er kann und was nicht |
| [docs/INSTALLATION.md](docs/INSTALLATION.md) | Erweiterung oder manuelle Installation, erneut anmelden (Englisch) |
| [docs/TOOLS.md](docs/TOOLS.md) | alle Tools und Prompts, Tipps für gute Fragen (Englisch) |
| [docs/FEHLERHILFE.md](docs/FEHLERHILFE.md) | Probleme lösen, aktualisieren, deinstallieren (Englisch) |
| [docs/ENTWICKLUNG.md](docs/ENTWICKLUNG.md) | Technik, Releases, Mitmachen (Englisch) |
| [chronik/README.md](chronik/README.md) | Trainingschronik: Funktionen, Ziele und Plan anpassen |
| [CHANGELOG.md](CHANGELOG.md) | Änderungen je Version |
| [AGENTS.md](AGENTS.md) | Projektkontext und goldene Regeln für KI-Assistenten (Claude Code liest sie über [CLAUDE.md](CLAUDE.md)) |

## Mit Claude Code weiterentwickeln

Wer am Repo arbeitet, bekommt in [Claude Code](https://claude.com/claude-code) automatisch den Projektkontext aus [AGENTS.md](AGENTS.md) (über [CLAUDE.md](CLAUDE.md)) und die Regeln aus `.claude/rules/`. Dazu gibt es fertige Befehle:

| Befehl | Zweck |
|---|---|
| `/check [Fokus]` | Änderungen read-only gegen die Regeln prüfen (Subagent `reviewer`), Funde nach 🔴 Muss · 🟡 Sollte · 🟢 Hinweis |
| `/tool <name> <was>` | neues Garmin-Tool nach Projektmuster anlegen, mit Plan, Doku und CHANGELOG |
| `/doku [Thema]` | Doku an die Änderungen anpassen, für Einsteiger und für Windows und Mac |
| `/release [Version]` | Version aus den Commits bestimmen, CHANGELOG pflegen, Release-PR `develop` → `main` vorbereiten |

Ein Secret-Guard (`.claude/hooks/secret_guard.py`) verhindert, dass Passwörter, Tokens oder Schlüssel in Repo-Dateien landen. Berechtigungen stehen in `.claude/settings.json`: `.env` und der Token-Ordner `~/.garminconnect` sind tabu, Commit und Push nur mit Rückfrage. Persönliche Ergänzungen gehören in `CLAUDE.local.md` (wird nicht eingecheckt).

Unit-Tests ohne Garmin-Login:

```bash
python -m pytest tests
```

## Konventionen

- **Commits:** Conventional Commits (`feat(server): add sleep details tool`), Details in [.claude/rules/commits.md](.claude/rules/commits.md).
- **Versionen:** SemVer. Der Release-Commit hebt die Version nach dem höchsten Rang der Commits seit dem letzten Release an, Änderungen stehen im [CHANGELOG](CHANGELOG.md); GitHub Actions prüfen das. Nach dem Merge von `develop` nach `main` entstehen Tag `vX.Y.Z` und Release mit `garmin.mcpb` automatisch.
- **Branches:** `main` ← Merge `develop` ← neue Features. Neue Arbeit wird direkt auf `develop` committet, `main` enthält nur veröffentlichte Versionen und bekommt nur den Release-PR von `develop`.
- **Daten:** keine Passwörter, Tokens oder echten Trainingsdaten im Repo.

## Lizenz und Dank

[MIT](LICENSE). Danke an [cyberjunky/python-garminconnect](https://github.com/cyberjunky/python-garminconnect) und [Anthropic](https://www.anthropic.com/) für Claude Desktop und MCP.
