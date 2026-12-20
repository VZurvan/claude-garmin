---
paths:
  - "garmin_mcp.py"
  - "src/**/*.py"
  - "tests/**/*.py"
---
# Regeln für den MCP-Server

## Wo was liegt
- Der Server ist das Paket `src/garmin_connect_mcp/`; `garmin_mcp.py` im Hauptordner startet es nur und bleibt so klein.
- Neue Tools kommen in das passende Themenmodul unter `tools/` (`health`, `activities`, `plans`, `sessions`); ein neues Modul dort auch in `tools/__init__.py` eintragen.
- Gemeinsame Helfer gehören nach `helpers.py`, Anmeldung nach `auth.py`, Prompts nach `prompts.py`.
- Helfer und Tools per Namen importieren (`from ..helpers import _safe`). Tests patchen deshalb im Modul, das den Namen nutzt (z. B. `auth._client`, `auth._login_with_recovery`).

## Aufbau eines Tools
- Tool-Namen und -Parameter nicht ändern ohne Rückfrage: Claude-Desktop-Nutzer verlassen sich darauf (sonst Breaking Change, siehe `commits.md`).
- Ein Tool = eine Funktion mit `@mcp.tool()`, Name `get_<bereich>` in `snake_case`, Rückgabe `dict[str, Any]`.
- Der Docstring ist die Beschreibung, die Claude sieht: erste Zeile = was es liefert, dann `Returns:` mit den Schlüsseln, zuletzt „Call this when …“. Englisch, wie die bestehenden Tools.
- Client immer über `_get_client()` holen, nie selbst einloggen.
- Jeden Garmin-Aufruf mit `_safe(lambda: …)` kapseln; mehrere unabhängige Aufrufe parallel über `ThreadPoolExecutor` wie in `get_recovery`.
- Ergebnisse knapp halten: nur Felder, die Claude braucht, Zahlen mit `_round`, leere Werte mit `_put` weglassen.
- Datum/Zeit über die vorhandenen Helfer (`_today_iso`, `_date_range_iso`, `_parse_local`), keine eigenen Formate.
- Sportarten nur über `_bucket(...)` zuordnen; neue `typeKey`s dort ergänzen.

## Lesbarkeit
- Bestehende Muster zuerst lesen und übernehmen. Kleine Hilfsfunktionen mit `_`-Präfix statt Copy-Paste (spätestens beim dritten Vorkommen extrahieren).
- Keine Magic Numbers: Standardwerte als Parameter-Default oder benannte Konstante.
- Kommentare erklären *warum*, nicht *was*.

## Fehler
- Fehlermeldungen an Nutzer sind freundlich und sagen, was zu tun ist (Vorbild: `_friendly_login_error`). Keine Stacktraces, keine Tokens in Ausgaben oder Logs.

## Nach jeder Änderung
- `python -m compileall -q garmin_mcp.py src` und `python -m pytest tests` müssen durchlaufen.
- Neues oder geändertes Tool → `docs/TOOLS.md` und, falls sinnvoll, `tests/smoke_tools.py` ergänzen.
