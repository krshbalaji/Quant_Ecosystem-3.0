"""Direction-neutral GOW Mode 3 alert contracts and qualification helpers.

This module is deliberately pure: it does not fetch market data, connect to a
broker, place orders, or send Telegram messages. It accepts already-vetted
candidate data and refuses to label incomplete/stale candidates actionable.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
import html
import math
from typing import Any, Mapping


class AlertKind(str, Enum):
    OPPORTUNITY = "OPPORTUNITY"
    MATERIAL_RISK = "MATERIAL_RISK"


class Action(str, Enum):
    OPEN_LONG = "OPEN_LONG"
    OPEN_SHORT = "OPEN_SHORT"
    CLOSE_LONG = "CLOSE_LONG"
    CLOSE_SHORT = "CLOSE_SHORT"
    TRIM_LONG = "TRIM_LONG"
    TRIM_SHORT = "TRIM_SHORT"
    OPEN_HEDGE = "OPEN_HEDGE"
    CLOSE_HEDGE = "CLOSE_HEDGE"


class Urgency(str, Enum):
    P0 = "P0"       # immediate opportunity
    P1 = "P1"       # time-sensitive
    P2 = "P2"       # normal horizon
    P0_R = "P0-R"   # urgent material risk


@dataclass(frozen=True)
class SizingResult:
    quantity: int | float | None
    risk_budget: float | None
    max_planned_loss: float | None
    capital_risk_pct: float | None
    risk_per_unit: float | None
    missing_inputs: tuple[str, ...] = ()


@dataclass
class TradeTicket:
    alert_id: str
    kind: AlertKind
    action: Action
    symbol: str
    asset_class: str
    venue: str
    strategy: str
    horizon: str
    regime: str
    catalyst: str
    entry_low: float | None
    entry_high: float | None
    trigger: str
    stop_loss: float | None
    targets: list[float]
    order_approach: str
    confidence: float
    source: str
    source_timestamp: str
    source_age_seconds: float
    invalidation: str
    cancel_if: str
    validity_seconds: int
    trigger_confirmed: bool = False
    seconds_to_expiry: int | None = None
    risk_severity: str = "NONE"
    currency: str = "INR"
    capital: float | None = None
    risk_fraction: float | None = None
    margin_per_unit: float | None = None
    margin_budget: float | None = None
    lot_size: int = 1
    contract_multiplier: float = 1.0
    estimated_cost_per_unit: float = 0.0
    spread_bps: float | None = None
    liquidity_score: float | None = None
    leverage: float | None = None
    derivative: dict[str, Any] = field(default_factory=dict)
    portfolio_position_id: str | None = None
    held_quantity: float | None = None
    explanation: dict[str, str] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any]) -> "TradeTicket":
        """Build from a mapping while rejecting unknown action/kind values."""
        values = dict(data)
        values["kind"] = AlertKind(str(values.get("kind", "OPPORTUNITY")).upper())
        values["action"] = Action(str(values["action"]).upper())
        values.setdefault("alert_id", "")
        values.setdefault("targets", [])
        values.setdefault("derivative", {})
        values.setdefault("explanation", {})
        values.setdefault("metadata", {})
        return cls(**values)

    @property
    def is_opening_trade(self) -> bool:
        return self.action in {Action.OPEN_LONG, Action.OPEN_SHORT, Action.OPEN_HEDGE}

    @property
    def is_bearish_exposure(self) -> bool:
        return self.action in {Action.OPEN_SHORT, Action.CLOSE_LONG, Action.TRIM_LONG}

    def entry_reference(self) -> float | None:
        if self.entry_low is None or self.entry_high is None:
            return None
        return (float(self.entry_low) + float(self.entry_high)) / 2.0

    def risk_reward(self) -> float | None:
        entry = self.entry_reference()
        if not self.is_opening_trade or entry is None or self.stop_loss is None or not self.targets:
            return None
        risk = (float(self.stop_loss) - entry) if self.action == Action.OPEN_SHORT else (entry - float(self.stop_loss))
        reward = (entry - float(self.targets[0])) if self.action == Action.OPEN_SHORT else (float(self.targets[0]) - entry)
        if risk <= 0 or reward <= 0:
            return None
        return reward / risk

    def validate(self) -> list[str]:
        errors: list[str] = []
        required_text = {
            "alert_id": self.alert_id,
            "symbol": self.symbol,
            "asset_class": self.asset_class,
            "venue": self.venue,
            "strategy": self.strategy,
            "horizon": self.horizon,
            "regime": self.regime,
            "catalyst": self.catalyst,
            "trigger": self.trigger,
            "source": self.source,
            "source_timestamp": self.source_timestamp,
            "invalidation": self.invalidation,
            "cancel_if": self.cancel_if,
        }
        errors.extend(f"{key} is required" for key, value in required_text.items() if not str(value).strip())
        if not 0.0 <= float(self.confidence) <= 1.0:
            errors.append("confidence must be between 0 and 1")
        if self.source_age_seconds < 0:
            errors.append("source_age_seconds cannot be negative")
        if self.validity_seconds <= 0:
            errors.append("validity_seconds must be positive")
        if self.lot_size < 1:
            errors.append("lot_size must be at least 1")
        if self.contract_multiplier <= 0:
            errors.append("contract_multiplier must be positive")
        if self.estimated_cost_per_unit < 0:
            errors.append("estimated_cost_per_unit cannot be negative")

        if self.is_opening_trade:
            if self.entry_low is None or self.entry_high is None or self.stop_loss is None or not self.targets:
                errors.append("opening trade requires entry zone, stop loss and at least one target")
            elif self.entry_low <= 0 or self.entry_high <= 0 or self.entry_low > self.entry_high:
                errors.append("entry zone must be positive and ordered")
            elif any(float(t) <= 0 for t in self.targets):
                errors.append("targets must be positive")
            elif self.action == Action.OPEN_LONG:
                if self.stop_loss >= self.entry_low:
                    errors.append("long stop loss must be below the entry zone")
                if self.targets[0] <= self.entry_high:
                    errors.append("long first target must be above the entry zone")
            elif self.action == Action.OPEN_SHORT:
                if self.stop_loss <= self.entry_high:
                    errors.append("short stop loss must be above the entry zone")
                if self.targets[0] >= self.entry_low:
                    errors.append("short first target must be below the entry zone")
            if self.action == Action.OPEN_HEDGE and not self.metadata.get("hedge_exposure"):
                errors.append("hedge requires metadata.hedge_exposure")
            if self.action == Action.OPEN_SHORT and self.asset_class.lower() in {"equity", "equities", "stock", "stocks", "etf"}:
                if self.metadata.get("borrow_available") is not True or self.metadata.get("shorting_constraints_verified") is not True:
                    errors.append("cash-equity short requires verified borrow/short-sale availability")
            derivative_class = self.asset_class.lower() in {"future", "futures", "option", "options", "derivative", "derivatives", "crypto_perpetual"}
            if derivative_class:
                required_derivative = ["expiry", "margin_required"]
                errors.extend(f"derivative.{key} is required" for key in required_derivative if not self.derivative.get(key))
                if self.asset_class.lower() in {"option", "options", "derivative", "derivatives"}:
                    if not self.derivative.get("option_type"):
                        errors.append("derivative.option_type is required for options")
                    greeks = self.derivative.get("greeks")
                    if not isinstance(greeks, Mapping) or not all(k in greeks for k in ("delta", "gamma", "theta", "vega")):
                        errors.append("option Greeks delta/gamma/theta/vega are required")
                    if self.derivative.get("iv") is None:
                        errors.append("derivative.iv is required for options")
                    if self.action == Action.OPEN_SHORT and not self.derivative.get("defined_risk"):
                        errors.append("short option strategy must disclose defined_risk or an explicit risk acknowledgement")
                if self.derivative.get("lot_size") is not None and int(self.derivative["lot_size"]) != self.lot_size:
                    errors.append("ticket lot_size must match derivative contract metadata")
        else:
            if not self.portfolio_position_id and not (self.held_quantity and self.held_quantity > 0):
                errors.append("closing/trimming action requires an existing position reference or held quantity")

        if self.kind == AlertKind.MATERIAL_RISK and self.risk_severity == "NONE":
            errors.append("material-risk alert requires a non-NONE risk_severity")
        return errors


def calculate_sizing(ticket: TradeTicket) -> SizingResult:
    """Calculate quantity only when capital and risk budget are explicitly supplied.

    Risk budget is capital * risk_fraction. Estimated costs are included in
    per-unit risk. Lot rounding is conservative. Optional margin constraints
    can further reduce quantity. This function never invents capital.
    """
    missing = []
    if ticket.capital is None or ticket.capital <= 0:
        missing.append("capital")
    if ticket.risk_fraction is None or not 0 < ticket.risk_fraction <= 1:
        missing.append("risk_fraction")
    entry = ticket.entry_reference()
    if entry is None or ticket.stop_loss is None or not ticket.is_opening_trade:
        missing.append("entry_or_stop")
    if missing:
        return SizingResult(None, None, None, None, None, tuple(missing))

    gap_buffer = float(ticket.derivative.get("gap_risk_buffer_per_unit", 0.0) or 0.0)
    raw_distance = abs(entry - float(ticket.stop_loss)) * ticket.contract_multiplier
    risk_per_unit = raw_distance + ticket.estimated_cost_per_unit + max(0.0, gap_buffer)
    if not math.isfinite(risk_per_unit) or risk_per_unit <= 0:
        return SizingResult(None, None, None, None, None, ("valid_risk_per_unit",))

    budget = float(ticket.capital) * float(ticket.risk_fraction)
    quantity = math.floor((budget / risk_per_unit) / ticket.lot_size) * ticket.lot_size

    # Capital constraint for fully-funded instruments.
    notional_per_unit = entry * ticket.contract_multiplier
    if notional_per_unit > 0 and not (ticket.margin_per_unit is not None and ticket.margin_per_unit > 0):
        capital_qty = math.floor((float(ticket.capital) / notional_per_unit) / ticket.lot_size) * ticket.lot_size
        quantity = min(quantity, capital_qty)

    # If explicit margin inputs exist, cap by margin budget too.
    if ticket.margin_per_unit is not None and ticket.margin_per_unit > 0 and ticket.margin_budget is not None:
        margin_qty = math.floor((ticket.margin_budget / ticket.margin_per_unit) / ticket.lot_size) * ticket.lot_size
        quantity = min(quantity, margin_qty)

    max_loss = quantity * risk_per_unit
    capital_risk_pct = (max_loss / float(ticket.capital) * 100.0) if ticket.capital else None
    return SizingResult(quantity, budget, max_loss, capital_risk_pct, risk_per_unit)


def qualify_ticket(
    ticket: TradeTicket,
    *,
    min_confidence: float = 0.72,
    min_reward_risk: float = 1.5,
    max_source_age_seconds: float = 300.0,
    max_spread_bps: float = 50.0,
    min_liquidity_score: float = 0.25,
) -> tuple[bool, list[str]]:
    """Return whether a candidate is complete and fresh enough to alert."""
    reasons = ticket.validate()
    if ticket.kind == AlertKind.OPPORTUNITY:
        if ticket.confidence < min_confidence:
            reasons.append("confidence below actionable threshold")
        age_limit = min(max_source_age_seconds, 60.0) if ticket.horizon.strip().upper() in {"SCALP", "1M", "3M", "5M"} else max_source_age_seconds
        if ticket.source_age_seconds > age_limit:
            reasons.append("market data is stale for actionable alert")
        if ticket.spread_bps is None:
            reasons.append("spread is unverified")
        elif ticket.spread_bps > max_spread_bps:
            reasons.append("spread exceeds execution-quality threshold")
        if ticket.liquidity_score is None:
            reasons.append("liquidity is unverified")
        elif ticket.liquidity_score < min_liquidity_score:
            reasons.append("liquidity below minimum threshold")
        if ticket.is_opening_trade:
            rr = ticket.risk_reward()
            if rr is None:
                reasons.append("reward/risk cannot be calculated from supplied levels")
            elif rr < min_reward_risk:
                reasons.append("reward/risk below actionable threshold")
    return not reasons, reasons


def classify_urgency(ticket: TradeTicket) -> Urgency:
    """Classify attention urgency independently of bullish/bearish direction."""
    if ticket.kind == AlertKind.MATERIAL_RISK:
        return Urgency.P0_R if (
            ticket.risk_severity.upper() in {"CRITICAL", "URGENT"}
            or (ticket.seconds_to_expiry is not None and ticket.seconds_to_expiry <= 300)
        ) else Urgency.P1

    horizon = ticket.horizon.strip().upper()
    scalp = horizon in {"SCALP", "1M", "3M", "5M"}
    intraday = horizon in {"INTRADAY", "DAY", "15M", "30M", "1H"}
    near_expiry = ticket.seconds_to_expiry is not None and ticket.seconds_to_expiry <= 300
    if scalp and ticket.trigger_confirmed and near_expiry:
        return Urgency.P0
    if scalp or intraday:
        return Urgency.P1
    return Urgency.P2


def build_inline_keyboard(alert_id: str) -> dict[str, Any]:
    """Telegram callback buttons; a running authorized callback handler is required."""
    if not alert_id or len(alert_id.encode("utf-8")) > 32:
        raise ValueError("alert_id must be 1-32 UTF-8 bytes")
    return {
        "inline_keyboard": [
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
    }


def format_compact_alert(ticket: TradeTicket, sizing: SizingResult | None = None) -> str:
    """Compact Telegram HTML message; direction/action and urgency are explicit."""
    urgency = classify_urgency(ticket)
    icon = {Urgency.P0: "🚨", Urgency.P0_R: "🆘", Urgency.P1: "⚡", Urgency.P2: "📊"}[urgency]
    action_label = {
        Action.OPEN_LONG: "BUY TO OPEN / LONG",
        Action.OPEN_SHORT: "OPEN SHORT",
        Action.CLOSE_LONG: "SELL TO CLOSE LONG",
        Action.CLOSE_SHORT: "BUY TO CLOSE SHORT",
        Action.TRIM_LONG: "TRIM LONG",
        Action.TRIM_SHORT: "TRIM SHORT",
        Action.OPEN_HEDGE: "OPEN HEDGE",
        Action.CLOSE_HEDGE: "CLOSE HEDGE",
    }[ticket.action]
    lines = [
        f"{icon} <b>QE3 GOW {html.escape(urgency.value)} · {html.escape(ticket.kind.value)}</b>",
        f"<b>{html.escape(action_label)} — {html.escape(ticket.symbol)}</b>",
        f"{html.escape(ticket.venue)} · {html.escape(ticket.asset_class)} · {html.escape(ticket.strategy)} · {html.escape(ticket.horizon)}",
    ]
    if ticket.entry_low is not None and ticket.entry_high is not None:
        lines.append(f"Entry: {ticket.entry_low:g} – {ticket.entry_high:g} {html.escape(ticket.currency)}")
    if ticket.stop_loss is not None:
        lines.append(f"SL: {ticket.stop_loss:g} {html.escape(ticket.currency)}")
    if ticket.targets:
        lines.append("TP: " + " / ".join(f"{float(x):g}" for x in ticket.targets))
    rr = ticket.risk_reward()
    if rr is not None:
        lines.append(f"R:R: {rr:.2f}:1")
    if sizing and sizing.quantity is not None:
        lines.append(f"Qty: {sizing.quantity:g} · Max planned loss: {sizing.max_planned_loss:,.2f} {html.escape(ticket.currency)}")
        if sizing.capital_risk_pct is not None:
            lines.append(f"Capital risk: {sizing.capital_risk_pct:.2f}%")
    else:
        lines.append("Qty: NOT CALCULATED — capital/risk inputs required")
    lines.extend([
        f"Confidence: {ticket.confidence:.0%} · Data age: {ticket.source_age_seconds:.0f}s",
        f"Trigger: {html.escape(ticket.trigger)}",
        f"Invalidation: {html.escape(ticket.invalidation)}",
        f"Valid for: {ticket.validity_seconds}s · Manual execution only",
    ])
    return "\n".join(lines)


def render_detail(ticket: TradeTicket, view: str, sizing: SizingResult | None = None) -> str:
    """Render one callback detail panel from the same ticket record."""
    view = view.strip().lower()
    sections = {
        "why": ("WHY THIS TRADE", [
            ("Regime", ticket.regime), ("Catalyst", ticket.catalyst),
            ("Strategy", ticket.strategy), ("Evidence", ticket.explanation.get("evidence", "Not supplied")),
            ("Source", f"{ticket.source} · {ticket.source_timestamp}"),
        ]),
        "position": ("POSITION DETAILS", [
            ("Action", ticket.action.value), ("Venue", ticket.venue),
            ("Order approach", ticket.order_approach), ("Quantity", str(sizing.quantity) if sizing and sizing.quantity is not None else "Not calculated"),
            ("Capital", str(ticket.capital) if ticket.capital is not None else "Not supplied"),
            ("Risk fraction", str(ticket.risk_fraction) if ticket.risk_fraction is not None else "Not supplied"),
            ("Margin / leverage", f"{ticket.margin_per_unit} / {ticket.leverage}"),
        ]),
        "chart": ("CHART & LEVELS", [
            ("Entry trigger", ticket.trigger), ("Entry zone", f"{ticket.entry_low} – {ticket.entry_high}"),
            ("Stop", str(ticket.stop_loss)), ("Targets", ", ".join(map(str, ticket.targets))),
            ("Spread", f"{ticket.spread_bps} bps"), ("Liquidity score", str(ticket.liquidity_score)),
        ]),
        "risk": ("RISK & INVALIDATION", [
            ("Invalidation", ticket.invalidation), ("Cancel if", ticket.cancel_if),
            ("Maximum planned loss", str(sizing.max_planned_loss) if sizing and sizing.max_planned_loss is not None else "Not calculable"),
            ("Fees / costs per unit", str(ticket.estimated_cost_per_unit)),
            ("Derivative risks", json_safe(ticket.derivative)),
        ]),
        "ack": ("ACKNOWLEDGEMENT", [("Status", "Seen by user. This is not trade authorization.")]),
    }
    # Legacy view names remain accepted aliases for the callback actions.
    sections.setdefault("plan", sections["position"])
    sections.setdefault("levels", sections["chart"])
    if view not in sections:
        return "Unknown GOW alert detail."
    title, pairs = sections[view]
    return "<b>" + html.escape(title) + "</b>\n" + "\n".join(
        f"<b>{html.escape(k)}:</b> {html.escape(str(v))}" for k, v in pairs
    )


def json_safe(value: Any) -> str:
    """Small deterministic representation suitable for a Telegram detail panel."""
    import json
    try:
        return json.dumps(value, sort_keys=True, default=str)[:1200]
    except (TypeError, ValueError):
        return "Unavailable"
