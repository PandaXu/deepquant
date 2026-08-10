"""Black-Scholes option pricing and Greeks."""
import math
from scipy.stats import norm

from deepquant_csi1000 import config as cfg


def bs_price(S: float, K: float, T: float, sigma: float, option_type: str = "C") -> float:
    """Black-Scholes price for European call/put."""
    if T <= 0 or sigma <= 0:
        return max(0, S - K) if option_type == "C" else max(0, K - S)
    d1 = (math.log(S / K) + (cfg.RISK_FREE_RATE + sigma**2 / 2) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)
    if option_type == "C":
        return S * norm.cdf(d1) - K * math.exp(-cfg.RISK_FREE_RATE * T) * norm.cdf(d2)
    else:
        return K * math.exp(-cfg.RISK_FREE_RATE * T) * norm.cdf(-d2) - S * norm.cdf(-d1)


def bs_greeks(S: float, K: float, T: float, sigma: float, option_type: str = "C") -> dict:
    """Compute all Greeks for a European option."""
    if T <= 0 or sigma <= 0:
        return {"delta": 0, "gamma": 0, "theta": 0, "vega": 0, "rho": 0}

    d1 = (math.log(S / K) + (cfg.RISK_FREE_RATE + sigma**2 / 2) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)
    pdf_d1 = norm.pdf(d1)
    sqrt_t = math.sqrt(T)

    if option_type == "C":
        delta = norm.cdf(d1)
        theta = (-S * pdf_d1 * sigma / (2 * sqrt_t) - cfg.RISK_FREE_RATE * K * math.exp(-cfg.RISK_FREE_RATE * T) * norm.cdf(d2)) / 365
        rho = K * T * math.exp(-cfg.RISK_FREE_RATE * T) * norm.cdf(d2) / 100
    else:
        delta = norm.cdf(d1) - 1
        theta = (-S * pdf_d1 * sigma / (2 * sqrt_t) + cfg.RISK_FREE_RATE * K * math.exp(-cfg.RISK_FREE_RATE * T) * norm.cdf(-d2)) / 365
        rho = -K * T * math.exp(-cfg.RISK_FREE_RATE * T) * norm.cdf(-d2) / 100

    gamma = pdf_d1 / (S * sigma * sqrt_t)
    vega = S * pdf_d1 * sqrt_t / 100

    return {"delta": round(delta, 4), "gamma": round(gamma, 4), "theta": round(theta, 4),
            "vega": round(vega, 4), "rho": round(rho, 4)}


def implied_vol(S: float, K: float, T: float, market_price: float, option_type: str = "C") -> float:
    """Newton-Raphson solve for implied volatility."""
    if T <= 0 or market_price <= 0:
        return 0
    sigma = 0.3  # initial guess
    for _ in range(100):
        price = bs_price(S, K, T, sigma, option_type)
        vega = bs_greeks(S, K, T, sigma, option_type)["vega"] * 100
        if abs(vega) < 1e-9:
            break
        diff = price - market_price
        if abs(diff) < 1e-6:
            return sigma
        sigma -= diff / vega
        sigma = max(0.01, min(sigma, 3.0))
    return sigma
