"""Beginner-friendly browser login page plus the garmin_login and garmin_status tools."""
from __future__ import annotations

import html
import os
import secrets
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs
from typing import Any

from . import auth
from .app import log, mcp
from .auth import (
    _API_KEY_LIMITS,
    _auth_config,
    _AUTH_ERROR_NAMES,
    _auth_mode,
    _get_client,
    _is_api_key_client,
    _personal_api_key,
    TOKEN_STORE,
)
from .helpers import _safe


# ---------------------------------------------------------------------------
# Beginner-friendly login: a local browser page instead of a terminal
# ---------------------------------------------------------------------------
#
# `garmin_login` starts a tiny HTTP server bound to 127.0.0.1 on a random
# port and opens it in the default browser. The URL carries a random token,
# so other local pages cannot drive it. Credentials and the MFA code are
# typed into that page — they never pass through the chat — and the
# password is dropped from memory once Garmin accepts it. The server shuts
# itself down after a successful login or after _LOGIN_TIMEOUT_S.

_LOGIN_TIMEOUT_S = 600
_MFA_TIMEOUT_S = 300

_TEXTS = {
    "de": {
        "title": "Garmin-Anmeldung für Claude",
        "intro": "Melde dich mit deinem Garmin-Connect-Konto an. Das Passwort "
                 "wird nur an Garmin gesendet und nirgends gespeichert.",
        "email": "E-Mail",
        "password": "Passwort",
        "login": "Anmelden",
        "working": "Anmeldung läuft … bitte warten.",
        "mfa_intro": "Garmin hat dir einen Bestätigungscode geschickt "
                     "(E-Mail oder Authenticator-App). Gib ihn hier ein:",
        "mfa": "Code",
        "confirm": "Bestätigen",
        "ok": "Fertig! Du bist angemeldet. Du kannst dieses Fenster schließen "
              "und in Claude weiterchatten.",
        "error": "Das hat nicht geklappt:",
        "retry": "Nochmal versuchen",
        "expired": "Diese Anmeldeseite ist abgelaufen. Bitte Claude, dich "
                   "erneut bei Garmin anzumelden.",
    },
    "en": {
        "title": "Garmin login for Claude",
        "intro": "Sign in with your Garmin Connect account. The password is "
                 "only sent to Garmin and never stored.",
        "email": "Email",
        "password": "Password",
        "login": "Sign in",
        "working": "Signing in … please wait.",
        "mfa_intro": "Garmin sent you a verification code (email or "
                     "authenticator app). Enter it here:",
        "mfa": "Code",
        "confirm": "Confirm",
        "ok": "Done! You are signed in. You can close this window and "
              "continue chatting in Claude.",
        "error": "That did not work:",
        "retry": "Try again",
        "expired": "This login page has expired. Ask Claude to log you in "
                   "to Garmin again.",
    },
}


class _LoginSession:
    """State of one browser login attempt."""

    def __init__(self) -> None:
        self.token = secrets.token_urlsafe(16)
        self.state = "form"  # form | working | need_mfa | ok | error | expired
        self.message = ""
        self.email = os.environ.get("GARMIN_EMAIL", "")
        self.mfa_event = threading.Event()
        self.mfa_code: str | None = None
        self.server: ThreadingHTTPServer | None = None
        self.url = ""
        self.started = time.monotonic()

    def shutdown_later(self, delay: float) -> None:
        def _stop() -> None:
            time.sleep(delay)
            if self.server is not None:
                self.server.shutdown()
                self.server.server_close()
        threading.Thread(target=_stop, daemon=True).start()


_login_lock = threading.Lock()
_login_session: _LoginSession | None = None


def _friendly_login_error(e: Exception) -> str:
    name = type(e).__name__
    if name in _AUTH_ERROR_NAMES:
        return ("Garmin rejected the email/password (or the MFA code). "
                "Please check them and try again.")
    if name == "GarminConnectTooManyRequestsError":
        return ("Garmin is rate-limiting logins right now. Wait 10-15 "
                "minutes, then try again.")
    if name == "GarminConnectConnectionError":
        return f"Could not reach Garmin. Check your internet connection. ({e})"
    return f"{name}: {e}"


def _run_browser_login(sess: _LoginSession, email: str, password: str) -> None:
    """Perform the Garmin SSO login in a worker thread."""
    from garminconnect import Garmin  # lazy import

    def _prompt_mfa() -> str:
        sess.state = "need_mfa"
        if not sess.mfa_event.wait(_MFA_TIMEOUT_S):
            raise RuntimeError("No MFA code entered within 5 minutes.")
        sess.mfa_event.clear()
        sess.state = "working"
        return (sess.mfa_code or "").strip()

    try:
        client = Garmin(email=email, password=password, prompt_mfa=_prompt_mfa)
        password = ""
        # No tokenstore: force a fresh SSO login (old tokens may be dead).
        client.login()
        client.client.dump(TOKEN_STORE)
        os.environ["GARMIN_EMAIL"] = email
        auth._client = client
        sess.state = "ok"
        log.info("Browser login succeeded; tokens saved in %s", TOKEN_STORE)
        sess.shutdown_later(15)
    except Exception as e:  # noqa: BLE001 - shown to the user
        log.warning("Browser login failed: %s", type(e).__name__)
        sess.message = _friendly_login_error(e)
        sess.state = "error"


def _render_page(sess: _LoginSession, lang: str) -> str:
    t = _TEXTS[lang]
    esc = html.escape
    base = f"/{sess.token}"
    if sess.state in ("form", "error"):
        err = ""
        if sess.state == "error":
            err = f'<p class="err">{esc(t["error"])} {esc(sess.message)}</p>'
        body = f"""{err}<p>{esc(t["intro"])}</p>
<form method="post" action="{base}/login">
<label>{esc(t["email"])}<input name="email" type="email" required autocomplete="username" value="{esc(sess.email)}"></label>
<label>{esc(t["password"])}<input name="password" type="password" required autocomplete="current-password"></label>
<button>{esc(t["login" if sess.state == "form" else "retry"])}</button></form>"""
        refresh = ""
    elif sess.state == "need_mfa":
        body = f"""<p>{esc(t["mfa_intro"])}</p>
<form method="post" action="{base}/mfa">
<label>{esc(t["mfa"])}<input name="code" inputmode="numeric" autocomplete="one-time-code" required autofocus></label>
<button>{esc(t["confirm"])}</button></form>"""
        refresh = ""
    elif sess.state == "working":
        body = f'<p class="spin">{esc(t["working"])}</p>'
        refresh = f'<meta http-equiv="refresh" content="2;url={base}/">'
    elif sess.state == "ok":
        body = f'<p class="ok">✅ {esc(t["ok"])}</p>'
        refresh = ""
    else:
        body = f'<p class="err">{esc(t["expired"])}</p>'
        refresh = ""
    return f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">{refresh}
<title>{esc(t["title"])}</title><style>
body{{font-family:system-ui,sans-serif;background:#f4f5f7;margin:0;display:flex;justify-content:center;padding:48px 16px;color:#1d2330}}
main{{background:#fff;max-width:420px;width:100%;padding:28px 32px;border-radius:12px;box-shadow:0 2px 12px #0001}}
h1{{font-size:1.3rem;margin:0 0 12px}} label{{display:block;margin:14px 0 4px;font-weight:600}}
input{{display:block;width:100%;box-sizing:border-box;margin-top:6px;padding:10px;border:1px solid #c5cad3;border-radius:8px;font-size:1rem}}
button{{margin-top:20px;width:100%;padding:12px;border:0;border-radius:8px;background:#0b6bcb;color:#fff;font-size:1rem;cursor:pointer}}
.err{{color:#b42318}} .ok{{color:#067647;font-weight:600}}</style></head>
<body><main><h1>{esc(t["title"])}</h1>{body}</main></body></html>"""


def _make_handler(sess: _LoginSession) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args: Any) -> None:  # keep stderr quiet
            pass

        def _lang(self) -> str:
            accept = (self.headers.get("Accept-Language") or "").lower()
            return "de" if accept.startswith("de") else "en"

        def _authorized(self) -> str | None:
            prefix = f"/{sess.token}"
            if not self.path.startswith(prefix):
                self.send_error(404)
                return None
            if time.monotonic() - sess.started > _LOGIN_TIMEOUT_S and sess.state != "ok":
                sess.state = "expired"
            return self.path[len(prefix):] or "/"

        def _send_page(self) -> None:
            data = _render_page(sess, self._lang()).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _redirect(self) -> None:
            self.send_response(303)
            self.send_header("Location", f"/{sess.token}/")
            self.end_headers()

        def do_GET(self) -> None:  # noqa: N802
            if self._authorized() is not None:
                self._send_page()

        def do_POST(self) -> None:  # noqa: N802
            sub = self._authorized()
            if sub is None:
                return
            length = min(int(self.headers.get("Content-Length") or 0), 10_000)
            form = parse_qs(self.rfile.read(length).decode("utf-8", "replace"))
            field = lambda k: (form.get(k) or [""])[0]  # noqa: E731
            if sub == "/login" and sess.state in ("form", "error"):
                email, password = field("email").strip(), field("password")
                if email and password:
                    sess.email = email
                    sess.state = "working"
                    threading.Thread(
                        target=_run_browser_login, args=(sess, email, password),
                        daemon=True,
                    ).start()
                    time.sleep(1.5)  # most logins without MFA finish quickly
            elif sub == "/mfa" and sess.state == "need_mfa":
                sess.mfa_code = field("code")
                sess.state = "working"
                sess.mfa_event.set()
                time.sleep(1.5)
            self._redirect()

    return Handler


def _start_login_session() -> _LoginSession:
    global _login_session
    with _login_lock:
        old = _login_session
        if old is not None and old.server is not None and old.state != "ok":
            old.state = "expired"
            old.shutdown_later(0)
        sess = _LoginSession()
        server = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(sess))
        sess.server = server
        sess.url = f"http://127.0.0.1:{server.server_address[1]}/{sess.token}/"
        threading.Thread(target=server.serve_forever, daemon=True).start()
        _login_session = sess

        def _expire() -> None:
            time.sleep(_LOGIN_TIMEOUT_S)
            if sess.state != "ok":
                sess.state = "expired"
                sess.shutdown_later(0)
        threading.Thread(target=_expire, daemon=True).start()
        return sess


@mcp.tool()
def garmin_login() -> dict[str, Any]:
    """Log the user in to Garmin Connect via a login page in their browser.

    Call this when:
      - the user says they want to connect / log in / sign in to Garmin,
      - any Garmin tool fails with a login, token or authentication error,
      - `garmin_status` reports logged_in = false.

    It opens a local page (http://127.0.0.1/...) in the default browser
    where the user types email, password and — if enabled — the MFA code.
    NEVER ask the user to type their Garmin password or MFA code into the
    chat; always point them to the browser page instead.

    The tool returns immediately. Tell the user to finish the login in the
    browser window (or open the returned `login_url` themselves if no
    window appeared), then call `garmin_status` to confirm it worked.
    """
    sess = _start_login_session()
    opened = False
    try:
        opened = webbrowser.open(sess.url)
    except Exception as e:  # noqa: BLE001
        log.warning("Could not open browser: %s", e)
    return {
        "status": "login_page_opened" if opened else "open_this_link",
        "login_url": sess.url,
        "expires_in_minutes": _LOGIN_TIMEOUT_S // 60,
        "next_step": (
            "Ask the user to sign in on the browser page that just opened "
            "(if none opened, give them login_url to click). Afterwards call "
            "garmin_status to confirm. Do not ask for the password in chat."
        ),
    }


@mcp.tool()
def garmin_status(diagnose: bool = False) -> dict[str, Any]:
    """Check whether the Garmin connection works, and what to do if not.

    Use this first when the user is new, asks whether Garmin is connected,
    or after `garmin_login` to confirm the browser login finished. Returns
    `logged_in`, the account name when available, and a `next_step` hint.

    `diagnose=True` (only with the personal API key) probes the personal
    API endpoints and returns HTTP status and field names, no values. Use
    it only when the user or a developer asks to debug empty data.
    """
    sess = _login_session
    if sess is not None and sess.state in ("working", "need_mfa", "form"):
        return {
            "logged_in": False,
            "login_in_progress": True,
            "login_step": {
                "form": "waiting for the user to enter email and password",
                "working": "talking to Garmin",
                "need_mfa": "waiting for the user to enter the MFA code",
            }[sess.state],
            "login_url": sess.url,
            "next_step": "Ask the user to finish the login in the browser, "
                         "then call garmin_status again.",
        }
    try:
        client = _get_client()
        name = _safe(lambda: client.get_full_name())
    except Exception as e:  # noqa: BLE001
        auth._client = None
        out: dict[str, Any] = {
            "logged_in": False,
            "reason": str(e),
            "next_step": "Call garmin_login to open the browser login page.",
            "config": _auth_config(),
        }
        if sess is not None and sess.state == "error":
            out["last_login_error"] = sess.message
        if _auth_mode() == "api_key" or _personal_api_key():
            out["next_step"] = (
                "Call garmin_login to open the browser login page, or check the "
                "personal API key in Claude Desktop → Settings → Extensions → "
                "Garmin Connect (it may be wrong, deleted or expired)."
            )
        return out
    if _is_api_key_client(client) and diagnose:
        return {
            "logged_in": True,
            "auth_mode": "api_key",
            "config": _auth_config(),
            "probe": client.probe(),
            "methods": client.probe_methods(),
            "note": "Status codes and field names only, no values.",
        }
    if _is_api_key_client(client):
        return {
            "logged_in": True,
            "auth_mode": "api_key",
            "limits": _API_KEY_LIMITS,
            "config": _auth_config(),
            "next_step": (
                "Connected via the personal API key. Suggest a first question, "
                "e.g. 'Summarize my last 7 days of training' or 'How did I "
                "sleep this week?'. Mention once that some metrics need the "
                "normal Garmin login (garmin_login)."
            ),
        }
    return {
        "logged_in": True,
        "auth_mode": "login",
        "config": _auth_config(),
        "account_name": name,
        "token_cache": TOKEN_STORE,
        "next_step": (
            "Connected. Suggest a first question, e.g. 'How is my recovery "
            "today?', 'Summarize my last 7 days of training' or 'Show my "
            "activities since <date>'."
        ),
    }
