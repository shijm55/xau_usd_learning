"""阶段 1：黄金交易计算器。

把"手、点、点差、杠杆、保证金"这些概念写成最简单的函数。
所有金额单位都是美元，价格是 1 盎司黄金的美元报价。
"""

# 标准合约：1 手 = 100 盎司
CONTRACT_SIZE = 100

# 最小报价单位（"点"）。多数平台黄金报价到小数点后两位，即 0.01；
# 也有平台把 0.1 叫做 1 点，所以做成可传入的参数。
PIP_SIZE = 0.01


def _direction_sign(direction: str) -> int:
    """把方向转成符号：买入（做多）= +1，卖出（做空）= -1。"""
    if direction == "buy":
        return 1
    if direction == "sell":
        return -1
    raise ValueError(f"direction 只能是 'buy' 或 'sell'，收到：{direction!r}")


def _check_lots(lots: float) -> None:
    if lots <= 0:
        raise ValueError(f"手数必须大于 0，收到：{lots}")


def pnl(entry_price: float, exit_price: float, lots: float, direction: str = "buy") -> float:
    """盈亏 = 价格变动 × 盎司数 × 方向。

    例：2400 买入 1 手，2410 平仓 → (2410 - 2400) × 100 × (+1) = +1000 美元
    """
    _check_lots(lots)
    sign = _direction_sign(direction)
    # 做多：涨了赚；做空：跌了赚，所以乘上方向符号
    price_change = exit_price - entry_price
    return price_change * CONTRACT_SIZE * lots * sign


def position_value(price: float, lots: float) -> float:
    """名义价值（合约总价值）= 价格 × 盎司数。

    例：2400 的价格持有 1 手 → 2400 × 100 = 240,000 美元
    """
    _check_lots(lots)
    return price * CONTRACT_SIZE * lots


def margin(price: float, lots: float, leverage: float) -> float:
    """所需保证金 = 名义价值 ÷ 杠杆。

    例：2400 买 1 手，杠杆 1:100 → 240,000 ÷ 100 = 2,400 美元
    """
    if leverage <= 0:
        raise ValueError(f"杠杆必须大于 0，收到：{leverage}")
    return position_value(price, lots) / leverage


def pip_value(lots: float, pip_size: float = PIP_SIZE) -> float:
    """点值：价格变动 1 个"点"时，持仓盈亏变化多少美元。

    例：1 手，1 点 = 0.01 → 0.01 × 100 = 1 美元
    """
    _check_lots(lots)
    return pip_size * CONTRACT_SIZE * lots


def spread_cost(bid: float, ask: float, lots: float) -> float:
    """点差成本 = (卖价 Ask - 买价 Bid) × 盎司数。

    买入按 Ask 成交、卖出按 Bid 成交，所以一开仓就先亏掉一个点差。
    例：Bid 2400.00 / Ask 2400.30，1 手 → 0.30 × 100 = 30 美元
    """
    _check_lots(lots)
    if ask < bid:
        raise ValueError(f"Ask 不应低于 Bid，收到：bid={bid}, ask={ask}")
    return (ask - bid) * CONTRACT_SIZE * lots
