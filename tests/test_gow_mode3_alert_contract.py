from quant_ecosystem.gow_alerts.alert_contract import (
    Action, AlertKind, TradeTicket, Urgency, build_inline_keyboard,
    calculate_sizing, classify_urgency, format_compact_alert,
    qualify_ticket, render_detail,
)


def ticket(**overrides):
    data = dict(
        alert_id="a1", kind=AlertKind.OPPORTUNITY, action=Action.OPEN_LONG,
        symbol="NSE:SBIN-EQ", asset_class="equity", venue="NSE / Groww",
        strategy="breakout retest", horizon="SCALP", regime="TRENDING_BULL",
        catalyst="volume-confirmed range breakout", entry_low=100.0,
        entry_high=101.0, trigger="5m close above 101 with volume",
        stop_loss=98.0, targets=[106.0, 109.0], order_approach="limit after trigger",
        confidence=0.86, source="verified exchange feed",
        source_timestamp="2026-12-07T10:00:00+00:00", source_age_seconds=10,
        invalidation="5m close below 98", cancel_if="spread widens above 50 bps",
        validity_seconds=180, trigger_confirmed=True, seconds_to_expiry=120,
        spread_bps=8.0, liquidity_score=0.9, capital=100000.0,
        risk_fraction=0.005, lot_size=1, contract_multiplier=1.0,
        estimated_cost_per_unit=0.05,
    )
    data.update(overrides)
    return TradeTicket(**data)


def test_long_and_short_risk_reward_are_directional():
    assert ticket().risk_reward() == 2.2
    short = ticket(action=Action.OPEN_SHORT, entry_low=100, entry_high=101,
                   stop_loss=103, targets=[94])
    assert round(short.risk_reward(), 2) == 2.6


def test_missing_capital_never_invents_quantity():
    result = calculate_sizing(ticket(capital=None))
    assert result.quantity is None
    assert "capital" in result.missing_inputs


def test_position_sizing_respects_lot_size_and_risk_budget():
    result = calculate_sizing(ticket(lot_size=5))
    assert result.quantity % 5 == 0
    assert result.max_planned_loss <= result.risk_budget


def test_p0_is_only_confirmed_imminent_scalp():
    assert classify_urgency(ticket()) == Urgency.P0
    assert classify_urgency(ticket(trigger_confirmed=False)) == Urgency.P1
    assert classify_urgency(ticket(horizon="SWING")) == Urgency.P2


def test_material_risk_escalates_independent_of_direction():
    risk = ticket(kind=AlertKind.MATERIAL_RISK, action=Action.CLOSE_LONG,
                  risk_severity="CRITICAL", entry_low=None, entry_high=None,
                  stop_loss=None, targets=[], portfolio_position_id="pos-1")
    assert classify_urgency(risk) == Urgency.P0_R


def test_stale_or_unverified_candidate_is_not_actionable():
    ok, reasons = qualify_ticket(ticket(source_age_seconds=900, spread_bps=None))
    assert not ok
    assert any("stale" in reason for reason in reasons)
    assert any("spread is unverified" in reason for reason in reasons)


def test_bearish_trade_is_not_mislabelled_as_sell_to_close():
    short = ticket(action=Action.OPEN_SHORT, stop_loss=103, targets=[94])
    text = format_compact_alert(short)
    assert "OPEN SHORT" in text
    assert "SELL TO CLOSE" not in text


def test_exit_requires_existing_position_reference():
    exit_ticket = ticket(kind=AlertKind.MATERIAL_RISK, action=Action.CLOSE_LONG,
                         entry_low=None, entry_high=None, stop_loss=None,
                         targets=[], portfolio_position_id=None, held_quantity=None,
                         risk_severity="HIGH")
    assert any("existing position" in x for x in exit_ticket.validate())


def test_inline_keyboard_uses_callback_data_and_stays_compact():
    keyboard = build_inline_keyboard("alert123")
    buttons = [b for row in keyboard["inline_keyboard"] for b in row]
    assert len(buttons) == 5
    assert all(len(b["callback_data"].encode()) <= 64 for b in buttons)


def test_detail_panels_are_distinct_and_ack_is_not_authorization():
    t = ticket()
    assert "Catalyst" in render_detail(t, "why")
    assert "Quantity" in render_detail(t, "plan")
    assert "Targets" in render_detail(t, "levels")
    assert "Invalidation" in render_detail(t, "risk")
    assert "not trade authorization" in render_detail(t, "ack").lower()


def test_cash_equity_open_short_requires_verified_borrow_and_restrictions():
    short = ticket(action=Action.OPEN_SHORT, stop_loss=103, targets=[94],
                   metadata={"borrow_available": True, "shorting_constraints_verified": True})
    assert not any("borrow/short-sale" in error for error in short.validate())
    unverified = ticket(action=Action.OPEN_SHORT, stop_loss=103, targets=[94], metadata={})
    assert any("borrow/short-sale" in error for error in unverified.validate())


def test_option_trade_requires_expiry_iv_greeks_and_margin():
    option = ticket(asset_class="options", derivative={
        "expiry": "2026-12-31", "margin_required": 12000,
        "option_type": "PUT", "iv": 0.24,
        "greeks": {"delta": -0.4, "gamma": 0.02, "theta": -3.1, "vega": 0.08},
        "defined_risk": True,
    })
    assert not any("derivative." in error or "Greeks" in error for error in option.validate())
    incomplete = ticket(asset_class="options", derivative={})
    assert any("derivative.expiry" in error for error in incomplete.validate())
