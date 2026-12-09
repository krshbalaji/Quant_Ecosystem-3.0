from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pandas as pd
import pytest

from scripts import global_market_watch as watch


def _frame(stamps, prices):
    return pd.DataFrame({"Close": prices}, index=pd.DatetimeIndex(stamps))


def test_one_hour_move_accepts_ordered_consecutive_active_bars():
    now = datetime(2026, 12, 1, 12, 20, tzinfo=timezone.utc)
    stamps = [now - timedelta(hours=3), now - timedelta(hours=2)]
    result = watch._one_hour_move(_frame(stamps, [100, 102]), now, "crypto")
    assert result is not None
    assert result[0] == 102
    assert result[1] == pytest.approx(2.0)
    assert result[3] == "active"


def test_one_hour_move_rejects_unsorted_timestamps():
    now = datetime(2026, 12, 1, 12, 20, tzinfo=timezone.utc)
    stamps = [now - timedelta(hours=2), now - timedelta(hours=3)]
    assert watch._one_hour_move(_frame(stamps, [102, 100]), now, "crypto") is None


def test_one_hour_move_rejects_duplicate_timestamps():
    now = datetime(2026, 12, 1, 12, 20, tzinfo=timezone.utc)
    stamp = now - timedelta(hours=2)
    assert watch._one_hour_move(_frame([stamp, stamp], [100, 102]), now, "crypto") is None


def test_one_hour_move_rejects_crypto_gap():
    now = datetime(2026, 12, 1, 12, 20, tzinfo=timezone.utc)
    stamps = [now - timedelta(hours=5), now - timedelta(hours=2)]
    assert watch._one_hour_move(_frame(stamps, [100, 102]), now, "crypto") is None


def test_one_hour_move_classifies_closed_market_data():
    now = datetime(2026, 12, 1, 18, 20, tzinfo=timezone.utc)
    stamps = [now - timedelta(hours=5), now - timedelta(hours=4)]
    result = watch._one_hour_move(_frame(stamps, [100, 102]), now, "index")
    assert result is not None
    assert result[3] == "closed"


def test_one_hour_move_classifies_stale_market_data():
    now = datetime(2026, 12, 4, 18, 20, tzinfo=timezone.utc)
    stamps = [now - timedelta(hours=50), now - timedelta(hours=49)]
    result = watch._one_hour_move(_frame(stamps, [100, 102]), now, "index")
    assert result is not None
    assert result[3] == "stale"


def test_alert_signature_ignores_closed_or_stale_symbols():
    payload = {"items": [
        {"symbol": "A", "category": "index", "move_pct": 3.0, "fresh": True, "status": "active"},
        {"symbol": "B", "category": "index", "move_pct": 4.0, "fresh": False, "status": "closed"},
        {"symbol": "C", "category": "crypto", "move_pct": 8.0, "fresh": False, "status": "stale"},
    ]}
    signature = watch.alert_signature(payload, lambda _name, default: default)
    assert signature == {"feed": "available", "A": "up"}


def test_provider_unavailable_is_distinct_from_missing(monkeypatch):
    class BrokenYF:
        @staticmethod
        def download(**_kwargs):
            raise RuntimeError("provider down")

    monkeypatch.setattr(watch, "configured_markets", lambda: [{"symbol": "BTC-USD", "label": "Bitcoin", "category": "crypto"}])
    monkeypatch.setitem(__import__("sys").modules, "yfinance", BrokenYF)
    result = watch.fetch_world_watch()
    assert result["items"][0]["status"] == "provider_unavailable"
    assert result["feed_error"] == "provider_unavailable"



def test_one_hour_move_skips_sparse_nan_rows_from_batched_provider():
    now = datetime(2026, 12, 1, 12, 20, tzinfo=timezone.utc)
    stamps = [now - timedelta(hours=4), now - timedelta(hours=3),
              now - timedelta(hours=2), now - timedelta(hours=1)]
    frame = _frame(stamps, [100, float("nan"), 101, 102])
    result = watch._one_hour_move(frame, now, "crypto")
    assert result is not None
    assert result[0] == 102
    assert result[3] == "active"
