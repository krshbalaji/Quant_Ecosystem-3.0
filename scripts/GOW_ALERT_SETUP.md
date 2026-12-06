# QE3 GOW global market Telegram watcher

This is QE3's read-only interim market watch. It keeps the existing BTC GOW checks and adds a representative world-market watch across equity benchmarks in the Americas, Europe, and Asia, major FX pairs, metals and energy, VIX volatility, and large-cap crypto. It does not connect to broker routes or place orders. It watches benchmarks, not every security listed worldwide.

## Configure and run

The watcher loads the repository `.env`. It accepts `TELEGRAM_BOT_TOKEN` or the legacy `TELEGRAM_TOKEN`, plus `TELEGRAM_CHAT_ID`. Copy `.env.example` to `.env` only when setting up a new checkout, then add credentials locally. Never commit `.env`. The world watch uses the existing `yfinance` requirement and needs no extra credentials. `GOW_SYMBOLS` can replace the default list with up to 50 comma-separated Yahoo Finance symbols; `GOW_ALERT_*_PCT` sets category thresholds.

Install the repository dependencies with `python -m pip install -r requirements.txt`. Check data without sending a message with `python scripts/btc_gow_alert.py --dry-run`. Send a report immediately with `python scripts/btc_gow_alert.py --force`.

## Hourly schedule

From the repository root, register the current user's hourly Windows task:

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File .\scripts\register_btc_gow_task.ps1
```

Remove it with:

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File .\scripts\register_btc_gow_task.ps1 -Remove
```

The Windows laptop must be awake and the user signed in. The existing hourly task scans both the BTC and world-market watchlists, but sends only on alert-state changes, threshold crossings, feed recovery, or the configured heartbeat. The default heartbeat is six hours.

Binance public BTC/USDT data supports the BTC price and candle alerts. CoinSwitch order-book spread and local premium are included only when the public market-data stream provides a valid snapshot; otherwise the alert marks those metrics unavailable. The world watch uses public Yahoo Finance hourly bars. Availability and delays vary by instrument and market session; each move includes its bar age, closed/aged markets are excluded from threshold alerts, and unavailable symbols are listed in the Telegram report.

The watcher is an interim read-only alert surface until QE3's deployed global market organism replaces or directly owns the service. It is not an execution signal and never places an order.
