# Troubleshooting, updating, uninstalling (English)

[← Back to README](../README.md) · Häufige Probleme auf Deutsch: [SCHNELLSTART.md](SCHNELLSTART.md#hilfe-bei-problemen)

## Troubleshooting

**Claude doesn't show the "garmin" connector**
- Did you **fully restart** Claude Desktop? (also close it from the tray icon, or run `Get-Process claude | Stop-Process -Force`)
- Verify the config was written in the correct location. **Store version**:
  ```powershell
  Get-ChildItem "$env:LOCALAPPDATA\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\Claude\claude_desktop_config.json" | Get-Content
  ```
  **Classic version**:
  ```powershell
  Get-Content "$env:APPDATA\Claude\claude_desktop_config.json"
  ```
- Check the Claude logs (Store version):
  ```powershell
  Get-ChildItem "$env:LOCALAPPDATA\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\Claude\logs"
  ```
- **macOS:** quit Claude Desktop with **⌘Q** (closing the window is not enough). The config is at `~/Library/Application Support/Claude/claude_desktop_config.json`, the logs at `~/Library/Logs/Claude/` (look for `mcp-server-garmin.log`):
  ```bash
  cat ~/Library/Application\ Support/Claude/claude_desktop_config.json
  ls ~/Library/Logs/Claude/
  ```

**"Garmin login failed... cached tokens are missing or expired"**
- Tell Claude *"log me in to Garmin again"* — it opens the browser login page. (Terminal alternative: `python garmin_mcp.py login`.) Tokens expire every few months or if Garmin invalidates the session.

**Lots of `null` values in `get_recovery` / `get_training_load`**
- Advanced metrics (training readiness, HRV, training load, body battery) require compatible devices: Forerunner 255 / 265 / 955 / 965, Fenix 6 Pro+, Venu 2+, Epix, etc. Older devices don't compute them, so Garmin simply doesn't have the data — the connector returns `null` faithfully.

**`GarminConnectTooManyRequestsError` (429)**
- Garmin rate-limits. Wait 5-10 minutes before retrying. Tools fetch in parallel but moderately — this usually only happens during heavy testing.

**`pip install` fails on `curl_cffi`**
- Make sure you have Python 3.11+ (not 3.9 or earlier). `python --version` should say 3.11.x, 3.12.x, or 3.13.x.

---

## Updating

Download the [latest garmin.mcpb](https://github.com/VZurvan/garmin-connect-mcp/releases/latest/download/garmin.mcpb) and double-click it again. Login and settings are kept.

Manual setup: `git pull` (or extract the new zip), then `pip install -r requirements.txt --upgrade` in the activated `.venv`, and restart the client.

---

## Uninstall

**Extension:** Claude Desktop → **Settings → Extensions** → *Garmin Connect* → remove (Windows and macOS).

**Older script install (`install.bat` / `install.command`) or manual setup:** the uninstall scripts were removed in favour of the extension. Remove it by hand:
1. Fully quit Claude Desktop (Windows: also from the tray icon; macOS: **⌘Q**).
2. Delete the `"garmin"` entry under `mcpServers` in `claude_desktop_config.json` (paths in [INSTALLATION.md](INSTALLATION.md#3-connect-it-to-your-client)); keep the rest of the file.
3. Delete the project folder (with its `.venv` and `.env`).
4. If you installed the Claude Code command, delete `activities.md` in `~/.claude/commands/`.
5. Keep `~/.garminconnect` if you use the extension: it holds the Garmin login of both. Delete it only if you remove everything.
