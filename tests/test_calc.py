"""calc.py 的单元测试：每个测试都是一道手算能验证的小题。"""

import pytest

from xau import calc


# ---------- 盈亏 ----------

def test_pnl_buy_profit():
    # 2400 买入 1 手，涨到 2410 → 赚 10 × 100 = 1000
    assert calc.pnl(2400, 2410, 1, "buy") == pytest.approx(1000)


def test_pnl_buy_loss():
    # 2400 买入 1 手，跌到 2395 → 亏 5 × 100 = 500
    assert calc.pnl(2400, 2395, 1, "buy") == pytest.approx(-500)


def test_pnl_sell_profit():
    # 做空：2400 卖出 1 手，跌到 2390 → 赚 1000
    assert calc.pnl(2400, 2390, 1, "sell") == pytest.approx(1000)


def test_pnl_small_lots():
    # 0.1 手（迷你手）= 10 盎司，涨 10 美元 → 赚 100
    assert calc.pnl(2400, 2410, 0.1, "buy") == pytest.approx(100)


def test_pnl_invalid_direction():
    with pytest.raises(ValueError):
        calc.pnl(2400, 2410, 1, "long")


def test_pnl_invalid_lots():
    with pytest.raises(ValueError):
        calc.pnl(2400, 2410, 0, "buy")


# ---------- 名义价值与保证金 ----------

def test_position_value():
    # 2400 × 100 盎司 = 240,000
    assert calc.position_value(2400, 1) == pytest.approx(240_000)


def test_margin_leverage_100():
    # 240,000 ÷ 100 = 2,400
    assert calc.margin(2400, 1, 100) == pytest.approx(2400)


def test_margin_leverage_20():
    # 杠杆越低，保证金越高：240,000 ÷ 20 = 12,000
    assert calc.margin(2400, 1, 20) == pytest.approx(12_000)


def test_margin_invalid_leverage():
    with pytest.raises(ValueError):
        calc.margin(2400, 1, 0)


# ---------- 点值 ----------

def test_pip_value_default():
    # 1 手，1 点 = 0.01 → 1 美元
    assert calc.pip_value(1) == pytest.approx(1)


def test_pip_value_other_pip_size():
    # 有的平台 1 点 = 0.1 → 1 手每点 10 美元
    assert calc.pip_value(1, pip_size=0.1) == pytest.approx(10)


# ---------- 点差成本 ----------

def test_spread_cost():
    # 点差 0.30 美元，1 手 → 30 美元
    assert calc.spread_cost(2400.00, 2400.30, 1) == pytest.approx(30)


def test_spread_cost_invalid_quote():
    with pytest.raises(ValueError):
        calc.spread_cost(2400.30, 2400.00, 1)
