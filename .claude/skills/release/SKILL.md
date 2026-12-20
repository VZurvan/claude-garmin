---
name: release
description: Version für einen PR bestimmen, CHANGELOG pflegen und nach dem Merge den Release-Tag vorbereiten
argument-hint: "[Version]"
disable-model-invocation: true
---
Bereite die Version vor. Gewünschte Version (optional): $ARGUMENTS

Regeln: `.claude/rules/commits.md` (SemVer-Tabelle, „Jeder PR hebt die Version selbst an“, „Freigabe“).

**Im Pull Request (vor dem Merge)**
1. Basis-Version aus `main` lesen (`git show origin/main:manifest.json`) und die Commits des Branches ansehen (`git log origin/main..HEAD --oneline`).
2. Ohne angegebene Version die Stufe nach der SemVer-Tabelle bestimmen und begründen. Nur `docs`/`test`/`build`/`ci`/`chore` → Version bleibt, Einträge unter „Unveröffentlicht“, fertig.
3. Version in `manifest.json` und `pyproject.toml` setzen (beide gleich). Im `CHANGELOG.md` einen Abschnitt `## [X.Y.Z] – JJJJ-MM-TT` unter „Unveröffentlicht“ anlegen und die Änderungen verständlich auf Deutsch eintragen; passende Punkte aus „Unveröffentlicht“ dorthin verschieben.
4. Prüfen: `python scripts/check_version.py --base origin/main --title "<PR-Titel>"`, `python -m py_compile garmin_mcp.py garmin_personal_api.py`, `python -m unittest discover -s tests -p "test_*guard*.py"`, `python -m pytest tests/test_personal_api.py`. Bei Fehlern abbrechen.
5. Änderungen zeigen und **mindestens drei Vorschläge für die Commit-Nachricht** machen. Erst nach dem OK der Person committen und pushen. Nie selbst mergen.

**Nach dem Merge (Release)**
6. Der Person den Tag vorschlagen und erst nach ihrem OK setzen:
   - Windows: `.\scripts\release.ps1 -Version X.Y.Z -Push` (auf aktuellem `main`)
   - Mac/Linux oder ohne Skript: `git checkout main && git pull && git tag -a vX.Y.Z -m "Release vX.Y.Z" && git push origin vX.Y.Z`
   - Ohne Terminal: auf GitHub *Releases → Draft a new release*, Tag `vX.Y.Z` auf `main` neu anlegen, veröffentlichen.
7. Der Tag startet `.github/workflows/release.yml`; sie baut `garmin.mcpb` und hängt es an das Release.
