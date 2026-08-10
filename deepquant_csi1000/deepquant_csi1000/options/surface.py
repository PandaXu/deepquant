"""Volatility surface builder from tick data."""
import numpy as np
from datetime import datetime
from collections import defaultdict

from deepquant_csi1000.options.pricing import implied_vol
from deepquant_csi1000 import config as cfg


class VolSurface:
    """Build and maintain a volatility surface for MO options."""

    def __init__(self):
        self._iv_data: dict[tuple, float] = {}  # (strike, expiry_date) → IV
        self._strikes: list[float] = []
        self._expiries: list[str] = []

    def on_tick(self, tick: dict):
        """Update IV from an option tick."""
        if not tick.get("vt_symbol", "").startswith("MO"):
            return
        S = tick.get("last_price", 0)
        strike = tick.get("option_strike", 0)
        expiry = tick.get("option_expiry", "")
        option_type = tick.get("option_type", "C")

        if not S or not strike or not expiry:
            return

        T = self._days_to_expiry(expiry)
        if T <= 0:
            return

        iv = implied_vol(S, strike, T, S, option_type)  # use last_price as market_price approximation
        if iv > 0:
            key = (strike, expiry)
            self._iv_data[key] = iv
            if strike not in self._strikes:
                self._strikes.append(strike)
            if expiry not in self._expiries:
                self._expiries.append(expiry)

    def surface_data(self) -> dict:
        """Return surface data suitable for ECharts heatmap: {strikes, expiries, matrix}."""
        if not self._strikes or not self._expiries:
            return {"strikes": [], "expiries": [], "matrix": []}

        strikes = sorted(set(self._strikes))
        expiries = sorted(set(self._expiries))
        matrix = []
        for exp in expiries:
            row = []
            for k in strikes:
                row.append(round(self._iv_data.get((k, exp), 0), 4))
            matrix.append(row)

        return {"strikes": strikes, "expiries": expiries, "matrix": matrix}

    @staticmethod
    def _days_to_expiry(expiry_str: str) -> float:
        try:
            dt = datetime.fromisoformat(expiry_str)
            return max(0, (dt - datetime.now()).days / 365.0)
        except Exception:
            return 0.1
