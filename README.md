# NIFTY Live Trend — P&F Straddle Signal

A single-page live dashboard that shows **one thing**: whether NIFTY is
currently reading BULLISH, BEARISH, or NEUTRAL, based on comparing
Point & Figure charts of the ATM+4 and ATM−4 strike straddle premiums
(Phatak's method — upper strike prints O + lower strike prints X = bullish,
and the mirror image for bearish).

Definedge's API and the underlying P&F charts are backend-only. The
public page and public API only ever expose the derived trend word, the
NIFTY spot level, and a timestamp — nothing from Definedge's raw feed is
re-served.

## How it's built

```
config.py            tunable parameters (box size, reversal, market hours...)
pf_engine.py          Point & Figure X/O engine (unit-testable, no network)
camarilla.py           Camarilla pivot calculator (computed, not currently shown — see note below)
signal_engine.py        combines the two P&F charts into BULLISH/BEARISH/NEUTRAL
strikes.py               resolves ATM + the 4-up/4-down strikes from Definedge's live instrument master
definedge_client.py        thin login wrapper (TOTP-based, so it can run unattended)
poller.py                   the live loop: logs in, polls quotes, updates state
server.py                    FastAPI app — serves the dashboard + GET /api/state
static/dashboard.html          the public page
resolve_symbols.py             run this once before trusting the live poller — see below
```

## Setup

1. **Install dependencies** (Python 3.11+):
   ```
   python3 -m venv venv && source venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Enable External TOTP** on your Definedge account: *My Account →
   Security → External TOTP*. This gives you a base32 secret — that's
   what lets this service log in every morning without you typing an
   OTP by hand. (Your account token/secret alone aren't enough; Definedge
   requires the second factor too.)

3. **Copy `.env.example` to `.env`** and fill in your token, secret, and
   TOTP secret. Never commit this file, never paste it into a chat —
   treat it exactly like a password.

4. **Run the diagnostic script first:**
   ```
   python resolve_symbols.py
   ```
   This logs in, downloads Definedge's instrument master, and prints
   exactly what it thinks the NIFTY index row, the current expiry, and
   the 4-up/4-down option symbols are. I couldn't verify Definedge's
   exact symbol-naming live from my side while building this, so
   `strikes.py` resolves everything by filtering the master file's
   structured columns rather than guessing string formats — but check
   this output once before trusting the live dashboard. If something
   looks off, the filters it's using are commented in `strikes.py`.

5. **Run the server:**
   ```
   python server.py
   ```
   Open `http://localhost:8000` — or whatever host/port you set in `.env`.

## Tuning the strategy

`config.py`:
- `BOX_SIZE` / `REVERSAL` — I couldn't find Phatak's exact published
  parameters for this specific 4-up/4-down construction, so these
  default to a standard 3-box reversal with a 2-point box. Watch it
  against a real session or two and adjust — if you have his exact
  numbers from the course, drop them in here.
- `STRIKE_STEPS` — currently 4, matching "4 strikes up / 4 down."
- `MARKET_OPEN` / `MARKET_CLOSE` — IST, used to gate both the polling
  loop and the public page's "market closed" state.

## Running it continuously

This needs to be running on something that stays on through market
hours (9:15 AM–3:30 PM IST) — a small VPS is the usual choice, not a
personal laptop that might sleep or lose wifi. Any process manager
works (`systemd`, `pm2`, `supervisord`, a `screen`/`tmux` session, or a
Docker container with a restart policy) — run `python server.py`
under whichever one you're already comfortable with.

## Worth remembering

- Definedge's API terms restrict that data to personal use — this is
  exactly why the public side only shows a derived trend word, never
  raw quotes, charts, or levels. Worth keeping the link to your
  community rather than making it public/indexed.
- SEBI Research Analyst registration governs distributing trading
  calls, even for free, as a recurring activity — not something this
  README can resolve for you, just flagging it stays relevant.
- Camarilla levels are computed each day (`poller.py` →
  `_compute_camarilla`) but not currently exposed anywhere, per "trend
  only." The values are sitting in `service.state.camarilla` if you
  want to wire them into `/api/state` and the dashboard later — it's a
  small change in both files.
- No NSE trading-holiday calendar is built in — the poller only checks
  weekday + time window, so it'll try to run on market holidays that
  fall on a weekday and simply fail to get fresh quotes (harmless, but
  worth knowing).
