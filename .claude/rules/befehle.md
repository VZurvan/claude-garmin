# Befehle

| Zweck | Befehl |
|---|---|
| Abhängigkeiten | `pip install -r requirements.txt` |
| Syntax-Check | `python -m py_compile garmin_mcp.py garmin_personal_api.py` |
| Unit-Tests (ohne Netz) | `python -m pytest tests` |
| Commit-Format auf `develop` | `python scripts/check_version.py --base origin/main --lint` |
| Versions-Check Release-PR | `python scripts/check_version.py --base origin/main --title "chore(release): vX.Y.Z" --commits` |
| Rauchtest gegen echtes Garmin-Konto | `python tests/smoke_tools.py [name]` (braucht Login, nur lokal, nie in CI erzwingen) |
| `.mcpb` bauen (Windows) | `.\scripts\build_mcpb.ps1` |
| Release vorbereiten | `.\scripts\release.ps1 -Version X.Y.Z [-Push]`, besser `/release` |
