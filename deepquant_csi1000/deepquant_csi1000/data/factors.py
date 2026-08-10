"""Technical factors: MA, MACD, RSI, ATR, Volatility."""
import numpy as np
from collections import deque


class FactorEngine:
    """Compute technical indicators from rolling bar data."""

    def __init__(self, max_bars: int = 200):
        self._closes: deque[float] = deque(maxlen=max_bars)
        self._highs: deque[float] = deque(maxlen=max_bars)
        self._lows: deque[float] = deque(maxlen=max_bars)
        self._volumes: deque[float] = deque(maxlen=max_bars)

    def on_bar(self, close: float, high: float, low: float, volume: float) -> dict:
        """Push a bar and return computed factors."""
        self._closes.append(close)
        self._highs.append(high)
        self._lows.append(low)
        self._volumes.append(volume)
        return self.compute()

    def compute(self) -> dict:
        arr = np.array(self._closes)
        if len(arr) < 2:
            return {}
        return {
            "ma20": self._sma(arr, 20),
            "ma60": self._sma(arr, 60),
            "macd": self._macd(arr),
            "macd_signal": self._macd_signal(arr),
            "rsi": self._rsi(arr, 14),
            "atr": self._atr(14),
            "volatility": float(np.std(np.diff(arr) / arr[:-1])) if len(arr) > 5 else 0,
            "volume_ma": float(np.mean(self._volumes)) if self._volumes else 0,
        }

    def signal(self) -> str:
        """Return 'BUY', 'SELL', or 'HOLD' based on MA cross + MACD."""
        factors = self.compute()
        ma20 = factors.get("ma20", 0)
        ma60 = factors.get("ma60", 0)
        macd = factors.get("macd", 0)
        macd_s = factors.get("macd_signal", 0)
        rsi = factors.get("rsi", 0)

        if not all([ma20, ma60, macd, macd_s, rsi]):
            return "HOLD"

        # MA crossover + MACD confirmation + RSI filter
        if ma20 > ma60 and macd > macd_s and rsi < 70:
            return "BUY"
        elif ma20 < ma60 and macd < macd_s and rsi > 30:
            return "SELL"
        return "HOLD"

    # ---- Internal helpers ----
    def _sma(self, arr, period):
        return float(np.mean(arr[-period:])) if len(arr) >= period else 0

    def _ema(self, arr, period):
        if len(arr) < period:
            return 0
        k = 2 / (period + 1)
        ema = arr[0]
        for v in arr[1:]:
            ema = v * k + ema * (1 - k)
        return ema

    def _macd(self, arr):
        if len(arr) < 26:
            return 0
        ema12 = self._ema(arr, 12)
        ema26 = self._ema(arr, 26)
        return ema12 - ema26

    def _macd_signal(self, arr):
        if len(arr) < 35:
            return 0
        macd_vals = []
        for i in range(26, len(arr) + 1):
            ema12 = self._ema(arr[:i], 12)
            ema26 = self._ema(arr[:i], 26)
            macd_vals.append(ema12 - ema26)
        if len(macd_vals) < 9:
            return 0
        return self._ema(np.array(macd_vals), 9)

    def _rsi(self, arr, period):
        if len(arr) < period + 1:
            return 50
        gains, losses = [], []
        for i in range(1, len(arr)):
            d = arr[i] - arr[i - 1]
            gains.append(max(d, 0))
            losses.append(max(-d, 0))
        avg_gain = float(np.mean(gains[-period:]))
        avg_loss = float(np.mean(losses[-period:]))
        if avg_loss == 0:
            return 100
        rs = avg_gain / avg_loss
        return 100 - (100 / (1 + rs))

    def _atr(self, period):
        if len(self._highs) < period + 1:
            return 0
        trs = []
        highs = list(self._highs)
        lows = list(self._lows)
        closes = list(self._closes)
        for i in range(1, len(highs)):
            tr = max(highs[i] - lows[i], abs(highs[i] - closes[i - 1]), abs(lows[i] - closes[i - 1]))
            trs.append(tr)
        return float(np.mean(trs[-period:])) if trs else 0
