from __future__ import annotations

import json
import sys
from datetime import datetime, timezone

import pytest

from scripts import btc_gow_alert as btc


def _kline(open_time: int, duration: int, close: float = 100.0):
    return [open_time, str(close), str(close + 2), str(close - 2), str(close + 1),
            "1.0", open_time + duration - 1, "10", 1, "1", "10", "0"]


@pytest.mark.parametrize("interval,duration", [("1h", 3_600_000), ("4h", 14_400_000)])
def test_binance_candles_accept_two_ordered_closed_consecutive_bars(monkeypatch, interval, duration):
    now = 100 * duration
    rows = [_kline(now - 3 * duration, duration), _kline(now - 2 * duration, duration),
            _kline(now - duration, duration)]
    monkeypatch.setattr(btc.time, "time", lambda: now / 1000)
    monkeypatch.setattr(btc, "_binance_get", lambda *_args, **_kwargs: rows)
    result = btc._latest_closed_candles(interval)
    assert len(result) == 2
    assert result[-1]["close"] == 101.0


def test_binance_candles_reject_unsorted_rows(monkeypatch):
    duration = 3_600_000
    now = 100 * duration
    rows = [_kline(now - duration, duration), _kline(now - 3 * duration, duration)]
    monkeypatch.setattr(btc.time, "time", lambda: now / 1000)
    monkeypatch.setattr(btc, "_binance_get", lambda *_args, **_kwargs: rows)
    with pytest.raises(btc.MarketDataError, match="strictly ordered"):
        btc._latest_closed_candles("1h")


def test_binance_candles_reject_discontinuity(monkeypatch):
    duration = 3_600_000
    now = 100 * duration
    rows = [_kline(now - 4 * duration, duration), _kline(now - 2 * duration, duration)]
    monkeypatch.setattr(btc.time, "time", lambda: now / 1000)
    monkeypatch.setattr(btc, "_binance_get", lambda *_args, **_kwargs: rows)
    with pytest.raises(btc.MarketDataError, match="discontinuous"):
        btc._latest_closed_candles("1h")


def test_binance_candles_reject_invalid_row_shape(monkeypatch):
    monkeypatch.setattr(btc, "_binance_get", lambda *_args, **_kwargs: [[1, 2, 3]])
    with pytest.raises(btc.MarketDataError, match="row shape"):
        btc._latest_closed_candles("1h")


def test_binance_candles_reject_non_finite_prices(monkeypatch):
    duration = 3_600_000
    now = 100 * duration
    rows = [_kline(now - 2 * duration, duration), _kline(now - duration, duration, float("nan"))]
    monkeypatch.setattr(btc.time, "time", lambda: now / 1000)
    monkeypatch.setattr(btc, "_binance_get", lambda *_args, **_kwargs: rows)
    with pytest.raises(btc.MarketDataError, match="non-positive or non-finite"):
        btc._latest_closed_candles("1h")


def test_binance_ticker_requires_finite_positive_price(monkeypatch):
    monkeypatch.setattr(btc, "_binance_get", lambda *_args, **_kwargs: {"price": "nan"})
    with pytest.raises(btc.MarketDataError, match="finite and positive"):
        btc.fetch_snapshot()


def test_coinswitch_depth_validates_all_levels(monkeypatch):
    now_ms = 1_800_000_000_000
    monkeypatch.setattr(btc.time, "time", lambda: now_ms / 1000)
    payload = {
        "bids": [["100", "2"], ["99", "nan"]],
        "asks": [["101", "1"]],
        "timestamp": now_ms,
    }
    with pytest.raises(btc.MarketDataError, match="non-positive or non-finite"):
        btc._normalize_depth(payload, required=True)


def test_coinswitch_depth_rejects_stale_book(monkeypatch):
    now_ms = 1_800_000_000_000
    monkeypatch.setattr(btc.time, "time", lambda: now_ms / 1000)
    payload = {"bids": [["100", "2"]], "asks": [["101", "1"]], "timestamp": now_ms - 180_000}
    with pytest.raises(btc.MarketDataError, match="stale"):
        btc._normalize_depth(payload, required=True)


def test_state_rejects_non_object_json(tmp_path, monkeypatch):
    path = tmp_path / "state.json"
    path.write_text(json.dumps([]), encoding="utf-8")
    monkeypatch.setattr(btc, "STATE_PATH", path)
    with pytest.raises(btc.MarketDataError, match="JSON object"):
        btc._load_state()


def test_state_rejects_non_finite_values(tmp_path, monkeypatch):
    path = tmp_path / "state.json"
    path.write_text('{"last_observed_price": NaN}', encoding="utf-8")
    monkeypatch.setattr(btc, "STATE_PATH", path)
    with pytest.raises(btc.MarketDataError, match="non-standard JSON"):
        btc._load_state()


def test_state_save_uses_valid_json_and_round_trips(tmp_path, monkeypatch):
    path = tmp_path / "nested" / "state.json"
    monkeypatch.setattr(btc, "STATE_PATH", path)
    expected = {"schema_version": 1, "last_observed_price": 123.5, "world_alert_signature": {"feed": "available"}}
    btc._save_state(expected)
    assert btc._load_state() == expected
    assert not list(path.parent.glob("*.tmp"))


def test_dry_run_does_not_require_telegram_credentials(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(btc, "STATE_PATH", tmp_path / "state.json")
    monkeypatch.setattr(btc, "LOG_PATH", tmp_path / "gow.log")
    monkeypatch.setattr(sys, "argv", ["btc_gow_alert.py", "--dry-run"])

    class NoTelegram:
        def enabled(self):
            return False

        def send(self, _message):
            raise AssertionError("dry-run must not send Telegram messages")

    monkeypatch.setattr(btc, "TelegramAlertSender", NoTelegram)
    monkeypatch.setattr(btc, "fetch_snapshot", lambda: {"global_price_usd": 100.0})
    monkeypatch.setattr(btc, "classify", lambda _snapshot: {"price_zone": "between_levels"})
    monkeypatch.setattr(btc, "fetch_world_watch", lambda: {"items": [], "configured_count": 0})
    monkeypatch.setattr(btc, "alert_signature", lambda *_args: {"feed": "unavailable"})
    monkeypatch.setattr(btc, "format_message", lambda *_args, **_kwargs: "dry-run report")
    assert btc.main() == 0
    assert "dry-run report" in capsys.readouterr().out
    assert not (tmp_path / "state.json").exists()



def test_coin_switch_premium_requires_synchronized_snapshots(monkeypatch):
    now_ms = 1_800_000_000_000
    monkeypatch.setattr(btc, "_binance_get", lambda *_args, **_kwargs: {"price": "100000"})
    candles = [{"close": 100000.0, "close_time": float(now_ms - 1000)},
               {"close": 101000.0, "close_time": float(now_ms - 500)}]
    monkeypatch.setattr(btc, "_latest_closed_candles", lambda *_args, **_kwargs: candles)
    monkeypatch.setattr(btc, "_coin_switch_depths", lambda: {
        "BTC/INR": {"bid": 8_000_000.0, "ask": 8_010_000.0, "mid": 8_005_000.0,
                    "spread_pct": 0.1, "timestamp_ms": float(now_ms)},
        "USDT/INR": {"bid": 83.0, "ask": 84.0, "mid": 83.5,
                     "spread_pct": 1.0, "timestamp_ms": float(now_ms - 120_000)},
    })
    snapshot = btc.fetch_snapshot()
    assert snapshot["premium_pct"] is None
    assert "not synchronized" in snapshot["venue_error"]


def test_scan_lock_prevents_overlapping_runs(tmp_path, monkeypatch):
    state_path = tmp_path / "state.json"
    monkeypatch.setattr(btc, "STATE_PATH", state_path)
    monkeypatch.setattr(btc, "LOG_PATH", tmp_path / "gow.log")
    monkeypatch.setattr(btc, "_configure_logging", lambda: None)
    monkeypatch.setattr(sys, "argv", ["btc_gow_alert.py", "--dry-run"])
    lock = btc.FileLock(str(state_path) + ".lock")
    with lock:
        assert btc.main() == 2



def test_scan_stops_and_preserves_malformed_state(tmp_path, monkeypatch):
    state_path = tmp_path / "state.json"
    state_path.write_text("{broken", encoding="utf-8")
    monkeypatch.setattr(btc, "STATE_PATH", state_path)
    monkeypatch.setattr(btc, "LOG_PATH", tmp_path / "gow.log")
    monkeypatch.setattr(sys, "argv", ["btc_gow_alert.py", "--dry-run"])
    assert btc.main() == 1
    assert state_path.read_text(encoding="utf-8") == "{broken"
