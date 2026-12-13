from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import pandas as pd
import pytest

from scripts import btc_gow_alert as btc
from scripts import global_market_watch as watch


NOW = datetime(2026, 12, 12, 12, 0, tzinfo=timezone.utc)


def _frame(stamps, prices):
    return pd.DataFrame({"Close": prices}, index=pd.DatetimeIndex(stamps))


def _item(symbol="AAA", move_pct=3.0, status="active", confirm="UNKNOWN", basis="none"):
    return {
        "symbol": symbol, "label": symbol, "category": "index",
        "move_pct": move_pct, "price": 100.0, "age_hours": 0.5,
        "bar_end_utc": NOW.isoformat(), "fresh": status == "active",
        "status": status, "confirm_4h": confirm, "confirm_basis": basis,
    }


def _watch(*items):
    return {"items": list(items), "configured_count": len(items), "feed_error": None}


# --- Rolling 4h confirmation (aggregated 1h, no native yfinance 4h) ---

def _eight_closes(prices):
    stamps = [NOW - timedelta(hours=h) for h in range(8, 0, -1)]
    return _frame(stamps, prices)


def test_rolling_4h_aligned_when_buckets_and_1h_agree():
    frame = _eight_closes([100, 101, 102, 103, 104, 105, 106, 107])
    assert watch._rolling_4h_confirm(frame, NOW, 1.0) == "ALIGNED"


def test_rolling_4h_opposed_when_buckets_disagree_with_1h():
    frame = _eight_closes([107, 106, 105, 104, 103, 102, 101, 100])
    assert watch._rolling_4h_confirm(frame, NOW, 1.0) == "OPPOSED"
    assert watch._rolling_4h_confirm(frame, NOW, -1.0) == "ALIGNED"


def test_rolling_4h_unknown_below_eight_bars():
    stamps = [NOW - timedelta(hours=h) for h in (3, 2, 1)]
    assert watch._rolling_4h_confirm(_frame(stamps, [100, 101, 102]), NOW, 1.0) == "UNKNOWN"


def test_rolling_4h_unknown_on_session_gap():
    stamps = [NOW - timedelta(hours=h) for h in (30, 29, 28, 27, 3, 2, 1)]
    stamps.append(NOW - timedelta(minutes=30))
    frame = _frame(stamps, [100, 101, 102, 103, 104, 105, 106, 107])
    assert watch._rolling_4h_confirm(frame, NOW, 1.0) == "UNKNOWN"


def test_rolling_4h_unknown_when_flat_or_move_missing():
    frame = _eight_closes([100] * 8)
    assert watch._rolling_4h_confirm(frame, NOW, 1.0) == "UNKNOWN"
    assert watch._rolling_4h_confirm(frame, NOW, None) == "UNKNOWN"


def test_alert_signature_excludes_only_opposed_and_keeps_unknown():
    payload = {"items": [
        _item("A", 3.0, confirm="OPPOSED"),
        _item("B", 3.0, confirm="UNKNOWN"),
        _item("C", -3.0, confirm="ALIGNED"),
    ]}
    signature = watch.alert_signature(payload, lambda _name, default: default)
    assert signature == {"feed": "available", "B": "up", "C": "down"}


# --- Durable membership: entry/clear/re-entry and invalid-data preservation ---

def test_membership_entry_clear_and_reentry_history():
    state: dict = {}
    events = btc._update_symbol_membership(state, {"feed": "available", "AAA": "up"}, _watch(_item()), NOW.isoformat())
    assert events["entered"] == {"AAA"}
    assert state["AAA"]["member"] is True and state["AAA"]["entered_at"] == NOW.isoformat()

    events = btc._update_symbol_membership(state, {"feed": "available"}, _watch(_item(move_pct=0.2)), (NOW + timedelta(hours=1)).isoformat())
    assert events["cleared"] == {"AAA"}
    assert state["AAA"]["member"] is False and state["AAA"]["cleared_at"] is not None

    events = btc._update_symbol_membership(state, {"feed": "available", "AAA": "down"}, _watch(_item(move_pct=-3.0)), (NOW + timedelta(hours=2)).isoformat())
    assert events["reentry"] == {"AAA"}
    assert state["AAA"]["member"] is True and state["AAA"]["direction"] == "down"
    assert state["AAA"]["cleared_at"] is not None  # history retained


def test_membership_preserved_when_symbol_data_invalid():
    state: dict = {}
    btc._update_symbol_membership(state, {"feed": "available", "AAA": "up"}, _watch(_item()), NOW.isoformat())
    invalid = _item(move_pct=None, status="invalid")
    events = btc._update_symbol_membership(state, {"feed": "available"}, _watch(invalid), (NOW + timedelta(hours=1)).isoformat())
    assert events["cleared"] == set()
    assert state["AAA"]["member"] is True and state["AAA"]["cleared_at"] is None


def test_membership_untouched_on_feed_outage():
    state: dict = {}
    btc._update_symbol_membership(state, {"feed": "available", "AAA": "up"}, _watch(_item()), NOW.isoformat())
    events = btc._update_symbol_membership(state, {"feed": "unavailable"}, _watch(_item(move_pct=None, status="provider_unavailable")), (NOW + timedelta(hours=1)).isoformat())
    assert not any(events.values())
    assert state["AAA"]["member"] is True


# --- Event-aware cooldown ---

def _alerted_state(direction="up", tier=2, minutes_ago=10):
    record = btc._blank_symbol_record()
    record.update({
        "member": True, "direction": direction, "tier": tier,
        "last_alerted_at": (NOW - timedelta(minutes=minutes_ago)).isoformat(),
        "last_alerted_direction": direction, "last_alerted_tier": tier,
    })
    return {"AAA": record}


def test_cooldown_suppresses_same_direction_same_or_lower_tier():
    state = _alerted_state()
    events = {"entered": {"AAA"}, "cleared": set(), "reversal": set(), "escalation": set(), "reentry": set()}
    assert btc._symbol_cooled_down("AAA", state, events, NOW, 60.0) is True
    state["AAA"]["tier"] = 1  # lower tier is still a repeat
    assert btc._symbol_cooled_down("AAA", state, events, NOW, 60.0) is True


def test_cooldown_bypasses_escalation_reversal_reentry_and_expiry():
    events = {"entered": {"AAA"}, "cleared": set(), "reversal": set(), "escalation": set(), "reentry": set()}
    escalated = _alerted_state()
    escalated["AAA"]["tier"] = 3
    assert btc._symbol_cooled_down("AAA", escalated, events, NOW, 60.0) is False

    reversed_state = _alerted_state()
    reversed_state["AAA"]["direction"] = "down"
    assert btc._symbol_cooled_down("AAA", reversed_state, events, NOW, 60.0) is False

    reentered = _alerted_state()
    reentry_events = {**events, "reentry": {"AAA"}}
    assert btc._symbol_cooled_down("AAA", reentered, reentry_events, NOW, 60.0) is False

    expired = _alerted_state(minutes_ago=120)
    assert btc._symbol_cooled_down("AAA", expired, events, NOW, 60.0) is False


def test_cooldown_suppresses_world_only_when_all_entries_cooled():
    state = _alerted_state()
    events = {"entered": {"AAA"}, "cleared": set(), "reversal": set(), "escalation": set(), "reentry": set()}
    previous = {"feed": "available"}
    current = {"feed": "available", "AAA": "up"}
    assert btc._cooldown_suppresses_world(current, previous, state, events, NOW, 60.0) is True
    with_clear = {**events, "cleared": {"BBB"}}
    assert btc._cooldown_suppresses_world(current, previous, state, with_clear, NOW, 60.0) is False


# --- State loader compatibility ---

def test_loader_accepts_live_state_shape_and_round_trips_symbol_state(tmp_path, monkeypatch):
    path = tmp_path / "state.json"
    monkeypatch.setattr(btc, "STATE_PATH", path)
    live_shape = {
        "schema_version": 1,
        "last_sent_at": "2026-12-12T08:39:58.486955+00:00",
        "last_observed_at": "2026-12-12T08:39:22.060024+00:00",
        "last_observed_price": 47444.88,
        "last_observed_premium": 0.5413071011065806,
        "notified_states": {"premium_zone": "within_band", "price_zone": "reclaimed", "spread_zone": "narrow"},
        "world_alert_signature": {"feed": "unavailable"},
    }
    path.write_text(json.dumps(live_shape), encoding="utf-8")
    loaded = btc._load_state()
    assert loaded["world_alert_signature"] == {"feed": "unavailable"}
    assert "symbol_state" not in loaded  # absent stays absent (no injection)

    record = btc._blank_symbol_record()
    record.update({"member": True, "direction": "up", "tier": 2, "entered_at": NOW.isoformat()})
    loaded["symbol_state"] = {"AAA": record}
    btc._save_state(loaded)
    assert btc._load_state()["symbol_state"]["AAA"]["tier"] == 2


def test_loader_rejects_malformed_symbol_state(tmp_path, monkeypatch):
    path = tmp_path / "state.json"
    monkeypatch.setattr(btc, "STATE_PATH", path)
    path.write_text(json.dumps({"schema_version": 1, "symbol_state": {"AAA": {"member": "yes"}}}), encoding="utf-8")
    with pytest.raises(btc.MarketDataError, match="symbol_state"):
        btc._load_state()


# --- Detail: ranking, track, evidence provenance ---

def test_market_detail_ranking_track_and_evidence():
    snapshot = {
        "global_price_usd": 100.0, "hour_change_pct": 0.5,
        "four_hour_close_usd": 99.0, "four_hour_close_time_ms": NOW.timestamp() * 1000,
        "one_hour_close_time_ms": (NOW - timedelta(hours=1)).timestamp() * 1000,
        "local_book": None, "venue_error": "down", "premium_pct": None,
    }
    states = {"price_zone": "between_levels", "spread_zone": "unavailable", "premium_zone": "unavailable"}
    small = _item("AAA", 1.6, confirm="ALIGNED", basis="aggregated_1h_rolling_2x4")
    big = _item("BBB", -9.0, confirm="UNKNOWN")
    big["bar_end_utc"] = (NOW - timedelta(hours=2)).isoformat()
    signature = {"feed": "available", "AAA": "up", "BBB": "down"}
    detail = btc._build_market_detail(
        alert_id="20261212t120000-abcdef01", alert_type="MARKET_MOVE",
        snapshot=snapshot, states=states, world_watch=_watch(small, big),
        world_signature=signature, previous_world_signature={"feed": "available"},
    )
    assert detail["track"] == "MARKET_OBSERVATION"
    assert [move["symbol"] for move in detail["triggered_moves"]] == ["BBB", "AAA"]  # ratio-ranked
    assert detail["triggered_moves"][0]["tier"] == 3
    assert detail["world_evidence"]["BBB"]["source"] == "yahoo_1h"
    assert detail["world_evidence"]["BBB"]["confirm_4h"] == "UNKNOWN"
    assert detail["btc_evidence"]["binance_1h_close_utc"] is not None
    assert detail["btc_evidence"]["coinswitch_book_utc"] is None
    assert detail["oldest_triggered_evidence_utc"] == big["bar_end_utc"]


# --- C7 callback alignment ---

def test_c7_keyboard_uses_handler_action_names():
    from quant_ecosystem.gow_alerts.alert_contract import (
        Action, AlertKind, TradeTicket, build_inline_keyboard, render_detail,
    )

    keyboard = build_inline_keyboard("alert123")
    callbacks = [b["callback_data"] for row in keyboard["inline_keyboard"] for b in row]
    assert "gow:position:alert123" in callbacks
    assert "gow:chart:alert123" in callbacks
    assert not any("gow:plan:" in c or "gow:levels:" in c for c in callbacks)

    ticket = TradeTicket(
        alert_id="a1", symbol="NSE:SBIN-EQ", kind=AlertKind.OPPORTUNITY, action=Action.OPEN_LONG,
        venue="NSE", asset_class="equity", strategy="test", horizon="SWING",
        regime="TRENDING", catalyst="c", entry_low=100.0, entry_high=101.0,
        trigger="t", stop_loss=98.0, targets=[106.0], order_approach="limit",
        confidence=0.8, source="test", source_timestamp=NOW.isoformat(),
        source_age_seconds=10, invalidation="i", cancel_if="c",
        validity_seconds=180, explanation={"evidence": "e"},
    )
    assert "POSITION DETAILS" in render_detail(ticket, "position")
    assert "Entry zone" in render_detail(ticket, "chart")
    assert "POSITION DETAILS" in render_detail(ticket, "plan")  # legacy alias
    assert "Entry zone" in render_detail(ticket, "levels")  # legacy alias
