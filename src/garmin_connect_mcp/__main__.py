"""Entry point: `python -m garmin_connect_mcp` runs the MCP server, `... login` signs in from a terminal."""
from __future__ import annotations

import sys

# Importing these modules registers all tools and prompts on `mcp`.
from . import login, prompts, tools  # noqa: F401
from .app import log, mcp
from .auth import _AUTH_ERROR_NAMES, _login_with_recovery, TOKEN_STORE


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def _interactive_login() -> None:
    """One-time interactive Garmin login.

    Run this from a real terminal BEFORE adding the server to Claude
    Desktop. Authenticates against Garmin Connect (handling MFA if
    enabled on your account) and saves OAuth tokens to ~/.garminconnect/.
    The MCP server will then reuse and auto-refresh those tokens.
    """
    print("Garmin Connect login...", file=sys.stderr)
    try:
        # Self-heals past a stale token cache: if the cached tokens are
        # rejected, the cache is cleared and a fresh SSO login is retried.
        # Without this, re-running `login` kept reading the same dead
        # cache and failing with a bogus 401 — the exact trap users hit.
        _login_with_recovery(allow_interactive_mfa=True)
    except Exception as e:
        # Catch by class name to avoid eager-importing garminconnect at the top
        cls_name = type(e).__name__
        if cls_name in _AUTH_ERROR_NAMES:
            print("", file=sys.stderr)
            print("ERROR: Garmin rejected your credentials (401 Unauthorized).", file=sys.stderr)
            print("       Check GARMIN_EMAIL in .env and re-run (you will be asked", file=sys.stderr)
            print("       for the password):  python garmin_mcp.py login", file=sys.stderr)
            sys.exit(1)
        # For anything else, give the original message but skip the stack trace
        print("", file=sys.stderr)
        print(f"ERROR ({cls_name}): {e}", file=sys.stderr)
        sys.exit(1)
    print(f"OK. Tokens saved in {TOKEN_STORE}", file=sys.stderr)
    print("You can now start the MCP server normally: python garmin_mcp.py", file=sys.stderr)


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] == "login":
        _interactive_login()
        return
    log.info("Starting Garmin MCP server (stdio)")
    mcp.run()


if __name__ == "__main__":
    main()
