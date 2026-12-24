"""The stored report of the 2028 economics test can be calculated again from its own tables."""

import json
import re
from pathlib import Path

import pandas as pd
import pytest

from election_prediction.data.economics_2028 import STATE_RELEASE_DATES
from election_prediction.evaluation import economics_2028 as test
from election_prediction.reporting import economics_2028 as reporting

REPORTS = Path(__file__).resolve().parents[2] / "reports"
CURRENT = json.loads((REPORTS / f"{reporting.STEM}.json").read_text())
FIRST_FOLDER = "economics_2028_2026-12-24"
SECOND_FOLDER = f"{FIRST_FOLDER}_run2"
RUNS = {
    folder: json.loads((REPORTS / folder / f"{reporting.STEM}.json").read_text())
    for folder in (FIRST_FOLDER, SECOND_FOLDER)
}
RUNS[CURRENT["folder"]] = CURRENT


@pytest.fixture(params=RUNS)
def stored_run(request):
    """The numbers and the folder of each run. All runs follow from the same rules."""
    return RUNS[request.param], REPORTS / request.param


def _same(ours, stored):
    if isinstance(stored, dict):
        assert {str(k) for k in ours} == set(stored)
        for key, value in ours.items():
            _same(value, stored[str(key)])
    elif isinstance(stored, float):
        assert ours == pytest.approx(stored, abs=1e-9)
    else:
        assert ours == stored


def test_national_results_follow_from_the_stored_inputs(stored_run):
    document, folder = stored_run
    inputs = pd.read_csv(folder / "inputs_national.csv")
    panel = pd.read_csv(folder / "targets_national.csv").merge(inputs, on="cycle")
    table = pd.concat([test.walk_national(panel, o) for o in ("us_house", "president")], ignore_index=True)
    stored = pd.read_csv(folder / "predictions_national.csv")
    pd.testing.assert_series_equal(table["prediction"], stored["prediction"])
    _same(test.national_scores(table), document["national"]["scores"])
    _same(test.national_decision(table), document["national"]["decision"])


def test_state_results_follow_from_the_stored_predictions(stored_run):
    document, folder = stored_run
    stored = pd.read_csv(folder / "predictions_states.csv")
    groups = {(str(n), str(o)): rows for (n, o), rows in stored.groupby(["formula", "office"])}
    _same(test.state_decision(groups), document["states"]["decision"])


def test_no_election_after_2024_and_no_late_value(stored_run):
    document, folder = stored_run
    for path in folder.glob("*.csv"):
        assert pd.read_csv(path)["cycle"].max() <= 2024, path.name
    states = pd.read_csv(folder / "inputs_states.csv")
    assert (states["data_vintage"] <= states["known_by_date"]).all()
    assert states.groupby("cycle").size().to_dict() == dict.fromkeys(STATE_RELEASE_DATES, 51)
    national = pd.read_csv(folder / "inputs_national.csv")
    for column in ("income_vintage", "price_index_vintage", "unemployment_vintage"):
        ending = national["cycle"].mod(100).map("{:02d}Q3".format)
        assert (national[column].str[-4:] == ending).all()
    assert document["elections_of_2026_used"] is False


def test_the_main_page_is_the_third_run():
    assert CURRENT["run_number"] == 3 and CURRENT["folder"] == f"{FIRST_FOLDER}_run3"
    assert CURRENT["earlier_run"]["folder"] == SECOND_FOLDER
    assert [run["folder"] for run in CURRENT["runs_before"]] == [FIRST_FOLDER, SECOND_FOLDER]
    # The last change of the rules is older than all runs.
    assert {run["rules_commit"] for run in (CURRENT, RUNS[SECOND_FOLDER])} == {
        RUNS[FIRST_FOLDER]["code_commit"]
    }


def test_all_runs_lead_to_the_same_decision():
    for run in RUNS.values():
        states = {key: row for key, row in run["states"]["decision"].items() if "president" not in key}
        for row in (*run["national"]["decision"]["formulas"].values(), *states.values()):
            assert row["passed"] is False


def test_a_second_calculation_agrees():
    """Written by scripts/check_economics_2028.py, which uses none of the project's code."""
    found = json.loads((REPORTS / CURRENT["folder"] / reporting.SECOND_WAY).read_text())
    assert found["all_within_limits"]
    assert found["largest_difference"] < 1e-9
    assert found["not_covered"]


def test_page_says_what_the_results_say():
    page = (REPORTS / f"{reporting.STEM}.md").read_text()
    second_way = json.loads((REPORTS / CURRENT["folder"] / reporting.SECOND_WAY).read_text())
    assert page == reporting.text(CURRENT, CURRENT["folder"], second_way)


def test_pointers_into_section_12_of_the_plan_name_a_part_that_is_there():
    """A part that is added later must not lead a reader to the wrong place."""
    plan = REPORTS.parent / "docs/economics-2028-plan.md"
    parts = set(re.findall(r"^### (Added .*)$", plan.read_text(), flags=re.MULTILINE))
    assert len(parts) == 3
    pages = [plan, *(REPORTS / name for name in (f"{reporting.STEM}.md", "model_cards/economics_2028.md"))]
    for page in pages:
        words = " ".join(page.read_text().split())
        assert not re.search(r"(last|last \w+) parts? of |end of (this section|section 12)", words), page.name
        named = set(re.findall(r"Added (?:Before|After) the [A-Z][a-z]+ Run", words))
        assert named and named <= parts, page.name


def test_the_model_card_has_the_numbers_of_the_third_run():
    card = (REPORTS / "model_cards/economics_2028.md").read_text()
    scores, decision = CURRENT["national"]["scores"], CURRENT["national"]["decision"]["formulas"]
    rows = [
        [cell.strip() for cell in line.split("|")[1:-1]] for line in card.splitlines() if line.count("|") == 5
    ]
    shown = {row[0]: row[1:] for row in rows}
    for name in (*reporting.BENCHMARKS, *reporting.FORMULAS):
        label = reporting.NAMES[name].replace(" (two parts not new)", "")
        house, president = (scores[o][name]["all"]["average_error"] for o in ("us_house", "president"))
        met = f"{sum(decision[name]['conditions'].values())} of 6" if name in decision else "-"
        assert shown[label] == [f"{house:.2f}", f"{president:.2f}", met]
    states = CURRENT["states"]["decision"]
    changes = {key: -100 * row["relative_gain_within"] for key, row in states.items()}
    words = " ".join(card.split())
    assert f"{changes['S1_president']:.1f} percent larger with unemployment" in words
    assert f"{changes['S2_president']:.1f} percent larger with jobs" in words
    met = {key: sum(row["conditions"].values()) for key, row in states.items() if "president" not in key}
    before = RUNS[SECOND_FOLDER]["states"]["decision"]["S1_us_senate"]["conditions"]
    assert (
        f"S1 meets {met['S1_us_senate']} for the Senate (in the second run {sum(before.values())}) "
        f"and {met['S1_us_house']} for the House. S2 meets {met['S2_us_senate']} for each." in words
    )
    assert met["S2_us_senate"] == met["S2_us_house"]


@pytest.mark.parametrize("page", [f"{reporting.STEM}.md", "model_cards/economics_2028.md"])
def test_no_change_of_a_senate_or_house_model_is_larger_than_the_page_says(page):
    states = CURRENT["states"]["decision"]
    largest = max(100 * abs(r["relative_gain_within"]) for k, r in states.items() if "president" not in k)
    words = " ".join((REPORTS / page).read_text().split())
    bounds = re.findall(r"Senate and House models by at most ([0-9.]+) percent", words)
    assert len(bounds) == 1 and largest <= float(bounds[0]) < largest + 0.01


@pytest.mark.parametrize("page", [f"{reporting.STEM}.md", "model_cards/economics_2028.md"])
def test_the_one_judgement_is_called_a_judgement(page):
    words = " ".join((REPORTS / page).read_text().split())
    assert "judgement" in words and "Texas 22 in 2006" in words
