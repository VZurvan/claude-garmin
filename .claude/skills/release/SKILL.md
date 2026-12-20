---
name: release
description: Version aus den Commits auf develop bestimmen, CHANGELOG pflegen und den Release-PR develop → main vorbereiten
argument-hint: "[Version]"
disable-model-invocation: true
---
Bereite ein Release vor. Gewünschte Version (optional): $ARGUMENTS

Regeln: `.claude/rules/commits.md` (SemVer-Tabelle, „Auf develop“, „Release“, „Freigabe“). Fluss: `main` ← Merge `develop` ← neue Features.

1. `git fetch origin` und die Commits seit dem letzten Release lesen: `git log origin/main..origin/develop --oneline`. Basis-Version: `git show origin/main:manifest.json`.
2. `python scripts/check_version.py --base origin/main --lint` (auf `develop`) zeigt die höchste Stufe. Ohne angegebene Version die neue Version danach bestimmen und begründen. Nur `docs`/`test`/`build`/`ci`/`chore` → sagen, dass kein Release nötig ist, und aufhören.
3. Auf `develop`: Version in `manifest.json` und `pyproject.toml` setzen (beide gleich), im `CHANGELOG.md` „Unveröffentlicht“ in `## [X.Y.Z] – JJJJ-MM-TT` umbenennen, fehlende Punkte aus den Commits ergänzen (verständlich, Deutsch), darüber einen leeren Block „Unveröffentlicht“.
4. Prüfen: `python scripts/check_version.py --base origin/main --title "chore(release): vX.Y.Z" --commits`, `python -m py_compile garmin_mcp.py garmin_personal_api.py`, `python -m pytest tests`. Bei Fehlern abbrechen.
5. Änderungen zeigen und **mindestens drei Vorschläge für die Commit-Nachricht** machen (z. B. `chore(release): vX.Y.Z`). Erst nach dem OK der Person committen und `develop` pushen.
6. Nach dem nächsten OK den PR `develop` → `main` mit Titel `chore(release): vX.Y.Z` öffnen. Die Person führt ihn mit **Create a merge commit** zusammen (kein Squash). Nie selbst mergen.
7. Nach dem Merge setzt `.github/workflows/release.yml` den Tag `vX.Y.Z` selbst, baut `garmin.mcpb` und veröffentlicht das Release. Den Lauf im Tab *Actions* beobachten und das Ergebnis melden.

**Notfall ohne Workflow** (nur nach OK): Tag von Hand, Windows `.\scripts\release.ps1 -Version X.Y.Z -Push` auf aktuellem `main`, Mac `git tag -a vX.Y.Z -m "Release vX.Y.Z" && git push origin vX.Y.Z`, ohne Terminal auf GitHub *Releases → Draft a new release*.
