"""
All the tunable knobs in one place.

BOX_SIZE / REVERSAL: I couldn't find Phatak's exact published parameters
for this specific 4-up/4-down straddle variant (his general ATM-straddle
teaching example used 0.5-point boxes on 1-minute charts, but that's a
different construction). These defaults are a reasonable starting point
for NIFTY weekly-option straddle premiums — tune them once you've watched
the chart against a session or two of real price action.
"""

import os

# --- Strategy parameters ---
SYMBOL = "NIFTY"
STRIKE_STEPS = 4          # "4 strikes up" / "4 strikes down" from ATM
BOX_SIZE = 1%             # in premium points — adjust to taste
REVERSAL = 3               # standard 3-box reversal

# --- Polling ---
POLL_INTERVAL_SECONDS = 15
MARKET_OPEN = (9, 15)      # (hour, minute) IST
MARKET_CLOSE = (15, 30)

# --- Camarilla ---
# Which OHLC to base levels on: "index" (NIFTY spot/cash) is the
# conventional choice for "NIFTY levels".
CAMARILLA_SOURCE = "index"

# --- Web ---
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "8000"))
