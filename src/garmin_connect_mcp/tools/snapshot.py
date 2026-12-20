"""get_full_snapshot: several tools in one call."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable

from ..app import mcp
from ..auth import _API_KEY_LIMITS, _get_client, _is_api_key_client
from ..helpers import _today_iso
from .activities import (
    get_activities,
    get_personal_records,
    get_progress_summary,
    get_recent_load,
)
from .health import (
    get_endurance_score,
    get_fitness,
    get_lactate_threshold,
    get_recovery,
    get_stress_data,
    get_training_load,
)
from .plans import get_training_plans_list


# ---------------------------------------------------------------------------
# Tool 26: get_full_snapshot
# ---------------------------------------------------------------------------

@mcp.tool()
def get_full_snapshot(activity_days: int = 14, load_days: int = 28) -> dict[str, Any]:
    """ONE-CALL comprehensive Garmin data dump for holistic analysis.

    Fetches every important metric in parallel and returns a single
    object with the complete picture: recovery, fitness markers (incl.
    race predictions), training load, recent activities (every sport),
    volume by sport, stress, endurance score, lactate threshold,
    training plans, and personal records.

    Use this when the user asks for a complete analysis, a holistic
    overview, "everything you know about my training", or anything that
    would otherwise require calling 10+ tools. Saves round-trips and
    gives Claude the full context in one shot.

    Args:
      activity_days: window for recent_activities (default 14)
      load_days: window for recent_load by sport (default 28)

    Failures in individual sections do not break the snapshot — each
    section is returned with whatever data was retrievable, or null
    if the section failed entirely.
    """
    # Pre-warm the client so every parallel call reuses the same one
    # without racing on the lazy init.
    client = _get_client()

    # Note: get_hr_zones / get_power_zones / get_hill_score /
    # get_race_predictions / get_training_effect were referenced here
    # but never defined (NameError). Removed; race predictions are
    # already part of get_fitness().
    sections: dict[str, Callable[[], Any]] = {
        "recovery": lambda: get_recovery(),
        "fitness": lambda: get_fitness(),
        "training_load": lambda: get_training_load(),
        "recent_load": lambda: get_recent_load(load_days),
        "recent_activities": lambda: get_activities(activity_days),
        "stress": lambda: get_stress_data(7),
        "personal_records": lambda: get_personal_records(),
        "endurance_score": lambda: get_endurance_score(),
        "lactate_threshold": lambda: get_lactate_threshold(),
        "training_plans": lambda: get_training_plans_list(),
        "progress_summary": lambda: get_progress_summary(90, "distance"),
    }

    # Moderate parallelism to avoid Garmin rate limits (429).
    # Each underlying tool already parallelizes its own internal calls.
    results: dict[str, Any] = {}
    with ThreadPoolExecutor(max_workers=4) as ex:
        futures = {name: ex.submit(_safe_section, fn) for name, fn in sections.items()}
        for name, fut in futures.items():
            results[name] = fut.result()

    out: dict[str, Any] = {
        "snapshot_date": _today_iso(),
        "activity_window_days": activity_days,
        "load_window_days": load_days,
    }
    if _is_api_key_client(client):
        out["auth_mode"] = "api_key"
        out["limits"] = _API_KEY_LIMITS
    out.update(results)
    return out


def _safe_section(fn: Callable[[], Any]) -> Any:
    """Run a tool function, returning {'error': ...} on any failure.

    Used by get_full_snapshot so a single failing section doesn't
    poison the whole snapshot.
    """
    try:
        return fn()
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}"}
