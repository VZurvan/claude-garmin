"""Small helpers shared by all tools: error handling, dates, rounding, sport buckets, formatting."""
from __future__ import annotations

import functools
from datetime import date, datetime, timedelta
from typing import Any, Callable

from .app import log
from .auth import _get_client, _is_api_key_client


# ---------------------------------------------------------------------------
# Error handling, dates and rounding
# ---------------------------------------------------------------------------

def _safe(fn: Callable[[], Any], default: Any = None) -> Any:
    """Run `fn` swallowing benign errors (missing data, partial endpoints).

    Garmin Connect commonly returns 404/500 for metrics that don't exist
    for a given day (e.g. HRV before a device has collected enough data).
    We treat these as missing values and return `default`.

    Auth/connection/rate-limit errors ARE fatal and bubble up — we detect
    them by class name to avoid an eager import of garminconnect.
    """
    try:
        return fn()
    except Exception as e:
        cls_name = type(e).__name__
        if cls_name in {
            "GarminConnectAuthenticationError",
            "GarminConnectConnectionError",
            "GarminConnectTooManyRequestsError",
            "PersonalApiAuthError",
            "PersonalApiRateLimitError",
        }:
            raise
        log.debug("safe-call swallowed (%s): %s", cls_name, e)
        return default


def _full_login_only(fn: Callable[..., dict[str, Any]]) -> Callable[..., dict[str, Any]]:
    """Mark a tool whose data Garmin's personal API key cannot provide.

    With the normal login the tool runs as usual. With the personal API key
    it returns a clear "not available" answer instead of empty data, so
    Claude does not mistake a missing metric for a real zero.
    """
    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> dict[str, Any]:
        if _is_api_key_client(_get_client()):
            return {
                "available": False,
                "auth_mode": "api_key",
                "reason": (
                    f"{fn.__name__} needs Garmin Connect data that the personal "
                    "API key does not provide."
                ),
                "next_step": (
                    "Tell the user this needs the normal Garmin login and offer "
                    "garmin_login. Do not guess the values."
                ),
            }
        return fn(*args, **kwargs)
    return wrapper


def _non_negative(value: Any) -> Any:
    """Garmin marks missing readings with negative numbers; treat them as None."""
    return None if isinstance(value, (int, float)) and value < 0 else value


def _today_iso() -> str:
    return date.today().isoformat()


def _date_range_iso(days: int) -> list[str]:
    """ISO dates for the last `days` days, most recent first."""
    return [(date.today() - timedelta(days=i)).isoformat() for i in range(days)]


def _round(value: Any, ndigits: int = 2) -> Any:
    if value is None:
        return None
    try:
        return round(float(value), ndigits)
    except (TypeError, ValueError):
        return None


def _put(out: dict[str, Any], key: str, value: Any) -> None:
    """Set `out[key]` only when value is not None (keeps output compact)."""
    if value is not None:
        out[key] = value


def _parse_local(ts: str | None) -> str | None:
    """Normalize Garmin's local timestamps (e.g. '2026-05-10 18:32:11') to ISO."""
    if not ts:
        return None
    try:
        return datetime.fromisoformat(ts.replace(" ", "T")).isoformat()
    except Exception:
        return ts


# ---------------------------------------------------------------------------
# Sport classification
# ---------------------------------------------------------------------------

SWIM_TYPES = {"lap_swimming", "open_water_swimming", "swimming"}
BIKE_TYPES = {
    "cycling",
    "indoor_cycling",
    "road_biking",
    "mountain_biking",
    "gravel_cycling",
    "virtual_ride",
    "e_bike_mountain",
    "e_bike_fitness",
}
RUN_TYPES = {"running", "treadmill_running", "trail_running", "track_running", "virtual_run"}
STRENGTH_TYPES = {"strength_training", "indoor_climbing", "bouldering"}
MINDFULNESS_TYPES = {"yoga", "pilates", "meditation", "breathwork", "mindfulness"}
HIIT_TYPES = {"hiit", "cardio", "indoor_cardio", "fitness_equipment"}
SKITOUR_TYPES = {
    "backcountry_skiing",
    "backcountry_skiing_snowboarding_ws",
    "backcountry_snowboarding",
    "splitboarding",
}
HIKE_TYPES = {"hiking", "mountaineering"}
WALK_TYPES = {"walking", "indoor_walking"}
OTHER_TYPES = {"other", "elliptical", "stair_climbing", "rowing", "indoor_rowing"}


def _bucket(type_key: str | None) -> str | None:
    """Map a Garmin activity typeKey to a coarse sport bucket.

    Returns one of: swim, bike, run, skitour, hike, strength, mindfulness,
    hiit, walk, other.
    Returns None only if the type_key is missing entirely.
    """
    if not type_key:
        return None
    if type_key in SWIM_TYPES:
        return "swim"
    if type_key in BIKE_TYPES:
        return "bike"
    if type_key in RUN_TYPES:
        return "run"
    if type_key in SKITOUR_TYPES:
        return "skitour"
    if type_key in HIKE_TYPES:
        return "hike"
    if type_key in STRENGTH_TYPES:
        return "strength"
    if type_key in MINDFULNESS_TYPES:
        return "mindfulness"
    if type_key in HIIT_TYPES:
        return "hiit"
    if type_key in WALK_TYPES:
        return "walk"
    return "other"


# ---------------------------------------------------------------------------
# Pace and time formatting
# ---------------------------------------------------------------------------

def _mps_to_pace(mps: float) -> str:
    """Convert m/s to a min:sec/km pace string."""
    secs = 1000.0 / mps
    return f"{int(secs // 60)}:{int(secs % 60):02d} /km"


def _pace_str(v: Any) -> str | None:
    """Convert a speed/pace value to a human-readable min:sec/km string.

    Garmin uses m/s in some endpoints (values 2–6) and sec/m in others
    (values 0.1–0.5). Detect by range and convert accordingly.
    """
    if not isinstance(v, (int, float)) or v <= 0:
        return None
    if v < 1.0:
        secs_per_km = v * 1000        # sec/m → sec/km
    else:
        secs_per_km = 1000.0 / v      # m/s → sec/km
    return f"{int(secs_per_km // 60)}:{int(secs_per_km % 60):02d} /km"


def _format_time(secs: Any) -> str | None:
    """Format seconds as M:SS or H:MM:SS."""
    if not isinstance(secs, (int, float)) or secs < 0:
        return None
    s = int(secs)
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    return f"{h}:{m:02d}:{sec:02d}" if h else f"{m}:{sec:02d}"
