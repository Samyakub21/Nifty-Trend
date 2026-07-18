python
from __future__ import annotations

from dataclasses import dataclass

# Assuming PointFigureEngine is in pf_engine.py in the same directory
from pf_engine import PointFigureEngine


@dataclass(frozen=True)
class Signal:
    """
    Represents the current trend signal derived from the P&F straddle analysis.
    """
    state: str  # e.g., "BULLISH", "BEARISH", "NEUTRAL"
    up_direction: str | None  # 'X' or 'O' for the upper straddle P&F chart
    down_direction: str | None  # 'X' or 'O' for the lower straddle P&F chart


def evaluate(up_engine: PointFigureEngine, down_engine: PointFigureEngine) -> Signal:
    """
    Evaluates the current trend based on the directions of the upper and lower
    straddle Point & Figure charts (Phatak's method).

    Args:
        up_engine: The PointFigureEngine instance tracking the upper straddle premium.
        down_engine: The PointFigureEngine instance tracking the lower straddle premium.

    Returns:
        A Signal dataclass indicating the current trend state and the
        individual directions of the P&F engines.
    """
    up_dir = up_engine.current_direction
    down_dir = down_engine.current_direction

    if up_dir == 'O' and down_dir == 'X':
        # Upper straddle trending down ('O') AND Lower straddle trending up ('X')
        # This combination indicates a BULLISH signal.
        state = "BULLISH"
    elif up_dir == 'X' and down_dir == 'O':
        # Upper straddle trending up ('X') AND Lower straddle trending down ('O')
        # This combination indicates a BEARISH signal.
        state = "BEARISH"
    else:
        # Any other combination (e.g., both 'X', both 'O', or one/both None)
        # indicates no clear trend.
        state = "NEUTRAL"

    return Signal(state=state, up_direction=up_dir, down_direction=down_dir)

