"""Summarize published observations against their own prior history."""
import math
import statistics


def unusual(series):
    signals = []
    for key, observations in series.items():
        history = [value for _, value in observations[-253:-1]]
        if len(history) < 60:
            continue
        day, value = observations[-1]
        mean = statistics.mean(history)
        sd = statistics.stdev(history)
        if not sd or not math.isfinite(sd):
            continue
        percentile = (sum(x < value for x in history) + 0.5 * sum(x == value for x in history)) / len(history)
        zscore = (value - mean) / sd
        if abs(zscore) >= 2 and (percentile >= 0.95 or percentile <= 0.05):
            signals.append(dict(indicator=key, observed=day, sample=len(history),
                                zscore=round(zscore, 2), percentile=round(percentile * 100, 1)))
    return sorted(signals, key=lambda row: abs(row["zscore"]), reverse=True)
