from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CamarillaLevels:
    """
    Calculates Camarilla pivot levels based on the previous day's OHLC data.
    """
    high: float
    low: float
    close: float

    def as_dict(self) -> dict:
        """
        Calculates and returns the H4, H3, L3, and L4 Camarilla levels.

        Returns:
            A dictionary containing the calculated Camarilla levels.
        """
        price_range = self.high - self.low
        factor = price_range * 1.1

        h4 = self.close + factor / 2
        h3 = self.close + factor / 4
        l3 = self.close - factor / 4
        l4 = self.close - factor / 2

        return {
            "h4": h4,
            "h3": h3,
            "l3": l3,
            "l4": l4,
        }

