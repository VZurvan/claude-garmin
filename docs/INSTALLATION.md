# Installation (English)

[← Back to README](../README.md) · Kurzfassung auf Deutsch: [SCHNELLSTART.md](SCHNELLSTART.md)

## Easiest install: one-click extension (recommended for beginners)

Works on **Windows and macOS**. No terminal, no Python setup, no config files.

1. Install [Claude Desktop](https://claude.ai/download) and sign in.
2. Download **[`garmin.mcpb`](https://github.com/VZurvan/garmin-connect-mcp/releases/latest/download/garmin.mcpb)** (direct link to the latest release; all versions are on the [Releases](https://github.com/VZurvan/garmin-connect-mcp/releases) page).
3. **Double-click** `garmin.mcpb` (or drag it into Claude Desktop → *Settings → Extensions*) and click **Install**. The email and language fields are optional.
4. In a new chat, write: *"Connect me to Garmin"*. A login page opens in your browser — enter your Garmin email, password and (if you use it) the MFA code **there**, never in the chat. The password goes only to Garmin and is not stored.
5. Click **+ → garmin** in the chat box and pick a ready-made prompt, e.g. **Getting started**, **Recovery today** or **Weekly review**.

> The extension uses Claude Desktop's Python runtime (`uv`), which downloads Python and the dependencies on first start — the first start can take a minute. If Claude Desktop reports that `uv` is missing, install it once and restart Claude Desktop: on Windows `winget install astral-sh.uv`, on macOS `curl -LsSf https://astral.sh/uv/install.sh | sh` in Terminal (or `brew install uv`).

*For developers only:* `scripts/build_mcpb.ps1` is **not** an installer — it builds the `garmin.mcpb` file that is then uploaded to a GitHub release (needs Node.js; output: `dist\garmin.mcpb`).

---

## Manual install (Claude Code, ChatGPT desktop or when the extension does not start)

The `.mcpb` extension is the only installer. If you want to run the server yourself (for example for Claude Code or another MCP client), set it up by hand. You need Python 3.11+ (or [`uv`](https://docs.astral.sh/uv/)) and the project folder ([zip](https://github.com/VZurvan/garmin-connect-mcp/archive/refs/heads/main.zip) or `git clone`).

Use either the extension **or** the manual setup, not both, otherwise Claude shows two Garmin connectors.

### 1. Dependencies

Windows (PowerShell, inside the project folder):
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

macOS (Terminal, inside the project folder):
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

> Windows: if PowerShell blocks the activation, run once `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`.

### 2. Optional settings

Copy `.env.example` to `.env` only if you need it (email for the terminal login, personal API key, `GARMIN_AUTH`). The password is never required in the file: the login asks for it.

### 3. Connect it to your client

Add a `garmin` entry under `mcpServers` in `claude_desktop_config.json` (or the equivalent setting of your MCP client). Keep other servers that are already there.

- Windows: `%APPDATA%\Claude\claude_desktop_config.json` (Microsoft Store version: `%LOCALAPPDATA%\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\Claude\claude_desktop_config.json`)
- macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`

```json
{
  "mcpServers": {
    "garmin": {
      "command": "C:/path/to/garmin-connect-mcp/.venv/Scripts/python.exe",
      "args": ["C:/path/to/garmin-connect-mcp/garmin_mcp.py"]
    }
  }
}
```

On macOS the command is `/path/to/garmin-connect-mcp/.venv/bin/python`. Claude Code: `claude mcp add garmin -- /path/to/.venv/bin/python /path/to/garmin_mcp.py`.

### 4. Sign in and test

Restart the client fully (Windows: also from the tray icon; macOS: **⌘Q**) and write *"Connect me to Garmin"*: the local login page opens. Terminal alternative: `python garmin_mcp.py login`. Check the data without a client: `python tests/smoke_tools.py` (one tool: `python tests/smoke_tools.py recovery`). Many `null` values for HRV or training readiness are normal on older watches.

---

## Logging in again (tokens expired)

Garmin logins last for months, but eventually expire. You don't need the terminal for that any more: just tell Claude *"log me in to Garmin again"*. The `garmin_login` tool opens a local login page (served on `127.0.0.1` only, with a random one-time URL) and `garmin_status` confirms it worked. Terminal alternative: `python garmin_mcp.py login`.

---

## Optional: Garmin personal API key

As a second, optional sign-in the server accepts Garmin's official personal API key (Garmin Connect web → Settings → Personal API Key). Put it into the extension setting *Garmin personal API key* (stored in the OS keychain) or into `.env` as `GARMIN_API_KEY=...`. With the default `GARMIN_AUTH=auto` the normal login is used when present and the key only fills in when that login is missing or expired; the checkbox *Use only the personal API key* (or `GARMIN_AUTH=api_key` in `.env`) uses only the key, `GARMIN_AUTH=login` never uses it.

The key is read-only and covers only activities, sleep, body battery, stress and resting heart rate (no HRV: Garmin answers without data). Tools that need more (training status, records, gear, plans, ...) answer with `available: false` instead of empty data. Details in German: [API-SCHLUESSEL.md](API-SCHLUESSEL.md).

---

## Lifecycle — it does NOT run 24/7

The connector is **not a Windows service**, **doesn't start at boot**, **doesn't stay resident**:

- Claude Desktop spawns it as a **child process** only when the app is open
- While idle (no tool calls), footprint is ~10 MB RAM, 0% CPU — heavy imports (`garminconnect`, `curl_cffi`) are lazy and only load on the first tool call
- When you close Claude Desktop, the server process exits automatically
- No network ports opened: it speaks stdio with Claude Desktop only

In short: if you don't open Claude Desktop, nothing is running.
