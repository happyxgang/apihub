"""Money & precision rules — single source of truth (architecture §6.4).

Rules:
- 单价 (price)            : DECIMAL(18,8)  USD / 1,000,000 tokens
- 计费成本 (computed_cost) : DECIMAL(18,10) — 不提前舍入；先按高精度求和，最后量化
- 钱包余额 (wallet)        : DECIMAL(18,6)  内部精度
- 展示 (display)          : 4 位
舍入：ROUND_HALF_UP（与 §6.4 一致）。
"""
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP, getcontext

# 充足精度，避免中间运算丢位（token 量 * 单价的乘除链）
getcontext().prec = 50

PER_MILLION: Decimal = Decimal(1_000_000)

PRICE_Q: Decimal = Decimal("0.00000001")     # 1e-8  DECIMAL(18,8)
COST_Q: Decimal = Decimal("0.0000000001")    # 1e-10 DECIMAL(18,10)
WALLET_Q: Decimal = Decimal("0.000001")      # 1e-6  DECIMAL(18,6)
DISPLAY_Q: Decimal = Decimal("0.0001")       # 1e-4  展示


def d(x) -> Decimal:
    """Coerce to Decimal without binary-float error (str round-trip)."""
    if isinstance(x, Decimal):
        return x
    return Decimal(str(x))


def q_price(x) -> Decimal:
    return d(x).quantize(PRICE_Q, rounding=ROUND_HALF_UP)


def q_cost(x) -> Decimal:
    return d(x).quantize(COST_Q, rounding=ROUND_HALF_UP)


def q_wallet(x) -> Decimal:
    return d(x).quantize(WALLET_Q, rounding=ROUND_HALF_UP)


def q_display(x) -> Decimal:
    return d(x).quantize(DISPLAY_Q, rounding=ROUND_HALF_UP)
