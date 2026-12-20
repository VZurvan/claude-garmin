# CLAUDE.md

Die Projektanweisungen stehen in [AGENTS.md](AGENTS.md), damit auch andere KI-Werkzeuge sie lesen. Claude Code lädt sie über die nächste Zeile mit:

@AGENTS.md

## Nur für Claude Code
- Regeln aus `.claude/rules/` werden automatisch geladen (`doku.md` und `python-server.md` nur bei passenden Dateien).
- Skills `/check`, `/tool`, `/release`, `/doku` in `.claude/skills/`, Subagent `reviewer` in `.claude/agents/`.
- Eigene Ergänzungen in `CLAUDE.local.md` (steht in `.gitignore`), Claude Code lädt sie automatisch mit.
