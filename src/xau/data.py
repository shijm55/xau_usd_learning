"""阶段 2：数据下载、本地缓存与重采样。

统一约定（后面所有模块都按这个格式用数据）：
- 列名固定为 Open / High / Low / Close / Volume
- 索引是时间，从早到晚排序，没有重复
- 日内数据（分钟、小时）的时间统一为 UTC；日线是不带时区的日期
"""

from pathlib import Path

import pandas as pd

# 缓存目录：项目根目录下的 data/（已在 .gitignore 中忽略）
DATA_DIR = Path(__file__).resolve().parents[2] / "data"

OHLCV = ["Open", "High", "Low", "Close", "Volume"]

# 重采样时每一列的合并规则
OHLC_AGG = {
    "Open": "first",   # 第一根的开盘价
    "High": "max",     # 区间最高
    "Low": "min",      # 区间最低
    "Close": "last",   # 最后一根的收盘价
    "Volume": "sum",   # 成交量相加
}


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """把 yfinance 返回的原始数据整理成统一格式。"""
    df = df.copy()

    # 1. yfinance 返回两层列名 (Price, Ticker)，只保留第一层
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    # 2. 只保留 OHLCV，丢掉 Adj Close 等
    df = df[OHLCV]

    # 3. 时区：带时区的（日内数据）统一转成 UTC
    if df.index.tz is not None:
        df.index = df.index.tz_convert("UTC")
    df.index.name = "time"

    # 4. 删掉价格全空的行，排序，去掉重复时间（保留最后一条）
    df = df.dropna(subset=["Open", "High", "Low", "Close"], how="all")
    df = df.sort_index()
    df = df[~df.index.duplicated(keep="last")]
    return df


def download(symbol: str = "GC=F", interval: str = "1d", period: str = "max") -> pd.DataFrame:
    """从 yfinance 下载数据并清洗。

    interval：'1m' '5m' '15m' '1h' '1d' ...
    period：  '7d' '60d' '1y' '5y' 'max' ...
    注意 yfinance 的限制：1m 只有近 7 天，5m/15m 近 60 天，1h 近 730 天。
    """
    import yfinance as yf  # 放在函数里导入：只用缓存或只做重采样时不需要它

    raw = yf.download(symbol, interval=interval, period=period,
                      auto_adjust=False, progress=False)
    if raw.empty:
        raise ValueError(f"没有下载到数据：{symbol} {interval} {period}（检查网络或周期限制）")
    return clean(raw)


def cache_path(symbol: str, interval: str, period: str, data_dir: Path = DATA_DIR) -> Path:
    """缓存文件名，例如 data/GC_F_1h_730d.parquet（文件名里不能有 '='）。"""
    safe = symbol.replace("=", "_").replace("^", "")
    return Path(data_dir) / f"{safe}_{interval}_{period}.parquet"


def load(symbol: str = "GC=F", interval: str = "1d", period: str = "max",
         refresh: bool = False, data_dir: Path = DATA_DIR) -> pd.DataFrame:
    """读数据：有缓存就读缓存，没有（或 refresh=True）才下载并保存。

    想要最新数据时传 refresh=True。
    """
    path = cache_path(symbol, interval, period, data_dir)
    if path.exists() and not refresh:
        return pd.read_parquet(path)

    df = download(symbol, interval, period)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path)
    return df


def resample_ohlc(df: pd.DataFrame, rule: str, offset: str | None = None) -> pd.DataFrame:
    """小周期合成大周期，例如 M5 → H1：resample_ohlc(df, "1h")。

    rule：'15min' '1h' '4h' '1D' '1W' ...（pandas 写法，小时用小写 h）
    offset：调整区间起点，例如 resample_ohlc(df, '24h', offset='22h') 让日线
            从 UTC 22:00 开始（接近纽约 18:00 的期货交易日分界）。
            注意：带 offset 时日线要写 '24h'，pandas 对 '1D' 会忽略 offset。
    """
    resampled = df.resample(rule, offset=offset).agg(OHLC_AGG)
    # 周末/休市的区间里没有任何 K 线，合成后 Open 为 NaN，删掉
    return resampled.dropna(subset=["Open"])
