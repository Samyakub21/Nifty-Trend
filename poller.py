from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

import config
from camarilla import CamarillaLevels
from definedge_client import DefinedgeSession
from pf_engine import PointFigureEngine
from signal_engine import Signal, evaluate
from strikes import StrikeSet, build_strike_set, _load_master, find_index_row

logger = logging.getLogger("poller")

IST = ZoneInfo("Asia/Kolkata")


def _now_ist() -> datetime:
    return datetime.now(IST)


def _within_market_hours(now: datetime) -> bool:
    if now.weekday() >= 5:  # Sat/Sun — doesn't account for NSE trading holidays
        return False
    open_t = time(*config.MARKET_OPEN)
    close_t = time(*config.MARKET_CLOSE)
    return open_t <= now.time() <= close_t


@dataclass
class AppState:
    """
    Full internal state. server.py deliberately exposes only a thin slice
    of this to the public API/dashboard (signal + spot + timestamp) —
    the rest (grids, camarilla, strike detail) stays server-side, per the
    "backend only" instruction, but is kept here so it's a one-line change
    to surface more later if you want it.
    """
    ready: bool = False
    error: str | None = None
    strikes: StrikeSet | None = None
    signal: Signal | None = None
    camarilla: dict | None = None
    up_grid: list = field(default_factory=list)
    down_grid: list = field(default_factory=list)
    spot: float | None = None
    last_update: str | None = None


class SignalService:
    def __init__(self) -> None:
        self.session = DefinedgeSession()
        self.state = AppState()
        self._up_engine: PointFigureEngine | None = None
        self._down_engine: PointFigureEngine | None = None
        self._day_key: str | None = None
        self._index_symbol_cache: str | None = None

    def _index_trading_symbol(self) -> str:
        if self._index_symbol_cache:
            return self._index_symbol_cache
        master = _load_master(self.session.c2i)
        row = find_index_row(master, config.SYMBOL)
        self._index_symbol_cache = row["trading_symbol"]
        self._index_row_segment = row["segment"]
        return self._index_symbol_cache

    def _get_spot(self) -> float:
        c2i = self.session.c2i
        symbol = self._index_trading_symbol()
        segment = getattr(self, "_index_row_segment", c2i.EXCHANGE_TYPE_NSE)
        q = self.session.data.quotes(exchange=segment, trading_symbol=symbol)
        return float(q.get("ltp") or q.get("last_traded_price"))

    def _setup_for_new_day(self) -> None:
        """Fresh P&F charts + freshly-resolved strikes + prior-day Camarilla, once per day."""
        self.session.ensure_logged_in()
        c2i = self.session.c2i

        spot = self._get_spot()
        self.state.spot = spot

        self.state.strikes = build_strike_set(
            c2i, spot_price=spot, symbol=config.SYMBOL, steps=config.STRIKE_STEPS
        )
        self._up_engine = PointFigureEngine(box_size=config.BOX_SIZE, reversal=config.REVERSAL)
        self._down_engine = PointFigureEngine(box_size=config.BOX_SIZE, reversal=config.REVERSAL)

        self.state.camarilla = self._compute_camarilla()
        self._day_key = _now_ist().date().isoformat()
        self.state.error = None

    def _compute_camarilla(self) -> dict:
        c2i = self.session.c2i
        end = _now_ist().replace(tzinfo=None)
        start = end - timedelta(days=7)  # pad for weekends/holidays; we take the last full day
        bars = list(
            self.session.data.historical_data(
                exchange=getattr(self, "_index_row_segment", c2i.EXCHANGE_TYPE_NSE),
                trading_symbol=self._index_trading_symbol(),
                timeframe=c2i.TIMEFRAME_TYPE_DAY,
                start=start,
                end=end,
            )
        )
        if not bars:
            raise LookupError("No historical daily bars returned for Camarilla calc.")
        prior_day = bars[-1]
        levels = CamarillaLevels(high=prior_day["high"], low=prior_day["low"], close=prior_day["close"])
        return levels.as_dict()

    def _poll_once(self) -> None:
        s = self.state.strikes

        def ltp(row: dict) -> float:
            q = self.session.data.quotes(exchange=row["segment"], trading_symbol=row["trading_symbol"])
            return float(q.get("ltp") or q.get("last_traded_price"))

        up_premium = ltp(s.up_ce) + ltp(s.up_pe)
        down_premium = ltp(s.down_ce) + ltp(s.down_pe)

        self._up_engine.update(up_premium)
        self._down_engine.update(down_premium)

        self.state.spot = self._get_spot()
        self.state.signal = evaluate(self._up_engine, self._down_engine)
        self.state.up_grid = self._up_engine.as_grid()
        self.state.down_grid = self._down_engine.as_grid()
        self.state.last_update = _now_ist().isoformat(timespec="seconds")
        self.state.ready = True

    async def run_forever(self) -> None:
        while True:
            now = _now_ist()
            if not _within_market_hours(now):
                self.state.ready = False
                self._day_key = None  # force a fresh setup next time the market opens
                await asyncio.sleep(30)
                continue
            try:
                if self._day_key != now.date().isoformat():
                    self._setup_for_new_day()
                self._poll_once()
            except Exception as e:  # keep the service alive; surface a status, not the raw error, publicly
                logger.exception("Poll failed")
                self.state.error = str(e)
            await asyncio.sleep(config.POLL_INTERVAL_SECONDS)
