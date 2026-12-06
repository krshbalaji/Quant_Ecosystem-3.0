"""Read-only BTC GOW scan with deduplicated Telegram notifications."""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import requests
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
from scripts.global_market_watch import alert_signature, fetch_world_watch, format_world_watch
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

    def send(self, message: str) -> bool:
        if not self.enabled():
            return False
        try:
            response = requests.post(
                f"https://api.telegram.org/bot{self._token}/sendMessage",
                json={"chat_id": self._chat_id, "text": message},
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


def _setting(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except (TypeError, ValueError) as exc:
        raise MarketDataError(f"Invalid alert setting: {name}") from exc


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


def _latest_closed_candles(interval: str, limit: int = 4) -> list[dict[str, float]]:
    rows = _binance_get(
        "/api/v3/klines",
        {"symbol": "BTCUSDT", "interval": interval, "limit": str(limit)},
    )
    now_ms = int(time.time() * 1000)
    closed = [row for row in rows if len(row) >= 7 and int(row[6]) <= now_ms]
    if len(closed) < 2:
        raise MarketDataError(f"Binance {interval} candles are missing or stale")
    selected = closed[-2:]
    return [
        {
            "close": float(row[4]),
            "close_time": float(row[6]),
        }
        for row in selected
    ]


def _normalize_depth(data: dict[str, Any], required: bool) -> dict[str, float] | None:
    bids = data.get("bids") or []
    asks = data.get("asks") or []
    if not bids or not asks:
        if not required:
            return None
        raise MarketDataError("CoinSwitch order book is empty")
    try:
        bid = max(float(level[0]) for level in bids)
        ask = min(float(level[0]) for level in asks)
        timestamp_ms = int(data["timestamp"])
    except (KeyError, TypeError, ValueError, IndexError) as exc:
        raise MarketDataError("CoinSwitch order-book fields are invalid") from exc
    if bid <= 0 or ask <= 0 or ask < bid:
        raise MarketDataError("CoinSwitch order book has invalid prices")
    age_seconds = (int(time.time() * 1000) - timestamp_ms) / 1000
    if age_seconds < -60 or age_seconds > 900:
        if not required:
            return None
        raise MarketDataError("CoinSwitch order book is stale")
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
    except (KeyError, TypeError, ValueError) as exc:
        raise MarketDataError("Binance ticker response is invalid") from exc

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
        global_inr = global_price * usdt_inr_book["mid"]
        if global_inr > 0:
            premium_pct = ((local_book["mid"] / global_inr) - 1) * 100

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
    if reclaim <= breakdown or spread_wide <= spread_narrow:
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


def _load_state() -> dict[str, Any]:
    try:
        return json.loads(STATE_PATH.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return {}


def _save_state(state: dict[str, Any]) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    temp_path = STATE_PATH.with_suffix(".tmp")
    temp_path.write_text(json.dumps(state, sort_keys=True), encoding="utf-8")
    temp_path.replace(STATE_PATH)


def _should_notify(
    snapshot: dict[str, Any],
    states: dict[str, str],
    world_signature: dict[str, str],
    state: dict[str, Any],
) -> bool:
    previous_states = state.get("notified_states")
    signature_changed = previous_states != states
    world_signature_changed = state.get("world_alert_signature") != world_signature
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


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only QE3 GOW world-market monitor with BTC GOW checks")
    parser.add_argument("--dry-run", action="store_true", help="Fetch and print a report without sending or saving state")
    parser.add_argument("--force", action="store_true", help="Send a report even when no alert state changed")
    args = parser.parse_args()
    _configure_logging()
    notifier = TelegramAlertSender()
    state = _load_state()
    if not notifier.enabled():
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
        logging.error("GOW scan could not complete because of an unexpected internal error")
        if not args.dry_run and notifier.enabled() and state.get("last_error") != "unexpected_internal_error":
            if notifier.send(f"QE3 BTC GOW data warning · {datetime.now(IST):%Y-%m-%d %H:%M IST}\nUnexpected internal error. Check the local GOW log. No order was placed."):
                state["last_error"] = "unexpected_internal_error"
                _save_state(state)
        return 1

    # Keep the existing BTC feed alive when the independent world feed is unavailable.
    world_watch = fetch_world_watch()
    try:
        world_signature = alert_signature(world_watch, _setting)
    except (ValueError, MarketDataError) as exc:
        logging.error("GOW market alert configuration is invalid: %s", exc)
        return 1

    if args.dry_run:
        print(format_message(snapshot, states, world_watch, world_signature, state.get("world_alert_signature"), startup=not bool(state)))
        return 0

    recovering = bool(state.get("last_error"))
    should_send = args.force or recovering or _should_notify(snapshot, states, world_signature, state)
    if should_send:
        message = format_message(snapshot, states, world_watch, world_signature, state.get("world_alert_signature"), startup=not bool(state.get("last_sent_at")))
        if recovering:
            message = "GOW data feed recovered.\n" + message
        if not notifier.send(message):
            logging.error("Telegram delivery failed; will retry on the next scheduled scan")
            return 1
        state["last_sent_at"] = datetime.now(timezone.utc).isoformat()
        state["notified_states"] = states
        state.pop("last_error", None)
        logging.info("Telegram GOW alert delivered")
    else:
        logging.info("Scan complete; no material alert change")

    state["last_observed_at"] = snapshot["observed_at"]
    state["last_observed_price"] = snapshot["global_price_usd"]
    state["last_observed_premium"] = snapshot["premium_pct"]
    state["world_alert_signature"] = world_signature
    _save_state(state)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
