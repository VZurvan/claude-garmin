"""Garmin sign-in: token cache, sign-in modes, personal API key and the cached client."""
from __future__ import annotations

import os
from datetime import datetime
from typing import Any

from .app import log


# OAuth tokens live here. garminconnect manages their lifecycle:
# access tokens auto-refresh, full re-login is only needed if the refresh
# token expires or is revoked (typically every few months).
# normpath cleans up the mixed-slash output of expanduser on Windows
# (turns "C:\Users\me/.garminconnect" into "C:\Users\me\.garminconnect").
TOKEN_STORE = os.path.normpath(os.path.expanduser("~/.garminconnect"))

# Token files garminconnect may write inside TOKEN_STORE. Current
# garminconnect (0.3.x) uses a single garmin_tokens.json; the oauth*.json
# names are the layout of old garminconnect versions (before 0.3, built on
# garth), cleared defensively.
_TOKEN_CACHE_FILES = ("garmin_tokens.json", "oauth1_token.json", "oauth2_token.json")

# Exception class name garminconnect raises when Garmin rejects
# authentication. Matched by name to avoid eager-importing garminconnect
# at module top (keeps server startup light).
_AUTH_ERROR_NAMES = {"GarminConnectAuthenticationError"}

# Appended to every login-related error so Claude knows the next step.
_RELOGIN_HINT = (
    "To fix it, call the `garmin_login` tool: it opens a Garmin login page "
    "in the user's browser (no terminal needed). Terminal alternative: "
    "`python garmin_mcp.py login`."
)


def _token_cache_present() -> bool:
    """True if any cached Garmin token file exists in TOKEN_STORE."""
    return any(
        os.path.isfile(os.path.join(TOKEN_STORE, name))
        for name in _TOKEN_CACHE_FILES
    )


def _clear_token_cache() -> None:
    """Delete cached Garmin OAuth tokens so the next login re-authenticates.

    When the cached access token has expired and the refresh token is no
    longer valid, garminconnect's login() reuses the dead tokens and the
    first authenticated API call returns 401 — surfaced as a misleading
    "credentials rejected" auth error rather than a clean fall-back to a
    fresh SSO login. Clearing the cache forces that fresh login.
    """
    for name in _TOKEN_CACHE_FILES:
        path = os.path.join(TOKEN_STORE, name)
        try:
            if os.path.isfile(path):
                os.remove(path)
                log.info("Cleared stale Garmin token cache: %s", path)
        except OSError as e:
            log.warning("Could not remove token cache %s: %s", path, e)


# ---------------------------------------------------------------------------
# Optional second sign-in: Garmin's official personal API key
# ---------------------------------------------------------------------------
#
# GARMIN_AUTH picks how the server signs in:
#   auto    (default) use the normal Garmin login (tokens in ~/.garminconnect);
#           if that is missing or expired and GARMIN_API_KEY is set, fall
#           back to the personal API key.
#   login   only the normal Garmin login.
#   api_key only the personal API key (read-only subset of the data).
# The key comes from GARMIN_API_KEY (Claude Desktop extension setting, kept
# in the OS keychain, or the local .env file). It is never logged.

_AUTH_MODES = ("auto", "login", "api_key")

_API_KEY_LIMITS = (
    "Connected with the Garmin personal API key, which offers only part of "
    "Garmin Connect: activities, sleep, body battery, stress and resting "
    "heart rate. Not available: HRV, training readiness, training status, VO2max, "
    "race predictions, personal records, gear, endurance score, lactate "
    "threshold, goals, workouts, training calendar and training plans. "
    "For those, the user can sign in with garmin_login."
)


_SERVER_STARTED = datetime.now().isoformat(timespec="seconds")


def _auth_config() -> dict[str, Any]:
    """What the server sees of the sign-in settings (never the key itself)."""
    raw = (os.environ.get("GARMIN_AUTH") or "").strip()
    if raw.startswith("${"):
        seen = "(not set)"
    elif raw.lower() in _AUTH_MODES or not raw:
        seen = raw.lower() or "(empty)"
    else:
        seen = "(unrecognized value)"
    key_raw = (os.environ.get("GARMIN_API_KEY") or "").strip()
    return {
        "sign_in_method_setting": seen,
        "api_key_only_checkbox": (os.environ.get("GARMIN_API_KEY_ONLY") or "").strip().lower() == "true",
        "effective_mode": _auth_mode(),
        "api_key_configured": _personal_api_key() is not None,
        "api_key_placeholder": key_raw.startswith("${"),
        "server_started": _SERVER_STARTED,
    }


def _auth_mode() -> str:
    """GARMIN_AUTH (.env) wins; else the extension checkbox GARMIN_API_KEY_ONLY."""
    mode = (os.environ.get("GARMIN_AUTH") or "").strip().lower()
    if mode in _AUTH_MODES:
        return mode
    if (os.environ.get("GARMIN_API_KEY_ONLY") or "").strip().lower() in ("true", "1", "yes"):
        return "api_key"
    return "auto"


def _personal_api_key() -> str | None:
    """The personal API key from the environment, or None if not set.

    Claude Desktop passes an unfilled optional setting through as an empty
    string or as the literal placeholder, both of which mean "not set".
    """
    key = (os.environ.get("GARMIN_API_KEY") or "").strip()
    if not key or key.startswith("${"):
        return None
    return key


def _is_api_key_client(client: Any) -> bool:
    return getattr(client, "auth_mode", None) == "api_key"


def _build_api_key_client() -> Any:
    from .personal_api import PersonalApiClient  # lazy import

    key = _personal_api_key()
    if not key:
        raise RuntimeError(
            "GARMIN_AUTH is set to api_key, but no personal API key is "
            "configured. Add it in Claude Desktop → Settings → Extensions → "
            "Garmin Connect (field 'Garmin personal API key'), or set "
            "GARMIN_API_KEY in the .env file."
        )
    client = PersonalApiClient(key)
    try:
        client.check()  # exchange the key once so a bad key fails clearly
    except Exception as e:
        raise RuntimeError(f"Personal API key sign-in failed: {e}") from e
    return client

# Cached Garmin client. Built on first tool invocation, then reused.
_client: Any = None


def _build_client(allow_interactive_mfa: bool) -> Any:
    """Construct a Garmin client from env credentials.

    `allow_interactive_mfa=True` is only safe when running from a real
    terminal (the `login` subcommand). Under the MCP runtime, stdin is
    owned by the protocol — prompting would corrupt the JSON-RPC stream.
    """
    from garminconnect import Garmin  # lazy import

    email = os.environ.get("GARMIN_EMAIL")
    password = os.environ.get("GARMIN_PASSWORD")
    # The password is optional: once ~/.garminconnect holds valid tokens,
    # garminconnect logs in from them alone. It is only needed for a fresh
    # SSO login, which the interactive `login` subcommand can prompt for.
    if allow_interactive_mfa and (not email or not password) and not _token_cache_present():
        import getpass
        if not email:
            email = input("Garmin email: ").strip()
        if not password:
            password = getpass.getpass("Garmin password: ")
    if not password and not _token_cache_present():
        raise RuntimeError(
            "Not logged in to Garmin yet (no cached tokens). "
            + _RELOGIN_HINT
        )
    return Garmin(
        email=email or None,
        password=password or None,
        prompt_mfa=(lambda: input("MFA code: ")) if allow_interactive_mfa else None,
    )


def _login_with_recovery(allow_interactive_mfa: bool) -> Any:
    """Authenticate, self-healing past a stale token cache.

    Tries a normal login (which reuses cached tokens when present). If
    Garmin rejects the cached tokens with an auth error AND a cache
    exists, clears the cache and retries a single fresh login. Returns
    the authenticated client, or raises the underlying exception (real
    bad credentials, MFA-required, rate-limit, etc.) for the caller to
    format.
    """
    client = _build_client(allow_interactive_mfa=allow_interactive_mfa)
    try:
        client.login(TOKEN_STORE)
        return client
    except Exception as e:
        if type(e).__name__ not in _AUTH_ERROR_NAMES or not _token_cache_present():
            raise
        if not os.environ.get("GARMIN_PASSWORD") and not allow_interactive_mfa:
            # No password to fall back on: keep the cache (it may still be
            # recoverable) and tell the user how to re-login instead.
            raise RuntimeError(
                "The saved Garmin login has expired. " + _RELOGIN_HINT
            ) from e
        log.warning(
            "Cached Garmin tokens rejected (%s); clearing cache and "
            "retrying a fresh login",
            type(e).__name__,
        )
        _clear_token_cache()
        client = _build_client(allow_interactive_mfa=allow_interactive_mfa)
        client.login(TOKEN_STORE)  # fresh SSO; raises on real bad creds/MFA
        return client


def _get_client() -> Any:
    """Return an authenticated Garmin client, reusing cached tokens.

    Lazy: the first call imports `garminconnect` and authenticates;
    subsequent calls reuse the cached client.

    MFA is intentionally disabled here: if the cached tokens are missing
    or expired, the call fails fast with an actionable error pointing
    the user at `python garmin_mcp.py login`.
    """
    global _client
    if _client is not None:
        return _client

    mode = _auth_mode()
    if mode == "api_key":
        _client = _build_api_key_client()
        log.info("Garmin client: personal API key")
        return _client

    try:
        # Self-heals past a stale token cache (expired access token +
        # dead refresh token), which otherwise surfaces as a bogus 401.
        client = _login_with_recovery(allow_interactive_mfa=False)
    except Exception as e:
        if mode == "auto" and _personal_api_key():
            log.warning(
                "Normal Garmin login unavailable (%s); using the personal API key",
                type(e).__name__,
            )
            _client = _build_api_key_client()
            return _client
        # Distinguish bad credentials from expired/missing tokens by
        # inspecting the exception class name (avoids eager-importing
        # garminconnect just for the isinstance check).
        cls_name = type(e).__name__
        if isinstance(e, RuntimeError) and _RELOGIN_HINT in str(e):
            raise
        if cls_name in _AUTH_ERROR_NAMES:
            raise RuntimeError(
                "Garmin rejected the login (email/password wrong or the "
                f"saved login expired). {_RELOGIN_HINT} Original error: {e}"
            ) from e
        raise RuntimeError(
            "Garmin login failed - the saved login is missing or expired. "
            f"{_RELOGIN_HINT} Original error: {e}"
        ) from e
    _client = client
    log.info("Garmin client authenticated (token cache: %s)", TOKEN_STORE)
    return client
