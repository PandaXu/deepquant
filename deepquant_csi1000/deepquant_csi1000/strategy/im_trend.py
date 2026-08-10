"""IM CTA trend strategy — hybrid mode (K-line signals + tick risk control)."""
import logging
from datetime import datetime

from deepquant_csi1000.data.factors import FactorEngine
from deepquant_csi1000 import config as cfg

logger = logging.getLogger(__name__)


class IMTrendStrategy:
    """IM futures trend-following strategy with tick-level risk control."""

    def __init__(self, capital: float = 1_000_000):
        self._capital = capital
        self._factor = FactorEngine(max_bars=200)
        self._position = 0            # current position (lots, +long, -short)
        self._entry_price = 0.0       # entry price
        self._high_since_entry = 0.0  # for trailing stop
        self._last_signal = "HOLD"
        self._orders: list[dict] = []

    @property
    def position(self) -> int:
        return self._position

    def on_tick(self, price: float, volume: float = 0):
        """Tick-level risk control: check stop-loss, take-profit, trailing stop."""
        if self._position == 0:
            return

        pnl_pct = (price - self._entry_price) / self._entry_price
        if self._position < 0:  # short position — invert
            pnl_pct = -pnl_pct

        # Stop-loss
        if pnl_pct <= -cfg.STOP_LOSS_PCT:
            self._close(f"止损 {pnl_pct:.2%}", price)
            return

        # Take-profit
        if pnl_pct >= cfg.TAKE_PROFIT_PCT:
            self._close(f"止盈 {pnl_pct:.2%}", price)
            return

        # Trailing stop
        if price > self._high_since_entry:
            self._high_since_entry = price
        trail_pct = (self._high_since_entry - price) / self._high_since_entry
        if trail_pct >= cfg.TRAIL_STOP_PCT:
            self._close(f"追踪止损 {trail_pct:.2%}", price)

    def on_bar(self, close: float, high: float, low: float, volume: float, factors: dict = None):
        """K-line level signal: evaluate MA cross + MACD."""
        if factors is None:
            factors = self._factor.on_bar(close, high, low, volume)

        signal = self._factor.signal()
        if signal == self._last_signal:
            return
        self._last_signal = signal

        if signal == "BUY" and self._position <= 0:
            lots = min(cfg.MAX_POSITION, int(self._capital * cfg.POSITION_PCT / (close * cfg.IM_MULTIPLIER * cfg.IM_MARGIN_RATE)))
            if lots > 0 and self._position < lots:
                self._open("BUY", lots, close)

        elif signal == "SELL" and self._position >= 0:
            lots = min(cfg.MAX_POSITION, int(self._capital * cfg.POSITION_PCT / (close * cfg.IM_MULTIPLIER * cfg.IM_MARGIN_RATE)))
            if lots > 0 and abs(self._position) < lots:
                self._open("SELL", lots, close)

    def _open(self, direction: str, lots: int, price: float):
        self._position = lots if direction == "BUY" else -lots
        self._entry_price = price
        self._high_since_entry = price
        o = {"time": datetime.now().isoformat(), "action": "OPEN", "direction": direction, "lots": lots, "price": price}
        self._orders.append(o)
        logger.info(f"[IM] OPEN {direction} {lots}手 @ {price:.2f}")

    def _close(self, reason: str, price: float):
        o = {"time": datetime.now().isoformat(), "action": "CLOSE", "reason": reason, "lots": abs(self._position), "price": price}
        self._orders.append(o)
        logger.info(f"[IM] CLOSE {self._position}手 @ {price:.2f} ({reason})")
        self._position = 0
        self._entry_price = 0
        self._high_since_entry = 0

    def get_orders(self) -> list[dict]:
        return list(self._orders)
