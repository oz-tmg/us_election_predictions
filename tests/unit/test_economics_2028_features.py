"""Formulas of the 2028 plan, checked by hand. All numbers here are invented."""

import math

import pandas as pd
import pytest

from election_prediction.data.economics_2028 import CPI_NEW_BASE, CPI_OLD_BASE, STATES, EconomicInputError
from election_prediction.features import economics_2028 as features


def _income(cycle, start):
    return {f"{cycle}:Q2": 220.0, f"{cycle - 1}:Q2": 200.0, f"{start}:Q1": 180.0}


def test_midterm_formulas_by_hand():
    prices = {"1990:Q2": 110.0, "1989:Q2": 100.0, "1989:Q1": 100.0}
    row = features.national_row(
        1990,
        income=("NDPI90Q3", _income(1990, 1989)),
        prices=("PCON90Q3", prices),
        jobless=("RUC90Q3", {"1990:06": 5.2, "1989:06": 5.3}),
        cpi={(CPI_NEW_BASE, 1990, 6): 130.0, (CPI_NEW_BASE, 1989, 6): 124.0, (CPI_NEW_BASE, 1989, 1): 121.0},
    )
    assert row["E1"] == pytest.approx(0.0)  # 220/110 = 200/100
    assert row["E2"] == pytest.approx(100 * math.log(130 / 124))
    assert row["E3"] == pytest.approx(-0.1)
    assert row["E4"] == pytest.approx(100 * 12 / 17 * math.log(130 / 121))
    assert row["E5"] == pytest.approx(100 * 4 / 5 * math.log(2.0 / 1.8))
    assert row["data_vintage"] == "1990-08-15"
    assert row["income_vintage"] == "NDPI90Q3"


def test_presidential_year_looks_back_to_the_first_january_of_the_term():
    prices = {"1984:Q2": 110.0, "1983:Q2": 105.0, "1981:Q1": 90.0}
    row = features.national_row(
        1984,
        income=("NDPI84Q3", _income(1984, 1981)),
        prices=("PCON84Q3", prices),
        jobless=("RUC84Q3", {"1984:06": 7.0, "1983:06": 10.0}),
        cpi={(CPI_OLD_BASE, 1984, 6): 310.0, (CPI_OLD_BASE, 1983, 6): 298.0, (CPI_OLD_BASE, 1981, 1): 260.0},
    )
    assert row["cpi_series"] == CPI_OLD_BASE  # one decimal on the new base is too coarse before 1988
    assert row["E4"] == pytest.approx(100 * 12 / 41 * math.log(310 / 260))
    assert row["E5"] == pytest.approx(100 * 4 / 13 * math.log((220 / 110) / (180 / 90)))


def test_missing_quarter_stops_the_row():
    with pytest.raises(EconomicInputError, match="income 1990"):
        features.national_row(
            1990,
            income=("NDPI90Q3", {}),
            prices=("PCON90Q3", {}),
            jobless=("RUC90Q3", {}),
            cpi={
                (CPI_NEW_BASE, 1990, 6): 1.0,
                (CPI_NEW_BASE, 1989, 6): 1.0,
                (CPI_NEW_BASE, 1989, 1): 1.0,
            },
        )


def test_term_start():
    assert [features.term_start(c) for c in (1970, 1972, 2022, 2024)] == [1969, 1969, 2021, 2021]


def _races(shares):
    """Two states of equal size. ``shares``: (cycle, office) to Democratic share in both."""
    rows = []
    for (cycle, office), share in shares.items():
        for state in ("CA", "TX"):
            rows.append(
                {
                    "cycle": cycle, "office": office, "state_po": state, "total_votes": 100.0,
                    "dem_votes": 100 * share, "rep_votes": 100 * (1 - share), "two_party_dem_share": share,
                }
            )  # fmt: skip
    rows.append(
        {
            "cycle": 1978, "office": "us_house", "state_po": "DC", "total_votes": 1e6,
            "dem_votes": 1e6, "rep_votes": 0.0, "two_party_dem_share": 1.0,
        }
    )  # fmt: skip
    return pd.DataFrame(rows)


RACES = _races(
    {
        (1976, "president"): 0.51, (1976, "us_house"): 0.56, (1978, "us_house"): 0.54,
        (1980, "president"): 0.45, (1980, "us_house"): 0.50, (1982, "us_house"): 0.55,
    }
)  # fmt: skip
CLERK = pd.DataFrame(
    {
        "cycle": [1974, 1976, 1978],
        "office": ["us_house"] * 3,
        "dem_votes": [60, 561, 54],
        "rep_votes": [40, 439, 46],
    }
)


def test_party_of_the_president_on_election_day():
    parties = {c: features.presidents_party(RACES, c) for c in (1970, 1974, 1976, 1978, 1980, 1982)}
    assert parties == {
        1970: "REPUBLICAN", 1974: "REPUBLICAN", 1976: "REPUBLICAN",
        1978: "DEMOCRAT", 1980: "DEMOCRAT", 1982: "REPUBLICAN",
    }  # fmt: skip


def test_targets_use_the_clerk_before_1976_and_leave_dc_out():
    table = features.national_target(RACES, CLERK, cycles=(1974, 1976, 1978)).set_index("cycle")
    assert table.loc[1974, "dem_us_house"] == pytest.approx(0.60)
    assert table.loc[1974, "source"] == "clerk"
    assert table.loc[1978, "dem_us_house"] == pytest.approx(0.54)
    assert table.loc[1976, "dem_president"] == pytest.approx(0.51)
    assert pd.isna(table.loc[1978, "dem_president"])


def test_clerk_comparison_in_points():
    gaps = features.clerk_gap_points(RACES, CLERK).set_index("cycle")["gap_points"]
    assert gaps[1976] == pytest.approx(-0.1)
    assert gaps[1978] == pytest.approx(0.0)


def test_2026_is_refused():
    late = pd.concat([RACES, RACES.assign(cycle=2026)])
    with pytest.raises(EconomicInputError, match="after 2024"):
        features.national_target(late, CLERK, cycles=(1974,))


def _releases(cycle):
    return pd.DataFrame(
        {
            "cycle": cycle, "state_po": list(STATES.values()),
            "unemployment_june_before": 5.0, "unemployment_june": 6.0,
            "jobs_june_before": 1000.0, "jobs_june": 1020.0,
            "data_vintage": f"{cycle}-07-20", "known_by_date": f"{cycle}-08-15",
        }
    )  # fmt: skip


def test_state_inputs_turn_the_sign_with_the_party_of_the_president():
    both = pd.concat([_releases(2010), _releases(2018)])
    table = features.state_inputs(both, {2010: "DEMOCRAT", 2018: "REPUBLICAN"})
    first = table[table["state_po"].eq("OH")].set_index("cycle")
    assert first.loc[2010, "S1"] == pytest.approx(1.0)
    assert first.loc[2018, "S1"] == pytest.approx(-1.0)
    assert first.loc[2010, "S2"] == pytest.approx(100 * math.log(1.02))
    assert first.loc[2018, "S2"] == pytest.approx(-100 * math.log(1.02))


def test_state_inputs_need_every_state_and_an_early_release():
    with pytest.raises(EconomicInputError, match="not exactly one row"):
        features.state_inputs(_releases(2010).iloc[1:], {2010: "DEMOCRAT"})
    late = _releases(2010).assign(data_vintage="2010-08-20")
    with pytest.raises(EconomicInputError, match="later than"):
        features.state_inputs(late, {2010: "DEMOCRAT"})
