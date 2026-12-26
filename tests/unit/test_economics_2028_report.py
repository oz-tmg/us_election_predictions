"""The build command and the report of the 2028 economics test. All numbers here are invented."""

import json
import re

import numpy as np
import pandas as pd
import pytest

from election_prediction import build_economics_2028 as build
from election_prediction.data.economics_2028 import STATES, EconomicInputError, file_snapshot
from election_prediction.features.economics_2028 import CYCLES
from election_prediction.reporting import economics_2028 as reporting

PLACES = sorted(set(STATES.values()) - {"DC"})


def _targets_and_inputs(effect):
    rng = np.random.default_rng(4)
    n = len(CYCLES)
    party = np.where(np.arange(n) // 4 % 2 == 0, "REPUBLICAN", "DEMOCRAT")
    midterm = np.array([int(c % 4 == 2) for c in CYCLES])
    x = rng.normal(size=(n, 5))
    y = 0.5 - 0.03 * midterm + effect * x[:, 0] + rng.normal(scale=0.005 if effect else 0.02, size=n)
    dem = np.where(party == "DEMOCRAT", y, 1 - y)
    targets = pd.DataFrame({"cycle": CYCLES, "president_party": party, "dem_us_house": dem})
    targets["dem_president"] = np.where(midterm == 1, np.nan, dem)
    national = pd.DataFrame(x, columns=["E1", "E2", "E3", "E4", "E5"]).assign(cycle=CYCLES, midterm=midterm)
    return targets, national


def _states():
    rng = np.random.default_rng(5)
    rows = []
    for cycle in range(1994, 2026, 2):
        size = len(STATES)
        rows.append(
            pd.DataFrame(
                {
                    "cycle": cycle, "state_po": list(STATES.values()),
                    "unemployment_june_before": 5.0, "unemployment_june": 5 + rng.normal(size=size),
                    "jobs_june_before": 1000.0, "jobs_june": 1000 + rng.normal(scale=20, size=size),
                    "data_vintage": f"{cycle}-07-20", "known_by_date": f"{cycle}-08-15",
                }
            )
        )  # fmt: skip
    return pd.concat(rows, ignore_index=True)


def _present():
    rng = np.random.default_rng(6)
    out = {}
    for office, skip, step in (
        ("us_senate", (), 2),
        ("us_house", (2002, 2012, 2022), 2),
        ("president", (), 4),
    ):
        rows = []
        for cycle in range(1996 if step == 4 else 1994, 2026, step):
            if cycle in skip:
                continue
            guess = rng.uniform(0.3, 0.7, size=len(PLACES))
            rows.append(
                pd.DataFrame(
                    {
                        "cycle": cycle, "race_id": [f"{cycle}-{s}" for s in PLACES], "state_po": PLACES,
                        "pred_dem_share": guess, "resid_sigma": 0.05,
                        "two_party_dem_share": guess + rng.normal(scale=0.05, size=len(PLACES)),
                    }
                )
            )  # fmt: skip
        out[office] = pd.concat(rows, ignore_index=True)
    return out


def _document(effect=0.0):
    targets, national = _targets_and_inputs(effect)
    results, predictions, by_state = build.evaluate(
        national.drop(columns="midterm").assign(midterm=national["midterm"]), targets, _states(), _present()
    )
    document = {
        "run_date": "2000-01-01", "run_number": 1, "folder": "economics_2028_2000-01-01", "earlier_run": None,
        "branch_commit": "0123", "result_tables": {},
        "proof_of_the_prices": {"print of the election year": 80, "later print": 1, "open": 3},
        "plan_commit": "0123456789", "plan_first_commit": "abcdef0123", "gaps": [],
        "clerk_comparison_1976_1984": [{"gap_points": -0.3}, {"gap_points": 0.1}], **results,
    }  # fmt: skip
    return document, predictions, by_state


@pytest.fixture(scope="module")
def nothing():
    return _document()


def test_every_formula_and_benchmark_is_in_the_results(nothing):
    document, predictions, by_state = nothing
    methods = {*reporting.BENCHMARKS, *reporting.FORMULAS}
    for office, count in (("us_house", 20), ("president", 8)):
        rows = predictions[predictions["office"].eq(office)]
        assert set(rows["method"]) == methods
        assert set(rows.groupby("method").size()) == {count}
        assert set(document["national"]["scores"][office]) == methods
    assert set(by_state["formula"]) == {"S1", "S2"}
    assert set(by_state["office"]) == {"us_senate", "us_house", "president"}


def test_report_starts_with_what_failed(nothing):
    document, _, _ = nothing
    page = reporting.text(document, "economics_2028_2000-01-01")
    assert document["national"]["decision"]["promoted"] is None
    assert "**No national formula passed.**" in page
    assert "**No state formula passed,**" in page
    assert page.index("## What Failed") < page.index("## National Formulas") < page.index("## State Formulas")
    failed = page[page.index("## What Failed") : page.index("## National Formulas")]
    for name in reporting.FORMULAS:
        assert reporting.NAMES[name] in failed
    for name in ("S1", "S2"):
        for office in ("Senate", "House"):
            assert f"{reporting.NAMES[name]}, {office}" in failed
    assert "nan" not in page.lower().replace("finance", "")
    assert "(not new)" in reporting.NAMES["E2"] and "(not new)" in reporting.NAMES["E3"]


def test_report_says_so_when_a_formula_passes():
    document, _, _ = _document(effect=0.04)
    assert document["national"]["decision"]["promoted"] == "E1"
    page = reporting.text(document, "x")
    assert "**E1 real income, one year** passed all six conditions" in page
    assert "No national formula passed" not in page
    assert "So nothing is promoted" not in page


def test_files_are_written(nothing, tmp_path):
    pytest.importorskip("matplotlib")
    document, _, _ = nothing
    reporting.write(document, tmp_path)
    stored = json.loads((tmp_path / "economics_2028_backtest.json").read_text())
    assert stored["national"]["decision"]["promoted"] is None
    assert (tmp_path / "economics_2028_backtest.md").read_text().startswith("# Economic Data")
    assert (tmp_path / "economics_2028_backtest.png").stat().st_size > 10_000


def test_observations_follow_the_numbers():
    document, _, _ = _document(effect=0.04)
    page = "\n".join(reporting._stands_out(document))
    row = document["national"]["decision"]["formulas"]["E1"]
    assert f"is {row['house_average_error']:.2f} (E1)" in page
    assert "points better" in page
    assert "alone did not make the predictions better" not in page


def _stored_first_run(document, folder):
    """An invented first run on disk, and the same inputs again for the second."""
    targets, national = _targets_and_inputs(0.0)
    folder.mkdir(parents=True)
    (folder / f"{reporting.STEM}.json").write_text(json.dumps(document))
    national.to_csv(folder / "inputs_national.csv", index=False)
    targets.to_csv(folder / "targets_national.csv", index=False)
    _states().to_csv(folder / "inputs_states.csv", index=False)
    return targets, national


def test_second_run_shows_both_runs_and_what_changed(nothing, tmp_path):
    document, _, _ = nothing
    folder = tmp_path / "economics_2028_2000-01-01"
    targets, national = _stored_first_run(document, folder)
    national.loc[national["cycle"].eq(1974), "E2"] += 0.25
    earlier = build.against_earlier(folder, national, targets, _states())
    assert [(i["cycle"], i["input"]) for i in earlier["changed_national_inputs"]] == [(1974, "E2")]
    second = {**document, "run_number": 2, "folder": "economics_2028_2000-01-01_run2", "earlier_run": earlier}
    page = reporting.text(second, second["folder"])
    assert "_Second run, 2000-01-01, with corrected inputs." in page
    assert "It leads to the same decision as the first." in page
    assert "(./economics_2028_2000-01-01/economics_2028_backtest.md)" in page
    assert "What changed in the national inputs: E2 in 1974 from" in page
    assert page.count("## First Run and Second Run") == 1
    changed = {**second, "earlier_run": {**earlier, "promoted": "E2"}}
    assert "**It changes the decision.**" in reporting.text(changed, "x")


def _stored_second_run(document, tmp_path):
    """Two invented runs on disk. The second has another price and another House vote in 2006."""
    first = tmp_path / "economics_2028_2000-01-01"
    targets, national = _stored_first_run({**document, "result_tables": {"senate_panel.parquet": "a"}}, first)
    national.loc[national["cycle"].eq(1974), "E2"] += 0.25
    targets.loc[targets["cycle"].eq(2006), "dem_us_house"] -= 0.001
    second = {
        **document,
        "run_number": 2,
        "folder": "economics_2028_2000-01-01_run2",
        "result_tables": {"house_panel.parquet": "b", "senate_panel.parquet": "b"},
        "earlier_run": build.against_earlier(first, national, targets, _states()),
    }
    folder = tmp_path / second["folder"]
    _stored_first_run(second, folder)
    national.to_csv(folder / "inputs_national.csv", index=False)
    targets.to_csv(folder / "targets_national.csv", index=False)
    return folder, targets, national


def test_third_run_shows_all_three_runs_and_what_changed_when(nothing, tmp_path):
    document, _, _ = nothing
    folder, targets, national = _stored_second_run(document, tmp_path)
    stored = build.runs_before(folder)
    assert [r["folder"] for r in stored] == ["economics_2028_2000-01-01", "economics_2028_2000-01-01_run2"]
    assert stored[0]["changed_since_the_run_before"] == []
    assert len(stored[1]["changed_since_the_run_before"]) == 2
    third = {
        **document, "run_number": 3, "folder": "economics_2028_2000-01-01_run3", "runs_before": stored,
        "result_tables": {"house_panel.parquet": "b", "senate_panel.parquet": "c"},
        "reason_for_this_run": "One race was wrong.",
        "earlier_run": build.against_earlier(folder, national, targets, _states()),
    }  # fmt: skip
    page = reporting.text(third, third["folder"])
    assert "_Third run, 2000-01-01, with corrected inputs. The [first run]" in page
    assert (
        "and the [second run](./economics_2028_2000-01-01_run2/economics_2028_backtest.md) are kept." in page
    )
    assert "It leads to the same decision as the two runs before it." in page
    assert "The part 'Added After the Third Run' of section 12 was added after it." in page
    assert page.count("## The Three Runs Side by Side") == 1 and "## First Run and Second Run" not in page
    assert "What changed in the national inputs: E2 in 1974 from" in page
    assert "Texas 22, and it is a judgement" in page
    assert (
        "Why the test ran again: One race was wrong. National inputs that differ from the second run: none."
        in page
    )
    assert "Of the four tables of past results, 1 differ: `senate_panel`." in page
    assert "| House vote, first | House vote, second | House vote, third | President, first |" in page
    line = next(x for x in page.splitlines() if x.startswith("| E1") and "of 6 |" in x)
    assert line.count("of 6") == 3
    third["runs_before"][0]["promoted"] = "E2"
    assert "**It changes the decision.**" in reporting.text(third, "x")


def test_a_changed_state_figure_stops_the_comparison(nothing, tmp_path):
    document, _, _ = nothing
    targets, national = _stored_first_run(document, tmp_path / "first")
    states = _states()
    states.loc[3, "jobs_june"] += 1
    with pytest.raises(AssertionError):
        build.against_earlier(tmp_path / "first", national, targets, states)


def test_the_error_for_president_is_not_hidden(nothing):
    """The first report said 'at most 0.7 percent' and left out the presidential error."""
    document, _, _ = nothing
    line = next(x for x in reporting._stands_out(document) if "state formulas" in x)
    for name in ("S1", "S2"):
        size = -100 * document["states"]["decision"][f"{name}_president"]["relative_gain_within"]
        assert f"{abs(size):.1f} percent {'larger' if size > 0 else 'smaller'} with {name}" in line


def test_a_number_after_at_most_is_never_too_small():
    """The second report said 'at most 0.2 percent' for a change of 0.249 percent."""
    assert reporting._bound(0.24872, 2) == "0.25"
    assert reporting._bound(0.24872, 1) == "0.3"
    assert reporting._bound(0.25, 2) == "0.25"
    assert reporting._bound(0.00089, 4) == "0.0009"


@pytest.mark.parametrize("effect", [0.0, 0.04])
def test_the_bound_for_the_state_formulas_holds(effect):
    document, _, _ = _document(effect)
    line = next(x for x in reporting._stands_out(document) if "state formulas" in x)
    states = document["states"]["decision"]
    largest = max(100 * abs(r["relative_gain_within"]) for k, r in states.items() if "president" not in k)
    bound = float(re.search(r"at most ([0-9.]+) percent", line)[1])
    assert largest <= bound < largest + 0.01


def test_the_judgement_is_named_where_the_vote_of_2006_changes(nothing, tmp_path):
    document, _, _ = nothing
    targets, national = _stored_first_run(document, tmp_path / "first")
    targets.loc[targets["cycle"].eq(2006), "dem_us_house"] -= 0.001
    earlier = build.against_earlier(tmp_path / "first", national, targets, _states())
    page = reporting.text({**document, "run_number": 2, "earlier_run": earlier}, "x")
    assert "Texas 22, and it is a judgement" in page
    assert "Texas 22" not in reporting.text(document, "x")


def test_open_prices_are_named_on_the_page_only_while_there_are_any(nothing):
    document, _, _ = nothing
    assert "Three are open (June 1971, June 1972, January 1973)." in reporting.text(document, "x")
    proven = {**document, "proof_of_the_prices": {"print of the election year": 81, "later print": 3}}
    line = " ".join(reporting._prices(proven))
    assert "84 values" in line and "For 81 values a print of the time" in line
    assert "The other three, all for the election of 1970, were read in a print half a year later." in line
    assert "open" not in line


def test_the_figure_names_the_open_prices_itself():
    line = reporting._footnote("2000-01-01", "Second run", 3)
    assert "Values as known on August 15 of each year; three old prices are not yet proven." in line
    assert "proven" not in reporting._footnote("2000-01-01", "Third run", 0)


def test_the_stand_in_is_explained_at_its_first_use(nothing):
    document, _, _ = nothing
    page = reporting.text(document, "x")
    assert "present rule" not in page.replace("The plan calls it 'the present rule'", "").lower()
    assert "**not** the national number of the live forecast" in page[: page.index("## What Stands Out")]


def test_the_page_names_what_the_second_calculation_left_out(nothing):
    document, _, _ = nothing
    assert "has not been stored for this run" in reporting.text(document, "x")
    found = {
        "tools": "other tools",
        "largest_difference": 2e-9,
        "largest_difference_of_a_range": 4e-4,
        "covered": ["the scores"],
        "not_covered": ["the scans"],
    }
    page = reporting.text(document, "x", found)
    assert "It covered: the scores." in page and "It did not cover: the scans." in page
    assert "differ by up to 2e-09. The 90 percent ranges differ by at most 0.0004 points" in page
    assert "the same to at least nine decimals" in reporting.text(
        document, "x", {**found, "largest_difference": 1e-13}
    )


def test_a_correction_that_makes_a_present_model_worse_is_said(nothing):
    document, _, _ = nothing
    states = document["states"]["decision"]
    error = {o: states[f"S1_{o}"]["present"]["average_error_within"] for o in ("us_senate", "us_house")}
    first, second = (
        {
            "states": {
                "S1_us_senate": {"present": error["us_senate"] + gap},
                "S1_us_house": {"present": error["us_house"]},
            }
        }
        for gap in (-0.1, 0.05)
    )
    text = " ".join(reporting._present_models([first], states))
    assert "for the Senate from" in text and "(larger)" in text
    assert "for the House" not in text
    text = " ".join(reporting._present_models([first, second], states))
    assert re.search(
        r"for the Senate from [0-9.]+ to [0-9.]+ \(larger\) and then to [0-9.]+ \(smaller\)", text
    )
    second["states"]["S1_us_senate"]["present"] = error["us_senate"]
    assert reporting._present_models([second], states) == []


def test_ranges_without_zero_are_counted_over_all_formulas(nothing):
    document, _, _ = nothing
    whole = document["national"]["all_elections_information_only"]
    clear = sum(not row["zero_inside"] for office in whole.values() for row in office.values())
    page = "\n".join(reporting._direction(document))
    assert f"Ranges that do not include zero: {clear} of 10" in page
    assert "about 1 of 10 such ranges would still miss zero by chance" in page


def test_a_later_run_needs_a_reason_and_the_run_before(monkeypatch, tmp_path):
    monkeypatch.setattr(build, "committed", dict)
    with pytest.raises(SystemExit, match="needs --reason and --earlier"):
        build.run(tmp_path, tmp_path, "2000-01-01", tmp_path, number=2)
    (tmp_path / "economics_2028_2000-01-01_run2").mkdir()
    with pytest.raises(SystemExit, match="there already"):
        build.run(tmp_path, tmp_path, "2000-01-01", tmp_path, number=2, reason="x", earlier=tmp_path)


def test_no_run_with_open_changes(monkeypatch):
    monkeypatch.setattr(build, "_git", lambda *words: " M docs/economics-2028-plan.md")
    with pytest.raises(SystemExit, match="commit these files"):
        build.committed()


def test_no_second_run_of_the_same_date(monkeypatch, tmp_path):
    monkeypatch.setattr(build, "committed", dict)
    (tmp_path / "economics_2028_2000-01-01").mkdir()
    with pytest.raises(SystemExit, match="there already"):
        build.run(tmp_path, tmp_path, "2000-01-01", tmp_path)


def test_a_stored_file_must_have_its_receipt(tmp_path):
    path = tmp_path / "data/raw/source=bls_cpi_u_unadjusted/retrieved=2000-01-01/a.json"
    path.parent.mkdir(parents=True)
    path.write_text("{}")
    with pytest.raises(EconomicInputError, match="no receipt"):
        build.stored(tmp_path / "data", "bls_cpi_u_unadjusted", "*.json")
    file_snapshot(
        path, source_id="bls_cpi_u_unadjusted", url="https://example.org", cycle="1970",
        acquired_at="2000-01-01T00:00:00+00:00", root=tmp_path,
    )  # fmt: skip
    assert build.stored(tmp_path / "data", "bls_cpi_u_unadjusted", "*.json") == [path]
    path.write_text("{} ")
    with pytest.raises(EconomicInputError, match="no receipt"):
        build.stored(tmp_path / "data", "bls_cpi_u_unadjusted", "*.json")
