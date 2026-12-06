# QE3 BTC GOW Telegram watcher

This is a read-only hourly BTC monitor. It does not connect to broker routes or place orders.

## Configure and run

The watcher loads the repository `.env`. It accepts `TELEGRAM_BOT_TOKEN` or the legacy `TELEGRAM_TOKEN`, plus `TELEGRAM_CHAT_ID`. Copy `.env.example` to `.env` only when setting up a new checkout, then add credentials locally. Never commit `.env`.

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

The PC must be awake and the user signed in. The watcher scans hourly but sends on alert-state changes, notable moves, recovery, or the configured heartbeat.

Binance public BTC/USDT data supports global price and candle alerts. CoinSwitch order-book spread and local premium are included only when the public market-data stream provides a valid snapshot; otherwise the alert marks those metrics unavailable.
