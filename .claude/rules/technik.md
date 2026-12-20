# Technik

- **Server:** Python 3.11+, [`mcp`](https://github.com/modelcontextprotocol/python-sdk) (FastMCP, stdio), [`garminconnect`](https://github.com/cyberjunky/python-garminconnect) ≥ 0.3, `curl_cffi`, `python-dotenv`.
- **Datenweg:** garminconnect bleibt der Weg zu Garmin. **Kein `garth`** (eingestellt, garminconnect ≥ 0.3 braucht es nicht).
- **Anmeldung:** lokale Browserseite (Tool `garmin_login`), Tokens in `~/.garminconnect`. Optional Garmins persönlicher API-Schlüssel (`src/garmin_connect_mcp/personal_api.py`, nur Lesen, Teil der Tools, siehe `docs/API-SCHLUESSEL.md`).
- **Verteilung:** nur das `.mcpb`-Paket (`manifest.json`); manuelle Einrichtung in `docs/INSTALLATION.md`. `scripts/` enthält nur Entwickler-Skripte.
- **Neue Abhängigkeiten** (`requirements.txt`, `pyproject.toml`, `manifest.json`) nur nach Rückfrage: sie landen im Paket jeder Nutzerin und jedes Nutzers.
