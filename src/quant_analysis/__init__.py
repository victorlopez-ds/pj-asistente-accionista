"""Análisis cuantitativo: forecast, riesgo y comparación con benchmark."""

from .analysis import analysis_to_json, run_analysis
from .benchmark import (
    compute_probability_outperform,
    obtain_forecast_market,
    obtain_market_correlation,
    obtain_mu,
    obtain_probability_outperform,
    obtain_sigma,
)
from .data import compute_returns, fetch_data
from .forecasting import (
    forecast_returns,
    load_ts_model,
    obtain_forecast,
    obtain_probability_positive_return,
)
from .risk_metrics import (
    calculate_mdd,
    obtain_drawdown_risk,
    obtain_expected_volatility,
    simulate_trajectories,
    volatilidad_analitica,
    volatilidad_anualizada,
)

__all__ = [
    "analysis_to_json",
    "calculate_mdd",
    "compute_probability_outperform",
    "compute_returns",
    "fetch_data",
    "forecast_returns",
    "load_ts_model",
    "obtain_drawdown_risk",
    "obtain_expected_volatility",
    "obtain_forecast",
    "obtain_forecast_market",
    "obtain_market_correlation",
    "obtain_mu",
    "obtain_probability_outperform",
    "obtain_probability_positive_return",
    "obtain_sigma",
    "run_analysis",
    "simulate_trajectories",
    "volatilidad_analitica",
    "volatilidad_anualizada",
]
