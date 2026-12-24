"""The held-out test of the 2028 plan and its rule. All numbers here are invented."""

from itertools import product

import numpy as np
import pandas as pd
import pytest

from election_prediction.evaluation import economics_2028 as test

CYCLES = list(range(1970, 2026, 2))


def _panel(seed=1, effect=0.0, noise=0.02):
    """An invented history. With ``effect`` the share of the president's party follows E1."""
    rng = np.random.default_rng(seed)
    n = len(CYCLES)
    party = np.where(rng.random(n) < 0.5, "DEMOCRAT", "REPUBLICAN")
    midterm = np.array([int(c % 4 == 2) for c in CYCLES])
    x = rng.normal(size=(n, 5))
    y = 0.5 - 0.03 * midterm + effect * x[:, 0] + rng.normal(scale=noise, size=n)
    y_president = 0.5 + effect * x[:, 0] + rng.normal(scale=noise, size=n)
    dem = np.where(party == "DEMOCRAT", y, 1 - y)
    dem_president = np.where(party == "DEMOCRAT", y_president, 1 - y_president)
    panel = pd.DataFrame({"cycle": CYCLES, "midterm": midterm, "president_party": party, "dem_us_house": dem})
    panel["dem_president"] = np.where(midterm == 1, np.nan, dem_president)
    for i, name in enumerate(test.NATIONAL):
        panel[name] = x[:, i]
    return panel


def _both(panel):
    return pd.concat([test.walk_national(panel, o) for o in ("us_house", "president")], ignore_index=True)


def test_range_is_the_prediction_range_of_the_regression():
    sm = pytest.importorskip("statsmodels.api")
    rng = np.random.default_rng(3)
    x = np.column_stack([np.ones(12), rng.normal(size=12), rng.normal(size=12)])
    y = x @ [1.0, 0.5, -0.3] + rng.normal(size=12)
    new = np.array([1.0, 0.7, -1.1])
    guess, half, coef = test.least_squares(x, y, new)
    frame = sm.OLS(y, x).fit().get_prediction(new[None, :]).summary_frame(alpha=0.10)
    assert guess == pytest.approx(float(frame["mean"].iloc[0]))
    assert guess + half == pytest.approx(float(frame["obs_ci_upper"].iloc[0]), rel=1e-4)
    assert len(coef) == 3


def test_t_values():
    assert test.t95(5) == 2.0150
    assert test.t95(25) == 1.7081
    with pytest.raises(ValueError):
        test.t95(0)


def test_number_and_years_of_the_predictions_are_those_of_the_plan():
    table = _both(_panel())
    house = table[table["office"].eq("us_house")]
    assert set(house["method"]) == {*test.BENCHMARKS, *test.NATIONAL_FAMILY}
    for _, rows in house.groupby("method"):
        assert list(rows["cycle"]) == list(range(1986, 2026, 2))
        assert rows["n_train"].iloc[0] == 8
        assert (rows["train_through"] == rows["cycle"] - 2).all()
    for _, rows in table[table["office"].eq("president")].groupby("method"):
        assert list(rows["cycle"]) == list(range(1996, 2026, 4))
        assert rows["n_train"].iloc[0] == 6


def test_later_elections_do_not_change_earlier_predictions():
    panel = _panel()
    changed = panel.copy()
    late = changed["cycle"] >= 2010
    changed.loc[late, ["dem_us_house", *test.NATIONAL]] = 0.9
    changed.loc[late, "dem_president"] = changed.loc[late, "dem_president"] * 0.5
    a, b = _both(panel), _both(changed)
    early = a["cycle"] < 2010
    pd.testing.assert_frame_equal(a[early], b[early])


def test_the_result_of_the_election_itself_is_not_used():
    panel = _panel()
    changed = panel.copy()
    changed.loc[changed["cycle"].eq(2024), ["dem_us_house", "dem_president"]] = 0.1
    a, b = _both(panel), _both(changed)
    np.testing.assert_allclose(a["prediction"], b["prediction"])


def test_no_formula_knows_a_party():
    """Swapping the two parties everywhere swaps the Democratic share and nothing else."""
    panel = _panel()
    mirror = panel.copy()
    mirror["president_party"] = np.where(panel["president_party"].eq("DEMOCRAT"), "REPUBLICAN", "DEMOCRAT")
    mirror["dem_us_house"], mirror["dem_president"] = 1 - panel["dem_us_house"], 1 - panel["dem_president"]
    a, b = _both(panel), _both(mirror)
    np.testing.assert_allclose(a["prediction"], b["prediction"])
    np.testing.assert_allclose(a["prediction_dem_share"], 1 - b["prediction_dem_share"])


def test_benchmarks_by_hand():
    panel = _panel()
    table = _both(panel).set_index(["office", "method", "cycle"]).sort_index()
    past = panel.set_index("cycle")
    row = table.loc[("us_house", "last_time", 1988)]
    assert row["prediction_dem_share"] == pytest.approx(past.loc[1986, "dem_us_house"])
    y = np.where(past["president_party"].eq("DEMOCRAT"), past["dem_president"], 1 - past["dem_president"])
    earlier = pd.Series(y, index=past.index).dropna().loc[:1992]
    assert table.loc[("president", "midterm_rule", 1996), "prediction"] == pytest.approx(earlier.mean())
    last = table.loc[("president", "last_time")]["prediction"]
    np.testing.assert_allclose(last, table.loc[("president", "present_rule")]["prediction"])


def test_average_formula():
    table = _both(_panel())
    wide = table[table["office"].eq("us_house")].pivot(
        index="cycle", columns="method", values=["prediction", "half_width"]
    )
    for value in ("prediction", "half_width"):
        parts = wide[value][list(test.AVERAGE_PARTS)].astype(float).mean(axis=1)
        np.testing.assert_allclose(wide[value]["E6"].astype(float), parts)


def test_measures_and_interval_score():
    rows = pd.DataFrame({"error": [0.01, -0.03], "half_width": [0.02, 0.02]})
    m = test.measures(rows)
    assert m["average_error"] == pytest.approx(2.0)
    assert m["average_miss"] == pytest.approx(-1.0)
    assert m["coverage_90"] == 0.5
    assert m["average_width_90"] == pytest.approx(4.0)
    assert m["interval_score_90"] == pytest.approx((4 + 4 + 20 * 1.0) / 2)


def _slow_p(gains, family):
    """The definition of the plan, written out."""
    values = gains.to_numpy()

    def statistic(column):
        column = column[~np.isnan(column)]
        return column.mean() / (column.std(ddof=1) / np.sqrt(len(column)))

    observed = [statistic(values[:, j]) for j in range(values.shape[1])]
    largest = [
        max(statistic(values[:, j] * np.array(signs)) for j in range(values.shape[1]))
        for signs in product((1, -1), repeat=len(values))
    ]
    share = [np.mean([m >= t - 1e-12 for m in largest]) for t in observed]
    return [min(1.0, s * family / values.shape[1]) for s in share]


@pytest.mark.parametrize("family", [3, 6])
def test_adjusted_p_follows_its_definition(family):
    rng = np.random.default_rng(5)
    gains = pd.DataFrame(rng.normal(loc=0.5, size=(8, 3)), columns=list("abc"))
    gains.loc[[1, 4], "c"] = np.nan
    fast = test.adjusted_p(gains, family=family)
    assert list(fast.values()) == pytest.approx(_slow_p(gains, family))


def test_adjusted_p_in_blocks_is_the_same_as_in_one_piece():
    rng = np.random.default_rng(6)
    gains = pd.DataFrame(rng.normal(loc=0.4, size=(15, 2)), columns=["a", "b"])
    assert list(test.adjusted_p(gains, family=2).values()) == pytest.approx(_slow_p(gains, 2))


def test_one_left_out():
    assert test.one_left_out(pd.Series([1.0, 1.0, 10.0])) == pytest.approx(1.0)
    assert test.one_left_out(pd.Series([-1.0, -1.0, 10.0])) == pytest.approx(-1.0)


def test_a_real_effect_is_promoted_and_noise_is_not():
    strong = test.national_decision(_both(_panel(effect=0.04, noise=0.005)))
    assert strong["promoted"] == "E1"
    assert all(strong["formulas"]["E1"]["conditions"].values())
    noise = [test.national_decision(_both(_panel(seed=s)))["promoted"] for s in range(12)]
    assert noise == [None] * 12


def test_wrong_sign_is_not_promoted():
    decision = test.national_decision(_both(_panel(effect=-0.04, noise=0.005)))
    row = decision["formulas"]["E1"]
    assert row["expected_sign_share"]["E1"] == 0.0
    assert not row["conditions"]["4_expected_sign_in_90_percent"]
    assert decision["promoted"] is None


def test_a_formula_without_data_counts_as_failed():
    panel = _panel(effect=0.04, noise=0.005)
    panel["E4"] = np.nan
    table = _both(panel)
    decision = test.national_decision(table)
    assert decision["formulas"]["E4"] == {"ran": False, "promoted": False}
    five = test.adjusted_p(test.national_gains(table), family=5)["E1"]
    assert decision["formulas"]["E1"]["adjusted_p"] == pytest.approx(five * 6 / 5)


def test_without_2020():
    table = test.walk_national(_panel(), "us_house", leave_out=2020)
    assert 2020 not in set(table["cycle"])
    rows = table[table["method"].eq("E1")].set_index("cycle")
    assert rows.loc[2024, "n_train"] == 26
    assert rows.loc[2018, "n_train"] == 24


def _present(effect=0.0, seed=2, first=1986):
    """An invented present model for 40 races in each election, and invented state values."""
    rng = np.random.default_rng(seed)
    states = [f"S{i:02d}" for i in range(40)]
    rows, inputs = [], []
    for cycle in range(first, 2026, 2):
        z = rng.normal(size=40)
        guess = rng.uniform(0.35, 0.65, size=40)
        actual = guess + effect * z + rng.normal(scale=0.02) + rng.normal(scale=0.03, size=40)
        rows.append(
            pd.DataFrame(
                {
                    "cycle": cycle, "race_id": [f"{cycle}-{s}" for s in states], "state_po": states,
                    "pred_dem_share": guess, "resid_sigma": 0.04, "two_party_dem_share": actual,
                }
            )
        )  # fmt: skip
        if cycle >= 1994:
            inputs.append(pd.DataFrame({"cycle": cycle, "state_po": states, "S1": -z + 5, "S2": z}))
    odd = rows[-1].assign(cycle=2021)
    return pd.concat([*rows, odd], ignore_index=True), pd.concat(inputs, ignore_index=True)


def test_state_formula_finds_the_effect_and_leaves_the_average_alone():
    present, inputs = _present(effect=0.02)
    table = test.walk_state(present, inputs, "S1", "us_senate")
    assert sorted(table["cycle"].unique()) == list(range(2006, 2026, 2))  # 2021 is left out
    assert table["c"].between(-0.025, -0.015).all()
    change = (table["corrected"] - table["pred_dem_share"]).groupby(table["cycle"]).mean()
    np.testing.assert_allclose(change, 0, atol=1e-12)
    assert (table["train_through"] < table["cycle"]).all()


def test_state_formula_does_not_look_ahead():
    present, inputs = _present(effect=0.02)
    later = present.copy()
    later.loc[later["cycle"] >= 2010, "two_party_dem_share"] = 0.9
    a = test.walk_state(present, inputs, "S2", "us_senate")
    b = test.walk_state(later, inputs, "S2", "us_senate")
    keep = a["cycle"] <= 2010
    np.testing.assert_allclose(a.loc[keep, "corrected"], b.loc[keep, "corrected"])


def test_state_formula_needs_a_value_for_every_race():
    present, inputs = _present()
    with pytest.raises(ValueError, match="no state value"):
        test.walk_state(present, inputs.iloc[1:], "S1", "us_senate")


def _state_tables(effect):
    out = {}
    for office, first in (("us_senate", 1986), ("us_house", 1986), ("president", 1986)):
        present, inputs = _present(effect=effect, first=first)
        if office == "us_house":
            present = present[~present["cycle"].isin([2002, 2012, 2022])]
        if office == "president":
            present = present[present["cycle"].mod(4).eq(0)]
        for name in test.STATE:
            out[name, office] = test.walk_state(present, inputs, name, office)
    return out


def test_state_rule():
    tables = _state_tables(0.02)
    assert sorted(tables["S1", "us_house"]["cycle"].unique()) == [2008, 2010, 2014, 2016, 2018, 2020, 2024]
    assert sorted(tables["S1", "president"]["cycle"].unique()) == [2012, 2016, 2020, 2024]
    decision = test.state_decision(tables)
    assert set(decision) == {f"{n}_{o}" for n in ("S1", "S2") for o in ("us_senate", "us_house", "president")}
    for office in ("us_senate", "us_house"):
        assert decision[f"S1_{office}"]["passed"] and decision[f"S2_{office}"]["passed"]
        # S1 and S2 carry the same information here. Only one may be used.
        assert decision[f"S1_{office}"]["promoted"] != decision[f"S2_{office}"]["promoted"]
    assert decision["S1_president"]["promoted"] is False
    assert "conditions" not in decision["S1_president"]
    noise = test.state_decision(_state_tables(0.0))
    assert not any(row["promoted"] for row in noise.values())


def test_every_election_counts_the_same():
    rows = pd.DataFrame(
        {
            "cycle": [2006] * 3 + [2008], "race_id": list("abcd"), "state_po": list("abcd"),
            "two_party_dem_share": 0.5, "pred_dem_share": [0.51, 0.51, 0.51, 0.55],
            "corrected": 0.5, "resid_sigma": 0.1,
        }
    )  # fmt: skip
    summary = test.state_summary(test.state_scores(rows))
    assert summary["present"]["average_error"] == pytest.approx((1.0 + 5.0) / 2)
