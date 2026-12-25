"""Interim scorecard: frozen-run verification and certified-only scoring (synthetic ledger)."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pandas as pd
import pytest

from election_prediction.data import results_2026

SPEC = importlib.util.spec_from_file_location("interim_scorecard", Path("scripts/interim_scorecard.py"))
assert SPEC and SPEC.loader
card_mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(card_mod)


def _snapshot(certified: bool) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "state_po": ["MT", "MT", "MT"],
            "district_num": [1, 2, None],
            "office": ["us_house", "us_house", "us_senate"],
            "dem_votes": [135096, 71179, 59960],
            "rep_votes": [124747, 128188, 235583],
            "other_votes": [7719, 21244, 193577],
            "certified": [certified] * 3,
            "source_url": ["https://example.gov/results"] * 3,
            "retrieved_on": ["2026-11-20"] * 3,
            "winner_party": ["DEMOCRAT", "REPUBLICAN", "REPUBLICAN"],
        }
    )


def test_uncertified_seats_are_never_scored(tmp_path: Path) -> None:
    results_2026.write_snapshot(_snapshot(False), observed_on="2026-11-20", directory=tmp_path)
    card = card_mod.build(as_of="2026-11-20", ledger_dir=tmp_path)
    assert card["coverage"]["seats_certified_by_as_of"] == 0
    assert all(not run["results"] for run in card["runs"].values())
    assert "No certified seats" in card_mod.to_markdown(card)


def test_certified_seats_score_every_run_and_assumption(tmp_path: Path) -> None:
    results_2026.write_snapshot(_snapshot(True), observed_on="2026-11-20", directory=tmp_path)
    card = card_mod.build(as_of="2026-11-20", ledger_dir=tmp_path)
    frozen = json.loads(card_mod.COMPARISON_SET.read_text())
    assert set(card["runs"]) == {r["run_id"] for r in frozen["runs"]}
    for run in card["runs"].values():
        assert len(run["results"]) == 5  # every shrinkage assumption, none selected
        assert {entry["overall"]["n"] for entry in run["results"].values()} == {3}
        assert run["failure_condition"]["status"] == "not_evaluable_incomplete_chamber"


def test_a_changed_frozen_run_is_refused() -> None:
    frozen = json.loads(card_mod.COMPARISON_SET.read_text())
    run = next(r for r in frozen["runs"] if "predictions_sha256" not in r)
    run["sha256"] = {k: "0" * 64 for k in run["sha256"]}
    with pytest.raises(card_mod.FrozenRunChanged):
        card_mod.load_run(run)


def _card(tmp_path: Path, frame: pd.DataFrame | None = None) -> dict:
    results_2026.write_snapshot(
        _snapshot(True) if frame is None else frame, observed_on="2026-11-20", directory=tmp_path
    )
    return card_mod.build(as_of="2026-11-20", ledger_dir=tmp_path)


def test_the_registered_plan_and_its_failure_condition_bind_every_run(tmp_path: Path) -> None:
    card = _card(tmp_path)
    declared = {run["failure_condition"]["declared"] for run in card["runs"].values()}
    assert len(declared) == 1 and "outside the 90% interval under every" in declared.pop()
    information = {k for k, run in card["runs"].items() if run["information_only"]}
    assert information == {"scenario_south_texas_2026-10-29"}


def test_every_run_reports_the_registered_comparators_on_the_same_seats(tmp_path: Path) -> None:
    card = _card(tmp_path)
    for run in card["runs"].values():
        assert run["audit"]["registered_comparators_supplied"] is True
        for entry in run["results"].values():
            c = entry["comparators"]
            assert c["naive_persistence"]["n"] == c["state_lean_all_seats"]["n"] == 2
            assert c["naive_persistence"]["mae"] > 0 and c["state_lean_all_seats"]["mae"] > 0
            assert c["backtest_reference_house_mae"] == 0.078694
            assert set(entry["comparators_by_source"]) == {"model"}


def test_the_page_shows_every_assumption_the_split_and_the_comparators(tmp_path: Path) -> None:
    text = card_mod.to_markdown(_card(tmp_path))
    assert text.startswith("# Interim scorecard")
    for run in text.split("\n## ")[1:5]:
        for words in (
            "own history",
            "State lean MAE",
            "uncontested excluded",
            "95% cov.",
            "failure condition",
        ):
            assert words in run
        assert run.count("| shrinkage=0.33 | own history |") == 3  # metrics, both parties, comparators
        assert run.count("| House, all |") == run.count("| Senate |") == 10


def test_an_uncontested_seat_from_the_reviewed_list_never_adds_to_the_share_error(tmp_path: Path) -> None:
    frame = _snapshot(True).iloc[:1].assign(state_po="MA", district_num=2, dem_votes=234345, rep_votes=0)
    card = _card(tmp_path, frame.assign(other_votes=5409))
    assert card["coverage"]["one_party_seats_to_review"] == []
    for run in card["runs"].values():
        for entry in run["results"].values():
            assert (entry["overall"]["n"], entry["overall"]["n_vote_share"]) == (1, 0)
            assert entry["uncontested"]["excluded"]["n"] == 0
    assert "| uncontested alone | 1 | 0 | - |" in card_mod.to_markdown(card)


def test_a_one_party_seat_nobody_looked_up_is_named(tmp_path: Path) -> None:
    frame = _snapshot(True).iloc[:1].assign(rep_votes=0, other_votes=9)
    card = _card(tmp_path, frame)
    assert card["coverage"]["one_party_seats_to_review"] == ["state:30|district:cong_01"]
    assert "**To review:**" in card_mod.to_markdown(card)


def test_the_page_says_what_an_incomplete_senate_means(tmp_path: Path) -> None:
    card = _card(tmp_path)
    assert card["interim"] is True
    sections = card_mod.to_markdown(card).split("\n## ")[1:5]
    assert "Senate seats with a certified winner: 1 of 33. This run made no forecast" in sections[0]
    assert "special elections in FL and OH. The Senate seat error waits" in sections[0]
    assert "Senate seats with a certified winner: 1 of 35. The Senate seat error waits" in sections[2]


def test_a_complete_house_without_the_senate_is_still_interim(tmp_path: Path, monkeypatch) -> None:
    done = card_mod.sp._chamber
    monkeypatch.setattr(card_mod.sp, "_chamber", lambda *a: {**done(*a), "complete": True})
    card = _card(tmp_path)
    assert card["interim"] is True and "The Senate is not complete" in card["what_this_is"]
    assert card_mod.to_markdown(card).startswith("# Interim scorecard")


def test_a_race_without_a_democrat_is_shown_apart_for_the_senate_too(tmp_path: Path) -> None:
    frame = pd.concat([_snapshot(True), _snapshot(True).iloc[2:].assign(state_po="NE", dem_votes=0)])
    card = _card(tmp_path, frame.assign(other_votes=9))
    for run in card["runs"].values():
        senate = run["results"]["shrinkage=1"]["by_office"]["us_senate"]
        assert (senate["n_vote_share"], senate["both_large_parties"]["n_vote_share"]) == (2, 1)
    assert "| shrinkage=1 | Senate | 1 |" in card_mod.to_markdown(card)


def test_seats_that_lost_their_certification_are_named(tmp_path: Path) -> None:
    results_2026.write_snapshot(_snapshot(True), observed_on="2026-11-20", directory=tmp_path)
    results_2026.write_snapshot(
        _snapshot(False).assign(retrieved_on="2026-11-21"), observed_on="2026-11-21", directory=tmp_path
    )
    card = card_mod.build(as_of="2026-11-21", ledger_dir=tmp_path)
    assert card["coverage"]["seats_no_longer_certified"] == ["MT", "MT-01", "MT-02"]
    assert "**No longer certified:**" in card_mod.to_markdown(card)
    before = card_mod.build(as_of="2026-11-20", ledger_dir=tmp_path)
    assert before["coverage"]["seats_no_longer_certified"] == []


def test_a_seat_that_was_always_open_is_not_said_to_have_been_counted(tmp_path: Path) -> None:
    frame = _snapshot(True)
    frame["outcome_resolved"] = [False, True, True]
    frame["winner_party"] = [None, "DEMOCRAT", "DEMOCRAT"]
    card = _card(tmp_path, frame)
    assert card["coverage"]["seats_no_longer_certified"] == []
    assert card["coverage"]["open_seats_of_certified_states"] == ["MT-01"]
    text = card_mod.to_markdown(card)
    assert "**Not counted:**" in text and "**No longer certified:**" not in text


def test_a_changed_map_voids_the_seats_of_that_state_and_no_other(tmp_path: Path) -> None:
    registration = card_mod.sp.load_registration("reports/preregistration_2026-11-03.json")
    assert card_mod.void_seats(registration) == {}
    maps = pd.read_csv(card_mod.MAPS_USED, dtype=str)
    assert set(maps["state_po"]) == {"AL", "LA", "MO", "TN"}
    path = tmp_path / "maps.csv"
    maps.assign(changed_after_seal=maps["state_po"].eq("TN").map({True: "yes", False: "no"})).to_csv(path)
    assert set(card_mod.void_seats(registration, path)) == {
        f"state:47|district:cong_{d:02d}" for d in range(1, 10)
    }
    maps.assign(changed_after_seal="perhaps").to_csv(path)
    with pytest.raises(ValueError, match="yes or no"):
        card_mod.void_seats(registration, path)


def test_the_literal_reading_of_each_seat_is_on_the_page(tmp_path: Path) -> None:
    text = card_mod.to_markdown(_card(tmp_path))
    assert text.count('The registration says "each seat".') == 4
    assert "0.0787, comes from seats with an earlier result" in text


def test_the_texas_poll_average_waits_for_a_certified_result(tmp_path: Path) -> None:
    frame = _snapshot(True).iloc[2:].assign(state_po="TX", dem_votes=49, rep_votes=51, other_votes=0)
    frame["winner_party"] = "REPUBLICAN"
    polls = _card(tmp_path / "a", frame)["texas_poll_cross_check"]
    assert polls["absolute_error"]["half_life_21d_all"] == pytest.approx(0.5127035 - 0.49, abs=1e-6)
    waiting = _card(tmp_path / "b", frame.assign(certified=False))["texas_poll_cross_check"]
    assert waiting["status"] == "not certified yet" and waiting["absolute_error"] is None
    assert waiting["actual_dem_share"] is None


def test_a_scorecard_is_never_overwritten(tmp_path: Path) -> None:
    results_2026.write_snapshot(_snapshot(True), observed_on="2026-11-20", directory=tmp_path / "ledger")
    args = ["--as-of", "2026-11-20", "--ledger-dir", str(tmp_path / "ledger"), "--out-dir", str(tmp_path)]
    assert card_mod.main(args) == 0
    before = (tmp_path / "scorecard_asof_2026-11-20.json").read_bytes()
    with pytest.raises(FileExistsError):
        card_mod.main(args)
    assert (tmp_path / "scorecard_asof_2026-11-20.json").read_bytes() == before


def test_the_page_shows_texas_apart_for_the_sealed_run_too(tmp_path: Path) -> None:
    rows = [("TX", 1, 40, 60), ("AL", 1, 40, 60), ("NE", 1, 45, 55)]
    frame = pd.concat(
        [
            _snapshot(True).iloc[:1].assign(state_po=s, district_num=d, dem_votes=dem, rep_votes=rep)
            for s, d, dem, rep in rows
        ]
    )
    sections = card_mod.to_markdown(_card(tmp_path, frame)).split("\n## ")[1:4]
    for section in sections:
        sealed = section.startswith("preregistration")
        assert section.count("| shrinkage=1 | - of which Texas |") == (3 if sealed else 0)
        assert section.count("| shrinkage=1 | transferred |") == (0 if sealed else 3)
