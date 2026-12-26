"""The two facts beside the rule of the 2028 test. All numbers here are invented."""

import numpy as np
import pandas as pd
import pytest

from election_prediction.evaluation import economics_2028 as rules
from election_prediction.evaluation import economics_2028_description as description
from election_prediction.features.economics_2028 import CYCLES


def _estimates(values):
    cycles = range(1996, 1996 + 4 * len(values), 4)
    return pd.DataFrame({"office": "president", "method": "E2", "cycle": cycles, "c": values})


@pytest.mark.parametrize(
    ("values", "expected", "since", "others"),
    [
        ([-1.0, -1.0, -1.0], 3, 1996, []),
        ([1.0, -1.0, -1.0], 2, 2000, [1996]),
        ([-1.0, 1.0, -1.0], 2, 2004, [2000]),
        ([-1.0, -1.0, 1.0], 2, None, [2004]),
    ],
)
def test_direction_counts_the_expected_sign(values, expected, since, others):
    row = description.direction(_estimates(values))["president"]["E2"]
    assert row == {
        "n": 3,
        "expected": expected,
        "steady_since": since,
        "elections_with_the_other_sign": others,
    }


def _panel(effect):
    rng = np.random.default_rng(7)
    midterm = np.array([int(c % 4 == 2) for c in CYCLES])
    x = rng.normal(size=(len(CYCLES), 5))
    y = 0.5 - 0.03 * midterm + effect * x[:, 1] + rng.normal(scale=0.01, size=len(CYCLES))
    party = np.where(np.arange(len(CYCLES)) % 3 == 0, "DEMOCRAT", "REPUBLICAN")
    dem = np.where(party == "DEMOCRAT", y, 1 - y)
    panel = pd.DataFrame(x, columns=list(rules.NATIONAL)).assign(cycle=CYCLES, midterm=midterm)
    return panel.assign(
        president_party=party, dem_us_house=dem, dem_president=np.where(midterm == 1, np.nan, dem)
    )


def test_all_elections_uses_the_formula_of_the_plan():
    found = description.all_elections(_panel(-0.02))
    assert {found[o]["E2"]["n"] for o in ("us_house", "president")} == {28, 14}
    row = found["us_house"]["E2"]
    assert row["estimate"] == pytest.approx(-2, abs=0.5)
    assert not row["zero_inside"]
    assert row["estimate"] == pytest.approx((row["low_90"] + row["high_90"]) / 2)


def test_all_elections_agrees_with_statsmodels():
    sm = pytest.importorskip("statsmodels.api")
    panel = _panel(-0.003)
    found = description.all_elections(panel)
    y = np.where(panel["president_party"].eq("DEMOCRAT"), panel["dem_us_house"], 1 - panel["dem_us_house"])
    for name in rules.NATIONAL:
        fit = sm.OLS(100 * y, sm.add_constant(panel[["midterm", name]])).fit()
        low, high = fit.conf_int(0.10).loc[name]
        row = found["us_house"][name]
        assert (row["estimate"], row["low_90"], row["high_90"]) == pytest.approx(
            (fit.params[name], low, high), abs=1e-3
        )
        assert row["zero_inside"] == (low <= 0 <= high)
