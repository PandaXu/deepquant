"""Data pipeline: auto-subscribe IM/MO, record ticks, compute factors."""
import asyncio
import aiohttp
import logging
from collections import defaultdict
from datetime import datetime

from deepquant_csi1000.data.factors import FactorEngine
from deepquant_csi1000 import config as cfg

logger = logging.getLogger(__name__)


class BarSynthesizer:
    """Synthesize bars from ticks and store to DB."""

    def __init__(self, db_path: str = ""):
        self._bars: dict[str, list[dict]] = defaultdict(list)  # interval → bars
        self._current: dict[str, dict] = {}                    # interval → current OHLCV
        self._db_path = db_path or ""

    def on_tick(self, tick: dict, vt_symbol: str):
        """Update current bar for all intervals."""
        price = tick.get("last_price", 0)
        volume = tick.get("volume", 0)
        dt = tick.get("datetime", datetime.now().isoformat())

        for interval in cfg.BAR_INTERVALS:
            key = f"{vt_symbol}|{interval}"
            cur = self._current.get(key)
            ts = self._bar_start(dt, interval)

            if cur and cur.get("ts") == ts:
                cur["high"] = max(cur["high"], price)
                cur["low"] = min(cur["low"], price)
                cur["close"] = price
                cur["volume"] += volume
            else:
                if cur:
                    self._bars[interval].append(cur)
                self._current[key] = {
                    "vt_symbol": vt_symbol, "interval": interval,
                    "ts": ts, "datetime": dt,
                    "open": price, "high": price, "low": price, "close": price, "volume": volume,
                }

    def flush_bars(self) -> dict[str, list[dict]]:
        """Return completed bars and clear."""
        result = dict(self._bars)
        self._bars.clear()
        return result

    @staticmethod
    def _bar_start(dt_str: str, interval: str) -> str:
        """Truncate datetime to interval boundary."""
        try:
            dt = datetime.fromisoformat(dt_str)
        except Exception:
            return dt_str[:16]
        minute_map = {"1m": 1, "5m": 5, "15m": 15, "1h": 60}
        mins = minute_map.get(interval, 1)
        t = dt.replace(second=0, microsecond=0)
        minute = (t.minute // mins) * mins
        t = t.replace(minute=minute % 60)
        if interval == "d":
            t = t.replace(hour=0, minute=0)
        return t.isoformat()


class DataPipeline:
    """Manage IM/MO data subscription, factor computation, and broadcasting."""

    def __init__(self, gateway_url: str = "http://127.0.0.1:8889"):
        self._gateway_url = gateway_url.rstrip("/")
        self._factor_engine = FactorEngine(max_bars=200)
        self._bar_synth = BarSynthesizer()
        self._on_factor = None  # callback(factors_dict)
        self._on_signal = None  # callback(signal_str: 'BUY'/'SELL'/'HOLD')

    def on_factor(self, cb):
        self._on_factor = cb

    def on_signal(self, cb):
        self._on_signal = cb

    async def start(self):
        """Subscribe to IM futures via Gateway REST."""
        async with aiohttp.ClientSession() as s:
            parts = cfg.IM_VT_SYMBOL.split(".")
            resp = await s.post(
                f"{self._gateway_url}/subscribe",
                json={"symbol": parts[0], "exchange": parts[1], "gateway": "CTP"},
            )
            logger.info(f"Subscribe {cfg.IM_VT_SYMBOL}: {await resp.json()}")

    def on_tick(self, tick: dict):
        """Process incoming tick: update bars, check signals."""
        vt_symbol = tick.get("vt_symbol", "")
        if not vt_symbol.startswith("IM"):
            return

        price = tick.get("last_price", 0)
        high = tick.get("high_price", price) or price
        low = tick.get("low_price", price) or price
        volume = tick.get("volume", 0)

        # Update bar synth
        self._bar_synth.on_tick(tick, vt_symbol)

        # Update factor engine with the tick's implied bar data
        factors = self._factor_engine.on_bar(price, high, low, volume)

        # Check signal on 5m bar completion
        if self._on_signal and self._factor_engine.signal() != "HOLD":
            self._on_signal(self._factor_engine.signal())

        # Push factors
        if self._on_factor and factors:
            self._on_factor(factors)

    def flush_bars(self) -> dict[str, list[dict]]:
        return self._bar_synth.flush_bars()
