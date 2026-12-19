"""Métricas de riesgo: volatilidad esperada y máximo drawdown."""

from __future__ import annotations

import numpy as np
import pandas as pd

DEFAULT_Q_LEVELS = np.array([i / 20 for i in range(1, 20)])


def volatilidad_analitica(
    q_values: np.ndarray,
    q_levels: np.ndarray | None = None,
) -> float:
    """
    Volatilidad exacta bajo interpolación lineal de la función cuantil.
    Extiende los extremos a u=0 y u=1 manteniendo constante el valor extremo.
    """
    q_values = np.asarray(q_values, dtype=float)
    if q_levels is None:
        q_levels = DEFAULT_Q_LEVELS
    else:
        q_levels = np.asarray(q_levels, dtype=float)

    u = np.concatenate(([0.0], q_levels, [1.0]))
    q = np.concatenate(([q_values[0]], q_values, [q_values[-1]]))

    du = np.diff(u)

    media = np.sum(0.5 * (q[:-1] + q[1:]) * du)

    d_izq = q[:-1] - media
    d_der = q[1:] - media
    varianza = np.sum(du * (d_izq**2 + d_izq * d_der + d_der**2) / 3.0)

    return float(np.sqrt(varianza))


def volatilidad_anualizada(
    vol: float,
    trading_days: int = 252,
    period_days: int = 30,
) -> float:
    """Anualiza una volatilidad de periodo (por defecto ~mensual)."""
    return float(vol * np.sqrt(trading_days / period_days))


def obtain_expected_volatility(
    q_values: np.ndarray,
    q_levels: np.ndarray | None = None,
) -> dict:
    """Volatilidad de periodo y anualizada a partir de cuantiles."""
    vol_period = volatilidad_analitica(q_values, q_levels=q_levels)
    vol_annualized = volatilidad_anualizada(vol_period)
    return {
        "period": vol_period,
        "annualized": vol_annualized,
    }


def simulate_trajectories(
    forecast: pd.DataFrame,
    n_simulations: int = 5000,
    seed: int = 42,
) -> np.ndarray:
    """Simula trayectorias de log-retornos muestreando la CDF cuantil en cada paso."""
    rng = np.random.default_rng(seed)

    q_cols = sorted(
        [c for c in forecast.columns if c.startswith("p")],
        key=lambda c: int(c[1:]),
    )
    quantile_levels = np.array([int(c[1:]) / 100 for c in q_cols])
    quantile_values = forecast[q_cols].to_numpy()

    n_steps = len(forecast)
    trajectories = np.zeros((n_simulations, n_steps))

    for t in range(n_steps):
        q = quantile_values[t]

        if not np.all(np.diff(q) >= 0):
            raise ValueError(f"Cuantiles desordenados en step {t}")

        u = rng.uniform(quantile_levels[0], quantile_levels[-1], n_simulations)
        trajectories[:, t] = np.interp(u, quantile_levels, q)

    return trajectories


def calculate_mdd(trajectories: np.ndarray) -> np.ndarray:
    """Maximum drawdown de cada trayectoria (capital inicial = 1)."""
    wealth = np.exp(np.cumsum(trajectories, axis=1))

    peaks = np.maximum.accumulate(
        np.column_stack([np.ones(wealth.shape[0]), wealth]),
        axis=1,
    )[:, 1:]

    drawdowns = (wealth - peaks) / peaks
    return drawdowns.min(axis=1)


def obtain_drawdown_risk(
    forecast: pd.DataFrame,
    n_simulations: int = 5000,
    seed: int = 42,
) -> dict:
    """Probabilidades de superar umbrales de máximo drawdown."""
    trajectories = simulate_trajectories(
        forecast,
        n_simulations=n_simulations,
        seed=seed,
    )
    mdd_array = calculate_mdd(trajectories)

    return {
        "probability_gt_5pct": float(np.mean(mdd_array < -0.05)),
        "probability_gt10pct": float(np.mean(mdd_array < -0.10)),
        "probability_gt20pct": float(np.mean(mdd_array < -0.20)),
    }
