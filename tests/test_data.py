"""data.py 的单元测试：全部用手造的小数据，不联网。"""

import pandas as pd
import pytest

from xau import data


def make_m5(start: str, n: int) -> pd.DataFrame:
    """造 n 根 M5 K 线：第 i 根 Open=100+i，High=Open+2，Low=Open-1，Close=Open+1，Volume=10。"""
    idx = pd.date_range(start, periods=n, freq="5min", tz="UTC")
    opens = [100.0 + i for i in range(n)]
    return pd.DataFrame(
        {
            "Open": opens,
            "High": [o + 2 for o in opens],
            "Low": [o - 1 for o in opens],
            "Close": [o + 1 for o in opens],
            "Volume": [10] * n,
        },
        index=idx,
    )


# ---------- 重采样 ----------

def test_resample_m5_to_h1():
    # 24 根 M5 = 2 小时 → 2 根 H1
    h1 = data.resample_ohlc(make_m5("2026-01-05 00:00", 24), "1h")
    assert len(h1) == 2
    first = h1.iloc[0]
    # 第一个小时包含第 0~11 根：Open 取第 0 根，Close 取第 11 根
    assert first["Open"] == 100
    assert first["Close"] == 111 + 1
    assert first["High"] == 111 + 2   # 最高在最后一根
    assert first["Low"] == 100 - 1    # 最低在第一根
    assert first["Volume"] == 12 * 10


def test_resample_drops_empty_periods():
    # 周五最后 1 小时 + 下周一第 1 小时，中间周末没有数据
    fri = make_m5("2026-01-09 20:00", 12)
    mon = make_m5("2026-01-12 00:00", 12)
    h1 = data.resample_ohlc(pd.concat([fri, mon]), "1h")
    # 不删空 K 线的话会有 53 根，删掉后只剩 2 根
    assert len(h1) == 2
    assert not h1.isna().any().any()


def test_resample_with_offset():
    # 日线从 22:00 开始：21:00~21:55 属于前一天，22:00 起属于新的一天
    m5 = make_m5("2026-01-05 21:00", 24)
    d1 = data.resample_ohlc(m5, "24h", offset="22h")
    assert len(d1) == 2
    assert d1.iloc[1]["Open"] == 112   # 第 12 根正好是 22:00


# ---------- 清洗 ----------

def test_clean_flattens_columns_and_converts_utc():
    # 模拟 yfinance 的格式：两层列名 + 纽约时间 + 多余的 Adj Close + 一行空数据 + 一行重复
    idx = pd.DatetimeIndex(
        ["2026-01-05 10:00", "2026-01-05 09:00", "2026-01-05 11:00", "2026-01-05 11:00"],
        tz="America/New_York",
    )
    cols = pd.MultiIndex.from_product([["Adj Close", *data.OHLCV], ["GC=F"]])
    raw = pd.DataFrame(1.0, index=idx, columns=cols)
    raw.iloc[0, :] = float("nan")             # 10:00 整行为空
    raw.iloc[3, cols.get_loc(("Close", "GC=F"))] = 2.0  # 11:00 的第二条

    df = data.clean(raw)
    assert list(df.columns) == data.OHLCV
    assert str(df.index.tz) == "UTC"
    # 剩下 09:00 和 11:00（纽约冬令时 = UTC-5）
    assert list(df.index.hour) == [14, 16]
    assert df["Close"].iloc[-1] == 2.0        # 重复时间保留最后一条


# ---------- 缓存 ----------

def test_load_uses_cache(tmp_path, monkeypatch):
    calls = []

    def fake_download(symbol, interval, period):
        calls.append(1)
        return make_m5("2026-01-05", 3)

    # 用假的 download 代替联网下载
    monkeypatch.setattr(data, "download", fake_download)

    first = data.load("GC=F", "5m", "60d", data_dir=tmp_path)
    second = data.load("GC=F", "5m", "60d", data_dir=tmp_path)
    assert len(calls) == 1                     # 第二次读的是缓存
    pd.testing.assert_frame_equal(first, second, check_freq=False)
    assert (tmp_path / "GC_F_5m_60d.parquet").exists()

    data.load("GC=F", "5m", "60d", refresh=True, data_dir=tmp_path)
    assert len(calls) == 2                     # refresh 强制重新下载


def test_download_empty_raises(monkeypatch):
    import yfinance as yf
    monkeypatch.setattr(yf, "download", lambda *a, **k: pd.DataFrame())
    with pytest.raises(ValueError):
        data.download("GC=F", "1m", "max")
