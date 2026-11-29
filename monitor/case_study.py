"""November 2026 current-vintage exploratory comparison."""
import itertools

import pandas as pd

from monitor.research import aligned_changes, correlation, lead_lag

INDICATORS = ("SPY", "QQQ", "SOX", "TLT", "IEF", "SOFR-IORB", "SRF", "RESERVES",
              "HY OAS", "IG OAS", "VIX", "VXN", "MOVE", "DXY", "REAL10Y", "BE10Y", "Term_Premium")
PRICES = {"SPY", "QQQ", "SOX", "TLT", "IEF", "DXY"}


def november(database):
    rows = database.execute("""
        SELECT id, observed_on, value FROM indicator_history
        WHERE observed_on BETWEEN '2026-11-01' AND '2026-11-29'
        QUALIFY row_number() OVER (PARTITION BY id, observed_on ORDER BY fetched_at DESC) = 1
    """).fetchdf()
    series = {key: group.set_index("observed_on")["value"] for key, group in rows.groupby("id")}
    available = [key for key in INDICATORS if key in series]
    pairs = []
    for a, b in itertools.combinations(available, 2):
        changes = aligned_changes(series[a], series[b], a in PRICES, b in PRICES)
        pairs.append(dict(a=a, b=b, **correlation(changes.a, changes.b), lead_lag=lead_lag(changes)))
    return {"period": ["2026-11-01", "2026-11-29"], "method": "現行版本、共同觀察日、無填補",
            "min_sample": 20, "available": {key: len(series[key]) for key in available},
            "missing": [key for key in INDICATORS if key not in series], "pairs": pairs}
