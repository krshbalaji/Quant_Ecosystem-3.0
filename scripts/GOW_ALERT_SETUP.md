# QE3 GOW global market Telegram watcher

This is QE3's read-only interim market watch. It keeps the existing BTC GOW checks and adds a representative world-market watch across equity benchmarks in the Americas, Europe, and Asia, major FX pairs, metals and energy, VIX volatility, and large-cap crypto. It does not connect to broker routes or place orders. It watches benchmarks, not every security listed worldwide.

## Configure and run

The watcher loads the repository `.env`. It accepts `TELEGRAM_BOT_TOKEN` or the legacy `TELEGRAM_TOKEN`, plus `TELEGRAM_CHAT_ID`. Copy `.env.example` to `.env` only when setting up a new checkout, then add credentials locally. Never commit `.env`. The world watch uses the existing `yfinance` requirement and needs no extra credentials. `GOW_SYMBOLS` can replace the default list with up to 50 comma-separated Yahoo Finance symbols; `GOW_ALERT_*_PCT` sets category thresholds.

Install the repository dependencies with `python -m pip install -r requirements.txt`. Check data without sending a message with `python scripts/btc_gow_alert.py --dry-run`. Dry-run does not require Telegram credentials and does not send a message or update the alert state. Send a report immediately with `python scripts/btc_gow_alert.py --force`.

## B01 data-integrity and process safeguards

- Binance BTC ticker prices must be finite and positive. BTC hourly and four-hour candles are checked for row shape, OHLC consistency, strict timestamp ordering, consecutive intervals, closed status, and freshness before a report is produced.
- CoinSwitch order-book depth validates every bid/ask price and quantity. The BTC/INR book must be no more than two minutes old; the indicative premium is calculated only when BTC/INR and USDT/INR snapshots are within 60 seconds of one another. Otherwise the premium is explicitly unavailable.
- World-watch bars are checked for timestamp ordering, duplicates, usable prices, and interval gaps. Symbols are classified as active, closed, stale, missing, invalid, or provider-unavailable. Only active bars can create threshold alerts; closed-session and stale observations remain informational.
- A process lock prevents overlapping scheduled/manual scans from racing the same state file. State writes use a unique temporary file and atomic replacement. Malformed or unsupported state is reported and preserved for inspection rather than silently reset.
- The existing `filelock` dependency is already present in `requirements.txt`; no duplicate dependency is required.

Run the focused regression tests with `python -m pytest tests/test_gow_btc_alert.py tests/test_gow_global_market_watch.py -q`.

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

## Glanceable Telegram alerts and one-click explanations

Production Telegram notifications use a compact first-screen format. The full global report remains available from `--dry-run` for diagnostics.

- **MARKET MOVE / MARKET UPDATE:** shows the triggered benchmark move(s), BTC context, global-watch coverage, and any CoinSwitch execution-data limitation. It is explicitly labelled as a market observation, not a qualified trade setup.
- **HEARTBEAT:** brief monitoring status; it does not repeat the full world-market table.
- **DATA WARNING / DATA RECOVERY:** separate operational messages.
- **OPPORTUNITY:** reserved for a complete, explicitly qualified opportunity payload. The sender rejects payloads unless `qualified=true` and the symbol, direction, timeframe, setup, entry zone, stop-loss, targets, risk/reward, and confidence are present.

Market-move cards expose read-only buttons: **WHY THIS MOVE**, **CHART & LEVELS**, **RISK & INVALIDATION**, and **ACKNOWLEDGE**.

Qualified-opportunity cards expose the agreed five actions: **WHY THIS TRADE**, **POSITION DETAILS**, **CHART & LEVELS**, **RISK & INVALIDATION**, and **ACKNOWLEDGE**. Explanation callbacks resolve the saved `alert_id` under `state/gow_alert_details/`. They do not call the trading router, create execution candidates, or submit orders. Acknowledgements are timestamped in the saved detail record.

The callback path extends the existing `TelegramController`; it does not start a second bot, poller, or controller. The existing QE3 TelegramController/MasterOrchestrator runtime must be active to consume button callbacks. The scheduled GOW watcher only sends the alert card.

The current BTC/global watcher generates market observations and heartbeat messages. It does not fabricate trade plans. The `TelegramAlertSender.send_opportunity()` interface is ready for a future qualification producer, but it is intentionally not wired to the broader scanner until that producer supplies validated trade levels and risk details.

## Existing task power-transition hardening

After reviewing the Task Scheduler Operational log, the existing task was found to stop when the laptop switched to battery power and to have missed-run recovery disabled. Back up and harden the existing task without replacing its action or hourly trigger:

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File .\scripts\harden_btc_gow_task.ps1
```

The script exports the current task XML, enables battery operation, prevents a battery transition from stopping an in-flight scan, enables start-when-available recovery, preserves the existing action/hourly trigger/principal and no-overlap policy, and caps an individual run at 15 minutes so a stuck process cannot block later hourly scans.

Run the expanded focused regression suite with:

```powershell
python -m pytest tests/test_gow_btc_alert.py tests/test_gow_global_market_watch.py tests/test_gow_alert_details.py -q
```
