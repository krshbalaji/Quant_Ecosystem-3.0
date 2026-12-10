"""Read-only GOW alert detail storage and Telegram explanation formatting.

This module deliberately has no broker/router dependency. Callback actions only
read the saved alert snapshot or record an acknowledgement.
"""
from __future__ import annotations

import json
import math
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[2]
DETAILS_DIR = REPO_ROOT / "state" / "gow_alert_details"
_ALERT_ID_RE = re.compile(r"^[A-Za-z0-9_-]{8,48}$")
_MARKET_ACTIONS = {"why_move", "chart", "risk", "ack"}
_OPPORTUNITY_ACTIONS = {"why", "position", "chart", "risk", "ack"}


def new_alert_id() -> str:
    """Return a compact opaque identifier suitable for Telegram callback_data."""
    from uuid import uuid4

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dt%H%M%S")
    return f"{stamp}-{uuid4().hex[:8]}"


def _path_for(alert_id: str) -> Path:
    value = str(alert_id or "")
    if not _ALERT_ID_RE.fullmatch(value):
        raise ValueError("Invalid GOW alert identifier")
    return DETAILS_DIR / f"{value}.json"


def save_alert_detail(alert_id: str, detail: dict[str, Any]) -> Path:
    """Atomically persist one alert snapshot for later read-only explanation."""
    path = _path_for(alert_id)
    if not isinstance(detail, dict):
        raise ValueError("GOW alert detail must be an object")
    payload = dict(detail)
    payload["alert_id"] = alert_id
    payload.setdefault("created_at", datetime.now(timezone.utc).isoformat())
    if payload.get("alert_type") not in {
        "MARKET_MOVE", "MARKET_STATE", "OPPORTUNITY", "HEARTBEAT",
        "DATA_WARNING", "DATA_RECOVERY", "SYSTEM_WARNING",
    }:
        raise ValueError("Unsupported GOW alert type")

    path.parent.mkdir(parents=True, exist_ok=True)
    temp_name = None
    try:
        encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, allow_nan=False)
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent,
            prefix=path.name + ".", suffix=".tmp", delete=False,
        ) as handle:
            temp_name = handle.name
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
    except (OSError, TypeError, ValueError):
        if temp_name:
            try:
                os.unlink(temp_name)
            except OSError:
                pass
        raise
    return path


def load_alert_detail(alert_id: str) -> dict[str, Any] | None:
    """Load a previously saved alert; never create or reset missing state."""
    path = _path_for(alert_id)
    try:
        raw = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    payload = json.loads(raw)
    if not isinstance(payload, dict) or payload.get("alert_id") != alert_id:
        raise ValueError("Stored GOW alert detail has an invalid schema")
    return payload


def _display(value: Any, fallback: str = "Not supplied by the alert source") -> str:
    if value is None or value == "":
        return fallback
    if isinstance(value, (dict, list, tuple)):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return str(value)


def _number(value: Any, digits: int = 2) -> str:
    try:
        parsed = float(value)
    except (TypeError, ValueError, OverflowError):
        return _display(value)
    if not math.isfinite(parsed):
        return "Unavailable"
    return f"{parsed:,.{digits}f}"


def _market_moves(detail: dict[str, Any]) -> list[str]:
    rows = []
    for item in detail.get("triggered_moves", [])[:6]:
        if not isinstance(item, dict):
            continue
        label = _display(item.get("label") or item.get("symbol"))
        move = _number(item.get("move_pct"))
        threshold = _number(item.get("threshold_pct"))
        age = item.get("age_minutes")
        age_text = f" · bar age {int(age)}m" if isinstance(age, (int, float)) else ""
        rows.append(f"• {label}: {move}% (threshold {threshold}%){age_text}")
    return rows or ["• No active threshold-crossing move was stored in this alert."]


def build_inline_keyboard(alert_id: str, alert_type: str) -> dict[str, Any] | None:
    """Create only read-only GOW detail callbacks; never trading controls."""
    _path_for(alert_id)
    kind = str(alert_type or "").upper()
    if kind in {"MARKET_MOVE", "MARKET_STATE"}:
        rows = [
            [{"text": "WHY THIS MOVE", "callback_data": f"gow:why_move:{alert_id}"}],
            [
                {"text": "CHART & LEVELS", "callback_data": f"gow:chart:{alert_id}"},
                {"text": "RISK & INVALIDATION", "callback_data": f"gow:risk:{alert_id}"},
            ],
            [{"text": "ACKNOWLEDGE", "callback_data": f"gow:ack:{alert_id}"}],
        ]
    elif kind == "OPPORTUNITY":
        rows = [
            [
                {"text": "WHY THIS TRADE", "callback_data": f"gow:why:{alert_id}"},
                {"text": "POSITION DETAILS", "callback_data": f"gow:position:{alert_id}"},
            ],
            [
                {"text": "CHART & LEVELS", "callback_data": f"gow:chart:{alert_id}"},
                {"text": "RISK & INVALIDATION", "callback_data": f"gow:risk:{alert_id}"},
            ],
            [{"text": "ACKNOWLEDGE", "callback_data": f"gow:ack:{alert_id}"}],
        ]
    else:
        return None
    return {"inline_keyboard": rows}


def validate_opportunity_detail(detail: dict[str, Any]) -> None:
    """Reject unqualified or incomplete trade plans before an opportunity alert."""
    if not isinstance(detail, dict) or detail.get("qualified") is not True:
        raise ValueError("GOW opportunity alert requires qualified=true")
    required = ("symbol", "direction", "timeframe", "setup", "entry_zone",
                "stop_loss", "targets", "risk_reward", "confidence",
                "invalidation", "reasons")
    missing = [key for key in required if detail.get(key) in (None, "", [])]
    if missing:
        raise ValueError("GOW opportunity detail is incomplete: " + ", ".join(missing))
    if str(detail["direction"]).upper() not in {"LONG", "SHORT"}:
        raise ValueError("GOW opportunity direction must be LONG or SHORT")
    if not isinstance(detail["targets"], list) or not detail["targets"]:
        raise ValueError("GOW opportunity requires at least one target")
    if not isinstance(detail["reasons"], list) or not detail["reasons"]:
        raise ValueError("GOW opportunity requires qualification reasons")
    try:
        risk_reward = float(detail["risk_reward"])
        confidence = float(detail["confidence"])
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("GOW opportunity risk/reward and confidence must be numeric") from exc
    if not math.isfinite(risk_reward) or risk_reward <= 0:
        raise ValueError("GOW opportunity risk/reward must be finite and positive")
    if not math.isfinite(confidence) or not 0 < confidence <= 100:
        raise ValueError("GOW opportunity confidence must be between 0 and 100")


def format_opportunity_message(detail: dict[str, Any]) -> str:
    """Format the compact first screen of a qualified opportunity."""
    validate_opportunity_detail(detail)
    grade = _display(detail.get("grade"), "QUALIFIED")
    confidence = detail.get("confidence")
    try:
        confidence_value = float(confidence)
        confidence_text = f"{confidence_value:.0f}%" if confidence_value > 1 else f"{confidence_value * 100:.0f}%"
    except (TypeError, ValueError, OverflowError):
        confidence_text = _display(confidence)
    targets = ", ".join(_display(item) for item in detail["targets"][:3])
    return (
        f"🚨 QE3 GOW OPPORTUNITY · {grade}\n"
        f"{detail['symbol']} · {str(detail['direction']).upper()} · {detail['timeframe']}\n"
        f"Setup: {detail['setup']}\n"
        f"Entry: {_display(detail['entry_zone'])} · SL: {_display(detail['stop_loss'])}\n"
        f"Targets: {targets}\n"
        f"R:R {_number(detail['risk_reward'])} · Confidence {confidence_text}\n"
        "Read-only research alert · No order placed."
    )


def format_explanation(action: str, detail: dict[str, Any]) -> str:
    kind = str(detail.get("alert_type", "")).upper()
    if action == "ack":
        return "GOW alert acknowledged."

    if kind in {"MARKET_MOVE", "MARKET_STATE"}:
        btc = detail.get("btc", {}) if isinstance(detail.get("btc"), dict) else {}
        venue = detail.get("venue", {}) if isinstance(detail.get("venue"), dict) else {}
        if action == "why_move":
            lines = [
                "GOW · WHY THIS MOVE",
                f"Alert time: {_display(detail.get('created_at'))}",
                *_market_moves(detail),
                f"BTC context: ${_number(btc.get('price_usd'))} · 1H {_number(btc.get('hour_change_pct'))}%",
                "Classification: market movement observation, not a qualified trade setup.",
            ]
            return "\n".join(lines)
        if action == "chart":
            lines = [
                "GOW · CHART & LEVELS",
                "Benchmark source: indicative hourly bars; this feed does not provide chart drawings or support/resistance.",
                "Triggered benchmark context:",
            ]
            for item in detail.get("triggered_moves", [])[:6]:
                if not isinstance(item, dict):
                    continue
                bar_time = _display(item.get("bar_end_utc"), "bar timestamp unavailable")
                age = item.get("age_minutes")
                age_text = f" · age {int(age)}m" if isinstance(age, (int, float)) else ""
                lines.append(
                    f"• {_display(item.get('label'))}: {_number(item.get('move_pct'))}% "
                    f"· last bar {_display(item.get('price'))} · ended {bar_time}{age_text}"
                )
            if not detail.get("triggered_moves"):
                lines.append("• No active benchmark move stored.")
            lines.extend([
                f"BTC/USDT: ${_number(btc.get('price_usd'))}",
                f"Last closed 4H: ${_number(btc.get('four_hour_close_usd'))}",
                f"4H reclaim: ${_number(btc.get('reclaim_usd'))}",
                f"4H breakdown: ${_number(btc.get('breakdown_usd'))}",
            ])
            return "\n".join(lines)
        if action == "risk":
            venue_status = _display(venue.get("status"), "Not checked")
            venue_reason = _display(venue.get("reason"), "No venue warning recorded")
            return (
                "GOW · RISK & INVALIDATION\n"
                f"CoinSwitch execution-data status: {venue_status}\n"
                f"Venue note: {venue_reason}\n"
                "This is a market observation only. No entry, stop-loss, target or position size "
                "has been qualified. Do not treat the move alert as a trade instruction."
            )
        if action == "position":
            return "No position details: this is a market-movement alert, not a qualified trade opportunity."

    if kind == "OPPORTUNITY":
        if action == "why":
            reasons = detail.get("reasons") or []
            reason_lines = [f"• {_display(item)}" for item in reasons[:8]]
            if not reason_lines:
                reason_lines = ["• No explanation reasons were supplied by the qualification source."]
            return (
                "GOW · WHY THIS TRADE\n"
                f"{detail.get('symbol')} · {detail.get('direction')} · {detail.get('timeframe')}\n"
                f"Setup: {_display(detail.get('setup'))}\n"
                f"Grade: {_display(detail.get('grade'))} · Confidence: {_display(detail.get('confidence'))}\n"
                + "\n".join(reason_lines)
            )
        if action == "position":
            targets = detail.get("targets") or []
            position = detail.get("position_details") or {}
            return (
                "GOW · POSITION DETAILS\n"
                f"Entry: {_display(detail.get('entry_zone'))}\n"
                f"Stop-loss: {_display(detail.get('stop_loss'))}\n"
                f"Targets: {', '.join(_display(x) for x in targets[:5])}\n"
                f"Risk/reward: {_display(detail.get('risk_reward'))}\n"
                f"Position sizing: {_display(position)}"
            )
        if action == "chart":
            levels = detail.get("chart_levels") or {}
            return (
                "GOW · CHART & LEVELS\n"
                f"Symbol: {detail.get('symbol')} · Timeframe: {detail.get('timeframe')}\n"
                f"Entry zone: {_display(detail.get('entry_zone'))}\n"
                f"Stop-loss: {_display(detail.get('stop_loss'))}\n"
                f"Targets: {', '.join(_display(x) for x in (detail.get('targets') or [])[:5])}\n"
                f"Additional levels: {_display(levels)}"
            )
        if action == "risk":
            risk = detail.get("risk_notes") or []
            invalidation = _display(detail.get("invalidation"))
            return (
                "GOW · RISK & INVALIDATION\n"
                f"Invalidation: {invalidation}\n"
                f"Risk/reward: {_display(detail.get('risk_reward'))}\n"
                "Risk notes:\n"
                + ("\n".join(f"• {_display(x)}" for x in risk[:8]) if risk else "• No additional risk notes supplied.")
            )

    return "This explanation is not available for this GOW alert."


def handle_gow_callback(command: str, actor_id: str = "") -> str:
    """Resolve gow:<action>:<alert_id> without touching the trading router."""
    parts = str(command or "").split(":")
    if len(parts) != 3 or parts[0].lower() != "gow":
        return "Invalid GOW callback."
    action, alert_id = parts[1].lower(), parts[2]
    try:
        detail = load_alert_detail(alert_id)
        if detail is None:
            return "This GOW alert detail has expired or is unavailable."
        allowed = _OPPORTUNITY_ACTIONS if detail.get("alert_type") == "OPPORTUNITY" else _MARKET_ACTIONS
        if action not in allowed:
            return "This explanation is not available for this alert type."
        if action == "ack":
            detail["acknowledged_at"] = datetime.now(timezone.utc).isoformat()
            save_alert_detail(alert_id, detail)
            return "GOW alert acknowledged."
        return format_explanation(action, detail)
    except (OSError, ValueError, json.JSONDecodeError):
        return "GOW alert detail could not be read. Check the local GOW detail log."
