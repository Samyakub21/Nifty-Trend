"""
Run this once, manually, after setting up your .env file:

    python resolve_symbols.py

It logs in, downloads Definedge's instrument master, and prints:
  - the row(s) it thinks are the NIFTY index
  - the expiry it would pick as "nearest"
  - the ATM strike + the 4-up/4-down strikes for that expiry
  - the exact trading_symbol strings it resolved for each leg

Check this output before trusting the live dashboard. If the index row
or expiry format look wrong, that's a sign Definedge's naming differs
from what strikes.py assumes — open strikes.py and adjust the filters
(the comments there explain what each one is doing).
"""

from dotenv import load_dotenv

load_dotenv()

from definedge_client import DefinedgeSession
from strikes import _load_master, build_strike_set, find_index_row, nearest_expiry
import config


def main() -> None:
    session = DefinedgeSession()
    session.login()
    c2i = session.c2i

    print("Logging in... OK\n")

    master = _load_master(c2i)
    print(f"Master file loaded: {len(master)} instrument rows total\n")

    index_row = find_index_row(master, config.SYMBOL)
    print("Index row found:")
    print(f"  {index_row}\n")

    expiry = nearest_expiry(master, config.SYMBOL)
    print(f"Nearest expiry selected: {expiry}\n")

    spot_quote = session.data.quotes(
        exchange=index_row["segment"], trading_symbol=index_row["trading_symbol"]
    )
    spot = float(spot_quote.get("ltp") or spot_quote.get("last_traded_price"))
    print(f"Current spot LTP: {spot}\n")

    strikes = build_strike_set(c2i, spot_price=spot, symbol=config.SYMBOL, steps=config.STRIKE_STEPS)
    print(f"ATM strike:  {strikes.atm_strike}")
    print(f"Up strike:   {strikes.up_strike}  (CE: {strikes.up_ce['trading_symbol']} / PE: {strikes.up_pe['trading_symbol']})")
    print(f"Down strike: {strikes.down_strike}  (CE: {strikes.down_ce['trading_symbol']} / PE: {strikes.down_pe['trading_symbol']})")


if __name__ == "__main__":
    main()
