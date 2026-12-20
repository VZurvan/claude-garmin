# Commits, Versionen, Branches

## Conventional Commits
Format: `<type>(<scope>): <subject>`

| type | wann |
|---|---|
| `feat` | neues Tool, neuer Prompt, neue Funktion |
| `fix` | Fehler behoben |
| `refactor` | Umbau ohne Verhaltensänderung |
| `perf` | schneller, weniger Garmin-Aufrufe |
| `test` | Tests |
| `docs` | nur Doku |
| `build` | Abhängigkeiten, `manifest.json`, `.mcpb`, Installer |
| `ci` | GitHub Actions |
| `chore` | Sonstiges |

- `scope` aus den geänderten Pfaden: `server`, `login`, `chronik`, `installer`, `docs`, `release` …
- Subject: Englisch, Imperativ, kleingeschrieben, ohne Punkt, max. 72 Zeichen (`feat(server): add sleep details tool`).
- Body optional: *warum* statt *was*.
- Breaking Change (z. B. Tool umbenannt oder Parameter entfernt): `!` nach type/scope **und** Footer `BREAKING CHANGE: …`.
- Ein Commit = eine logische Änderung; Refactoring und Feature nie im selben Commit.

## Versionen (SemVer)
Die neue Version ergibt sich aus der Art der Änderung (bei mehreren der höchste Rang):

| Commit | Erhöhung |
|---|---|
| `!` / `BREAKING CHANGE` | Major (1.4.2 → 2.0.0) |
| `feat` | Minor (1.4.2 → 1.5.0) |
| `fix`, `refactor`, `perf` | Patch (1.4.2 → 1.4.3) |
| `docs`, `test`, `build`, `ci`, `chore` | keine |

Version steht in `manifest.json` und `pyproject.toml`, beide immer gleich.

### Jeder PR hebt die Version selbst an
- Der **PR-Titel** ist ein Conventional Commit (er wird beim Squash-Merge zur Commit-Nachricht).
- Ein PR mit `feat`, `fix`, `refactor`, `perf` oder `!` setzt die nächste Version nach der Tabelle oben in `manifest.json` und `pyproject.toml` und trägt seine Änderungen im CHANGELOG unter `## [X.Y.Z] – JJJJ-MM-TT` ein.
- `docs`, `test`, `build`, `ci`, `chore` lassen die Version stehen; ihre Einträge kommen unter „Unveröffentlicht“.
- Die GitHub Action `pr-check.yml` (`scripts/check_version.py`) prüft das bei jedem PR. Lokal: `python scripts/check_version.py --base origin/main --title "<PR-Titel>"`.
- Nach dem Merge den Tag `vX.Y.Z` auf `main` setzen (siehe `/release`); der Tag baut das Release.

### Freigabe
Vor jedem Commit, Push, PR, Tag, Release und Merge die Person fragen und auf ihr OK warten, mit mindestens drei Vorschlägen für die Commit-Nachricht. Claude mergt nie selbst.

## Branches
- `main` ist immer installierbar. Arbeit auf `feat/…`, `fix/…` oder `docs/…`, Zusammenführen per Pull Request.
- Nie `git push --force` auf `main`.
- Pull Requests per **Squash-Merge** zusammenführen, damit der PR-Titel die Commit-Nachricht wird.
