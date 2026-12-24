"""The build command and the report of the 2028 economics test. All numbers here are invented."""

import json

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
        "run_date": "2000-01-01", "plan_commit": "0123456789", "plan_first_commit": "abcdef0123", "gaps": [],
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
