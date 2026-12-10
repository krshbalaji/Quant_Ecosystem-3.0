from __future__ import annotations

from datetime import datetime, timezone

import pytest

from quant_ecosystem.notifications import gow_alert_details as details
from quant_ecosystem.control.telegram_controller import TelegramController
from scripts.btc_gow_alert import TelegramAlertSender, _format_notification_message, _notification_type


def _market_detail(alert_id="20261210t080900-a1b2c3d4"):
    return {
        "alert_id": alert_id,
        "alert_type": "MARKET_MOVE",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "triggered_moves": [
            {
                "symbol": "SI=F",
                "label": "Silver",
                "move_pct": -3.5,
                "threshold_pct": 2.5,
                "age_minutes": 39,
                "status": "active",
            }
        ],
        "cleared_moves": ["South Korea KOSPI"],
        "btc": {
            "price_usd": 48952.99,
            "hour_change_pct": -1.74,
            "four_hour_close_usd": 50433.05,
            "reclaim_usd": 45000,
            "breakdown_usd": 42700,
        },
        "venue": {
            "status": "unavailable",
            "reason": "CoinSwitch public market-data stream is unreachable",
        },
        "world_watch": {"configured_count": 31, "usable_count": 31, "active_count": 31},
    }


def _opportunity_detail(alert_id="20261210t081000-e5f6a7b8"):
    return {
        "alert_id": alert_id,
        "alert_type": "OPPORTUNITY",
        "qualified": True,
        "symbol": "NSE:SBIN-EQ",
        "direction": "LONG",
        "timeframe": "SWING",
        "setup": "Breakout retest",
        "grade": "A",
        "confidence": 0.82,
        "entry_zone": "₹842–₹846",
        "stop_loss": "₹829",
        "targets": ["₹870", "₹892"],
        "risk_reward": 2.1,
        "reasons": ["Daily trend aligned", "Volume confirmation", "Retest held"],
        "invalidation": "Close below ₹829",
        "position_details": {"risk_budget": "User-defined", "quantity": "Not sized"},
        "chart_levels": {"resistance": "₹870", "support": "₹829"},
        "risk_notes": ["Check live spread before any manual order"],
    }


def test_market_move_keyboard_is_read_only_and_explanatory():
    keyboard = details.build_inline_keyboard("20261210t080900-a1b2c3d4", "MARKET_MOVE")
    buttons = [button for row in keyboard["inline_keyboard"] for button in row]
    assert [button["text"] for button in buttons] == [
        "WHY THIS MOVE", "CHART & LEVELS", "RISK & INVALIDATION", "ACKNOWLEDGE"
    ]
    assert all(button["callback_data"].startswith("gow:") for button in buttons)
    assert not any("trade" in button["callback_data"].lower() for button in buttons)


def test_opportunity_keyboard_uses_the_agreed_five_actions():
    keyboard = details.build_inline_keyboard("20261210t081000-e5f6a7b8", "OPPORTUNITY")
    buttons = [button for row in keyboard["inline_keyboard"] for button in row]
    assert [button["text"] for button in buttons] == [
        "WHY THIS TRADE", "POSITION DETAILS", "CHART & LEVELS",
        "RISK & INVALIDATION", "ACKNOWLEDGE"
    ]


def test_market_move_detail_round_trip_and_explanation(monkeypatch, tmp_path):
    monkeypatch.setattr(details, "DETAILS_DIR", tmp_path)
    detail = _market_detail()
    details.save_alert_detail(detail["alert_id"], detail)

    loaded = details.load_alert_detail(detail["alert_id"])
    assert loaded["triggered_moves"][0]["label"] == "Silver"

    explanation = details.handle_gow_callback(f"gow:why_move:{detail['alert_id']}")
    assert "Silver" in explanation
    assert "-3.50%" in explanation
    assert "not a qualified trade setup" in explanation
    chart = details.handle_gow_callback(f"gow:chart:{detail['alert_id']}")
    assert "does not provide chart drawings or support/resistance" in chart


def test_market_move_does_not_expose_position_action(monkeypatch, tmp_path):
    monkeypatch.setattr(details, "DETAILS_DIR", tmp_path)
    detail = _market_detail()
    details.save_alert_detail(detail["alert_id"], detail)

    result = details.handle_gow_callback(f"gow:position:{detail['alert_id']}")
    assert "not available" in result.lower()


def test_acknowledge_records_timestamp(monkeypatch, tmp_path):
    monkeypatch.setattr(details, "DETAILS_DIR", tmp_path)
    detail = _market_detail()
    details.save_alert_detail(detail["alert_id"], detail)

    result = details.handle_gow_callback(f"gow:ack:{detail['alert_id']}")
    loaded = details.load_alert_detail(detail["alert_id"])
    assert result == "GOW alert acknowledged."
    assert loaded["acknowledged_at"]


def test_controller_routes_gow_callback_without_router(monkeypatch, tmp_path):
    monkeypatch.setattr(details, "DETAILS_DIR", tmp_path)
    detail = _market_detail()
    details.save_alert_detail(detail["alert_id"], detail)

    controller = TelegramController.__new__(TelegramController)
    controller.router = None
    result = controller.handle_command(f"gow:why_move:{detail['alert_id']}", actor_id="123")
    assert "GOW · WHY THIS MOVE" in result
    assert "Router not attached" not in result


def test_opportunity_message_requires_qualified_complete_plan():
    incomplete = _opportunity_detail()
    incomplete["qualified"] = False
    with pytest.raises(ValueError, match="qualified=true"):
        details.format_opportunity_message(incomplete)

    incomplete = _opportunity_detail()
    incomplete.pop("stop_loss")
    with pytest.raises(ValueError, match="incomplete"):
        details.format_opportunity_message(incomplete)


def test_opportunity_message_is_compact_and_contains_trade_plan():
    message = details.format_opportunity_message(_opportunity_detail())
    assert "QE3 GOW OPPORTUNITY" in message
    assert "NSE:SBIN-EQ · LONG · SWING" in message
    assert "₹842–₹846" in message
    assert "₹829" in message
    assert "₹870, ₹892" in message
    assert "No order placed" in message


def test_opportunity_explanations_are_read_only(monkeypatch, tmp_path):
    monkeypatch.setattr(details, "DETAILS_DIR", tmp_path)
    detail = _opportunity_detail()
    details.save_alert_detail(detail["alert_id"], detail)

    why = details.handle_gow_callback(f"gow:why:{detail['alert_id']}")
    position = details.handle_gow_callback(f"gow:position:{detail['alert_id']}")
    risk = details.handle_gow_callback(f"gow:risk:{detail['alert_id']}")
    assert "Breakout retest" in why
    assert "₹842–₹846" in position
    assert "Close below ₹829" in risk
    assert "order" not in why.lower()


def test_sender_refuses_unqualified_opportunity_without_sending(monkeypatch, tmp_path):
    monkeypatch.setattr(details, "DETAILS_DIR", tmp_path)
    sender = TelegramAlertSender.__new__(TelegramAlertSender)
    sender.enabled = lambda: True
    sender.send = lambda *_args, **_kwargs: pytest.fail("unqualified opportunity must not be sent")

    payload = _opportunity_detail()
    payload["qualified"] = False
    with pytest.raises(ValueError, match="qualified=true"):
        sender.send_opportunity(payload)


def test_sender_attaches_agreed_keyboard_to_qualified_opportunity(monkeypatch, tmp_path):
    monkeypatch.setattr(details, "DETAILS_DIR", tmp_path)
    sender = TelegramAlertSender.__new__(TelegramAlertSender)
    sender.enabled = lambda: True
    sent = {}
    sender.send = lambda message, reply_markup=None: sent.update(
        message=message, reply_markup=reply_markup
    ) or True

    payload = _opportunity_detail()
    assert sender.send_opportunity(payload) is True
    assert "QE3 GOW OPPORTUNITY" in sent["message"]
    labels = [
        button["text"]
        for row in sent["reply_markup"]["inline_keyboard"]
        for button in row
    ]
    assert labels == [
        "WHY THIS TRADE", "POSITION DETAILS", "CHART & LEVELS",
        "RISK & INVALIDATION", "ACKNOWLEDGE"
    ]


def test_compact_market_move_message_is_glanceable_and_not_a_trade_signal():
    snapshot = {
        "global_price_usd": 48952.99,
        "hour_change_pct": -1.74,
        "four_hour_close_usd": 50433.05,
        "local_book": None,
    }
    states = {"price_zone": "reclaimed", "spread_zone": "unavailable"}
    detail = _market_detail()
    message = _format_notification_message("MARKET_MOVE", snapshot, states, detail)

    assert "GOW · MARKET MOVE" in message
    assert "Silver -3.50%" in message
    assert "BTC/INR venue data: UNAVAILABLE" in message
    assert "not a qualified trade setup" in message
    assert "31/31 usable" in message
    assert "Read-only · no order placed." in message


def test_notification_type_separates_market_move_and_heartbeat():
    snapshot = {
        "global_price_usd": 100.0,
        "hour_change_pct": 0.0,
        "premium_pct": None,
    }
    states = {"price_zone": "reclaimed"}
    world_signature = {"feed": "available", "SI=F": "down"}
    previous = {
        "last_sent_at": datetime.now(timezone.utc).isoformat(),
        "notified_states": states,
        "last_observed_price": 100.0,
        "last_observed_premium": None,
        "world_alert_signature": {"feed": "available"},
    }
    assert _notification_type(snapshot, states, world_signature, previous) == "MARKET_MOVE"
    previous["world_alert_signature"] = world_signature
    assert _notification_type(snapshot, states, world_signature, previous) == "HEARTBEAT"



def test_first_scan_without_threshold_crossing_is_a_heartbeat():
    snapshot = {"global_price_usd": 100.0, "hour_change_pct": 0.0, "premium_pct": None}
    states = {"price_zone": "reclaimed"}
    state = {"world_alert_signature": {"feed": "available"}}
    assert _notification_type(
        snapshot, states, {"feed": "available"}, state
    ) == "HEARTBEAT"


def test_opportunity_validation_rejects_non_finite_risk_reward():
    detail = _opportunity_detail()
    detail["risk_reward"] = float("nan")
    with pytest.raises(ValueError, match="finite and positive"):
        details.format_opportunity_message(detail)


def test_controller_sends_explanation_without_touching_dashboard(monkeypatch, tmp_path):
    monkeypatch.setattr(details, "DETAILS_DIR", tmp_path)
    detail = _market_detail()
    details.save_alert_detail(detail["alert_id"], detail)

    class FakeWebhook:
        def consume(self):
            return [{
                "callback_query": {
                    "id": "callback-1",
                    "data": f"gow:why_move:{detail['alert_id']}",
                    "message": {"chat": {"id": "123"}},
                    "from": {"id": "123"},
                }
            }]

    class FakeWatchdog:
        def mark_callback(self):
            pass

    class FakeAudit:
        def log(self, **_kwargs):
            pass

    controller = TelegramController.__new__(TelegramController)
    controller._webhook_server = FakeWebhook()
    controller._polling_fallback = False
    controller._active_role = "viewer"
    controller.router = None
    controller.watchdog = FakeWatchdog()
    controller.audit = FakeAudit()
    controller._handle_incoming_chat = lambda _chat_id: None
    controller._is_chat_allowed = lambda _chat_id, _actor_id: True
    controller._role_for_actor = lambda _actor_id: "viewer"
    sent = []
    answered = []
    controller.send_message = lambda message: sent.append(message) or True
    controller._answer_callback = lambda callback_id, message: answered.append((callback_id, message))
    controller.update_dashboard = lambda **_kwargs: pytest.fail("GOW explanation must not touch trading dashboard")

    actions = controller.consume_webhook_events()
    assert len(sent) == 1
    assert "GOW · WHY THIS MOVE" in sent[0]
    assert answered == [("callback-1", "Explanation sent")]
    assert actions[0][0].startswith("button:gow:why_move:")



def test_new_alert_ids_are_lowercase_and_callback_safe():
    alert_id = details.new_alert_id()
    assert alert_id == alert_id.lower()
    assert 8 <= len(alert_id) <= 48
    assert details._path_for(alert_id).name == f"{alert_id}.json"


def test_alert_id_rejects_path_traversal():
    with pytest.raises(ValueError, match="Invalid GOW alert identifier"):
        details.load_alert_detail("../secrets")
