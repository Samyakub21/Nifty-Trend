from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

from dotenv import load_dotenv

load_dotenv()  # must run before config/definedge_client read os.environ

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

import config
from poller import SignalService, _within_market_hours, _now_ist

logging.basicConfig(level=logging.INFO)

service = SignalService()


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(service.run_forever())
    yield
    task.cancel()


app = FastAPI(title="NIFTY Trend Signal", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
async def root():
    return FileResponse("static/dashboard.html")


@app.get("/api/state")
async def get_state():
    """
    Deliberately minimal, public-facing payload: just the trend call,
    the spot level, and when it was last computed. The P&F grids,
    Camarilla levels, and strike/session details all stay server-side
    in `service.state` — see poller.py — and are not exposed here.
    """
    s = service.state

    if not _within_market_hours(_now_ist()):
        status = "market_closed"
    elif s.error:
        status = "error"
    elif not s.ready or s.signal is None:
        status = "warming_up"
    else:
        status = "live"

    return {
        "status": status,
        "signal": s.signal.state if (status == "live" and s.signal) else None,
        "up_mark": s.signal.up_direction if (status == "live" and s.signal) else None,
        "down_mark": s.signal.down_direction if (status == "live" and s.signal) else None,
        "spot": s.spot,
        "as_of": s.last_update,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=config.HOST, port=config.PORT)
