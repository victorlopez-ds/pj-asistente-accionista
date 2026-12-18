"""Comparación del activo frente a un benchmark de mercado."""

from __future__ import annotations

import numpy as np
import pandas as pd
from chronos import Chronos2Pipeline
from scipy.stats import norm

from .data import compute_returns, fetch_data
from .forecasting import forecast_returns


def compute_probability_outperform(
    mu_asset: float,
    sigma_asset: float,
    mu_market: float,
    sigma_market: float,
    correlation: float,
) -> float:
    """P(R_asset > R_market) bajo normalidad conjunta de los retornos."""
    mu_diff = mu_asset - mu_market
    variance_diff = (
        sigma_asset**2
        + sigma_market**2
        - 2 * correlation * sigma_asset * sigma_market
    )
    sigma_diff = np.sqrt(variance_diff)

    if sigma_diff == 0:
        return float(mu_diff > 0)

    return float(norm.cdf(mu_diff / sigma_diff))


def obtain_mu(forecast: pd.DataFrame) -> float:
    """Retorno esperado (mediana) en el último paso del horizonte."""
    return float(forecast.iloc[-1]["p50"])


def obtain_sigma(forecast: pd.DataFrame) -> float:
    """
    Desviación típica aproximada a partir del rango intercuantil p10-p90
    del último paso (z ≈ 1.2816 para N(0,1)).
    """
    last = forecast.iloc[-1]
    return float((last["p90"] - last["p10"]) / (2 * 1.2816))


def obtain_forecast_market(
    pipeline: Chronos2Pipeline,
    period: str,
    interval: str,
    horizon: int,
    market_ticker: str = "^GSPC",
) -> pd.DataFrame:
    """Forecast de rendimientos del benchmark de mercado."""
    close = fetch_data(ticker=market_ticker, period=period, interval=interval)
    returns_market = compute_returns(close, ticker=market_ticker)
    return forecast_returns(
        pipeline,
        returns_market["target"].to_numpy(),
        horizon=horizon,
    )


def obtain_market_correlation(
    asset_close: pd.Series,
    period: str,
    interval: str,
    market_ticker: str = "^GSPC",
) -> float:
    """Correlación de log-retornos entre el activo y el mercado."""
    market_close = fetch_data(
        ticker=market_ticker,
        period=period,
        interval=interval,
    )

    asset_returns = np.log(asset_close / asset_close.shift(1))
    market_returns = np.log(market_close / market_close.shift(1))

    returns = pd.concat(
        [
            asset_returns.rename("asset"),
            market_returns.rename("market"),
        ],
        axis=1,
    ).dropna()

    return float(returns["asset"].corr(returns["market"]))


def obtain_probability_outperform(
    pipeline: Chronos2Pipeline,
    forecast_asset: pd.DataFrame,
    asset_close: pd.Series,
    period: str,
    interval: str,
    horizon: int,
    market_ticker: str = "^GSPC",
) -> float:
    """Probabilidad de que el activo supere al benchmark en el horizonte."""
    mu_asset = obtain_mu(forecast_asset)
    sigma_asset = obtain_sigma(forecast_asset)

    forecast_market = obtain_forecast_market(
        pipeline,
        period=period,
        interval=interval,
        horizon=horizon,
        market_ticker=market_ticker,
    )
    mu_market = obtain_mu(forecast_market)
    sigma_market = obtain_sigma(forecast_market)

    market_corr = obtain_market_correlation(
        asset_close,
        period=period,
        interval=interval,
        market_ticker=market_ticker,
    )

    return compute_probability_outperform(
        mu_asset,
        sigma_asset,
        mu_market,
        sigma_market,
        market_corr,
    )
