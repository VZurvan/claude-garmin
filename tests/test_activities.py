"""Offline unit tests for the activity list (get_activities with a date range).

No network: the Garmin client is a fake object.
Run with:  python -m pytest tests
"""
from __future__ import annotations

import os
import sys
from datetime import date, timedelta

import pytest

# The server package lives in src/garmin_connect_mcp/, one level above tests/.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from garmin_connect_mcp.tools import activities  # noqa: E402


def _act(activity_id: int, day: str, type_key: str = "running") -> dict:
    return {
        "activityId": activity_id,
        "activityName": f"Test {activity_id}",
        "activityType": {"typeKey": type_key},
        "startTimeLocal": f"{day} 08:00:00",
        "duration": 3600,
        "distance": 10000,
    }


class FakeClient:
    """Answers the date search with a fixed list and records the query."""

    def __init__(self, items: list[dict]):
        self.items = items
        self.queries: list[tuple[str, str | None]] = []

    def get_activities_by_date(self, startdate, enddate=None):
        self.queries.append((startdate, enddate))
        return list(self.items)


@pytest.fixture
def client(monkeypatch):
    fake = FakeClient([
        _act(1, "2026-11-30"),
        _act(2, "2026-12-01"),
        _act(3, "2026-12-10", "strength_training"),
        _act(4, "2026-12-15"),
        _act(5, "2026-12-16"),
    ])
    monkeypatch.setattr(activities, "_get_client", lambda: fake)
    return fake


def test_date_range_is_inclusive_and_padded(client):
    r = activities.get_activities(start_date="2026-12-01", end_date="2026-12-15")
    assert [a["activity_id"] for a in r["activities"]] == [4, 3, 2]
    assert (r["start_date"], r["end_date"], r["count"]) == ("2026-12-01", "2026-12-15", 3)
    # One day of padding on each side guards against time-zone quirks.
    assert client.queries == [("2026-11-30", "2026-12-16")]


def test_start_date_alone_runs_until_today(client):
    r = activities.get_activities(start_date="2026-12-15")
    assert [a["activity_id"] for a in r["activities"]] == [5, 4]
    assert r["end_date"] == date.today().isoformat()
    assert client.queries == [("2026-12-14", None)]


def test_days_still_works_without_dates(monkeypatch):
    today = date.today()
    fake = FakeClient([_act(1, (today - timedelta(days=3)).isoformat()),
                       _act(2, (today - timedelta(days=30)).isoformat())])
    monkeypatch.setattr(activities, "_get_client", lambda: fake)
    r = activities.get_activities(days=14)
    assert r["period_days"] == 14 and [a["activity_id"] for a in r["activities"]] == [1]


@pytest.mark.parametrize("kwargs", [
    {"end_date": "2026-12-15"},
    {"start_date": "15.12.2026"},
    {"start_date": "2026-12-15", "end_date": "2026-12-01"},
])
def test_invalid_dates_give_an_error_without_calling_garmin(client, kwargs):
    assert "error" in activities.get_activities(**kwargs)
    assert client.queries == []
