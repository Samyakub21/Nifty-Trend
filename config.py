"""
All the tunable knobs in one place.

BOX_SIZE / REVERSAL: I couldn't find Phatak's exact published parameters
for this specific 4-up/4-down straddle variant (his general ATM-straddle
teaching example used 0.5-point boxes on 1-minute charts, but that's a
different construction). These defaults are a reasonable starting point
for NIFTY weekly-option straddle premiums — tune them once you've watched
the chart against a session or two of real price action.
"""

import logging
import os
import sys

from dotenv import load_dotenv

# Load environment variables from the .env file
load_dotenv()

# Configure basic logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')


class Config:
	"""Centralized configuration manager for the trading bot."""

	# Definedge Settings
	DEFINEDGE_API_TOKEN = os.getenv("DEFINEDGE_API_TOKEN")
	DEFINEDGE_API_SECRET = os.getenv("DEFINEDGE_API_SECRET")

	@classmethod
	def validate_config(cls):
		"""
		Validates that all strictly required API keys are present.
		Halts execution immediately if critical configurations are missing.
		"""
		missing_keys = []

		if not cls.DEFINEDGE_API_TOKEN:
			missing_keys.append("DEFINEDGE_API_TOKEN")
		if not cls.DEFINEDGE_API_SECRET:
			missing_keys.append("DEFINEDGE_API_SECRET")

		if missing_keys:
			error_msg = f"CRITICAL: Missing required environment variables: {', '.join(missing_keys)}"
			logging.error(error_msg)
			sys.exit(error_msg)  # Stop the bot immediately


# Run validation on import so the app fails fast if misconfigured
Config.validate_config()

# --- Strategy parameters ---
SYMBOL = "NIFTY"
STRIKE_STEPS = 4          # "4 strikes up" / "4 strikes down" from ATM
BOX_SIZE = 2.0            # in premium points — adjust to taste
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
