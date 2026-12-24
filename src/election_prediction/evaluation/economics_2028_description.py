"""Two facts for the report of the 2028 test that no rule uses (docs/economics-2028-plan.md, section 12).

The formulas, the benchmarks and the rule stand in ``economics_2028.py``, which did not change
between the first and the second run. Here is only a description of what the estimates said.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from .economics_2028 import NATIONAL, t95


def direction(predictions: pd.DataFrame) -> dict[str, dict]:
    """For each office and formula: in which elections the estimate of ``c`` had the expected sign.

    ``steady_since`` is the first election from which on every estimate had it. The estimates are
    not independent: each one uses all elections before it.
    """
    out: dict[str, dict] = {}
    for (office, name), rows in predictions[predictions["method"].isin(list(NATIONAL))].groupby(
        ["office", "method"]
    ):
        rows = rows.sort_values("cycle")
        cycles = [int(c) for c in rows["cycle"]]
        fits = [bool(c * NATIONAL[str(name)] > 0) for c in rows["c"].astype(float)]
        others = [cycle for cycle, fit in zip(cycles, fits, strict=True) if not fit]
        later = [cycle for cycle in cycles if not others or cycle > max(others)]
        out.setdefault(str(office), {})[str(name)] = {
            "n": len(cycles),
            "expected": sum(fits),
            "steady_since": min(later) if later else None,
            "elections_with_the_other_sign": others,
        }
    return out


def all_elections(panel: pd.DataFrame) -> dict[str, dict]:
    """``c`` estimated once from all elections, with its 90 percent range, in points per percentage point.

    The House vote formula has the midterm term, the presidential one has not, as in the plan. The
    range is the usual one of least squares. It is not corrected for looking at several formulas.
    """
    out: dict[str, dict] = {}
    for office in ("us_house", "president"):
        rows = panel.dropna(subset=[f"dem_{office}"])
        if office == "president":
            rows = rows[rows["midterm"].eq(0)]
        out[office] = {}
        for name in NATIONAL:
            used = rows.dropna(subset=[name])
            dem = used[f"dem_{office}"].to_numpy(float)
            y = np.where(used["president_party"].eq("DEMOCRAT"), dem, 1 - dem)
            parts = [np.ones(len(used))]
            if office == "us_house":
                parts.append(used["midterm"].to_numpy(float))
            x = np.column_stack([*parts, used[name].to_numpy(float)])
            coef, *_ = np.linalg.lstsq(x, y, rcond=None)
            left = y - x @ coef
            freedom = len(y) - x.shape[1]
            error = math.sqrt(float(left @ left) / freedom * np.linalg.inv(x.T @ x)[-1, -1])
            half = t95(freedom) * error
            low, high = 100 * (coef[-1] - half), 100 * (coef[-1] + half)
            out[office][name] = {
                "n": len(used),
                "estimate": float(100 * coef[-1]),
                "low_90": float(low),
                "high_90": float(high),
                "zero_inside": bool(low <= 0 <= high),
            }
    return out
