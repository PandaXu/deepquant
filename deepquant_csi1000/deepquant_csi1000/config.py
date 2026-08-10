"""IM/MO contract configuration and risk parameters."""
from dataclasses import dataclass, field

# ---- Contracts ----
IM_SYMBOL = "IM2607"
IM_EXCHANGE = "CFFEX"
IM_VT_SYMBOL = f"{IM_SYMBOL}.{IM_EXCHANGE}"
IM_MULTIPLIER = 200  # 每点200元
IM_MARGIN_RATE = 0.12  # 12% 保证金

MO_SYMBOL = "MO2607"
MO_EXCHANGE = "CFFEX"
MO_VT_PREFIX = f"{MO_SYMBOL}.{MO_EXCHANGE}"
MO_MULTIPLIER = 100

# ---- Risk Parameters ----
STOP_LOSS_PCT = 0.02      # 止损 -2%
TAKE_PROFIT_PCT = 0.05    # 止盈 +5%
TRAIL_STOP_PCT = 0.01     # 追踪止损回撤 1%
MAX_POSITION = 2          # 最大持仓 2 手
POSITION_PCT = 0.20       # 20% 资金用于开仓

# ---- Signal Parameters ----
SIGNAL_INTERVAL = "5m"    # 5分钟 K 线信号
MA_FAST = 20              # 快线 MA20
MA_SLOW = 60              # 慢线 MA60
RSI_PERIOD = 14           # RSI 周期
RSI_OVERBOUGHT = 70       # RSI 超买
RSI_OVERSOLD = 30         # RSI 超卖

# ---- Data ----
SUBSCRIBE_SYMBOLS = [IM_VT_SYMBOL]
BAR_INTERVALS = ["1m", "5m", "15m", "1h", "d"]

# ---- Option Pricing ----
RISK_FREE_RATE = 0.02     # 无风险利率 2%
