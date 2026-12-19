"""Descarga de cotizaciones y cálculo de rendimientos."""

import numpy as np
import pandas as pd
import yfinance as yf


def fetch_data(ticker: str, period: str, interval: str) -> pd.Series:
    """Descarga precios de cierre ajustados desde Yahoo Finance."""
    raw = yf.download(
        tickers=ticker,
        period=period,
        interval=interval,
        auto_adjust=True,
        progress=False,
    )

    if raw.empty:
        raise RuntimeError("Yahoo Finance no ha devuelto datos.")

    close = raw["Close"]
    if isinstance(close, pd.DataFrame):
        if ticker in close.columns:
            close = close[ticker]
        else:
            close = close.iloc[:, 0]

    close = close.dropna().astype(float).sort_index()
    close.index = pd.to_datetime(close.index).tz_localize(None)
    close = close[~close.index.duplicated(keep="last")]

    return close


def compute_returns(close: pd.Series, ticker: str) -> pd.DataFrame:
    """Calcula rendimientos logarítmicos a partir de una serie de cierres."""
    returns = np.log(close / close.shift(1)).dropna()
    returns.name = "target"

    return pd.DataFrame(
        {
            "timestamp": returns.index,
            "target": returns.to_numpy(),
            "item_id": ticker,
        }
    )
