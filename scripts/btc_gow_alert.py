"""Read-only BTC GOW scan with deduplicated Telegram notifications."""

from __future__ import annotations

import argparse
import json
import logging
import math
import os
import sys
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import requests
from filelock import FileLock, Timeout as FileLockTimeout
from dotenv import load_dotenv


REPO_ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = REPO_ROOT / "state" / "gow_btc_alert_state.json"
LOG_PATH = REPO_ROOT / "state" / "gow_btc_alert.log"
BINANCE_BASE_URL = "https://data-api.binance.vision"
COINSWITCH_SOCKET_URL = "wss://ws.coinswitch.co/"
COINSWITCH_EXCHANGE = "coinswitchx"
COINSWITCH_NAMESPACE = "/coinswitchx"
COINSWITCH_BOOK_EVENT = "FETCH_ORDER_BOOK_CS_PRO"
IST = ZoneInfo("Asia/Kolkata")

sys.path.insert(0, str(REPO_ROOT))
load_dotenv(REPO_ROOT / ".env", override=False)
from scripts.global_market_watch import alert_signature, category_threshold, fetch_world_watch, format_world_watch, market_events
from quant_ecosystem.notifications.gow_alert_details import build_inline_keyboard, format_opportunity_message, new_alert_id, save_alert_detail
if not os.getenv("TELEGRAM_BOT_TOKEN") and os.getenv("TELEGRAM_TOKEN"):
    os.environ["TELEGRAM_BOT_TOKEN"] = os.environ["TELEGRAM_TOKEN"]


class MarketDataError(RuntimeError):
    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


class TelegramAlertSender:
    """Send plain text through the existing QE3 Bot API credentials."""

    def __init__(self) -> None:
        self._token = (os.getenv("TELEGRAM_BOT_TOKEN") or os.getenv("TELEGRAM_TOKEN") or "").strip()
        self._chat_id = (os.getenv("TELEGRAM_CHAT_ID") or "").strip()

    def enabled(self) -> bool:
        return bool(self._token and self._chat_id)

    def send(self, message: str, reply_markup: dict[str, Any] | None = None) -> bool:
        if not self.enabled():
            return False
        payload = {"chat_id": self._chat_id, "text": message}
        if reply_markup:
            payload["reply_markup"] = reply_markup
        try:
            response = requests.post(
                f"https://api.telegram.org/bot{self._token}/sendMessage",
                json=payload,
                timeout=12,
            )
        except requests.RequestException:
            logging.error("Telegram delivery failed because the Bot API is unreachable")
            return False
        if response.status_code != 200:
            logging.error("Telegram delivery failed with HTTP %s", response.status_code)
            return False
        try:
            return response.json().get("ok") is True
        except (AttributeError, ValueError):
            return False

    def send_opportunity(self, detail: dict[str, Any]) -> bool:
        """Send a pre-qualified, complete, read-only opportunity with detail buttons."""
        if not self.enabled():
            return False
        payload = dict(detail)
        alert_id = str(payload.get("alert_id") or new_alert_id())
        payload["alert_id"] = alert_id
        payload["alert_type"] = "OPPORTUNITY"
        message = format_opportunity_message(payload)
        save_alert_detail(alert_id, payload)
        return self.send(
            message,
            reply_markup=build_inline_keyboard(alert_id, "OPPORTUNITY"),
        )


def _setting(name: str, default: float) -> float:
    try:
        value = float(os.getenv(name, str(default)))
    except (TypeError, ValueError) as exc:
        raise MarketDataError(f"Invalid alert setting: {name}") from exc
    if not math.isfinite(value):
        raise MarketDataError(f"Invalid alert setting: {name}")
    return value


def _binance_get(path: str, params: dict[str, str]) -> Any:
    try:
        response = requests.get(BINANCE_BASE_URL + path, params=params, timeout=12)
    except requests.RequestException as exc:
        raise MarketDataError("Binance public market-data service is unreachable") from exc
    if response.status_code != 200:
        raise MarketDataError(f"Binance market-data request returned HTTP {response.status_code}")
    try:
        return response.json()
    except ValueError as exc:
        raise MarketDataError("Binance returned an unreadable market-data response") from exc


def _latest_closed_candles(interval: str, limit: int = 6) -> list[dict[str, float]]:
    durations = {"1h": 3_600_000, "4h": 14_400_000}
    if interval not in durations:
        raise MarketDataError(f"Unsupported Binance candle interval: {interval}")
    rows = _binance_get(
        "/api/v3/klines",
        {"symbol": "BTCUSDT", "interval": interval, "limit": str(limit)},
    )
    if not isinstance(rows, list) or not rows:
        raise MarketDataError(f"Binance {interval} candles are missing")
    now_ms = int(time.time() * 1000)
    parsed: list[dict[str, float]] = []
    for row in rows:
        if not isinstance(row, (list, tuple)) or len(row) < 7:
            raise MarketDataError(f"Binance {interval} candle has an invalid row shape")
        try:
            open_time = int(row[0])
            close_time = int(row[6])
            close = float(row[4])
            high = float(row[2])
            low = float(row[3])
            open_price = float(row[1])
        except (TypeError, ValueError, OverflowError) as exc:
            raise MarketDataError(f"Binance {interval} candle contains invalid values") from exc
        values = (close, high, low, open_price)
        if not all(math.isfinite(value) and value > 0 for value in values):
            raise MarketDataError(f"Binance {interval} candle contains non-positive or non-finite prices")
        if high < max(open_price, close) or low > min(open_price, close) or low > high:
            raise MarketDataError(f"Binance {interval} candle has inconsistent OHLC values")
        if close_time < open_time or close_time - open_time >= durations[interval]:
            raise MarketDataError(f"Binance {interval} candle timestamps are invalid")
        parsed.append({"open_time": float(open_time), "close": close, "close_time": float(close_time)})
    if len(parsed) < 2:
        raise MarketDataError(f"Binance {interval} candles are missing")
    for previous, current in zip(parsed, parsed[1:]):
        if current["open_time"] <= previous["open_time"]:
            raise MarketDataError(f"Binance {interval} candles are not strictly ordered")
        if current["open_time"] - previous["open_time"] != durations[interval]:
            raise MarketDataError(f"Binance {interval} candles contain a missing or discontinuous interval")
    closed = [row for row in parsed if row["close_time"] < now_ms]
    if len(closed) < 2:
        raise MarketDataError(f"Binance {interval} candles are missing or not yet closed")
    selected = closed[-2:]
    max_age_ms = durations[interval] * 2 + 60_000
    if now_ms - selected[-1]["close_time"] > max_age_ms:
        raise MarketDataError(f"Binance {interval} latest closed candle is stale")
    return [{"close": row["close"], "close_time": row["close_time"]} for row in selected]


def _normalize_depth(data: dict[str, Any], required: bool) -> dict[str, float] | None:
    if not isinstance(data, dict):
        if not required:
            return None
        raise MarketDataError("CoinSwitch order book has an invalid payload")
    bids = data.get("bids")
    asks = data.get("asks")
    if not isinstance(bids, list) or not isinstance(asks, list) or not bids or not asks:
        if not required:
            return None
        raise MarketDataError("CoinSwitch order book is empty or malformed")

    def parse_levels(levels: list[Any], side: str) -> list[tuple[float, float]]:
        parsed: list[tuple[float, float]] = []
        for level in levels:
            if not isinstance(level, (list, tuple)) or len(level) < 2:
                raise MarketDataError(f"CoinSwitch {side} depth level has an invalid shape")
            try:
                price, quantity = float(level[0]), float(level[1])
            except (TypeError, ValueError, OverflowError) as exc:
                raise MarketDataError(f"CoinSwitch {side} depth level has invalid values") from exc
            if not math.isfinite(price) or not math.isfinite(quantity) or price <= 0 or quantity <= 0:
                raise MarketDataError(f"CoinSwitch {side} depth level is non-positive or non-finite")
            parsed.append((price, quantity))
        return parsed

    bid_levels = parse_levels(bids, "bid")
    ask_levels = parse_levels(asks, "ask")
    try:
        raw_timestamp = float(data["timestamp"])
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        raise MarketDataError("CoinSwitch order-book timestamp is invalid") from exc
    if not math.isfinite(raw_timestamp) or raw_timestamp <= 0:
        raise MarketDataError("CoinSwitch order-book timestamp is invalid")
    timestamp_ms = int(raw_timestamp)
    bid = max(price for price, _ in bid_levels)
    ask = min(price for price, _ in ask_levels)
    if ask < bid:
        raise MarketDataError("CoinSwitch order book is crossed")
    age_seconds = (int(time.time() * 1000) - timestamp_ms) / 1000
    if age_seconds < -30 or age_seconds > 120:
        if not required:
            return None
        raise MarketDataError("CoinSwitch order book is stale or timestamp is in the future")
    midpoint = (bid + ask) / 2
    return {
        "bid": bid,
        "ask": ask,
        "mid": midpoint,
        "spread_pct": ((ask - bid) / midpoint) * 100,
        "timestamp_ms": float(timestamp_ms),
    }


def _coin_switch_depths(timeout_seconds: float = 12.0) -> dict[str, dict[str, float] | None]:
    try:
        import socketio
    except ImportError as exc:
        raise MarketDataError("CoinSwitch public market-data support is not installed") from exc

    client = socketio.Client(logger=False, engineio_logger=False, reconnection=False)
    received: dict[str, dict[str, Any]] = {}
    ready = threading.Event()
    connection_error = threading.Event()

    @client.on("connect", namespace=COINSWITCH_NAMESPACE)
    def _subscribe() -> None:
        for pair in ("BTC,INR", "USDT,INR"):
            client.emit(
                COINSWITCH_BOOK_EVENT,
                {"event": "subscribe", "pair": pair},
                namespace=COINSWITCH_NAMESPACE,
            )

    @client.on("connect_error", namespace=COINSWITCH_NAMESPACE)
    def _on_connect_error(_data: Any = None) -> None:
        connection_error.set()
        ready.set()

    @client.on(COINSWITCH_BOOK_EVENT, namespace=COINSWITCH_NAMESPACE)
    def _on_book(data: Any) -> None:
        if not isinstance(data, dict):
            return
        pair = str(data.get("s") or data.get("symbol") or "").upper()
        if pair in {"BTC,INR", "USDT,INR"}:
            received[pair] = data
            if pair == "BTC,INR":
                ready.set()

    try:
        client.connect(
            COINSWITCH_SOCKET_URL,
            namespaces=[COINSWITCH_NAMESPACE],
            transports=["websocket"],
            socketio_path=f"/pro/realtime-rates-socket/spot/{COINSWITCH_EXCHANGE}",
            wait=True,
            wait_timeout=timeout_seconds,
        )
        if not ready.wait(timeout_seconds) or connection_error.is_set():
            raise MarketDataError("CoinSwitch public market-data stream did not provide an order book")
        # Give the optional USDT/INR pair a brief chance to arrive as well.
        if "USDT,INR" not in received:
            ready.clear()
            ready.wait(1.0)
    except MarketDataError:
        raise
    except Exception as exc:
        raise MarketDataError("CoinSwitch public market-data stream is unreachable") from exc
    finally:
        if client.connected:
            client.disconnect()

    btc_inr = _normalize_depth(received["BTC,INR"], required=True)
    usdt_inr = _normalize_depth(received["USDT,INR"], required=False) if "USDT,INR" in received else None
    return {"BTC/INR": btc_inr, "USDT/INR": usdt_inr}


def fetch_snapshot() -> dict[str, Any]:
    ticker = _binance_get("/api/v3/ticker/price", {"symbol": "BTCUSDT"})
    try:
        global_price = float(ticker["price"])
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        raise MarketDataError("Binance ticker response is invalid") from exc
    if not math.isfinite(global_price) or global_price <= 0:
        raise MarketDataError("Binance ticker price must be finite and positive")

    hourly = _latest_closed_candles("1h")
    four_hour = _latest_closed_candles("4h")
    venue_error = None
    try:
        books = _coin_switch_depths()
        local_book = books["BTC/INR"]
        usdt_inr_book = books["USDT/INR"]
    except MarketDataError as exc:
        # Keep global BTC alerts running, but never imply venue quality is known.
        local_book = None
        usdt_inr_book = None
        venue_error = str(exc)
    premium_pct = None
    if local_book and usdt_inr_book:
        if abs(local_book["timestamp_ms"] - usdt_inr_book["timestamp_ms"]) <= 60_000:
            global_inr = global_price * usdt_inr_book["mid"]
            if global_inr > 0 and math.isfinite(global_inr):
                premium_pct = ((local_book["mid"] / global_inr) - 1) * 100
        else:
            venue_error = "CoinSwitch BTC/INR and USDT/INR books are not synchronized"

    latest_hour, prior_hour = hourly[-1], hourly[-2]
    if prior_hour["close"] <= 0:
        raise MarketDataError("Binance candle prices are invalid")
    hour_change_pct = ((latest_hour["close"] / prior_hour["close"]) - 1) * 100
    return {
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "global_price_usd": global_price,
        "four_hour_close_usd": four_hour[-1]["close"],
        "four_hour_close_time_ms": four_hour[-1]["close_time"],
        "hour_change_pct": hour_change_pct,
        "one_hour_close_time_ms": latest_hour["close_time"],
        "local_book": local_book,
        "venue_error": venue_error,
        "premium_pct": premium_pct,
    }


def classify(snapshot: dict[str, Any]) -> dict[str, str]:
    reclaim = _setting("GOW_BTC_RECLAIM_USD", 45000.0)
    breakdown = _setting("GOW_BTC_BREAKDOWN_USD", 42700.0)
    spread_wide = _setting("GOW_SPREAD_WIDE_PCT", 2.0)
    spread_narrow = _setting("GOW_SPREAD_NARROW_PCT", 1.0)
    premium_limit = _setting("GOW_PREMIUM_WARNING_PCT", 5.0)
    if reclaim <= breakdown or spread_wide <= spread_narrow or premium_limit <= 0:
        raise MarketDataError("Alert thresholds are invalid")

    close = snapshot["four_hour_close_usd"]
    book = snapshot["local_book"]
    spread = book["spread_pct"] if book else None
    premium = snapshot["premium_pct"]
    return {
        "price_zone": "reclaimed" if close >= reclaim else "below_watch" if close <= breakdown else "between_levels",
        "spread_zone": "unavailable" if spread is None else "wide" if spread >= spread_wide else "narrow" if spread <= spread_narrow else "watch",
        "premium_zone": "unavailable" if premium is None else "dislocated" if abs(premium) >= premium_limit else "within_band",
    }


def format_message(
    snapshot: dict[str, Any],
    states: dict[str, str],
    world_watch: dict[str, Any],
    world_signature: dict[str, str],
    previous_world_signature: dict[str, str] | None = None,
    startup: bool = False,
) -> str:
    now_local = datetime.now(IST).strftime("%Y-%m-%d %H:%M IST")
    close_time = datetime.fromtimestamp(snapshot["four_hour_close_time_ms"] / 1000, tz=timezone.utc).astimezone(IST)
    close = snapshot["four_hour_close_usd"]
    reclaim = _setting("GOW_BTC_RECLAIM_USD", 45000.0)
    breakdown = _setting("GOW_BTC_BREAKDOWN_USD", 42700.0)
    book = snapshot["local_book"]
    premium = snapshot["premium_pct"]
    premium_text = "unavailable" if premium is None else f"{premium:.2f}%"
    premium_label = "USDT-implied cross versus Binance BTC/USDT"
    header = "QE3 GOW global market monitoring started" if startup else "QE3 GOW global market update"
    if book:
        venue_line = (
            f"CoinSwitch BTC/INR best bid/ask: INR {book['bid']:,.0f} / {book['ask']:,.0f}\n"
            f"CoinSwitch book spread: {book['spread_pct']:.2f}% ({states['spread_zone']})"
        )
    else:
        venue_line = f"CoinSwitch BTC/INR order book: unavailable ({snapshot['venue_error'] or 'no snapshot'})"
    return (
        f"{header} - {now_local}\n"
        f"Binance BTC/USDT: ${snapshot['global_price_usd']:,.2f}\n"
        f"Last closed 4h: ${close:,.2f} at {close_time:%H:%M IST}; "
        f"last 1h move: {snapshot['hour_change_pct']:.2f}%\n"
        f"{venue_line}\n"
        f"{premium_label}: {premium_text} ({states['premium_zone']})\n"
        f"4h watch levels: reclaim ${reclaim:,.0f}; breakdown ${breakdown:,.0f} "
        f"({states['price_zone']})\n\n"
        f"{format_world_watch(world_watch, world_signature, previous_world_signature, _setting)}\n\n"
        "Read-only monitoring. No order was placed."
    )



def _notification_type(
    snapshot: dict[str, Any],
    states: dict[str, str],
    world_signature: dict[str, str],
    state: dict[str, Any],
    recovering: bool = False,
    force: bool = False,
) -> str:
    if recovering:
        return "DATA_RECOVERY"
    entered, cleared = market_events(world_signature, state.get("world_alert_signature"))
    if entered or cleared:
        return "MARKET_MOVE"
    if force:
        return "MARKET_STATE"
    if not state.get("last_sent_at"):
        return "HEARTBEAT"
    if state.get("notified_states") != states:
        return "MARKET_STATE"
    previous_price = float(state.get("last_observed_price", 0) or 0)
    if previous_price > 0:
        price_move = abs(snapshot["global_price_usd"] / previous_price - 1) * 100
        if price_move >= 2.5:
            return "MARKET_STATE"
    previous_premium = state.get("last_observed_premium")
    if snapshot["premium_pct"] is not None and previous_premium is not None:
        if abs(snapshot["premium_pct"] - float(previous_premium)) >= 2.5:
            return "MARKET_STATE"
    if state.get("world_alert_signature") != world_signature:
        return "MARKET_STATE"
    return "HEARTBEAT"


def _ms_to_iso(value: Any) -> str | None:
    try:
        stamp = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if not math.isfinite(stamp) or stamp <= 0:
        return None
    return datetime.fromtimestamp(stamp / 1000, tz=timezone.utc).isoformat()


def _move_tier(move_pct: Any, threshold: Any) -> int:
    try:
        ratio = abs(float(move_pct)) / float(threshold)
    except (TypeError, ValueError, OverflowError, ZeroDivisionError):
        return 1
    if not math.isfinite(ratio) or ratio <= 0:
        return 1
    return min(3, int(ratio) + 1)


def _blank_symbol_record() -> dict[str, Any]:
    return {
        "member": False, "direction": None, "tier": 0,
        "entered_at": None, "cleared_at": None,
        "last_alerted_at": None, "last_alerted_direction": None, "last_alerted_tier": None,
    }


def _update_symbol_membership(
    symbol_state: dict[str, Any],
    world_signature: dict[str, str],
    world_watch: dict[str, Any],
    now_iso: str,
) -> dict[str, set[str]]:
    """Update durable per-symbol membership from this scan's observations.

    Runs every scan, independent of whether an alert is sent or suppressed,
    and must run before ``world_alert_signature`` is overwritten. Safeguards:
    a whole-feed outage (``feed == "unavailable"``) changes nothing, and an
    individual symbol with missing/invalid data (no usable ``move_pct``)
    keeps its prior membership instead of being cleared. Entry/clear history
    (``entered_at``/``cleared_at``) is written only here, never by cooldown.
    """
    events: dict[str, set[str]] = {"entered": set(), "cleared": set(), "reversal": set(), "escalation": set(), "reentry": set()}
    if not isinstance(world_signature, dict) or world_signature.get("feed") == "unavailable":
        return events
    items = world_watch.get("items", []) if isinstance(world_watch, dict) else []
    by_symbol = {item.get("symbol"): item for item in items if isinstance(item, dict)}
    current = {symbol: direction for symbol, direction in world_signature.items() if symbol != "feed"}
    for symbol, direction in current.items():
        record = symbol_state.setdefault(symbol, _blank_symbol_record())
        if not isinstance(record, dict):
            record = _blank_symbol_record()
            symbol_state[symbol] = record
        was_member = record.get("member") is True
        item = by_symbol.get(symbol)
        if isinstance(item, dict) and item.get("move_pct") is not None:
            try:
                threshold = category_threshold(item.get("category", "custom"), _setting)
            except (ValueError, MarketDataError):
                threshold = None
            tier = _move_tier(item["move_pct"], threshold) if threshold else (record.get("tier") if was_member else 1)
        else:
            tier = record.get("tier") if was_member else 1
        if not isinstance(tier, int) or isinstance(tier, bool) or tier < 1:
            tier = 1
        if not was_member:
            if record.get("cleared_at"):
                events["reentry"].add(symbol)
            record["entered_at"] = now_iso
            events["entered"].add(symbol)
        elif record.get("direction") and record["direction"] != direction:
            events["reversal"].add(symbol)
        if was_member and isinstance(record.get("tier"), int) and tier > record["tier"]:
            events["escalation"].add(symbol)
        record["member"] = True
        record["direction"] = direction
        record["tier"] = tier
    for symbol, record in list(symbol_state.items()):
        if not isinstance(record, dict) or record.get("member") is not True or symbol in current:
            continue
        item = by_symbol.get(symbol)
        if item is None or item.get("move_pct") is None:
            continue  # missing/invalid observation: preserve membership
        record["member"] = False
        record["cleared_at"] = now_iso
        events["cleared"].add(symbol)
    return events


def _symbol_cooled_down(
    symbol: str,
    symbol_state: dict[str, Any],
    events: dict[str, set[str]],
    now: datetime,
    cooldown_minutes: float,
) -> bool:
    """True only for a same-direction, same-or-lower-tier repeat in-window.

    Reversal, tier escalation above the last alerted tier, and re-entry
    always bypass; recovery bypasses at the caller level.
    """
    record = symbol_state.get(symbol)
    if not isinstance(record, dict):
        return False
    if symbol in events.get("reentry", set()) or symbol in events.get("reversal", set()):
        return False
    last_direction = record.get("last_alerted_direction")
    if not last_direction or record.get("direction") != last_direction:
        return False
    last_tier = record.get("last_alerted_tier")
    tier = record.get("tier")
    if isinstance(last_tier, int) and isinstance(tier, int) and tier > last_tier:
        return False
    last_at = record.get("last_alerted_at")
    if not last_at:
        return False
    try:
        elapsed = (now - datetime.fromisoformat(last_at)).total_seconds()
    except (TypeError, ValueError):
        return False
    return 0 <= elapsed < cooldown_minutes * 60


def _cooldown_suppresses_world(
    world_signature: dict[str, str],
    previous_world_signature: dict[str, str] | None,
    symbol_state: dict[str, Any],
    events: dict[str, set[str]],
    now: datetime,
    cooldown_minutes: float,
) -> bool:
    """True when the only world change is cooled-down repeat entries."""
    entered, cleared = market_events(world_signature, previous_world_signature)
    if cleared or events.get("cleared") or not entered:
        return False
    return all(
        _symbol_cooled_down(symbol, symbol_state, events, now, cooldown_minutes)
        for symbol in entered
    )


def _valid_symbol_state(value: Any) -> bool:
    if not isinstance(value, dict):
        return False
    allowed = {
        "member", "direction", "tier", "entered_at", "cleared_at",
        "last_alerted_at", "last_alerted_direction", "last_alerted_tier",
    }
    for symbol, record in value.items():
        if not isinstance(symbol, str) or not isinstance(record, dict) or set(record) - allowed:
            return False
        if "member" in record and not isinstance(record["member"], bool):
            return False
        for key in ("direction", "last_alerted_direction"):
            if key in record and record[key] not in ("up", "down", None):
                return False
        for key in ("tier", "last_alerted_tier"):
            field = record.get(key)
            if key in record and field is not None and (
                isinstance(field, bool) or not isinstance(field, int) or field < 0
            ):
                return False
        for key in ("entered_at", "cleared_at", "last_alerted_at"):
            field = record.get(key)
            if field is None:
                continue
            if not isinstance(field, str):
                return False
            try:
                parsed = datetime.fromisoformat(field)
            except ValueError:
                return False
            if parsed.tzinfo is None:
                return False
    return True


def _build_market_detail(
    alert_id: str,
    alert_type: str,
    snapshot: dict[str, Any],
    states: dict[str, str],
    world_watch: dict[str, Any],
    world_signature: dict[str, str],
    previous_world_signature: dict[str, str] | None,
) -> dict[str, Any]:
    items = world_watch.get("items", [])
    by_symbol = {item.get("symbol"): item for item in items if isinstance(item, dict)}
    triggered = []
    for symbol in world_signature:
        if symbol == "feed":
            continue
        item = by_symbol.get(symbol)
        if not item or item.get("move_pct") is None:
            continue
        threshold = category_threshold(item.get("category", "custom"), _setting)
        age_hours = item.get("age_hours")
        triggered.append({
            "symbol": symbol,
            "label": item.get("label", symbol),
            "category": item.get("category", "custom"),
            "move_pct": float(item["move_pct"]),
            "tier": _move_tier(item["move_pct"], threshold),
            "confirm_4h": item.get("confirm_4h", "UNKNOWN"),
            "confirm_basis": item.get("confirm_basis", "none"),
            "price": item.get("price"),
            "bar_end_utc": item.get("bar_end_utc"),
            "threshold_pct": float(threshold),
            "age_minutes": round(float(age_hours) * 60) if isinstance(age_hours, (int, float)) else None,
            "status": item.get("status", "unknown"),
        })
    # Rank by threshold-relative magnitude (never a confidence score).
    triggered.sort(key=lambda move: (-(abs(move["move_pct"]) / move["threshold_pct"]) if move["threshold_pct"] > 0 else 0.0, move["symbol"]))
    entered, cleared = market_events(world_signature, previous_world_signature)
    cleared_labels = [by_symbol.get(symbol, {}).get("label", symbol) for symbol in cleared]
    reclaim = _setting("GOW_BTC_RECLAIM_USD", 45000.0)
    breakdown = _setting("GOW_BTC_BREAKDOWN_USD", 42700.0)
    book = snapshot.get("local_book")
    usable = sum(item.get("move_pct") is not None for item in items)
    active = sum(item.get("status") == "active" for item in items)
    # Provenance is per feed/symbol: no cross-feed timestamp is presented as
    # if every source were equally fresh. The only aggregate is the oldest
    # triggered evidence, labelled as such.
    world_evidence = {
        move["symbol"]: {
            "source": "yahoo_1h",
            "bar_end_utc": move["bar_end_utc"],
            "status": move["status"],
            "confirm_4h": move["confirm_4h"],
            "confirm_basis": move["confirm_basis"],
        }
        for move in triggered
    }
    evidence_stamps = []
    for move in triggered:
        if move["bar_end_utc"]:
            try:
                evidence_stamps.append(datetime.fromisoformat(move["bar_end_utc"]))
            except ValueError:
                continue
    return {
        "alert_id": alert_id,
        "alert_type": alert_type,
        "track": "MARKET_OBSERVATION",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "triggered_moves": triggered,
        "world_evidence": world_evidence,
        "btc_evidence": {
            "binance_4h_close_utc": _ms_to_iso(snapshot.get("four_hour_close_time_ms")),
            "binance_1h_close_utc": _ms_to_iso(snapshot.get("one_hour_close_time_ms")),
            "coinswitch_book_utc": _ms_to_iso(book.get("timestamp_ms")) if book else None,
        },
        "oldest_triggered_evidence_utc": min(evidence_stamps).isoformat() if evidence_stamps else None,
        "entered_symbols": entered,
        "cleared_moves": cleared_labels,
        "btc": {
            "price_usd": snapshot.get("global_price_usd"),
            "hour_change_pct": snapshot.get("hour_change_pct"),
            "four_hour_close_usd": snapshot.get("four_hour_close_usd"),
            "four_hour_close_time_ms": snapshot.get("four_hour_close_time_ms"),
            "price_zone": states.get("price_zone"),
            "reclaim_usd": reclaim,
            "breakdown_usd": breakdown,
        },
        "venue": {
            "status": "available" if book else "unavailable",
            "reason": snapshot.get("venue_error") or ("Valid CoinSwitch order book received" if book else "No CoinSwitch order book snapshot"),
            "spread_pct": book.get("spread_pct") if book else None,
            "premium_pct": snapshot.get("premium_pct"),
            "spread_zone": states.get("spread_zone"),
            "premium_zone": states.get("premium_zone"),
        },
        "world_watch": {
            "configured_count": world_watch.get("configured_count", len(items)),
            "usable_count": usable,
            "active_count": active,
        },
    }


def _format_notification_message(
    alert_type: str,
    snapshot: dict[str, Any],
    states: dict[str, str],
    detail: dict[str, Any] | None,
) -> str:
    now_local = datetime.now(IST).strftime("%Y-%m-%d %H:%M IST")
    reclaim = _setting("GOW_BTC_RECLAIM_USD", 45000.0)
    breakdown = _setting("GOW_BTC_BREAKDOWN_USD", 42700.0)
    book = snapshot.get("local_book")
    world = (detail or {}).get("world_watch", {})
    configured = world.get("configured_count", 0)
    usable = world.get("usable_count", 0)
    active = world.get("active_count", 0)
    moves = (detail or {}).get("triggered_moves", [])
    cleared = (detail or {}).get("cleared_moves", [])

    if alert_type == "HEARTBEAT":
        heading = "🟢 QE3 GOW · HEARTBEAT"
    elif alert_type == "DATA_RECOVERY":
        heading = "🟢 QE3 GOW · DATA FEED RECOVERED"
    elif alert_type == "MARKET_MOVE":
        heading = "🌍 QE3 GOW · MARKET MOVE"
    else:
        heading = "🌍 QE3 GOW · MARKET UPDATE"

    lines = [f"{heading} · {now_local}"]

    # Put the event that caused the notification first; keep the first screen
    # short enough to understand without opening a long global-market report.
    if moves:
        for item in moves[:5]:
            lines.append(
                f"⚡ {item['label']} {item['move_pct']:+.2f}% "
                f"(threshold {item['threshold_pct']:g}%)"
            )
    elif alert_type == "HEARTBEAT":
        lines.append("No new global threshold-crossing move.")
    else:
        lines.append("No new global threshold-crossing move in this update.")

    if cleared:
        lines.append("Cleared: " + ", ".join(cleared[:4]))

    lines.extend([
        f"BTC/USDT ${snapshot['global_price_usd']:,.2f} · 1H {snapshot['hour_change_pct']:+.2f}%",
        f"BTC 4H close ${snapshot['four_hour_close_usd']:,.2f} · {states['price_zone']}",
        f"BTC 4H levels: reclaim ${reclaim:,.0f} / breakdown ${breakdown:,.0f}",
    ])

    if book:
        lines.append(f"BTC/INR venue spread {book['spread_pct']:.2f}% ({states['spread_zone']})")
    else:
        lines.append("BTC/INR venue data: UNAVAILABLE")

    if configured:
        lines.append(f"Global watch: {usable}/{configured} usable · {active} active")

    if alert_type in {"MARKET_MOVE", "MARKET_STATE"}:
        lines.append("Market observation only · not a qualified trade setup.")
    else:
        lines.append("No qualified trade setup generated by this watcher.")

    lines.append("Read-only · no order placed.")
    return "\n".join(lines)

def _load_state() -> dict[str, Any]:
    try:
        raw = STATE_PATH.read_text(encoding="utf-8")
    except FileNotFoundError:
        return {"schema_version": 1}
    except OSError as exc:
        raise MarketDataError("GOW state file cannot be read") from exc
    def reject_json_constant(value: str):
        raise ValueError(f"Non-standard JSON constant: {value}")

    try:
        state = json.loads(raw, parse_constant=reject_json_constant)
    except (json.JSONDecodeError, ValueError) as exc:
        raise MarketDataError("GOW state file contains malformed or non-standard JSON; preserve it for inspection") from exc
    if not isinstance(state, dict):
        raise MarketDataError("GOW state file must contain a JSON object")
    allowed_fields = {
        "schema_version", "last_sent_at", "notified_states", "last_error",
        "last_observed_at", "last_observed_price", "last_observed_premium",
        "world_alert_signature", "symbol_state",
    }
    unknown_fields = set(state) - allowed_fields
    if unknown_fields:
        raise MarketDataError("GOW state file contains unsupported fields: " + ", ".join(sorted(unknown_fields)))
    if "schema_version" in state and (type(state["schema_version"]) is not int or state["schema_version"] != 1):
        raise MarketDataError("GOW state file has an unsupported schema version")
    dict_fields = ("notified_states", "world_alert_signature")
    for key in dict_fields:
        if key in state and (not isinstance(state[key], dict) or not all(
            isinstance(k, str) and isinstance(v, str) for k, v in state[key].items()
        )):
            raise MarketDataError(f"GOW state field {key} has an invalid schema")
    for key in ("last_sent_at", "last_observed_at", "last_error"):
        if key in state and state[key] is not None and not isinstance(state[key], str):
            raise MarketDataError(f"GOW state field {key} must be text")
    for key in ("last_observed_price", "last_observed_premium"):
        value = state.get(key)
        if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float))
                                  or not math.isfinite(float(value))):
            raise MarketDataError(f"GOW state field {key} must be a finite number or null")
    if state.get("last_observed_price") is not None and state["last_observed_price"] <= 0:
        raise MarketDataError("GOW state last_observed_price must be positive")
    if "symbol_state" in state and not _valid_symbol_state(state["symbol_state"]):
        raise MarketDataError("GOW state field symbol_state has an invalid schema")
    for key in ("last_sent_at", "last_observed_at"):
        if state.get(key):
            try:
                parsed_timestamp = datetime.fromisoformat(state[key])
            except ValueError as exc:
                raise MarketDataError(f"GOW state {key} is not a valid timestamp") from exc
            if parsed_timestamp.tzinfo is None:
                raise MarketDataError(f"GOW state {key} must include a timezone")
    state["schema_version"] = 1
    return state


def _save_state(state: dict[str, Any]) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    temp_name = None
    try:
        payload = json.dumps(state, sort_keys=True, allow_nan=False)
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=STATE_PATH.parent,
            prefix=STATE_PATH.name + ".", suffix=".tmp", delete=False,
        ) as handle:
            temp_name = handle.name
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, STATE_PATH)
    except (OSError, TypeError, ValueError) as exc:
        if temp_name:
            try:
                os.unlink(temp_name)
            except OSError:
                pass
        raise MarketDataError("GOW state could not be saved atomically") from exc


def _should_notify(
    snapshot: dict[str, Any],
    states: dict[str, str],
    world_signature: dict[str, str],
    state: dict[str, Any],
    suppress_world: bool = False,
) -> bool:
    previous_states = state.get("notified_states")
    signature_changed = previous_states != states
    # Cooldown suppresses only the world-move trigger; BTC state, price,
    # premium and heartbeat triggers are unaffected.
    world_signature_changed = not suppress_world and state.get("world_alert_signature") != world_signature
    last_sent = state.get("last_sent_at")
    heartbeat_hours = max(1.0, _setting("GOW_HEARTBEAT_HOURS", 6.0))
    if not last_sent:
        return True
    try:
        elapsed = datetime.now(timezone.utc) - datetime.fromisoformat(last_sent)
    except (TypeError, ValueError):
        return True
    previous_price = float(state.get("last_observed_price", 0) or 0)
    price_move = abs(snapshot["global_price_usd"] / previous_price - 1) * 100 if previous_price > 0 else 0
    previous_premium = state.get("last_observed_premium")
    premium_move = (
        abs(snapshot["premium_pct"] - float(previous_premium))
        if snapshot["premium_pct"] is not None and previous_premium is not None
        else 0
    )
    return (
        signature_changed
        or world_signature_changed
        or price_move >= 2.5
        or premium_move >= 2.5
        or elapsed.total_seconds() >= heartbeat_hours * 3600
    )


def _configure_logging() -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.FileHandler(LOG_PATH, encoding="utf-8"), logging.StreamHandler(sys.stdout)],
    )


def _run_scan(args: argparse.Namespace) -> int:
    try:
        state = _load_state()
    except MarketDataError as exc:
        logging.error("GOW state validation failed; state file preserved: %s", exc)
        return 1
    notifier = TelegramAlertSender()
    if not args.dry_run and not notifier.enabled():
        logging.error("Telegram sender is not configured")
        return 1

    try:
        snapshot = fetch_snapshot()
        states = classify(snapshot)
    except MarketDataError as exc:
        reason = str(exc)
        logging.error("GOW scan could not complete: %s", reason)
        if not args.dry_run and notifier.enabled() and state.get("last_error") != reason:
            if notifier.send(f"QE3 BTC GOW data warning · {datetime.now(IST):%Y-%m-%d %H:%M IST}\n{reason}\nNo order was placed."):
                state["last_error"] = reason
                _save_state(state)
        return 1
    except Exception:
        logging.exception("GOW scan could not complete because of an unexpected internal error")
        if not args.dry_run and notifier.enabled() and state.get("last_error") != "unexpected_internal_error":
            if notifier.send(f"QE3 GOW SYSTEM ERROR · {datetime.now(IST):%Y-%m-%d %H:%M IST}\nUnexpected internal error. Check the local GOW log. No order was placed."):
                state["last_error"] = "unexpected_internal_error"
                _save_state(state)
        return 1

    world_watch = fetch_world_watch()
    try:
        world_signature = alert_signature(world_watch, _setting)
    except (ValueError, MarketDataError) as exc:
        logging.error("GOW market alert configuration is invalid: %s", exc)
        return 1

    if args.dry_run:
        print(format_message(snapshot, states, world_watch, world_signature, state.get("world_alert_signature"), startup=not bool(state.get("last_sent_at"))))
        return 0

    recovering = bool(state.get("last_error"))
    # Durable membership is updated before world_alert_signature is
    # overwritten below and regardless of send/suppress outcome, so
    # suppressed symbols keep their entry/clear history.
    symbol_state = state.get("symbol_state") if isinstance(state.get("symbol_state"), dict) else {}
    scan_now = datetime.now(timezone.utc)
    membership_events = _update_symbol_membership(
        symbol_state, world_signature, world_watch, scan_now.isoformat()
    )
    state["symbol_state"] = symbol_state
    try:
        cooldown_minutes = _setting("GOW_SYMBOL_COOLDOWN_MIN", 60.0)
        if cooldown_minutes <= 0:
            raise MarketDataError("Invalid alert setting: GOW_SYMBOL_COOLDOWN_MIN")
    except MarketDataError:
        cooldown_minutes = 60.0
    suppress_world = not args.force and not recovering and _cooldown_suppresses_world(
        world_signature,
        state.get("world_alert_signature"),
        symbol_state,
        membership_events,
        scan_now,
        cooldown_minutes,
    )
    should_send = args.force or recovering or _should_notify(
        snapshot, states, world_signature, state, suppress_world=suppress_world
    )
    if should_send:
        alert_type = _notification_type(
            snapshot, states, world_signature, state,
            recovering=recovering, force=args.force,
        )
        alert_id = new_alert_id()
        detail = _build_market_detail(
            alert_id=alert_id,
            alert_type=alert_type,
            snapshot=snapshot,
            states=states,
            world_watch=world_watch,
            world_signature=world_signature,
            previous_world_signature=state.get("world_alert_signature"),
        )
        reply_markup = None
        if alert_type in {"MARKET_MOVE", "MARKET_STATE"}:
            try:
                save_alert_detail(alert_id, detail)
            except (OSError, TypeError, ValueError):
                logging.exception("GOW alert detail could not be saved; interactive alert not sent")
                return 1
            reply_markup = build_inline_keyboard(alert_id, alert_type)

        message = _format_notification_message(alert_type, snapshot, states, detail)
        if recovering:
            message = "GOW data feed recovered.\n" + message
        if not notifier.send(message, reply_markup=reply_markup):
            logging.error("Telegram delivery failed; will retry on the next scheduled scan")
            return 1
        state["last_sent_at"] = datetime.now(timezone.utc).isoformat()
        state["notified_states"] = states
        state.pop("last_error", None)
        for move in detail.get("triggered_moves", []):
            record = symbol_state.get(move.get("symbol"))
            if isinstance(record, dict):
                record["last_alerted_at"] = scan_now.isoformat()
                record["last_alerted_direction"] = world_signature.get(move.get("symbol"))
                record["last_alerted_tier"] = move.get("tier")
        logging.info("Telegram GOW alert delivered")
        logging.info("GOW notification type=%s alert_id=%s", alert_type, alert_id if reply_markup else "none")
    else:
        logging.info("Scan complete; no material alert change")

    state["last_observed_at"] = snapshot["observed_at"]
    state["last_observed_price"] = snapshot["global_price_usd"]
    state["last_observed_premium"] = snapshot["premium_pct"]
    state["world_alert_signature"] = world_signature
    _save_state(state)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only QE3 GOW world-market monitor with BTC GOW checks")
    parser.add_argument("--dry-run", action="store_true", help="Fetch and print a report without sending or saving state")
    parser.add_argument("--force", action="store_true", help="Send a report even when no alert state changed")
    args = parser.parse_args()
    _configure_logging()
    lock = FileLock(str(STATE_PATH) + ".lock")
    try:
        with lock.acquire(timeout=0):
            return _run_scan(args)
    except FileLockTimeout:
        logging.warning("Another GOW scan is already running; this invocation exits without changing state")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
