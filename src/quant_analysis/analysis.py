"""Orquestación del análisis cuantitativo y respuesta JSON."""

from __future__ import annotations

import json
import uuid
from typing import Any

import numpy as np

from .benchmark import obtain_probability_outperform
from .data import compute_returns, fetch_data
from .forecasting import (
    forecast_returns,
    load_ts_model,
    obtain_forecast,
    obtain_probability_positive_return,
)
from .risk_metrics import obtain_drawdown_risk, obtain_expected_volatility

MODEL_ID = "amazon/chronos-2"
DISTRIBUTION_QUANTILES = ("p10", "p25", "p50", "p75", "p90")

def _new_request_id() -> str:
    return f"fcst_{uuid.uuid4().hex[:10]}"


def _round_floats(value: Any, ndigits: int = 3) -> Any:
    if isinstance(value, (float, np.floating)):
        return round(float(value), ndigits)
    if isinstance(value, dict):
        return {key: _round_floats(item, ndigits) for key, item in value.items()}
    return value


def _subset_distribution(distribution: dict[str, float]) -> dict[str, float]:
    return {
        quantile: float(distribution[quantile])
        for quantile in DISTRIBUTION_QUANTILES
        if quantile in distribution
    }


def _volatility_from_distribution(distribution: dict[str, float]) -> dict[str, float]:
    q_cols = sorted(
        [col for col in distribution if str(col).startswith("p")],
        key=lambda col: int(str(col)[1:]),
    )
    q_values = np.array([distribution[col] for col in q_cols], dtype=float)
    q_levels = np.array([int(col[1:]) / 100 for col in q_cols])
    return obtain_expected_volatility(q_values, q_levels)


def run_analysis(
    ticker: str = "AAPL",
    horizon: int = 30,
    period: str = "2y",
    interval: str = "1d",
    market_ticker: str = "^GSPC",
    round_digits: int = 3,
) -> dict[str, Any]:
    """Ejecuta el pipeline cuantitativo y devuelve el payload del contrato JSON."""
    pipeline = load_ts_model(MODEL_ID)
    close = fetch_data(ticker=ticker, period=period, interval=interval)
    returns = compute_returns(close, ticker=ticker)
    forecast = forecast_returns(
        pipeline,
        returns["target"].to_numpy(),
        horizon=horizon,
    )

    summary = obtain_forecast(forecast)
    distribution = summary["return_distribution"]

    payload = {
        "request_id": _new_request_id(),
        "asset": ticker,
        "horizon": {
            "value": horizon,
            "unit": "trading_days",
        },
        "model": {
            "name": "chronos-2",
            "version": "2",
            "type": "foundation_model",
        },
        "forecast": {
            "expected_return": float(summary["expected_return"]),
            "return_distribution": _subset_distribution(distribution),
            "probability_positive_return": obtain_probability_positive_return(
                forecast
            ),
            "expected_volatility": _volatility_from_distribution(distribution),
            "drawdown_risk": obtain_drawdown_risk(forecast),
            "probability_outperform_benchmark": obtain_probability_outperform(
                pipeline,
                forecast,
                close,
                period=period,
                interval=interval,
                horizon=horizon,
                market_ticker=market_ticker,
            ),
        },
    }
    return _round_floats(payload, ndigits=round_digits)


def analysis_to_json(payload: dict[str, Any] | None = None, **kwargs: Any) -> str:
    """Serializa el análisis a JSON (indentado, para inspección o HTTP)."""
    if payload is None:
        payload = run_analysis(**kwargs)
    return json.dumps(payload, indent=2)


if __name__ == "__main__":
    print(analysis_to_json())
