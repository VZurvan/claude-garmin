"""Tools around activities: lists, load, zones, running dynamics, records, progress, gear."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from typing import Any

from ..app import mcp
from ..auth import _get_client
from ..helpers import (
    _bucket,
    _format_time,
    _full_login_only,
    _mps_to_pace,
    _parse_local,
    _put,
    _round,
    _safe,
    _today_iso,
)


# ---------------------------------------------------------------------------
# Internal: fetch recent activities (used by multiple tools)
# ---------------------------------------------------------------------------

def _normalize_activity(activity: dict[str, Any]) -> dict[str, Any] | None:
    """Convert a raw Garmin activity into a clean, sport-aware dict.

    Returns None only if the activity has no type key at all.
    Optional fields (elevation, training effect, power, ...) are only
    included when Garmin actually reports them.
    """
    type_key = (activity.get("activityType") or {}).get("typeKey")
    sport = _bucket(type_key)
    if not sport:
        return None

    duration_s = activity.get("duration") or 0
    distance_m = activity.get("distance") or 0
    hr_avg = activity.get("averageHR")
    hr_max = activity.get("maxHR")
    out: dict[str, Any] = {
        "activity_id": activity.get("activityId"),
        "name": activity.get("activityName"),
        "sport": sport,
        "type_key": type_key,
        "date": _parse_local(activity.get("startTimeLocal")),
        "duration_min": _round(duration_s / 60, 1),
        "distance_km": _round(distance_m / 1000, 2) if distance_m else None,
        "hr_avg": int(hr_avg) if isinstance(hr_avg, (int, float)) else None,
        "hr_max": int(hr_max) if isinstance(hr_max, (int, float)) else None,
    }

    # --- Elevation (all sports; Garmin activity list reports meters) ---
    _put(out, "elevation_gain_m", _round(activity.get("elevationGain"), 0))
    _put(out, "elevation_loss_m", _round(activity.get("elevationLoss"), 0))
    _put(out, "elevation_min_m", _round(activity.get("minElevation"), 0))
    _put(out, "elevation_max_m", _round(activity.get("maxElevation"), 0))

    # --- Training effect / load (all sports) ---
    _put(out, "te_aerobic", _round(activity.get("aerobicTrainingEffect"), 1))
    _put(out, "te_anaerobic", _round(activity.get("anaerobicTrainingEffect"), 1))
    _put(out, "training_load", _round(activity.get("activityTrainingLoad"), 0))

    if sport == "run":
        avg_speed_mps = activity.get("averageSpeed")
        if isinstance(avg_speed_mps, (int, float)) and avg_speed_mps > 0:
            pace_seconds_per_km = 1000.0 / avg_speed_mps
            minutes = int(pace_seconds_per_km // 60)
            seconds = int(pace_seconds_per_km % 60)
            out["pace_min_km"] = f"{minutes}:{seconds:02d}"
        cadence = (
            activity.get("averageRunningCadenceInStepsPerMinute")
            or activity.get("avgRunCadence")
        )
        if isinstance(cadence, (int, float)):
            out["cadence_spm"] = _round(cadence, 0)

        max_speed = activity.get("maxSpeed")
        if isinstance(max_speed, (int, float)) and max_speed > 0:
            out["best_pace_min_km"] = _mps_to_pace(max_speed)
        gap = activity.get("avgGradeAdjustedSpeed")
        if isinstance(gap, (int, float)) and gap > 0:
            out["gap_pace_min_km"] = _mps_to_pace(gap)

        _put(out, "avg_power_w", _round(activity.get("avgPower"), 0))
        _put(out, "max_power_w", _round(activity.get("maxPower"), 0))
        _put(out, "avg_respiration_brpm", _round(activity.get("avgRespirationRate"), 0))
        _put(out, "max_respiration_brpm", _round(activity.get("maxRespirationRate"), 0))
        _put(out, "temp_min_c", _round(activity.get("minTemperature"), 0))
        _put(out, "temp_max_c", _round(activity.get("maxTemperature"), 0))
        # Key names unverified – check raw JSON if these stay empty
        _put(out, "stamina_start_pct", _round(activity.get("beginPotentialStamina"), 0))
        _put(out, "stamina_end_pct", _round(activity.get("endPotentialStamina"), 0))

    if sport == "bike":
        avg_power = activity.get("avgPower") or activity.get("averagePower")
        if isinstance(avg_power, (int, float)):
            out["avg_power_w"] = int(avg_power)
        normalized_power = activity.get("normPower") or activity.get("normalizedPower")
        if isinstance(normalized_power, (int, float)):
            out["normalized_power_w"] = int(normalized_power)

    if sport == "swim":
        strokes = activity.get("totalNumberOfStrokes") or activity.get("strokes")
        if isinstance(strokes, (int, float)):
            out["total_strokes"] = int(strokes)
        stroke_distance = activity.get("avgStrokeDistance")
        if isinstance(stroke_distance, (int, float)):
            out["avg_stroke_distance_m"] = _round(stroke_distance, 2)

    return out


def _fetch_activities_between(
    client: Any, start: str, end: str | None = None
) -> list[dict[str, Any]]:
    """Fetch activities whose local start date lies in [start, end].

    Dates are YYYY-MM-DD; end=None means "up to now". Uses Garmin's
    server-side date search (garminconnect pages it in chunks of 20), so
    there is no cap on how far back we can go; the old single
    get_activities(0, 200) call silently stopped after 200 activities.

    The server-side window is padded by one day on each side and the
    exact bounds are applied on startTimeLocal, so time-zone or
    inclusive/exclusive quirks of the endpoint cannot drop activities.
    """
    query_start = (date.fromisoformat(start) - timedelta(days=1)).isoformat()
    query_end = (
        (date.fromisoformat(end) + timedelta(days=1)).isoformat() if end else None
    )
    raw = _safe(
        lambda: client.get_activities_by_date(query_start, query_end), default=[]
    ) or []
    activities: list[dict[str, Any]] = []
    for activity in raw:
        if not isinstance(activity, dict):
            continue
        # ISO strings sort lexicographically, so a string compare on YYYY-MM-DD works
        day = (activity.get("startTimeLocal") or "")[:10]
        if day < start or (end and day > end):
            continue
        normalized = _normalize_activity(activity)
        if normalized:
            activities.append(normalized)
    activities.sort(key=lambda a: a.get("date") or "", reverse=True)
    return activities


def _fetch_recent_activities(client: Any, days: int) -> list[dict[str, Any]]:
    """Fetch activities from the last `days` days (cutoff day inclusive)."""
    cutoff = (date.today() - timedelta(days=days)).isoformat()
    return _fetch_activities_between(client, cutoff)


# ---------------------------------------------------------------------------
# Tool 3: get_recent_load
# ---------------------------------------------------------------------------

@mcp.tool()
def get_recent_load(days: int = 28) -> dict[str, Any]:
    """Training load aggregated by sport over the last `days` days.

    For each of swim / bike / run / skitour / hike returns:
      - session count
      - total km
      - total minutes and hours
      - total elevation gain in meters (summed where Garmin reports it)
      - average heart rate across sessions that have HR data

    Default window is 28 days (roughly a training block). Use this for
    weekly/monthly volume questions, sport balance discussions, or to see
    if the user is over- or under-doing one discipline.
    """
    client = _get_client()
    activities = _fetch_recent_activities(client, days)

    buckets: dict[str, dict[str, Any]] = {
        sport: {
            "sessions": 0, "total_km": 0.0, "total_minutes": 0.0,
            "elevation_gain_m": 0.0, "hr_sum": 0.0, "hr_count": 0,
        }
        for sport in ("swim", "bike", "run", "skitour", "hike")
    }
    for activity in activities:
        bucket = buckets.get(activity["sport"])
        if not bucket:
            continue
        bucket["sessions"] += 1
        if activity.get("distance_km"):
            bucket["total_km"] += activity["distance_km"]
        if activity.get("duration_min"):
            bucket["total_minutes"] += activity["duration_min"]
        if activity.get("elevation_gain_m"):
            bucket["elevation_gain_m"] += activity["elevation_gain_m"]
        if activity.get("hr_avg"):
            bucket["hr_sum"] += activity["hr_avg"]
            bucket["hr_count"] += 1

    by_sport: dict[str, Any] = {}
    for sport, bucket in buckets.items():
        by_sport[sport] = {
            "sessions": bucket["sessions"],
            "total_km": _round(bucket["total_km"], 2),
            "total_minutes": _round(bucket["total_minutes"], 1),
            "total_hours": _round(bucket["total_minutes"] / 60, 2) if bucket["total_minutes"] else 0,
            "elevation_gain_m": _round(bucket["elevation_gain_m"], 0),
            "avg_hr": _round(bucket["hr_sum"] / bucket["hr_count"], 0) if bucket["hr_count"] else None,
        }

    return {"period_days": days, "by_sport": by_sport}


# ---------------------------------------------------------------------------
# Tool 4: get_activities
# ---------------------------------------------------------------------------

@mcp.tool()
def get_activities(
    days: int = 14, start_date: str = "", end_date: str = ""
) -> dict[str, Any]:
    """List activities of every sport with normalized details.

    Covers swim/bike/run, ski touring, hiking AND strength, yoga,
    mindfulness, HIIT, walk, etc.
    Each activity includes:
      - sport (swim/bike/run/skitour/hike/strength/mindfulness/hiit/walk/
        other), date,
        duration_min, distance_km (when applicable), hr_avg, hr_max
      - elevation_gain_m, elevation_loss_m, elevation_min_m,
        elevation_max_m, te_aerobic, te_anaerobic, training_load
        (all sports, when reported)
      - run: pace_min_km, cadence_spm, best_pace_min_km,
        gap_pace_min_km (grade-adjusted), avg_power_w, max_power_w,
        avg/max_respiration_brpm, temp_min_c/temp_max_c,
        stamina_start_pct/stamina_end_pct
      - bike: avg_power_w / normalized_power_w
      - swim: total_strokes / avg_stroke_distance_m
      - activity_id (use with get_running_dynamics, get_strength_session,
        get_swim_session, get_bike_session, get_mindfulness_session,
        or get_intervals_session for deep per-sport analysis)

    Default window is the last 14 days. For a specific period pass
    start_date and optionally end_date (YYYY-MM-DD, both inclusive),
    e.g. start_date="2026-12-01", end_date="2026-12-15"; `days` is then
    ignored. There is no limit on how far back you can go, but keep the
    window narrow (a week, a month or a season), since every activity
    adds output.

    Use this to discuss specific sessions, for weekly or monthly reviews,
    or to find an activity_id for further analysis.
    """
    if not start_date:
        if end_date:
            return {"error": "end_date needs a start_date (YYYY-MM-DD)"}
        client = _get_client()
        activities = _fetch_recent_activities(client, days)
        return {"period_days": days, "count": len(activities), "activities": activities}

    try:
        start = date.fromisoformat(start_date.strip()).isoformat()
        end = date.fromisoformat(end_date.strip()).isoformat() if end_date.strip() else None
    except ValueError:
        return {"error": "start_date and end_date must be YYYY-MM-DD"}
    if end and end < start:
        return {"error": "end_date must not be before start_date"}
    client = _get_client()
    activities = _fetch_activities_between(client, start, end)
    return {
        "start_date": start,
        "end_date": end or _today_iso(),
        "count": len(activities),
        "activities": activities,
    }


# ---------------------------------------------------------------------------
# Tool 5: get_running_dynamics
# ---------------------------------------------------------------------------

@mcp.tool()
def get_running_dynamics(activity_id: int) -> dict[str, Any]:
    """Running form metrics for a specific run (requires compatible sensor).

    Returns:
      - cadence_spm (steps per minute)
      - ground_contact_time_ms
      - vertical_oscillation_cm
      - vertical_ratio_pct
      - stride_length_m
      - run_time / walk_time (Garmin run/walk detection)

    These metrics need an HRM-Pro/HRM-Run strap, a foot pod, or a watch
    with onboard running dynamics. If the activity wasn't a run or no
    compatible sensor was paired, fields will be null.

    Pass an activity_id from get_activities(). If you pass a cycling or
    swimming ID, you'll get an error rather than misleading numbers.

    Use this to give technique feedback on a specific run.
    """
    client = _get_client()
    raw = _safe(lambda: client.get_activity(activity_id))
    if not isinstance(raw, dict):
        return {"activity_id": activity_id, "error": "activity not found or not accessible"}

    type_key = (raw.get("activityTypeDTO") or raw.get("activityType") or {}).get("typeKey")
    sport = _bucket(type_key)

    # Reject non-run activities: dynamics fields exist for some non-run sports
    # but have different semantics; returning them under "running dynamics"
    # would mislead the consumer.
    if sport != "run":
        return {
            "activity_id": activity_id,
            "sport": sport,
            "type_key": type_key,
            "error": (
                f"activity_id {activity_id} is not a run "
                f"(sport={sport}, type_key={type_key}). "
                "Running dynamics are only meaningful for run activities. "
                "Use get_activities() to find a run and pass its activity_id."
            ),
        }

    summary = raw.get("summaryDTO") or raw
    if isinstance(summary, dict):
        cadence = (
            summary.get("averageRunCadence")
            or summary.get("averageRunningCadenceInStepsPerMinute")
            or summary.get("avgRunCadence")
        )
        gct = summary.get("groundContactTime") or summary.get("avgGroundContactTime")
        vertical = summary.get("verticalOscillation") or summary.get("avgVerticalOscillation")
        # summaryDTO uses "strideLength"; the activity list uses "avgStrideLength"
        stride = (
            summary.get("strideLength")
            or summary.get("avgStrideLength")
            or summary.get("averageStrideLength")
        )
        vratio = summary.get("verticalRatio") or summary.get("avgVerticalRatio")
    else:
        cadence = gct = vertical = stride = vratio = None

    # Garmin reports stride length in cm in most endpoints — convert to meters.
    # If the raw value is suspiciously small (<5) we assume it's already meters.
    stride_m: float | None = None
    if isinstance(stride, (int, float)):
        stride_m = _round(stride / 100.0 if stride > 5 else stride, 2)

    vertical_oscillation_cm: float | None = None
    if isinstance(vertical, (int, float)):
        vertical_oscillation_cm = _round(vertical, 1)

    # Run/walk split (Garmin auto-detects running vs. walking segments)
    run_s: Any = None
    walk_s: Any = None
    split_sum = _safe(lambda: client.get_activity_split_summaries(activity_id)) or {}
    split_items = split_sum.get("splitSummaries") or [] if isinstance(split_sum, dict) else []
    for s in split_items:
        if not isinstance(s, dict):
            continue
        if s.get("splitType") == "RWD_RUN":
            run_s = s.get("duration")
        elif s.get("splitType") == "RWD_WALK":
            walk_s = s.get("duration")

    return {
        "activity_id": activity_id,
        "sport": sport,
        "type_key": type_key,
        "cadence_spm": _round(cadence, 0) if isinstance(cadence, (int, float)) else None,
        "ground_contact_time_ms": _round(gct, 0) if isinstance(gct, (int, float)) else None,
        "vertical_oscillation_cm": vertical_oscillation_cm,
        "vertical_ratio_pct": _round(vratio, 1) if isinstance(vratio, (int, float)) else None,
        "stride_length_m": stride_m,
        "run_time": _format_time(run_s),
        "walk_time": _format_time(walk_s),
    }


# ---------------------------------------------------------------------------
# Tool 8: get_personal_records
# ---------------------------------------------------------------------------

# Garmin uses numeric typeIds for personal records. The map below covers
# the most common multisport records; unknown typeIds are still returned
# with their raw typeLabelKey so nothing is hidden.
PR_TYPE_LABELS: dict[int, dict[str, str]] = {
    1:  {"sport": "run",     "label": "1K best time",            "unit": "seconds"},
    2:  {"sport": "run",     "label": "1 mile best time",        "unit": "seconds"},
    3:  {"sport": "run",     "label": "5K best time",            "unit": "seconds"},
    4:  {"sport": "run",     "label": "10K best time",           "unit": "seconds"},
    5:  {"sport": "run",     "label": "Half marathon best time", "unit": "seconds"},
    6:  {"sport": "run",     "label": "Marathon best time",      "unit": "seconds"},
    7:  {"sport": "run",     "label": "Longest run",             "unit": "meters"},
    8:  {"sport": "bike",    "label": "Longest ride",            "unit": "meters"},
    9:  {"sport": "bike",    "label": "Best 20-min power",       "unit": "watts"},
    10: {"sport": "bike",    "label": "Best 1-hour power",       "unit": "watts"},
    12: {"sport": "general", "label": "Most steps in a day",     "unit": "steps"},
    13: {"sport": "general", "label": "Most steps in a week",    "unit": "steps"},
}


def _format_pr_value(value: Any, unit: str) -> str | None:
    if not isinstance(value, (int, float)):
        return None
    if unit == "seconds":
        total = int(value)
        hours, remainder = divmod(total, 3600)
        minutes, secs = divmod(remainder, 60)
        return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes}:{secs:02d}"
    if unit == "meters":
        return f"{value / 1000:.2f} km"
    if unit == "watts":
        return f"{int(value)} W"
    if unit == "steps":
        return f"{int(value)} steps"
    return str(value)


@mcp.tool()
@_full_login_only
def get_personal_records() -> dict[str, Any]:
    """Personal records grouped by sport.

    Includes best times on standard running distances (1K/5K/10K/HM/marathon),
    longest distances, cycling power records, and general PRs tracked by
    Garmin (e.g. most steps in a day).

    Returns a structure like:
        {
          "count": 12,
          "by_sport": {
            "run":  [{"label": "5K best time", "value_formatted": "21:33", "date": ...}, ...],
            "bike": [...],
            "general": [...]
          }
        }

    Use this when discussing the user's all-time bests or contextualizing
    a recent performance against their personal history.
    """
    client = _get_client()
    raw = _safe(lambda: client.get_personal_records(), default=[])
    if not isinstance(raw, list):
        return {"by_sport": {}, "count": 0}

    grouped: dict[str, list[dict[str, Any]]] = {"run": [], "bike": [], "swim": [], "general": []}
    for record in raw:
        if not isinstance(record, dict):
            continue
        type_id = record.get("typeId")
        meta = PR_TYPE_LABELS.get(type_id) if isinstance(type_id, int) else None
        value = record.get("value")
        date_value = (
            record.get("prStartTimeGmtFormatted")
            or record.get("prStartTimeGmt")
            or record.get("prTypeLabelKey")
        )
        entry: dict[str, Any] = {
            "type_id": type_id,
            "label": meta["label"] if meta else (record.get("prTypeLabelKey") or f"type_{type_id}"),
            "value_raw": value,
            "value_formatted": (
                _format_pr_value(value, meta["unit"]) if meta else
                (str(value) if value is not None else None)
            ),
            "unit": meta["unit"] if meta else None,
            "date": _parse_local(date_value) if isinstance(date_value, str) else date_value,
            "activity_id": record.get("activityId"),
        }
        sport = meta["sport"] if meta else "general"
        grouped.setdefault(sport, []).append(entry)

    total = sum(len(records) for records in grouped.values())
    # Drop empty sport buckets so the output stays compact
    return {"count": total, "by_sport": {k: v for k, v in grouped.items() if v}}


# ---------------------------------------------------------------------------
# Tool 16: get_activity_zones
# ---------------------------------------------------------------------------

@mcp.tool()
def get_activity_zones(activity_id: int) -> dict[str, Any]:
    """Heart rate and power zone distribution for a specific activity.

    For each zone returns zone number, name, seconds and percentage of
    time spent. For cycling with a power meter also returns power zones.

    Pass an activity_id from get_activities(). Use this to verify that
    an easy run was truly easy (most time in Z1-Z2), that an interval
    session hit the right zones, or to analyze intensity distribution
    for any session.
    """
    client = _get_client()
    with ThreadPoolExecutor(max_workers=2) as ex:
        f_hr = ex.submit(_safe, lambda: client.get_activity_hr_in_timezones(activity_id))
        f_pw = ex.submit(_safe, lambda: client.get_activity_power_in_timezones(activity_id))
        hr_raw = f_hr.result()
        pw_raw = f_pw.result()

    def _parse_zones(raw: Any) -> list[dict[str, Any]] | None:
        if not raw:
            return None
        items = raw if isinstance(raw, list) else (raw.get("zones") or raw.get("timeInZones") or [])
        if not items:
            return None
        total_secs = sum(
            (z.get("secsInZone") or z.get("seconds") or z.get("timeInZone") or 0)
            for z in items if isinstance(z, dict)
        )
        zones = []
        for z in items:
            if not isinstance(z, dict):
                continue
            secs = z.get("secsInZone") or z.get("seconds") or z.get("timeInZone") or 0
            pct = _round(secs / total_secs * 100, 1) if total_secs else None
            zones.append({
                "zone": z.get("zoneNumber") or z.get("zone"),
                "name": z.get("zoneName") or z.get("name"),
                "seconds": int(secs),
                "percent": pct,
            })
        return zones or None

    hr_zones = _parse_zones(hr_raw)
    pw_zones = _parse_zones(pw_raw)

    if hr_zones is None and pw_zones is None:
        return {"activity_id": activity_id, "error": "no zone data available for this activity"}
    return {"activity_id": activity_id, "hr_zones": hr_zones, "power_zones": pw_zones}


# ---------------------------------------------------------------------------
# Tool 19: get_progress_summary
# ---------------------------------------------------------------------------

@mcp.tool()
def get_progress_summary(days: int = 90, metric: str = "distance") -> dict[str, Any]:
    """Historical training volume aggregated by sport type.

    `metric` options:
      - "distance"  → total km per sport
      - "duration"  → total time (hours and minutes) per sport

    Default window is 90 days (~one quarter). Use this for trend analysis:
    how has volume evolved across swim/bike/run, or to compare sport
    balance across periods.

    Note: computed from individual activity records (Garmin's aggregation
    endpoint is unreliable for some account types).
    """
    valid = {"distance", "duration"}
    if metric not in valid:
        return {"error": f"invalid metric '{metric}'; choose from {sorted(valid)}"}

    client = _get_client()
    activities = _fetch_recent_activities(client, days)

    buckets: dict[str, dict[str, Any]] = {}
    for act in activities:
        sport = act.get("sport") or "other"
        if sport not in buckets:
            buckets[sport] = {"sessions": 0, "distance_km": 0.0, "duration_min": 0.0}
        b = buckets[sport]
        b["sessions"] += 1
        if isinstance(act.get("distance_km"), (int, float)):
            b["distance_km"] += act["distance_km"]
        if isinstance(act.get("duration_min"), (int, float)):
            b["duration_min"] += act["duration_min"]

    entries: list[dict[str, Any]] = []
    for sport, b in sorted(buckets.items()):
        if metric == "distance":
            value = b["distance_km"]
            display = f"{value:.1f} km"
        else:
            total_min = b["duration_min"]
            h, m = divmod(int(total_min), 60)
            value = total_min
            display = f"{h}h {m:02d}m"
        entries.append({
            "sport": sport,
            "sessions": b["sessions"],
            "value_raw": _round(value, 2),
            "value_display": display,
        })

    end = _today_iso()
    start = (date.today() - timedelta(days=days)).isoformat()
    return {
        "period_days": days,
        "metric": metric,
        "start": start,
        "end": end,
        "total_activities": len(activities),
        "by_sport": entries,
    }


# ---------------------------------------------------------------------------
# Tool 20: get_gear
# ---------------------------------------------------------------------------

@mcp.tool()
@_full_login_only
def get_gear() -> dict[str, Any]:
    """Registered gear (shoes, bikes) with total usage statistics.

    For each item returns:
      - name, type (shoes / bike / etc.)
      - total_km and total_activities tracked by Garmin
      - status (active / retired) and date added

    Use this to check shoe mileage (typical replacement at 700–800 km),
    compare equipment usage, or identify which gear is paired with which
    activities.
    """
    client = _get_client()
    # The /gear-service/gear/filterGear endpoint returns HTTP 500
    # (IllegalArgumentException) for many account types — unusable.
    # Instead, call get_activity_gear() on each recent activity and
    # collect unique gear items from the responses.
    activities = _fetch_recent_activities(client, 90)
    seen: dict[str, dict[str, Any]] = {}
    for act in activities[:40]:
        act_id = act.get("activity_id")
        if not act_id:
            continue
        try:
            gear_raw = client.get_activity_gear(act_id)
        except Exception:
            continue
        items = gear_raw if isinstance(gear_raw, list) else (
            gear_raw.get("gear") or [] if isinstance(gear_raw, dict) else []
        )
        for g in items:
            if not isinstance(g, dict):
                continue
            uuid = g.get("gearPk") or g.get("gearUUID") or g.get("uuid")
            key = str(uuid) if uuid else (g.get("displayName") or g.get("customMakeModel") or "")
            if key and key not in seen:
                seen[key] = g

    gear_list: list[dict[str, Any]] = []
    for g in seen.values():
        uuid = g.get("gearPk") or g.get("gearUUID") or g.get("uuid")
        stats_raw = None
        if uuid:
            try:
                stats_raw = client.get_gear_stats(uuid)
            except Exception:
                pass
        total_m = None
        total_activities = None
        if isinstance(stats_raw, dict):
            total_m = stats_raw.get("totalDistance") or stats_raw.get("distance")
            total_activities = stats_raw.get("totalActivities") or stats_raw.get("activities")
        gear_list.append({
            "name": g.get("displayName") or g.get("customMakeModel") or g.get("name"),
            "type": g.get("gearTypeName") or g.get("gearType") or g.get("type"),
            "uuid": uuid,
            "total_km": _round(total_m / 1000, 1) if isinstance(total_m, (int, float)) else None,
            "total_activities": int(total_activities) if isinstance(total_activities, (int, float)) else None,
            "status": g.get("gearStatusName") or g.get("status"),
            "date_begin": g.get("dateBegin") or g.get("beginDate"),
        })

    return {
        "count": len(gear_list),
        "gear": gear_list,
        "source": "inferred from recent activities (last 90 days)",
    }
