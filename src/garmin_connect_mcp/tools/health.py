"""Tools for recovery, fitness and physiology: readiness, HRV, stress, load, thresholds."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from typing import Any

from ..app import mcp
from ..auth import _get_client
from ..helpers import (
    _date_range_iso,
    _full_login_only,
    _non_negative,
    _pace_str,
    _round,
    _safe,
    _today_iso,
)


# ---------------------------------------------------------------------------
# Tool 1: get_recovery
# ---------------------------------------------------------------------------

@mcp.tool()
def get_recovery() -> dict[str, Any]:
    """Current recovery state and how ready you are to train hard.

    Returns:
      - training_readiness: score 0-100, level, estimated recovery time
      - hrv: 7-day average, status, daily values
      - sleep: 7-day average hours and score
      - body_battery_today: charged/drained, end-of-day level
      - resting_heart_rate_bpm
      - training_status: productive / maintaining / recovery / detraining
                         / overreaching / unproductive

    Call this when deciding intensity for today, when the user asks how
    they're recovering, or before suggesting a hard workout.
    """
    client = _get_client()
    today = _today_iso()
    week_dates = _date_range_iso(7)

    with ThreadPoolExecutor(max_workers=8) as ex:
        f_readiness = ex.submit(_safe, lambda: client.get_training_readiness(today))
        f_status = ex.submit(_safe, lambda: client.get_training_status(today))
        f_hrv = {d: ex.submit(_safe, lambda dd=d: client.get_hrv_data(dd)) for d in week_dates}
        f_sleep = {d: ex.submit(_safe, lambda dd=d: client.get_sleep_data(dd)) for d in week_dates}
        f_bb = ex.submit(_safe, lambda: client.get_body_battery(week_dates[-1], today))
        f_rhr = ex.submit(_safe, lambda: client.get_resting_heart_rate(today))

        readiness_raw = f_readiness.result()
        status_raw = f_status.result()
        hrv_raw = {d: f.result() for d, f in f_hrv.items()}
        sleep_raw = {d: f.result() for d, f in f_sleep.items()}
        body_battery_raw = f_bb.result()
        rhr_raw = f_rhr.result()

    # --- Training readiness ---
    readiness: dict[str, Any] | None = None
    item: dict[str, Any] | None = None
    if isinstance(readiness_raw, list) and readiness_raw:
        item = readiness_raw[0] if isinstance(readiness_raw[0], dict) else None
    elif isinstance(readiness_raw, dict):
        item = readiness_raw
    if item:
        readiness = {
            "score": item.get("score"),
            "level": item.get("level"),
            "feedback_short": item.get("feedbackShort"),
            "feedback_long": item.get("feedbackLong"),
            "recovery_time_hours": item.get("recoveryTime"),
            "sleep_score": item.get("sleepScore"),
            "hrv_weekly_avg": item.get("hrvWeeklyAverage"),
        }

    # --- HRV: daily values and 7-day average ---
    hrv_daily: list[dict[str, Any]] = []
    for d in week_dates:
        raw = hrv_raw.get(d)
        if not isinstance(raw, dict):
            continue
        summary = raw.get("hrvSummary") or {}
        last_night = summary.get("lastNightAvg")
        if last_night is None and summary.get("weeklyAvg") is None:
            continue
        hrv_daily.append({
            "date": d,
            "last_night_avg_ms": last_night,
            "weekly_avg_ms": summary.get("weeklyAvg"),
            "status": summary.get("status"),
        })
    hrv_values = [h["last_night_avg_ms"] for h in hrv_daily if h["last_night_avg_ms"] is not None]
    hrv_7d_avg = _round(sum(hrv_values) / len(hrv_values), 1) if hrv_values else None
    hrv_status_latest = hrv_daily[0]["status"] if hrv_daily else None

    # --- Sleep: 7-day averages ---
    sleep_hour_values: list[float] = []
    sleep_score_values: list[float] = []
    for d in week_dates:
        raw = sleep_raw.get(d)
        if not isinstance(raw, dict):
            continue
        dto = raw.get("dailySleepDTO") or {}
        seconds = dto.get("sleepTimeSeconds")
        if isinstance(seconds, (int, float)) and seconds > 0:
            sleep_hour_values.append(seconds / 3600)
        scores = dto.get("sleepScores") or {}
        overall = scores.get("overall") if isinstance(scores, dict) else None
        score = overall.get("value") if isinstance(overall, dict) else None
        if isinstance(score, (int, float)):
            sleep_score_values.append(float(score))
    sleep_7d_avg_hours = (
        _round(sum(sleep_hour_values) / len(sleep_hour_values), 2) if sleep_hour_values else None
    )
    sleep_7d_avg_score = (
        _round(sum(sleep_score_values) / len(sleep_score_values), 1) if sleep_score_values else None
    )

    # --- Body battery (today) ---
    body_battery: dict[str, Any] | None = None
    if isinstance(body_battery_raw, list) and body_battery_raw:
        # Most recent day that has data (today's entry is often still empty).
        with_data = [
            d for d in body_battery_raw
            if isinstance(d, dict) and d.get("charged") is not None
        ]
        latest = with_data[-1] if with_data else (
            body_battery_raw[-1] if isinstance(body_battery_raw[-1], dict) else None
        )
        if latest:
            body_battery = {
                "date": latest.get("date") or latest.get("calendarDate"),
                "charged": latest.get("charged"),
                "drained": latest.get("drained"),
                "highest": latest.get("highestBatteryLevel") or latest.get("highest"),
                "lowest": latest.get("lowestBatteryLevel") or latest.get("lowest"),
                "end_of_day": latest.get("endOfDayBatteryLevel"),
            }

    # --- Resting heart rate ---
    rhr_bpm: int | None = None
    if isinstance(rhr_raw, dict):
        try:
            metrics_list = rhr_raw["allMetrics"]["metricsMap"]["WELLNESS_RESTING_HEART_RATE"]
            if isinstance(metrics_list, list) and metrics_list:
                value = metrics_list[0].get("value")
                if isinstance(value, (int, float)):
                    rhr_bpm = int(value)
        except (KeyError, TypeError, IndexError):
            pass

    # --- Training status ---
    training_status: dict[str, Any] | None = None
    if isinstance(status_raw, dict):
        try:
            most_recent = status_raw.get("mostRecentTrainingStatus") or {}
            latest_map = most_recent.get("latestTrainingStatusData") or {}
            if latest_map:
                first = next(iter(latest_map.values()))
                if isinstance(first, dict):
                    training_status = {
                        "status": first.get("trainingStatus"),
                        "feedback": first.get("trainingStatusFeedbackPhrase"),
                        "fitness_trend": first.get("fitnessTrend"),
                        "load_tunnel_min": first.get("loadTunnelMin"),
                        "load_tunnel_max": first.get("loadTunnelMax"),
                    }
        except Exception:
            pass

    return {
        "training_readiness": readiness,
        "hrv": {
            "weekly_avg_ms": hrv_7d_avg,
            "status_latest": hrv_status_latest,
            "daily": hrv_daily,
        },
        "sleep": {
            "weekly_avg_hours": sleep_7d_avg_hours,
            "weekly_avg_score": sleep_7d_avg_score,
        },
        "body_battery_today": body_battery,
        "resting_heart_rate_bpm": rhr_bpm,
        "training_status": training_status,
    }


# ---------------------------------------------------------------------------
# Tool 2: get_fitness
# ---------------------------------------------------------------------------

@mcp.tool()
def get_fitness() -> dict[str, Any]:
    """Current fitness markers: VO2max, cycling FTP, and race time predictions.

    Returns:
      - vo2_max_running, vo2_max_cycling (mL/kg/min)
      - cycling_ftp_w (functional threshold power in watts)
      - race_predictions for 5K / 10K / half marathon / marathon
        (each with both raw seconds and a formatted hh:mm:ss string)

    Call this when discussing performance level, race goals, or comparing
    progress over time.
    """
    client = _get_client()
    today = _today_iso()

    with ThreadPoolExecutor(max_workers=3) as ex:
        f_max = ex.submit(_safe, lambda: client.get_max_metrics(today))
        f_race = ex.submit(_safe, lambda: client.get_race_predictions())
        f_ftp = ex.submit(_safe, lambda: client.get_cycling_ftp())
        max_raw = f_max.result()
        race_raw = f_race.result()
        ftp_raw = f_ftp.result()

    vo2_run = None
    vo2_bike = None
    if isinstance(max_raw, list) and max_raw:
        first = max_raw[0] if isinstance(max_raw[0], dict) else {}
        generic = first.get("generic") or {}
        cycling = first.get("cycling") or {}
        if isinstance(generic, dict):
            vo2_run = _round(generic.get("vo2MaxPreciseValue") or generic.get("vo2MaxValue"), 1)
        if isinstance(cycling, dict):
            vo2_bike = _round(cycling.get("vo2MaxPreciseValue") or cycling.get("vo2MaxValue"), 1)

    def _format_time(seconds: Any) -> str | None:
        if not isinstance(seconds, (int, float)) or seconds <= 0:
            return None
        total = int(seconds)
        hours, remainder = divmod(total, 3600)
        minutes, secs = divmod(remainder, 60)
        return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes}:{secs:02d}"

    race: dict[str, Any] = {}
    race_item: dict[str, Any] | None = None
    if isinstance(race_raw, list) and race_raw:
        race_item = race_raw[-1] if isinstance(race_raw[-1], dict) else None
    elif isinstance(race_raw, dict):
        race_item = race_raw
    if race_item:
        for key_in, key_out in [
            ("time5K", "5k"),
            ("time10K", "10k"),
            ("timeHalfMarathon", "half_marathon"),
            ("timeMarathon", "marathon"),
        ]:
            seconds = race_item.get(key_in)
            if isinstance(seconds, (int, float)) and seconds > 0:
                race[key_out] = {"seconds": int(seconds), "time": _format_time(seconds)}

    ftp_watts: int | None = None
    if isinstance(ftp_raw, dict):
        ftp_watts = ftp_raw.get("functionalThresholdPower") or ftp_raw.get("ftp")
    elif isinstance(ftp_raw, (int, float)):
        ftp_watts = int(ftp_raw)

    return {
        "vo2_max_running": vo2_run,
        "vo2_max_cycling": vo2_bike,
        "cycling_ftp_w": ftp_watts,
        "race_predictions": race or None,
    }


# ---------------------------------------------------------------------------
# Tool 6: get_training_load
# ---------------------------------------------------------------------------

@mcp.tool()
@_full_login_only
def get_training_load() -> dict[str, Any]:
    """Training load metrics: acute load, chronic load, ratio, and focus breakdown.

    Returns:
      - acute_load: ~7-day training load (ATL)
      - chronic_load: ~28-day training load (CTL)
      - load_ratio: acute / chronic (a.k.a. ACWR)
          * 0.8 - 1.3: sweet spot
          * > 1.5:     overtraining risk
          * < 0.8:     detraining
      - acwr_status: Garmin's qualitative label for the ratio
      - load_focus: distribution across base / tempo / threshold / vo2 /
        anaerobic with target ranges from Garmin

    Use this when discussing periodization, intensity distribution
    (e.g. polarized vs. pyramidal), or to spot imbalances.
    """
    client = _get_client()
    today = _today_iso()
    status_raw = _safe(lambda: client.get_training_status(today))

    if not isinstance(status_raw, dict):
        return {
            "error": "training status not available "
                     "(needs ~7 days of activities on a compatible device)"
        }

    acute = chronic = ratio = None
    acwr_status = None
    load_focus: dict[str, Any] | None = None

    try:
        most_recent = status_raw.get("mostRecentTrainingStatus") or {}
        latest_map = most_recent.get("latestTrainingStatusData") or {}
        if latest_map:
            first = next(iter(latest_map.values()))
            if isinstance(first, dict):
                atl_dto = first.get("acuteTrainingLoadDTO") or {}
                if isinstance(atl_dto, dict):
                    acute = _round(atl_dto.get("dailyTrainingLoadAcute"), 1)
                    chronic = _round(atl_dto.get("dailyTrainingLoadChronic"), 1)
                    ratio = _round(atl_dto.get("dailyAcuteChronicWorkloadRatio"), 2)
                    acwr_status = atl_dto.get("acwrStatus")
    except Exception:
        pass

    try:
        balance = status_raw.get("mostRecentTrainingLoadBalance") or {}
        balance_map = balance.get("metricsTrainingLoadBalanceDTOMap") or {}
        if balance_map:
            first_balance = next(iter(balance_map.values()))
            if isinstance(first_balance, dict):
                load_focus = {
                    "monthly_load_aerobic_low": _round(first_balance.get("monthlyLoadAerobicLow"), 1),
                    "monthly_load_aerobic_high": _round(first_balance.get("monthlyLoadAerobicHigh"), 1),
                    "monthly_load_anaerobic": _round(first_balance.get("monthlyLoadAnaerobic"), 1),
                    "aerobic_low_target_min": _round(first_balance.get("monthlyLoadAerobicLowTargetMin"), 1),
                    "aerobic_low_target_max": _round(first_balance.get("monthlyLoadAerobicLowTargetMax"), 1),
                    "aerobic_high_target_min": _round(first_balance.get("monthlyLoadAerobicHighTargetMin"), 1),
                    "aerobic_high_target_max": _round(first_balance.get("monthlyLoadAerobicHighTargetMax"), 1),
                    "anaerobic_target_min": _round(first_balance.get("monthlyLoadAnaerobicTargetMin"), 1),
                    "anaerobic_target_max": _round(first_balance.get("monthlyLoadAnaerobicTargetMax"), 1),
                    "training_balance_feedback_phrase": first_balance.get("trainingBalanceFeedbackPhrase"),
                }
    except Exception:
        pass

    return {
        "acute_load": acute,
        "chronic_load": chronic,
        "load_ratio": ratio,
        "acwr_status": acwr_status,
        "load_focus": load_focus,
    }


# ---------------------------------------------------------------------------
# Tool 7: get_stress_data
# ---------------------------------------------------------------------------

@mcp.tool()
def get_stress_data(days: int = 7) -> dict[str, Any]:
    """Daily stress levels over the last `days` days.

    Garmin's all-day stress score is derived from HRV. Higher numbers
    mean more physiological stress (NOT necessarily psychological).

    Per-day fields:
      - stress_avg (0-100), max_stress
      - rest_minutes (0-25), low_minutes (26-50),
        medium_minutes (51-75), high_minutes (76-100)
      - activity_minutes (time spent exercising — excluded from stress)

    Plus `period_avg_stress` aggregated across the window.

    Use this to discuss life-load (work, illness, poor sleep) interacting
    with training, or to flag patterns of chronic high stress.
    """
    client = _get_client()
    dates = _date_range_iso(days)
    daily: list[dict[str, Any]] = []

    with ThreadPoolExecutor(max_workers=6) as ex:
        futures = {d: ex.submit(_safe, lambda dd=d: client.get_all_day_stress(dd)) for d in dates}
        for d in dates:
            raw = futures[d].result()
            if not isinstance(raw, dict):
                daily.append({"date": d, "stress_avg": None})
                continue
            daily.append({
                "date": d,
                # Garmin uses -1 / -2 for "no data".
                "stress_avg": _non_negative(raw.get("avgStressLevel") or raw.get("overallStressLevel")),
                "max_stress": raw.get("maxStressLevel"),
                "rest_minutes": _round((raw.get("restStressDuration") or 0) / 60, 1),
                "low_minutes": _round((raw.get("lowStressDuration") or 0) / 60, 1),
                "medium_minutes": _round((raw.get("mediumStressDuration") or 0) / 60, 1),
                "high_minutes": _round((raw.get("highStressDuration") or 0) / 60, 1),
                "activity_minutes": _round((raw.get("activityStressDuration") or 0) / 60, 1),
            })

    valid_days = [d for d in daily if isinstance(d.get("stress_avg"), (int, float))]
    period_avg = (
        _round(sum(d["stress_avg"] for d in valid_days) / len(valid_days), 1) if valid_days else None
    )

    return {
        "period_days": days,
        "period_avg_stress": period_avg,
        "daily": daily,
    }


# ---------------------------------------------------------------------------
# Tool 14: get_lactate_threshold
# ---------------------------------------------------------------------------

@mcp.tool()
@_full_login_only
def get_lactate_threshold() -> dict[str, Any]:
    """Lactate threshold: speed/power and heart rate at threshold intensity.

    Returns:
      - threshold_pace_min_km and threshold_hr_bpm (running)
      - threshold_power_w and power_to_weight (cycling, if available)
      - date of the last measurement

    The lactate threshold is the highest intensity at which lactate
    production and clearance balance. Use this to set accurate training
    zones, verify FTP/LTHR, and anchor tempo/threshold workout targets.
    Requires a compatible device with enough run/bike history.
    """
    client = _get_client()
    raw = _safe(lambda: client.get_lactate_threshold())
    if not isinstance(raw, dict):
        return {"error": "lactate threshold data not available"}

    shr = raw.get("speed_and_heart_rate") or {}
    power_data = raw.get("power") or {}

    pace: str | None = None
    speed_raw = shr.get("speed")
    if isinstance(speed_raw, (int, float)) and speed_raw > 0:
        pace = _pace_str(speed_raw)  # handles both m/s and sec/m automatically

    hr = shr.get("heartRate")
    hr_bpm = int(hr) if isinstance(hr, (int, float)) else None

    power_w = power_data.get("power") or power_data.get("functionalThresholdPower")
    p2w = power_data.get("powerToWeightRatio") or power_data.get("value")

    return {
        "date": shr.get("calendarDate"),
        "threshold_pace_min_km": pace,
        "threshold_speed_raw": _round(speed_raw, 4) if isinstance(speed_raw, (int, float)) else None,
        "threshold_hr_bpm": hr_bpm,
        "threshold_hr_cycling_bpm": shr.get("heartRateCycling"),
        "threshold_power_w": int(power_w) if isinstance(power_w, (int, float)) else None,
        "power_to_weight_w_kg": _round(p2w, 2) if isinstance(p2w, (int, float)) else None,
    }


# ---------------------------------------------------------------------------
# Tool 15: get_running_tolerance
# ---------------------------------------------------------------------------

@mcp.tool()
@_full_login_only
def get_running_tolerance(weeks: int = 4) -> dict[str, Any]:
    """Weekly running tolerance: accumulated load vs. what your body can handle.

    Garmin computes this from long-term running history. A high tolerance
    means you can absorb more km without injury risk; low tolerance flags
    overreach relative to your recent baseline.

    Returns per-week data for the last `weeks` weeks:
      - week_start, load, tolerance, status

    Use this to spot overtraining risk in runners, especially when
    mileage increases rapidly or after a layoff period.
    """
    end = date.today().isoformat()
    start = (date.today() - timedelta(weeks=weeks)).isoformat()
    client = _get_client()
    raw = _safe(lambda: client.get_running_tolerance(start, end, "weekly"), default=[]) or []

    entries: list[dict[str, Any]] = []
    for item in (raw if isinstance(raw, list) else []):
        if not isinstance(item, dict):
            continue
        entries.append({
            "week_start": item.get("startDate") or item.get("calendarDate") or item.get("date"),
            "load": _round(item.get("load") or item.get("runningLoad"), 1),
            "tolerance": _round(item.get("tolerance") or item.get("runningTolerance"), 1),
            "status": item.get("status") or item.get("runningToleranceStatus"),
        })

    return {"weeks": weeks, "data": entries}


# ---------------------------------------------------------------------------
# Tool 17: get_endurance_score
# ---------------------------------------------------------------------------

@mcp.tool()
@_full_login_only
def get_endurance_score() -> dict[str, Any]:
    """Endurance score: overall aerobic capacity for sustained efforts.

    Garmin's endurance score reflects long-duration aerobic performance,
    complementing VO2max (which is peak aerobic power). A high score
    means you can sustain effort over long durations efficiently.

    Returns today's overall score plus run/bike sub-scores and the
    qualifier label Garmin assigns. Requires a compatible device.
    Use alongside VO2max for long-course triathlon and ultra-distance
    capacity discussions.
    """
    client = _get_client()
    today = _today_iso()
    raw = _safe(lambda: client.get_endurance_score(today))

    if isinstance(raw, list) and raw:
        raw = raw[0] if isinstance(raw[0], dict) else None
    if not isinstance(raw, dict):
        return {"error": "endurance score not available (requires compatible device)"}

    return {
        "date": raw.get("calendarDate") or today,
        "score": raw.get("overallEnduranceScore") or raw.get("score") or raw.get("value"),
        "qualifier": raw.get("overallEnduranceQualifier") or raw.get("qualifier"),
        "run_score": raw.get("runEnduranceScore") or raw.get("runScore"),
        "bike_score": raw.get("bikeEnduranceScore") or raw.get("bikeScore"),
    }
