"""The stored report of the 2028 economics test can be calculated again from its own tables."""

import json
from pathlib import Path

import pandas as pd
import pytest

from election_prediction.data.economics_2028 import STATE_RELEASE_DATES
from election_prediction.evaluation import economics_2028 as test
from election_prediction.reporting import economics_2028 as reporting

REPORTS = Path(__file__).resolve().parents[2] / "reports"
DOCUMENT = json.loads((REPORTS / f"{reporting.STEM}.json").read_text())
FOLDER = REPORTS / f"economics_2028_{DOCUMENT['run_date']}"


def _same(ours, stored):
    if isinstance(stored, dict):
        assert {str(k) for k in ours} == set(stored)
        for key, value in ours.items():
            _same(value, stored[str(key)])
    elif isinstance(stored, float):
        assert ours == pytest.approx(stored, abs=1e-9)
    else:
        assert ours == stored


def test_national_results_follow_from_the_stored_inputs():
    inputs = pd.read_csv(FOLDER / "inputs_national.csv")
    panel = pd.read_csv(FOLDER / "targets_national.csv").merge(inputs, on="cycle")
    table = pd.concat([test.walk_national(panel, o) for o in ("us_house", "president")], ignore_index=True)
    stored = pd.read_csv(FOLDER / "predictions_national.csv")
    pd.testing.assert_series_equal(table["prediction"], stored["prediction"])
    _same(test.national_scores(table), DOCUMENT["national"]["scores"])
    _same(test.national_decision(table), DOCUMENT["national"]["decision"])


def test_state_results_follow_from_the_stored_predictions():
    stored = pd.read_csv(FOLDER / "predictions_states.csv")
    groups = {(str(n), str(o)): rows for (n, o), rows in stored.groupby(["formula", "office"])}
    _same(test.state_decision(groups), DOCUMENT["states"]["decision"])


def test_no_election_after_2024_and_no_late_value():
    for path in FOLDER.glob("*.csv"):
        assert pd.read_csv(path)["cycle"].max() <= 2024, path.name
    states = pd.read_csv(FOLDER / "inputs_states.csv")
    assert (states["data_vintage"] <= states["known_by_date"]).all()
    assert states.groupby("cycle").size().to_dict() == dict.fromkeys(STATE_RELEASE_DATES, 51)
    national = pd.read_csv(FOLDER / "inputs_national.csv")
    for column in ("income_vintage", "price_index_vintage", "unemployment_vintage"):
        ending = national["cycle"].mod(100).map("{:02d}Q3".format)
        assert (national[column].str[-4:] == ending).all()
    assert DOCUMENT["elections_of_2026_used"] is False


def test_page_says_what_the_results_say():
    page = (REPORTS / f"{reporting.STEM}.md").read_text()
    assert page == reporting.text(DOCUMENT, FOLDER.name)
