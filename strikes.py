from dataclasses import dataclass
from typing import Any
import pandas as pd
from requests import Session


@dataclass
class StrikeSet:
    """Contains ATM and nearby strike options data."""
    atm_strike: float
    up_strike: float
    down_strike: float
    up_ce: dict[Any, Any]
    up_pe: dict[Any, Any]
    down_ce: dict[Any, Any]
    down_pe: dict[Any, Any]


def _load_master(c2i: Session) -> pd.DataFrame:
    """Download and return the Definedge instrument master list."""
    url = "https://api.definedge.com/api/instrumentmaster"
    response = c2i.get(url)
    response.raise_for_status()
    data = response.json()
    master_df = pd.DataFrame(data)
    return master_df


def find_index_row(master: pd.DataFrame, symbol: str) -> dict[Any, Any]:
    """Locate the Nifty index row in the instrument master."""
    row = master[master["symbol"] == symbol].iloc[0]
    return row.to_dict()


def nearest_expiry(master: pd.DataFrame, symbol: str) -> str:
    """Determine the current options expiry date for a symbol."""
    symbol_rows = master[master["symbol"].str.startswith(symbol)]
    expiry_dates = symbol_rows["expiryDate"].unique()
    expiry_dates = sorted(expiry_dates)
    return expiry_dates[0]


def build_strike_set(
    c2i: Session, spot_price: float, symbol: str, steps: int
) -> StrikeSet:
    """
    Build a strike set for options around the current spot price.
    
    Args:
        c2i: Session object for API calls
        spot_price: Current spot price
        symbol: Index symbol (e.g., 'NIFTY50')
        steps: Number of 50-point steps away from ATM
    
    Returns:
        StrikeSet with ATM and nearby strike options
    """
    master = _load_master(c2i)
    
    # Round spot price to nearest 50 for ATM
    atm_strike = round(spot_price / 50) * 50
    up_strike = atm_strike + (steps * 50)
    down_strike = atm_strike - (steps * 50)
    
    # Get expiry date
    expiry = nearest_expiry(master, symbol)
    
    # Filter for options on nearest expiry
    options_df = master[
        (master["symbol"].str.contains(symbol)) &
        (master["expiryDate"] == expiry) &
        (master["optionType"].notna())
    ]
    
    # Find strike rows
    up_ce_row = options_df[
        (options_df["strikePrice"] == up_strike) &
        (options_df["optionType"] == "CE")
    ].iloc[0]
    
    up_pe_row = options_df[
        (options_df["strikePrice"] == up_strike) &
        (options_df["optionType"] == "PE")
    ].iloc[0]
    
    down_ce_row = options_df[
        (options_df["strikePrice"] == down_strike) &
        (options_df["optionType"] == "CE")
    ].iloc[0]
    
    down_pe_row = options_df[
        (options_df["strikePrice"] == down_strike) &
        (options_df["optionType"] == "PE")
    ].iloc[0]
    
    return StrikeSet(
        atm_strike=atm_strike,
        up_strike=up_strike,
        down_strike=down_strike,
        up_ce=up_ce_row.to_dict(),
        up_pe=up_pe_row.to_dict(),
        down_ce=down_ce_row.to_dict(),
        down_pe=down_pe_row.to_dict(),
    )