"""
Garmin Connect MCP server for Claude Desktop: starter script.

The server code lives in the package `src/garmin_connect_mcp/`. This file only
puts `src/` on the import path and starts it, so existing setups keep
working unchanged:

    python garmin_mcp.py
        Normal mode. Speaks the MCP protocol over stdio. Spawned by
        Claude Desktop as a child process — do not run interactively.

    python garmin_mcp.py login
        One-time interactive login that authenticates against Garmin
        Connect and caches OAuth tokens in ~/.garminconnect/.
        Handles MFA via input prompt.

Beginners do not need the terminal at all: the `garmin_login` tool opens a
small login page in the browser (served on 127.0.0.1 only). Email, password
and MFA code are typed there, never into the chat, and the password is
never written to disk.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from garmin_connect_mcp.__main__ import main, mcp  # noqa: E402,F401

if __name__ == "__main__":
    main()
