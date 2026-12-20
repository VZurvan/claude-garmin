# AGENTS.md

Projektanweisungen für KI-Assistenten (Claude Code, Kilo, Codex, Cursor …). Diese Datei ist der Wegweiser; die Details stehen in `.claude/rules/`. Claude Code lädt sie automatisch, andere Werkzeuge lesen bitte die passende Datei aus der Tabelle, bevor sie etwas ändern.

## Projekt
Ein lokaler MCP-Server (Paket `src/garmin_connect_mcp/`, Start über `garmin_mcp.py`), der Garmin-Connect-Daten (Erholung, Fitness, Belastung, Aktivitäten, Pläne) in Claude Desktop bringt, dazu die Trainingschronik (`chronik/`, Start `index.html`, Beispielziele in `js/config.js`) als Web-App. Zielgruppe sind Sportlerinnen und Sportler ohne Programmierkenntnisse, auf Windows und macOS.

## Wo steht was?
| Thema | Datei |
|---|---|
| Technik, Anmeldung, Verteilung | [.claude/rules/technik.md](.claude/rules/technik.md) |
| Befehle (Tests, Checks, Build) | [.claude/rules/befehle.md](.claude/rules/befehle.md) |
| Commits, Versionen, Branches, Release | [.claude/rules/commits.md](.claude/rules/commits.md) |
| Geheimnisse und Datenschutz | [.claude/rules/sicherheit.md](.claude/rules/sicherheit.md) |
| MCP-Server und Tools (lädt bei `*.py`) | [.claude/rules/python-server.md](.claude/rules/python-server.md) |
| Doku für Einsteiger (lädt bei `*.md`) | [.claude/rules/doku.md](.claude/rules/doku.md) |
| Entwickler-Befehle `/check`, `/tool`, `/release`, `/doku` | `.claude/skills/` (Claude Code) |

## Goldene Regeln
1. **Keine Geheimnisse und keine Trainingsdaten ins Repo.**
2. **Einsteiger zuerst:** Installation ohne Terminal muss weiter funktionieren.
3. **Windows und Mac gleich behandeln.**
4. **Vor Commit, Push, PR, Tag und Merge die Person fragen**, mit mindestens drei Vorschlägen für die Commit-Nachricht.
5. **Keine neuen Abhängigkeiten und keine geänderten Tool-Namen oder -Parameter ohne Rückfrage.**
6. Unklar? Nachfragen statt raten.
