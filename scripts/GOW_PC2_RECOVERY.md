# QE3 GOW — PC-2 recovery runbook

Stage 2D-6 recovery documentation. This runbook describes how to rebuild the
GOW (global market watch / BTC alert) runtime on a second PC from Git plus
this document. It does **not** authorize changing the live PC-1 scheduled
task, copying production databases, or deploying until separately approved.

Companion setup notes: `scripts/GOW_ALERT_SETUP.md` (configure/run, B01
safeguards, hourly schedule). Dependency validation evidence: Stage 2D-3
report in the migration audit pack (frozen 38-package resolution).

## A. Prerequisites (PC-2)

- Windows PC with network access to PyPI and GitHub at install/first-run time
  (live feeds are contacted at run time, not at install time).
- Stock **Python 3.11.x on PATH** (validated: 3.11.4). Do not clone or reuse
  any repository `venv311/` directory — a fresh venv is created in step C.
- Git for Windows.
- A Telegram bot token and chat ID, available to enter locally on PC-2 only
  (step D). Never commit them, never paste them into Git, tickets, or chat.

## B. Repository recovery — correct branch (read this warning)

> **Warning: do NOT use `pack231-capability-intelligence` as the future
> canonical branch.** Canonical GOW/QE3 alignment is the remote branch
> **`gow-b01-hardening`** (Stage 2C decision D1/D3). The pack231 branch name
> is a retained local/staging name only; its same-named upstream is an old
> diverged tip. Pushing preservation work must target
> `gow-b01-hardening` by fast-forward only (Stage 2C §3.2 procedure) — never
> force-push, and never push pack231 to its namesake upstream as a substitute
> for canonical alignment.

Repository: `https://github.com/krshbalaji/Quant_Ecosystem-3.0.git`

```powershell
git clone https://github.com/krshbalaji/Quant_Ecosystem-3.0.git
cd Quant_Ecosystem-3.0
git fetch origin
git checkout gow-b01-hardening
git pull --ff-only origin gow-b01-hardening
```

Expected preservation commits after the future authorized canonical
fast-forward push (they exist locally first; PC-2 can only recover them once
pushed — until then this step is a prerequisite, not yet satisfiable from
origin):

| Commit | Subject |
|---|---|
| `737b633b5518512f8f9c530db9ab5de83d850f6d` | GOW: preserve verified runtime alert and market-watch updates |
| `eceda70eb5f1b9d20c9e040b76dddad939dd78a3` | GOW: preserve Mode-3 alert contract test-support module |
| `5f36f750c3c12c1505f0338f827c222130389197` | GOW: preserve Stage 1 and Mode-3 contract regression tests |
| (Stage 2D-6 commit) | GOW: add dedicated dependency manifest, env template completion and PC-2 recovery runbook |

Verify with `git log --oneline -6` (canonical tip `34e87ef…` as ancestor,
then the preservation commits in order) and `git status` (clean tree).

## C. Fresh virtual environment (never reuse a copied venv)

```powershell
py -3.11 -m venv venv_gow311
.\venv_gow311\Scripts\python.exe -m pip install --upgrade pip
.\venv_gow311\Scripts\python.exe -m pip install -r requirements-gow.txt
.\venv_gow311\Scripts\python.exe -m pip freeze
```

`requirements-gow.txt` (repo root) declares only the direct GOW imports at
Stage 2D-3-tested exact pins: `requests==2.34.2`, `filelock==4.5.3`,
`python-dotenv==1.2.4`, lazy `yfinance==0.2.65`, lazy
`python-socketio[client]==5.19.1`, and `tzdata==2026.6` (Windows zoneinfo).
`pandas` is **not** declared: it arrives transitively via yfinance (tested
resolutions 3.1.2 in the validation venv and 2.3.3 on the live system both
pass). Do not substitute the stale `yfinance==1.3.0` pin in root
`requirements.txt`, and do not use `qe3-btc-gow-overlay/requirements-gow.txt`
(a superseded overlay directory's stale single-line file).

Record the resolved `pip freeze` output locally for comparison with the
Stage 2D-3 frozen evidence (38 packages). Differences in transitive-only
packages are expected if PyPI resolution dates differ; direct pins must match.

## D. Environment file (local secrets only)

```powershell
Copy-Item .env.example .env
notepad .env
```

- Set `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` to the real local values.
  `TELEGRAM_TOKEN` is a legacy fallback read only when `TELEGRAM_BOT_TOKEN`
  is unset — prefer the primary name.
- Leave `GOW_*` thresholds at template defaults unless the operator decides
  otherwise. `GOW_SYMBOLS` stays commented (unset = built-in world
  watchlist). `GOW_SYMBOL_COOLDOWN_MIN=60` is the validated default; an
  invalid value silently falls back to 60 in code (Stage-1-tested behavior).
- `.env` is git-ignored and must **never** be committed, copied through Git,
  or shared. If a value was ever exposed, rotate it before PC-2 use.

## E. Launcher and scheduled task (PC-2 creates its own; PC-1 task untouched)

Live PC-1 facts verified read-only on 2026-12-13 (do not modify the PC-1
task to match this document — PC-2 mirrors them in its own task):

- Task name: `QE3 BTC GOW Watch` (root `\\`), principal: interactive user,
  Limited, LogonType Interactive.
- Action: `pythonw.exe` (system Python 3.11) running the external launcher
  `C:\Users\<user>\AppData\Local\QE3_GOW\gow_task_launcher.py` with
  `--repo <repo> --script <repo>\scripts\btc_gow_alert.py --log-dir <repo>\state`,
  working directory = repo root. On PC-2 the venv python may be substituted
  for `pythonw.exe` only by explicit operator decision; changing the
  interpreter changes the runtime being recovered, so record any substitution.
- The launcher changes to the repo, inserts it on `sys.path`, and runs the
  script via `runpy` with stdout/stderr appended to
  `state\gow_task_stdout.log` / `state\gow_task_stderr.log`, recording
  START/END lines in `state\gow_task_execution.log`. It is an **external,
  unversioned file** (not in Git): PC-2 must recreate it from this
  specification. Versioning the launcher is a future-stage decision.
- Trigger/settings: hourly repetition (`PT1H`, first run on the hour :09
  pattern of PC-1), `MultipleInstances=IgnoreNew`, execution time limit
  `PT15M`, `StartWhenAvailable=True`, battery start/stop allowed,
  `RestartCount=0`, last result `0` at verification time.
- Tracked `scripts/register_btc_gow_task.ps1` is **not** equivalent to the
  live task: it registers a direct-`python` schtasks entry (no launcher, no
  PT15M/IgnoreNew settings), refuses to replace an existing task, and
  immediately starts a first run (`/Run`). Do not run it blindly. On PC-2,
  either recreate the launcher-based task explicitly, or use the register
  script only with operator acceptance of those differences.

Safe read-back verification (creates/changes nothing):

```powershell
Get-ScheduledTask -TaskName 'QE3 BTC GOW Watch' | Select-Object TaskName, State
(Get-ScheduledTask -TaskName 'QE3 BTC GOW Watch').Actions | Format-List Execute, Arguments, WorkingDirectory
Export-ScheduledTask -TaskName 'QE3 BTC GOW Watch'
Get-ScheduledTaskInfo -TaskName 'QE3 BTC GOW Watch'
```

## F. Runtime state (generated locally on PC-2)

`state/` at repo root is runtime-generated and git-ignored; PC-2 starts with
**no** state directory — the first run creates it:

- `gow_btc_alert_state.json` — durable membership/cooldown/heartbeat state
  (Stage 1 schema-validated on load; malformed state is reported and
  preserved, never silently reset).
- `gow_alert_details/` — per-alert detail JSON written by the send path.
- `gow_btc_alert.log`, `gow_task_stdout.log`, `gow_task_stderr.log`,
  `gow_task_execution.log` — append-only logs (no rotation in the launcher;
  PC-2 operator owns log hygiene).
- ⚠️ **Never copy production SQLite databases or sidecars** (e.g. any
  `*.db`, `*-wal`, `*-shm` under `state/` or elsewhere) to PC-2 without a
  separately approved migration plan. A fresh empty state is the recovered
  starting point; first-run alerting behavior therefore matches a new
  install, not a continuation of PC-1 history.

## G. Verification steps (no send, no production mutation)

In order, on PC-2, with the venv active:

1. Versions: `python --version` (3.11.x) and `pip freeze` shows the exact
   direct pins from `requirements-gow.txt`; `pip show yfinance` = `0.2.65`.
2. Imports (offline-safe; stub nothing, call no entry point):

   ```powershell
   .\venv_gow311\Scripts\python.exe -c "import scripts.btc_gow_alert, scripts.global_market_watch, quant_ecosystem.notifications.gow_alert_details; print('imports ok')"
   ```

   Note: importing `btc_gow_alert` loads `.env` via dotenv — that is local
   and intended on PC-2; it sends nothing.
3. Focused tests (install pytest separately — validation-only, not a runtime
   dependency — e.g. `pip install pytest==9.2.0`):

   ```powershell
   .\venv_gow311\Scripts\python.exe -m pytest tests/test_gow_stage1_c7.py tests/test_gow_mode3_alert_contract.py tests/test_gow_alert_details.py tests/test_gow_btc_alert.py tests/test_gow_global_market_watch.py -q
   ```

   Expected: 71 passed. Tests use fakes/tmp state; they exercise no network,
   Telegram send, scheduler, or database.
4. Config presence check **without sending**: confirm token/chat ID variable
   *names* exist in the local `.env` (print names/presence only, never
   values), e.g. check `$env:TELEGRAM_BOT_TOKEN` is non-empty in a session
   that loaded `.env` — do not echo the value.
5. Scheduler read-back: run the step-E `Get-ScheduledTask` commands; confirm
   next run time and `LastTaskResult` from the previous run afterwards.
6. Feed freshness (only in an authorized live window):
   `python scripts/btc_gow_alert.py --dry-run` contacts live feeds but does
   not send a message or update alert state. Do not use `--force` as a
   “test” — it sends a real Telegram message.

## H. Known limitations (explicit)

- **Real `yfinance.download` network leg unvalidated** in offline stages:
  Stage 2D-3 proved signature compatibility (all 8 call-site kwargs present
  in 0.2.65) and executed the call path against a fake module; no real
  download was attempted (it touches the network and yfinance SQLite caches
  under separate observation). First authorized PC-2 dry-run closes this.
- **Live CoinSwitch Socket.IO connection unvalidated**: lazy import and
  client construction path are proven by imports/tests; no live socket
  connection has been made in validation stages.
- **Full scheduler recovery on PC-2 not demonstrated**: this runbook is
  documented and read-back-verified against PC-1, but a PC-2 task
  registration + hourly cycle is future operator work, not evidence in hand.
- **Production readiness is not certified** by this document. It records a
  reproducible, tested-as-far-as-staged recovery path only.
- Transitive resolution can drift (pandas and other yfinance transitives are
  not exact-pinned by design); re-run step G after any future reinstall.
- The launcher file remains external/unversioned (see step E).
