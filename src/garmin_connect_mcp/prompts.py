"""Ready-made prompts shown in Claude Desktop under "+" -> garmin."""
from __future__ import annotations

import os
from datetime import date, datetime

from .app import mcp


# ---------------------------------------------------------------------------
# Ready-made prompts (shown in Claude Desktop under "+" -> garmin)
# ---------------------------------------------------------------------------
#
# Beginners often don't know what to ask. These prompts are one-click
# starting points. GARMIN_LANGUAGE (e.g. "Deutsch", "English") sets the
# answer language; without it Claude answers in the user's language.

def _lang_line() -> str:
    lang = (os.environ.get("GARMIN_LANGUAGE") or "").strip()
    if lang:
        return f"Answer in {lang}."
    return "Answer in the language I normally use with you."


def _parse_user_date(text: str) -> date | None:
    text = (text or "").strip()
    for fmt in ("%d.%m.%Y", "%Y-%m-%d", "%d.%m.%y", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


@mcp.prompt(
    name="getting_started",
    title="Getting started / Erste Schritte",
    description="Check the Garmin connection and get a short overview of what you can ask.",
)
def prompt_getting_started() -> str:
    return (
        "I'm new to the Garmin connector. First call garmin_status. If I'm "
        "not logged in, call garmin_login and guide me through the browser "
        "login (never ask me for my password in the chat). Once connected, "
        "give me a 5-line overview of my current state (recovery, recent "
        "training, fitness) and list 5 example questions I could ask you "
        f"about my own data. Keep it short and beginner-friendly. {_lang_line()}"
    )


@mcp.prompt(
    name="recovery_today",
    title="Recovery today / Erholung heute",
    description="Should I train hard, easy or rest today? Based on HRV, sleep, Body Battery and load.",
)
def prompt_recovery_today() -> str:
    return (
        "Use get_recovery and get_training_load. Tell me in plain words how "
        "recovered I am today and whether I should train hard, easy or rest. "
        "Give one concrete session suggestion and explain the 2-3 numbers "
        f"that drove the decision. {_lang_line()}"
    )


@mcp.prompt(
    name="weekly_review",
    title="Weekly review / Wochenrückblick",
    description="Summary of the last 7 days: sessions, volume, load, and a tip for next week.",
)
def prompt_weekly_review() -> str:
    return (
        "Use get_activities(days=7), get_recent_load(days=28) and "
        "get_recovery. Give me a weekly review: a table of my sessions "
        "(date, sport, duration, distance, avg HR, training load), totals "
        "per sport, how this week compares to my 4-week average, and one "
        f"clear recommendation for next week. {_lang_line()}"
    )


@mcp.prompt(
    name="activities_since",
    title="Activities since date / Aktivitäten seit Datum",
    description="List all activities from a start date (e.g. 1.12.2025) until today.",
)
def prompt_activities_since(start_date: str) -> str:
    start = _parse_user_date(start_date)
    if start is None:
        return (
            f"I wanted my Garmin activities since '{start_date}', but that is "
            "not a valid date. Ask me for the date again (format DD.MM.YYYY). "
            f"{_lang_line()}"
        )
    days = (date.today() - start).days + 1
    if days < 1:
        return (
            f"I asked for activities since {start.isoformat()}, which is in "
            f"the future. Tell me that and ask for another date. {_lang_line()}"
        )
    return (
        f"Call get_activities(days={days}) and keep only activities on or "
        f"after {start.isoformat()}. Show them newest first in a table (date, "
        "sport, duration min, distance km, avg/max HR, pace or power, "
        "training load), omitting columns that are empty for all rows. Then "
        "summarize count, total time and distance per sport, total training "
        "load, and 2-3 notable points. Finally ask whether I want a deeper "
        f"analysis of a single activity. {_lang_line()}"
    )


@mcp.prompt(
    name="last_activity",
    title="Analyze last activity / Letzte Aktivität analysieren",
    description="Detailed analysis of your most recent workout.",
)
def prompt_last_activity() -> str:
    return (
        "Call get_activities(days=14) and take the most recent activity. "
        "Then call the matching deep-dive tool for its sport "
        "(get_running_dynamics, get_bike_session, get_swim_session, "
        "get_strength_session, get_mindfulness_session or "
        "get_intervals_session) and get_activity_zones. Explain how the "
        "session went, what was good, what to improve, and how it fits my "
        f"recent training. {_lang_line()}"
    )


@mcp.prompt(
    name="training_plan",
    title="Training plan / Trainingsplan",
    description="Build a week-by-week plan for a goal, based on your current fitness.",
)
def prompt_training_plan(goal: str, weeks: str = "8") -> str:
    return (
        f"My goal: {goal}. Time available: {weeks} weeks. Use "
        "get_full_snapshot to understand my current fitness, volume and "
        "recovery. Build a realistic week-by-week plan starting from my "
        "actual current volume (no big jumps), with sessions per day, "
        "intensity guidance (HR zones or pace from my data) and a deload "
        f"week where sensible. {_lang_line()}"
    )
