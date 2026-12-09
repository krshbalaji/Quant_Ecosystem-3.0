"""Read-only, representative world-market watch for the interim GOW alerts."""

from __future__ import annotations

import math
import os
from datetime import datetime, timedelta, timezone
from typing import Any


# Representative benchmarks, rather than every listed security in every country.
# Yahoo Finance symbols are used only for public market-data reads.
DEFAULT_MARKETS: tuple[tuple[str, str, str], ...] = (
    ("^GSPC", "US S&P 500", "index"),
    ("^IXIC", "US Nasdaq Composite", "index"),
    ("^DJI", "US Dow Jones", "index"),
    ("^RUT", "US Russell 2000", "index"),
    ("^STOXX50E", "Euro Stoxx 50", "index"),
    ("^FTSE", "UK FTSE 100", "index"),
    ("^GDAXI", "Germany DAX", "index"),
    ("^FCHI", "France CAC 40", "index"),
    ("^N225", "Japan Nikkei 225", "index"),
    ("^HSI", "Hong Kong Hang Seng", "index"),
    ("000001.SS", "China Shanghai Composite", "index"),
    ("^NSEI", "India Nifty 50", "index"),
    ("^BSESN", "India Sensex", "index"),
    ("^AXJO", "Australia ASX 200", "index"),
    ("^KS11", "South Korea KOSPI", "index"),
    ("EURUSD=X", "EUR/USD", "fx"),
    ("GBPUSD=X", "GBP/USD", "fx"),
    ("USDJPY=X", "USD/JPY", "fx"),
    ("USDCNH=X", "USD/CNH", "fx"),
    ("USDINR=X", "USD/INR", "fx"),
    ("AUDUSD=X", "AUD/USD", "fx"),
    ("GC=F", "Gold", "commodity"),
    ("SI=F", "Silver", "commodity"),
    ("CL=F", "WTI crude oil", "commodity"),
    ("BZ=F", "Brent crude oil", "commodity"),
    ("NG=F", "Natural gas", "commodity"),
    ("HG=F", "Copper", "commodity"),
    ("^VIX", "US VIX volatility", "volatility"),
    ("ETH-USD", "Ether", "crypto"),
    ("SOL-USD", "Solana", "crypto"),
    ("XRP-USD", "XRP", "crypto"),
)

_BY_SYMBOL = {symbol: (label, category) for symbol, label, category in DEFAULT_MARKETS}
_CATEGORY_LABELS = {
    "index": "Equity indices",
    "fx": "Foreign exchange",
    "commodity": "Commodities",
    "volatility": "Volatility",
    "crypto": "Crypto",
    "custom": "Custom symbols",
}
_FRESHNESS_HOURS = {
    "index": 36.0,
    "fx": 18.0,
    "commodity": 18.0,
    "volatility": 36.0,
    "crypto": 3.0,
    "custom": 18.0,
}


def configured_markets() -> list[dict[str, str]]:
    """Return the default world watch or a bounded GOW_SYMBOLS override."""
    override = os.getenv("GOW_SYMBOLS", "").strip()
    symbols = [part.strip().upper() for part in override.split(",") if part.strip()] if override else [
        symbol for symbol, _, _ in DEFAULT_MARKETS
    ]

    result: list[dict[str, str]] = []
    seen: set[str] = set()
    for symbol in symbols:
        if symbol in seen or len(result) >= 50:
            continue
        if len(symbol) > 24 or not all(ch.isalnum() or ch in "^=.-" for ch in symbol):
            continue
        seen.add(symbol)
        label, category = _BY_SYMBOL.get(symbol, (symbol, "custom"))
        result.append({"symbol": symbol, "label": label, "category": category})
    return result


def _ticker_frame(data: Any, symbol: str, requested_count: int) -> Any:
    columns = getattr(data, "columns", None)
    if columns is None:
        return data
    if getattr(columns, "nlevels", 1) > 1:
        for level in range(columns.nlevels):
            values = {str(value).upper() for value in columns.get_level_values(level)}
            if symbol in values:
                try:
                    return data.xs(symbol, axis=1, level=level, drop_level=True)
                except (KeyError, TypeError, ValueError):
                    continue
        return data if requested_count == 1 else None
    return data


def _close_column(frame: Any) -> Any:
    for column in getattr(frame, "columns", []):
        if str(column).strip().lower() == "close":
            return frame[column]
    return None


def _as_utc(value: Any) -> datetime:
    if hasattr(value, "to_pydatetime"):
        value = value.to_pydatetime()
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _one_hour_move(
    frame: Any, now: datetime, category: str
) -> tuple[float, float, datetime, str] | None:
    """Validate provider ordering and closed bars before calculating a move."""
    closes = _close_column(frame)
    if closes is None:
        return None
    points: list[tuple[datetime, float]] = []
    try:
        entries = list(closes.items())
    except (AttributeError, TypeError):
        return None
    try:
        for stamp, raw_price in entries:
            price = float(raw_price)
            bar_start = _as_utc(stamp)
            if not math.isfinite(price) or price <= 0:
                return None
            points.append((bar_start, price))
    except (TypeError, ValueError, OverflowError, AttributeError):
        return None
    if len(points) < 2:
        return None
    times = [point[0] for point in points]
    if times != sorted(times) or len(set(times)) != len(times):
        return None
    closed = [(stamp, price) for stamp, price in points if stamp + timedelta(hours=1) <= now]
    if len(closed) < 2:
        return None
    prior_time, prior_price = closed[-2]
    latest_time, latest_price = closed[-1]
    gap_hours = (latest_time - prior_time).total_seconds() / 3600
    max_gap = 2.25 if category in {"crypto", "fx"} else 24.0
    if gap_hours <= 0 or gap_hours > max_gap or prior_price <= 0:
        return None
    bar_end = latest_time + timedelta(hours=1)
    age_hours = max(0.0, (now - bar_end).total_seconds() / 3600)
    max_age = _FRESHNESS_HOURS.get(category, 18.0)
    status = "active" if age_hours <= 1.5 else "closed" if age_hours <= max_age else "stale"
    return latest_price, ((latest_price / prior_price) - 1) * 100, bar_end, status


def fetch_world_watch() -> dict[str, Any]:
    """Fetch indicative hourly bars and classify each symbol's data quality."""
    markets = configured_markets()
    results = [
        {
            **market, "price": None, "move_pct": None, "age_hours": None,
            "bar_end_utc": None, "fresh": False, "status": "missing",
        }
        for market in markets
    ]
    if not markets:
        return {"items": results, "configured_count": 0, "feed_error": "empty_watchlist"}

    try:
        import yfinance as yf

        raw = yf.download(
            tickers=[market["symbol"] for market in markets],
            period="5d",
            interval="1h",
            group_by="ticker",
            auto_adjust=False,
            progress=False,
            threads=False,
            timeout=18,
        )
    except Exception:
        for item in results:
            item["status"] = "provider_unavailable"
        return {"items": results, "configured_count": len(markets), "feed_error": "provider_unavailable"}

    now = datetime.now(timezone.utc)
    for item in results:
        frame = _ticker_frame(raw, item["symbol"], len(markets))
        if frame is None or getattr(frame, "empty", True):
            continue
        move = _one_hour_move(frame, now, item["category"])
        if move is None:
            item["status"] = "invalid"
            continue
        price, move_pct, bar_end, status = move
        age_hours = max(0.0, (now - bar_end).total_seconds() / 3600)
        item.update({
            "price": price,
            "move_pct": move_pct,
            "age_hours": age_hours,
            "bar_end_utc": bar_end.isoformat(),
            "fresh": status == "active",
            "status": status,
        })
    active_count = sum(item["status"] == "active" for item in results)
    usable_count = sum(item["move_pct"] is not None for item in results)
    return {
        "items": results,
        "configured_count": len(markets),
        "feed_error": None if active_count else "no_active_bars" if usable_count else "no_usable_bars",
    }


def category_threshold(category: str, setting) -> float:
    defaults = {
        "index": ("GOW_ALERT_INDEX_PCT", 1.5),
        "fx": ("GOW_ALERT_FX_PCT", 0.8),
        "commodity": ("GOW_ALERT_COMMODITY_PCT", 2.5),
        "volatility": ("GOW_ALERT_VOLATILITY_PCT", 10.0),
        "crypto": ("GOW_ALERT_CRYPTO_PCT", 5.0),
        "custom": ("GOW_ALERT_CUSTOM_PCT", 2.0),
    }
    name, default = defaults.get(category, defaults["custom"])
    threshold = setting(name, default)
    if not math.isfinite(threshold) or threshold <= 0:
        raise ValueError(f"Invalid alert setting: {name}")
    return threshold


def alert_signature(watch: dict[str, Any], setting) -> dict[str, str]:
    """Return only active, fresh threshold crossings."""
    items = watch.get("items", [])
    signature = {"feed": "available" if any(item.get("status") == "active" for item in items) else "unavailable"}
    for item in items:
        move = item.get("move_pct")
        if move is None or item.get("status") != "active" or not item.get("fresh"):
            continue
        if abs(move) >= category_threshold(item.get("category", "custom"), setting):
            signature[item["symbol"]] = "up" if move > 0 else "down"
    return signature


def market_events(current: dict[str, str], previous: dict[str, str] | None) -> tuple[list[str], list[str]]:
    previous = previous or {}
    entered = [
        symbol for symbol, direction in current.items()
        if symbol != "feed" and previous.get(symbol) != direction
    ]
    cleared = [symbol for symbol in previous if symbol != "feed" and symbol not in current]
    return entered, cleared


def format_world_watch(
    watch: dict[str, Any],
    signature: dict[str, str],
    previous: dict[str, str] | None,
    setting,
) -> str:
    items = watch.get("items", [])
    configured = watch.get("configured_count", len(items))
    with_data = sum(item.get("move_pct") is not None for item in items)
    active_count = sum(item.get("status") == "active" for item in items)
    status_counts: dict[str, int] = {}
    for item in items:
        status = item.get("status", "missing")
        status_counts[status] = status_counts.get(status, 0) + 1
    lines = [
        f"World watch: {active_count}/{configured} active; {with_data} with a usable closed-bar move",
        "Data states: " + ", ".join(f"{key}={value}" for key, value in sorted(status_counts.items())),
        "Public Yahoo Finance indicative hourly bars; timestamps show bar age; delays/market closures apply.",
    ]

    for category in ("index", "fx", "commodity", "volatility", "crypto", "custom"):
        selected = [item for item in items if item.get("category") == category and item.get("move_pct") is not None]
        if not selected:
            continue
        rows = []
        for item in selected:
            age = item.get("age_hours")
            age_text = "age ?" if age is None else f"age {age:.0f}h" if age >= 1 else f"age {max(1, int(age * 60))}m"
            rows.append(f"{item['label']} {item['move_pct']:+.2f}% ({item.get('status', 'unknown')}, {age_text})")
        lines.append(f"{_CATEGORY_LABELS[category]}: " + "; ".join(rows))

    unavailable = [item["symbol"] for item in items if item.get("move_pct") is None]
    if unavailable:
        lines.append("No usable move: " + ", ".join(unavailable))
    if watch.get("feed_error") and not active_count:
        lines.append(f"World-market alert feed has no active data this scan ({watch['feed_error']}); BTC monitoring remains active.")

    entered, cleared = market_events(signature, previous)
    if entered:
        event_text = []
        for symbol in entered:
            item = next((row for row in items if row["symbol"] == symbol), None)
            if item:
                threshold = category_threshold(item.get("category", "custom"), setting)
                event_text.append(f"{item['label']} {item['move_pct']:+.2f}% (threshold {threshold:g}%)")
        lines.append("GOW move alerts: " + "; ".join(event_text))
    if cleared:
        labels = [next((item["label"] for item in items if item["symbol"] == symbol), symbol) for symbol in cleared]
        lines.append("GOW move alerts cleared: " + ", ".join(labels))
    if not entered and not cleared:
        lines.append("GOW move alerts: none currently beyond configured thresholds")
    return "\\n".join(lines)


from __future__ import annotations

import math
import os
from datetime import datetime, timedelta, timezone
from typing import Any


# Representative benchmarks, rather than every listed security in every country.
# Yahoo Finance symbols are used only for public market-data reads.
DEFAULT_MARKETS: tuple[tuple[str, str, str], ...] = (
    ("^GSPC", "US S&P 500", "index"),
    ("^IXIC", "US Nasdaq Composite", "index"),
    ("^DJI", "US Dow Jones", "index"),
    ("^RUT", "US Russell 2000", "index"),
    ("^STOXX50E", "Euro Stoxx 50", "index"),
    ("^FTSE", "UK FTSE 100", "index"),
    ("^GDAXI", "Germany DAX", "index"),
    ("^FCHI", "France CAC 40", "index"),
    ("^N225", "Japan Nikkei 225", "index"),
    ("^HSI", "Hong Kong Hang Seng", "index"),
    ("000001.SS", "China Shanghai Composite", "index"),
    ("^NSEI", "India Nifty 50", "index"),
    ("^BSESN", "India Sensex", "index"),
    ("^AXJO", "Australia ASX 200", "index"),
    ("^KS11", "South Korea KOSPI", "index"),
    ("EURUSD=X", "EUR/USD", "fx"),
    ("GBPUSD=X", "GBP/USD", "fx"),
    ("USDJPY=X", "USD/JPY", "fx"),
    ("USDCNH=X", "USD/CNH", "fx"),
    ("USDINR=X", "USD/INR", "fx"),
    ("AUDUSD=X", "AUD/USD", "fx"),
    ("GC=F", "Gold", "commodity"),
    ("SI=F", "Silver", "commodity"),
    ("CL=F", "WTI crude oil", "commodity"),
    ("BZ=F", "Brent crude oil", "commodity"),
    ("NG=F", "Natural gas", "commodity"),
    ("HG=F", "Copper", "commodity"),
    ("^VIX", "US VIX volatility", "volatility"),
    ("ETH-USD", "Ether", "crypto"),
    ("SOL-USD", "Solana", "crypto"),
    ("XRP-USD", "XRP", "crypto"),
)

_BY_SYMBOL = {symbol: (label, category) for symbol, label, category in DEFAULT_MARKETS}
_CATEGORY_LABELS = {
    "index": "Equity indices",
    "fx": "Foreign exchange",
    "commodity": "Commodities",
    "volatility": "Volatility",
    "crypto": "Crypto",
    "custom": "Custom symbols",
}
_FRESHNESS_HOURS = {
    "index": 36.0,
    "fx": 18.0,
    "commodity": 18.0,
    "volatility": 36.0,
    "crypto": 3.0,
    "custom": 18.0,
}


def configured_markets() -> list[dict[str, str]]:
    """Return the default world watch or a bounded GOW_SYMBOLS override."""
    override = os.getenv("GOW_SYMBOLS", "").strip()
    symbols = [part.strip().upper() for part in override.split(",") if part.strip()] if override else [
        symbol for symbol, _, _ in DEFAULT_MARKETS
    ]

    result: list[dict[str, str]] = []
    seen: set[str] = set()
    for symbol in symbols:
        if symbol in seen or len(result) >= 50:
            continue
        if len(symbol) > 24 or not all(ch.isalnum() or ch in "^=.-" for ch in symbol):
            continue
        seen.add(symbol)
        label, category = _BY_SYMBOL.get(symbol, (symbol, "custom"))
        result.append({"symbol": symbol, "label": label, "category": category})
    return result


def _ticker_frame(data: Any, symbol: str, requested_count: int) -> Any:
    columns = getattr(data, "columns", None)
    if columns is None:
        return data
    if getattr(columns, "nlevels", 1) > 1:
        for level in range(columns.nlevels):
            values = {str(value).upper() for value in columns.get_level_values(level)}
            if symbol in values:
                try:
                    return data.xs(symbol, axis=1, level=level, drop_level=True)
                except (KeyError, TypeError, ValueError):
                    continue
        return data if requested_count == 1 else None
    return data


def _close_column(frame: Any) -> Any:
    for column in getattr(frame, "columns", []):
        if str(column).strip().lower() == "close":
            return frame[column]
    return None


def _as_utc(value: Any) -> datetime:
    if hasattr(value, "to_pydatetime"):
        value = value.to_pydatetime()
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _one_hour_move(
    frame: Any, now: datetime, category: str
) -> tuple[float, float, datetime, str] | None:
    """Validate provider ordering and closed bars before calculating a move."""
    closes = _close_column(frame)
    if closes is None:
        return None
    points: list[tuple[datetime, float]] = []
    try:
        entries = list(closes.items())
    except (AttributeError, TypeError):
        return None
    try:
        for stamp, raw_price in entries:
            price = float(raw_price)
            bar_start = _as_utc(stamp)
            if not math.isfinite(price) or price <= 0:
                return None
            points.append((bar_start, price))
    except (TypeError, ValueError, OverflowError, AttributeError):
        return None
    if len(points) < 2:
        return None
    times = [point[0] for point in points]
    if times != sorted(times) or len(set(times)) != len(times):
        return None
    closed = [(stamp, price) for stamp, price in points if stamp + timedelta(hours=1) <= now]
    if len(closed) < 2:
        return None
    prior_time, prior_price = closed[-2]
    latest_time, latest_price = closed[-1]
    gap_hours = (latest_time - prior_time).total_seconds() / 3600
    max_gap = 2.25 if category in {"crypto", "fx"} else 24.0
    if gap_hours <= 0 or gap_hours > max_gap or prior_price <= 0:
        return None
    bar_end = latest_time + timedelta(hours=1)
    age_hours = max(0.0, (now - bar_end).total_seconds() / 3600)
    max_age = _FRESHNESS_HOURS.get(category, 18.0)
    status = "active" if age_hours <= 1.5 else "closed" if age_hours <= max_age else "stale"
    return latest_price, ((latest_price / prior_price) - 1) * 100, bar_end, status


def fetch_world_watch() -> dict[str, Any]:
    """Fetch indicative hourly bars and classify each symbol's data quality."""
    markets = configured_markets()
    results = [
        {
            **market, "price": None, "move_pct": None, "age_hours": None,
            "bar_end_utc": None, "fresh": False, "status": "missing",
        }
        for market in markets
    ]
    if not markets:
        return {"items": results, "configured_count": 0, "feed_error": "empty_watchlist"}

    try:
        import yfinance as yf

        raw = yf.download(
            tickers=[market["symbol"] for market in markets],
            period="5d",
            interval="1h",
            group_by="ticker",
            auto_adjust=False,
            progress=False,
            threads=False,
            timeout=18,
        )
    except Exception:
        for item in results:
            item["status"] = "provider_unavailable"
        return {"items": results, "configured_count": len(markets), "feed_error": "provider_unavailable"}

    now = datetime.now(timezone.utc)
    for item in results:
        frame = _ticker_frame(raw, item["symbol"], len(markets))
        if frame is None or getattr(frame, "empty", True):
            continue
        move = _one_hour_move(frame, now, item["category"])
        if move is None:
            item["status"] = "invalid"
            continue
        price, move_pct, bar_end, status = move
        age_hours = max(0.0, (now - bar_end).total_seconds() / 3600)
        item.update({
            "price": price,
            "move_pct": move_pct,
            "age_hours": age_hours,
            "bar_end_utc": bar_end.isoformat(),
            "fresh": status == "active",
            "status": status,
        })
    active_count = sum(item["status"] == "active" for item in results)
    usable_count = sum(item["move_pct"] is not None for item in results)
    return {
        "items": results,
        "configured_count": len(markets),
        "feed_error": None if active_count else "no_active_bars" if usable_count else "no_usable_bars",
    }


def category_threshold(category: str, setting) -> float:
    defaults = {
        "index": ("GOW_ALERT_INDEX_PCT", 1.5),
        "fx": ("GOW_ALERT_FX_PCT", 0.8),
        "commodity": ("GOW_ALERT_COMMODITY_PCT", 2.5),
        "volatility": ("GOW_ALERT_VOLATILITY_PCT", 10.0),
        "crypto": ("GOW_ALERT_CRYPTO_PCT", 5.0),
        "custom": ("GOW_ALERT_CUSTOM_PCT", 2.0),
    }
    name, default = defaults.get(category, defaults["custom"])
    threshold = setting(name, default)
    if not math.isfinite(threshold) or threshold <= 0:
        raise ValueError(f"Invalid alert setting: {name}")
    return threshold


def alert_signature(watch: dict[str, Any], setting) -> dict[str, str]:
    """Return only active, fresh threshold crossings."""
    items = watch.get("items", [])
    signature = {"feed": "available" if any(item.get("status") == "active" for item in items) else "unavailable"}
    for item in items:
        move = item.get("move_pct")
        if move is None or item.get("status") != "active" or not item.get("fresh"):
            continue
        if abs(move) >= category_threshold(item.get("category", "custom"), setting):
            signature[item["symbol"]] = "up" if move > 0 else "down"
    return signature


def market_events(current: dict[str, str], previous: dict[str, str] | None) -> tuple[list[str], list[str]]:
    previous = previous or {}
    entered = [
        symbol for symbol, direction in current.items()
        if symbol != "feed" and previous.get(symbol) != direction
    ]
    cleared = [symbol for symbol in previous if symbol != "feed" and symbol not in current]
    return entered, cleared


def format_world_watch(
    watch: dict[str, Any],
    signature: dict[str, str],
    previous: dict[str, str] | None,
    setting,
) -> str:
    items = watch.get("items", [])
    configured = watch.get("configured_count", len(items))
    with_data = sum(item.get("move_pct") is not None for item in items)
    fresh_count = sum(bool(item.get("fresh")) for item in items)
    lines = [
        f"World watch: {with_data}/{configured} with data; {fresh_count} fresh for alerting",
        "Public Yahoo Finance indicative hourly bars; timestamps show bar age; delays/market closures apply.",
    ]

    for category in ("index", "fx", "commodity", "volatility", "crypto", "custom"):
        selected = [
            item for item in items
            if item.get("category") == category and item.get("move_pct") is not None
        ]
        if not selected:
            continue
        rows = []
        for item in selected:
            age = item.get("age_hours")
            age_text = "age ?" if age is None else f"age {age:.0f}h" if age >= 1 else f"age {max(1, int(age * 60))}m"
            status = "" if item.get("fresh") else ", closed/aged"
            rows.append(f"{item['label']} {item['move_pct']:+.2f}% ({age_text}{status})")
        lines.append(f"{_CATEGORY_LABELS[category]}: " + "; ".join(rows))

    missing = [item["symbol"] for item in items if item.get("move_pct") is None]
    if missing:
        lines.append("Unavailable: " + ", ".join(missing))
    if watch.get("feed_error") and not with_data:
        lines.append("World-market feed unavailable this scan; BTC monitoring remains active.")

    entered, cleared = market_events(signature, previous)
    if entered:
        event_text = []
        for symbol in entered:
            item = next((row for row in items if row["symbol"] == symbol), None)
            if item:
                threshold = category_threshold(item.get("category", "custom"), setting)
                event_text.append(f"{item['label']} {item['move_pct']:+.2f}% (threshold {threshold:g}%)")
        lines.append("GOW move alerts: " + "; ".join(event_text))
    if cleared:
        labels = [next((item["label"] for item in items if item["symbol"] == symbol), symbol) for symbol in cleared]
        lines.append("GOW move alerts cleared: " + ", ".join(labels))
    if not entered and not cleared:
        lines.append("GOW move alerts: none currently beyond configured thresholds")
    return "\n".join(lines)
