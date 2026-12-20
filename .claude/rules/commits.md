# Commits, Versionen, Branches

Kurz: `main` ← Merge `develop` ← neue Features. Features direkt auf `develop`, nur der Release-PR geht nach `main`; nach dem Merge setzt `release.yml` den Tag und baut `garmin.mcpb`.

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
Die neue Version ergibt sich aus den Commits seit dem letzten Release, der höchste Rang gewinnt:

| Commit | Erhöhung |
|---|---|
| `!` / `BREAKING CHANGE` | Major (1.4.2 → 2.0.0) |
| `feat` | Minor (1.4.2 → 1.5.0) |
| `fix`, `refactor`, `perf` | Patch (1.4.2 → 1.4.3) |
| `docs`, `test`, `build`, `ci`, `chore` | keine |

Version steht in `manifest.json` und `pyproject.toml`, beide immer gleich.

### Auf `develop`
- Features und Fixes werden direkt auf `develop` committet (kein PR), jeder Commit ist ein Conventional Commit.
- Änderungen, die Nutzer betreffen, kommen im CHANGELOG unter „Unveröffentlicht“.
- `develop-check.yml` prüft jeden Push: Commit-Format seit dem letzten Release und Tests. Lokal: `python scripts/check_version.py --base origin/main --lint`.

### Release (`develop` → `main`)
1. Auf `develop` einen Commit `chore(release): vX.Y.Z`: Version nach dem höchsten Rang aller Commits seit `main` (Tabelle oben) in `manifest.json` und `pyproject.toml`, „Unveröffentlicht“ im CHANGELOG in `## [X.Y.Z] – JJJJ-MM-TT` umbenennen, darüber einen leeren Block „Unveröffentlicht“.
2. Pull Request `develop` → `main` mit Titel `chore(release): vX.Y.Z`. `pr-check.yml` prüft: nur von `develop`, Version passt zum höchsten Rang aller Commits, CHANGELOG-Abschnitt da, Tests, Testpaket. Lokal: `python scripts/check_version.py --base origin/main --title "chore(release): vX.Y.Z" --commits`.
3. Zusammenführen mit **Create a merge commit** (kein Squash, sonst laufen `develop` und `main` auseinander).
4. Danach setzt `release.yml` den Tag `vX.Y.Z` selbst, baut `garmin.mcpb` und veröffentlicht das Release mit den Notizen aus dem CHANGELOG. Hat die Version schon einen Tag, passiert nichts.

### Freigabe
Vor jedem Commit, Push, PR, Tag, Release und Merge die Person fragen und auf ihr OK warten, mit mindestens drei Vorschlägen für die Commit-Nachricht. Claude mergt nie selbst.

## Branches
`main` ← Merge `develop` ← neue Features

- `main` ist immer installierbar und enthält nur veröffentlichte Versionen. Einziger Weg nach `main` ist der Release-PR von `develop` (prüft `pr-check.yml`).
- Neue Features und Fixes direkt auf `develop` committen.
- Nie `git push --force` auf `main` oder `develop`.
