"""Descriptive and point-in-time research primitives."""
import numpy as np
import pandas as pd
from scipy.stats import spearmanr


def aligned_changes(a, b, price_a=False, price_b=False):
    paired = pd.concat({"a": a, "b": b}, axis=1, join="inner").sort_index().dropna()
    for key, price in (("a", price_a), ("b", price_b)):
        values = paired[key]
        paired[key] = values.pct_change(fill_method=None) if price else values.diff()
    return paired.replace([np.inf, -np.inf], np.nan).dropna()


def correlation(a, b, min_sample=20):
    pair = pd.concat([a.rename("a"), b.rename("b")], axis=1).dropna()
    n = len(pair)
    if n < min_sample or min(pair.nunique()) < 2:
        return dict(n=n, pearson=None, spearman=None)
    return dict(n=n, pearson=float(pair.a.corr(pair.b)),
                spearman=float(spearmanr(pair.a, pair.b).statistic))


def lead_lag(changes, max_lag=20):
    """Positive lag means a leads b on the matched observation calendar."""
    return [dict(lag=lag, **correlation(changes.a.shift(lag), changes.b))
            for lag in range(-max_lag, max_lag + 1)]


def rolling_correlations(changes, windows=(20, 60, 120, 252)):
    return pd.DataFrame({n: changes.a.rolling(n).corr(changes.b) for n in windows})


def point_in_time(database, cutoff):
    return database.execute("""
        SELECT id, observed_on, released_at, value FROM indicator_history
        WHERE released_at <= CAST(? AS TIMESTAMPTZ)
        QUALIFY row_number() OVER (
            PARTITION BY id, observed_on ORDER BY released_at DESC, fetched_at DESC
        ) = 1 ORDER BY id, observed_on
    """, [cutoff]).fetchdf()


def forward_outcomes(prices, horizon):
    if horizon < 1:
        raise ValueError("Horizon must be positive")
    future = pd.concat([prices.shift(-i) for i in range(horizon + 1)], axis=1)
    complete = future.notna().all(axis=1) & (future > 0).all(axis=1)
    drawdown = (future / future.cummax(axis=1) - 1).min(axis=1)
    return pd.DataFrame({"return": (future.iloc[:, -1] / prices - 1).where(complete),
                         "drawdown": drawdown.where(complete)})


def event_starts(condition):
    condition = condition.fillna(False).astype(bool)
    return condition & ~condition.shift(fill_value=False)


def hit_rate(outcomes, condition, threshold=-0.05, block=60, repetitions=1000, seed=0):
    """Resample paired condition and outcome from the same full-calendar blocks."""
    if block < 1 or repetitions < 1 or len(outcomes) < block:
        raise ValueError("Insufficient time series or invalid bootstrap parameters")
    flags = condition.reindex(outcomes.index).fillna(False).astype(bool).to_numpy()
    valid = outcomes.notna().to_numpy()
    hit = outcomes.le(threshold).to_numpy()
    if not (valid & flags).any():
        return {"n": 0, "baseline_n": int(valid.sum()), "lift": None, "difference_ci": None}

    def rates(index):
        base = valid[index]
        selected = base & flags[index]
        return (hit[index][selected].mean(), hit[index][base].mean()) if selected.any() else (np.nan, np.nan)

    n = len(outcomes)
    observed, baseline = rates(np.arange(n))
    rng = np.random.default_rng(seed)
    differences = []
    for _ in range(repetitions):
        starts = rng.integers(0, n-block+1, size=(n+block-1)//block)
        index = (starts[:, None] + np.arange(block)).ravel()[:n]
        a, b = rates(index)
        if np.isfinite(a):
            differences.append(a-b)
    return {"n": int((valid & flags).sum()), "baseline_n": int(valid.sum()),
            "hit_rate": float(observed), "baseline": float(baseline),
            "lift": float(observed/baseline) if baseline else None,
            "difference_ci": np.quantile(differences, [0.025, 0.975]).tolist() if differences else None}
