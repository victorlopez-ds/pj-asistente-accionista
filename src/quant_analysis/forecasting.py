"""Forecast de rendimientos con Chronos-2."""

from __future__ import annotations

import numpy as np
import pandas as pd
import torch
from chronos import Chronos2Pipeline


def load_ts_model(model_id: str = "amazon/chronos-2") -> Chronos2Pipeline:
    """Carga el pipeline Chronos-2 en GPU si está disponible."""
    device = "cuda" if torch.cuda.is_available() else "cpu"
    return Chronos2Pipeline.from_pretrained(model_id, device_map=device)


def forecast_returns(
    pipeline: Chronos2Pipeline,
    history: np.ndarray,
    horizon: int = 20,
) -> pd.DataFrame:
    """
    Predice cuantiles de rendimientos futuros.

    history: array con rendimientos observados hasta el origen.
    Devuelve una tabla con cuantiles p5..p95 para cada paso del horizonte.
    """
    history = np.asarray(history, dtype=np.float32)

    if len(history) < 30:
        raise ValueError("Se necesitan más observaciones históricas.")

    if not np.isfinite(history).all():
        raise ValueError("La serie contiene valores no finitos.")

    quantile_levels = [i / 20 for i in range(1, 20)]
    quantiles, _means = pipeline.predict_quantiles(
        inputs=[history],
        prediction_length=horizon,
        quantile_levels=quantile_levels,
    )

    # Forma: (variables, horizonte, cuantiles)
    q = quantiles[0].detach().cpu().numpy()

    data: dict[str, np.ndarray] = {"step": np.arange(1, horizon + 1)}
    for i in range(1, 20):
        data[f"p{i * 5}"] = q[0, :, i - 1]

    forecast = pd.DataFrame(data)
    forecast.set_index("step", inplace=True)
    return forecast


def _cumulative_simple_returns(forecast: pd.DataFrame) -> pd.Series:
    """Suma log-retornos por cuantil y convierte a rendimientos simples."""
    cumulative_quantiles = forecast.drop(columns="step", errors="ignore").sum()
    return np.exp(cumulative_quantiles) - 1


def obtain_forecast(forecast: pd.DataFrame) -> dict:
    """Resume el forecast en retorno esperado y distribución de cuantiles."""
    cumulative_returns = _cumulative_simple_returns(forecast)

    return {
        "expected_return": float(cumulative_returns["p50"]),
        "return_distribution": cumulative_returns.to_dict(),
    }


def obtain_probability_positive_return(forecast: pd.DataFrame) -> float:
    """
    Probabilidad de retorno acumulado positivo, interpolando la CDF empírica
    definida por los cuantiles del forecast.
    """
    cumulative_returns = _cumulative_simple_returns(forecast)
    q_cols = sorted(
        [c for c in cumulative_returns.index if str(c).startswith("p")],
        key=lambda c: int(str(c)[1:]),
    )
    q_values = cumulative_returns[q_cols].to_numpy(dtype=float)
    q_levels = np.array([int(c[1:]) / 100 for c in q_cols])

    prob_leq_zero = float(np.interp(0.0, q_values, q_levels, left=0.0, right=1.0))
    return 1.0 - prob_leq_zero
