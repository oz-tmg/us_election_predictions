"""Scoring a sealed forecast: proven against invented worlds, before the real one exists.

The point of writing these now is that every judgement the scorer makes can be checked
against outcomes we control. A perfect forecast must score perfectly; a reversed one must
score terribly; the pre-specified exclusions must behave identically whichever way the
result went. Once that holds across made-up elections, nothing is left to decide in
November except pressing go.
"""

from __future__ import annotations

import copy
import json

import numpy as np
import pandas as pd
import pytest

from election_prediction.evaluation import score_preregistration as sp
from election_prediction.reporting import preregistration as prereg

N = 20


def _registration(win_probs=None, shares=None) -> dict:
    """Two assumptions over N House seats, so 'every assumption is scored' is testable."""
    rng = np.random.default_rng(1)
    base_share = np.linspace(0.35, 0.65, N) if shares is None else np.asarray(shares)
    base_prob = base_share if win_probs is None else np.asarray(win_probs)
    rows = []
    for a in ("shrinkage=0.25", "shrinkage=1"):
        for i in range(N):
            rows.append(
                {
                    "assumption": a,
                    "office": "us_house",
                    "geography_id": f"g{i}",
                    "state_po": "GA",
                    "district_num": float(i),
                    "mean_dem_share": float(base_share[i]),
                    "sigma": 0.11,
                    "dem_win_prob": float(np.clip(base_prob[i], 0.01, 0.99)),
                    "source": "model" if i % 2 else "fallback_state_lean",
                    "boundary_confidence": "unchanged" if i % 2 else "redrawn",
                    "litigation_risk": "none",
                }
            )
    band = [
        {"assumption": "shrinkage=0.25", "house_mean_seats": 10.0, "house_5th": 4, "house_95th": 16},
        {"assumption": "shrinkage=1", "house_mean_seats": 12.0, "house_5th": 6, "house_95th": 18},
    ]
    rng.random()
    return prereg.build(
        election_date="2026-11-03",
        band=pd.DataFrame(band),
        seats=pd.DataFrame(rows),
        environment={"identified": False},
        house_coverage={},
        senate_coverage={},
        conclusions=[],
        declared_defects=["fallback seats are the least informed"],
        data_snapshots={},
    )


def _actual(dem_share, certified="2026-11-20", n=N) -> pd.DataFrame:
    share = np.full(n, dem_share) if np.isscalar(dem_share) else np.asarray(dem_share)
    return pd.DataFrame(
        {
            "geography_id": [f"g{i}" for i in range(n)],
            "office": "us_house",
            "actual_dem_share": share,
            "certified_on": certified,
        }
    )


def _inputs(reg, actual, as_of="2026-12-01", void=None) -> sp.ScoringInputs:
    return sp.ScoringInputs(registration=reg, actual=actual, as_of=as_of, void_geographies=void or {})


# ---- the seal ---------------------------------------------------------------------------


def test_a_tampered_registration_cannot_be_scored():
    reg = _registration()
    reg["predictions"]["seats"][0]["dem_win_prob"] = 0.999
    with pytest.raises(sp.SealBroken, match="modified since sealing"):
        sp.score(_inputs(reg, _actual(0.5)))


def test_an_intact_registration_verifies():
    out = sp.score(_inputs(_registration(), _actual(0.52)))
    assert out["registration"]["seal_verified"] is True


# ---- behaviour across invented worlds ---------------------------------------------------


def test_a_perfect_forecast_scores_perfectly():
    """Predicted share == actual share, probabilities at the extremes that match outcomes."""
    shares = np.linspace(0.35, 0.65, N)
    probs = (shares > 0.5).astype(float)
    reg = _registration(win_probs=probs, shares=shares)
    res = sp.score(_inputs(reg, _actual(shares)))["results"]["shrinkage=0.25"]["overall"]
    assert res["mae_vote_share"] == pytest.approx(0.0)
    assert res["winner_accuracy"] == pytest.approx(1.0)
    assert res["brier"] < 0.001


def test_a_reversed_forecast_scores_terribly():
    shares = np.linspace(0.35, 0.65, N)
    probs = (shares > 0.5).astype(float)
    reg = _registration(win_probs=probs, shares=shares)
    res = sp.score(_inputs(reg, _actual(1 - shares)))["results"]["shrinkage=0.25"]["overall"]
    assert res["winner_accuracy"] == pytest.approx(0.0)
    assert res["brier"] > 0.9


def test_a_coin_flip_forecast_lands_in_between():
    reg = _registration(win_probs=np.full(N, 0.5))
    res = sp.score(_inputs(reg, _actual(0.6)))["results"]["shrinkage=0.25"]["overall"]
    assert res["brier"] == pytest.approx(0.25, abs=0.01)


def test_every_registered_assumption_is_scored_and_none_is_singled_out():
    out = sp.score(_inputs(_registration(), _actual(0.52)))
    assert out["every_assumption_scored"] == ["shrinkage=0.25", "shrinkage=1"]
    assert set(out["results"]) == {"shrinkage=0.25", "shrinkage=1"}
    assert "best_assumption" not in out and "selected" not in out


# ---- the four pre-specified exclusions --------------------------------------------------


def test_uncertified_seats_are_excluded_and_counted_never_dropped():
    actual = _actual(0.52)
    actual.loc[:4, "certified_on"] = "2026-12-20"  # certified after as_of
    out = sp.score(_inputs(_registration(), actual, as_of="2026-12-01"))
    assert out["audit"]["unscored_not_certified"] == 5
    assert out["audit"]["scored"] == N - 5
    assert out["results"]["shrinkage=0.25"]["overall"]["n"] == N - 5


def test_the_as_of_date_is_reported_so_it_cannot_become_a_free_parameter():
    out = sp.score(_inputs(_registration(), _actual(0.52), as_of="2026-11-10"))
    assert out["audit"]["as_of"] == "2026-11-10"


def test_a_map_that_moved_after_sealing_voids_those_seats_with_a_source():
    void = {"g0": "https://example.gov/order", "g1": "https://example.gov/order"}
    out = sp.score(_inputs(_registration(), _actual(0.52), void=void))
    assert out["audit"]["void_map_changed_after_sealing"] == 2
    assert out["audit"]["void_sources"] == void
    assert out["results"]["shrinkage=0.25"]["overall"]["n"] == N - 2


def test_void_and_uncertified_are_reported_separately_not_merged():
    actual = _actual(0.52)
    actual.loc[:2, "certified_on"] = "2026-12-20"
    out = sp.score(_inputs(_registration(), actual, as_of="2026-12-01", void={"g10": "src"}))
    assert out["audit"]["void_map_changed_after_sealing"] == 1
    assert out["audit"]["unscored_not_certified"] == 3


def test_there_is_no_carve_out_for_retirements_or_primary_losses():
    """The forecast assumed renomination and declared it; excusing it would void the test."""
    out = sp.score(_inputs(_registration(), _actual(0.52)))
    assert "no_carve_out_for" in out["audit"]
    assert "retirements" in out["audit"]["no_carve_out_for"]


def test_uncontested_seats_are_reported_both_ways_so_neither_can_be_chosen_later():
    """Both numbers always, so the flattering one cannot be selected in November."""
    actual = _actual(0.52)
    actual["uncontested"] = [i < 4 for i in range(N)]
    out = sp.score(_inputs(_registration(), actual))
    unc = out["results"]["shrinkage=0.25"]["uncontested"]
    assert unc["included"]["n"] == N
    assert unc["excluded"]["n"] == N - 4
    # They must be genuinely different numbers, not the same metric twice.
    assert unc["included"]["n"] != unc["excluded"]["n"]


def test_without_an_uncontested_column_the_two_variants_match_rather_than_dropping_rows():
    unc = sp.score(_inputs(_registration(), _actual(0.52)))["results"]["shrinkage=0.25"]["uncontested"]
    assert unc["included"]["n"] == unc["excluded"]["n"] == N


# ---- splits and comparability -----------------------------------------------------------


def test_fallback_and_modelled_seats_are_scored_separately():
    """A pooled number would hide which half of the chamber the model understood."""
    out = sp.score(_inputs(_registration(), _actual(0.52)))
    by_source = out["results"]["shrinkage=0.25"]["house_by_source"]
    assert set(by_source) == {"model", "fallback_state_lean"}
    assert by_source["model"]["n"] + by_source["fallback_state_lean"]["n"] == N


def test_metrics_come_from_the_same_module_the_backtest_used():
    """A holdout graded by different machinery is not comparable to the backtest."""
    out = sp.score(_inputs(_registration(), _actual(0.52)))["results"]["shrinkage=0.25"]["overall"]
    assert {"brier", "log_score", "ece", "coverage_90", "coverage_95", "calibration_curve"} <= set(out)


def test_the_backtest_reference_is_carried_as_a_fixed_comparator():
    out = sp.score(_inputs(_registration(), _actual(0.52)))
    assert out["results"]["shrinkage=0.25"]["comparators"]["backtest_reference_house_mae"] == 0.078694


# ---- the pre-declared failure condition -------------------------------------------------


def test_the_failure_condition_triggers_only_when_every_interval_missed():
    """Realised 20 of 20 seats Democratic; both registered intervals top out at 16 and 18."""
    out = sp.score(_inputs(_registration(), _actual(0.90)))
    assert out["chamber"]["realised_dem_seats_among_scored"] == N
    assert out["failure_condition"]["triggered"] is True


def test_the_failure_condition_does_not_trigger_when_an_interval_contained_the_truth():
    shares = np.where(np.arange(N) < 10, 0.6, 0.4)  # exactly 10 Democratic seats
    out = sp.score(_inputs(_registration(), _actual(shares)))
    assert out["chamber"]["realised_dem_seats_among_scored"] == 10
    assert out["failure_condition"]["triggered"] is False
    assert out["chamber"]["shrinkage=0.25"]["inside_90_interval"] is True


def test_seat_count_error_is_reported_per_assumption():
    shares = np.where(np.arange(N) < 10, 0.6, 0.4)
    ch = sp.score(_inputs(_registration(), _actual(shares)))["chamber"]
    assert ch["shrinkage=0.25"]["absolute_error"] == pytest.approx(0.0)
    assert ch["shrinkage=1"]["absolute_error"] == pytest.approx(2.0)


def test_partial_certification_cannot_fail_a_full_chamber_interval():
    actual = _actual(0.9)
    actual.loc[5:, "certified_on"] = "2026-12-20"
    report = sp.score(_inputs(_registration(), actual, as_of="2026-12-01"))
    assert report["chamber"]["scored_seats"] == 5
    assert report["chamber"]["shrinkage=0.25"]["inside_90_interval"] is None
    assert report["chamber"]["shrinkage=1"]["absolute_error"] is None
    assert report["failure_condition"]["triggered"] is None


# ---- the exclusions must not depend on which way the result went -------------------------


def test_exclusion_counts_are_identical_whichever_way_the_election_went():
    """The whole reason to write this now: the rules cannot react to the outcome."""
    reg = _registration()
    void = {"g0": "src"}
    landslide_d = _actual(0.95)
    landslide_r = _actual(0.05)
    landslide_d.loc[:1, "certified_on"] = "2026-12-20"
    landslide_r.loc[:1, "certified_on"] = "2026-12-20"

    a = sp.score(_inputs(reg, landslide_d, as_of="2026-12-01", void=void))["audit"]
    b = sp.score(_inputs(copy.deepcopy(reg), landslide_r, as_of="2026-12-01", void=void))["audit"]
    assert a["scored"] == b["scored"]
    assert a["unscored_not_certified"] == b["unscored_not_certified"]
    assert a["void_map_changed_after_sealing"] == b["void_map_changed_after_sealing"]


def test_the_committed_registration_can_be_loaded_and_its_seal_verified():
    reg = sp.load_registration("reports/preregistration_2026-11-03.json")
    sp.verify_seal(reg)  # must not raise
    assert reg["election_date"] == "2026-11-03"


def test_scoring_cli_requires_a_void_decision_and_never_overwrites(tmp_path):
    registration = tmp_path / "registration.json"
    registration.write_text(json.dumps(_registration(), default=str))
    actual = tmp_path / "actual.csv"
    _actual(0.55).to_csv(actual, index=False)
    out = tmp_path / "score.json"
    args = [
        "--registration",
        str(registration),
        "--actual",
        str(actual),
        "--as-of",
        "2026-12-01",
        "--out",
        str(out),
    ]
    for incomplete in ([], ["--no-void-geographies"], ["--no-comparators"]):
        with pytest.raises(SystemExit):  # nothing is left out of a grade without saying so
            sp.main([*args, *incomplete])
    args.append("--no-comparators")
    assert sp.main([*args, "--no-void-geographies"]) == 0
    assert json.loads(out.read_text())["audit"]["scored"] == N
    with pytest.raises(FileExistsError):
        sp.main([*args, "--no-void-geographies"])


def test_third_party_winner_changes_win_score_not_two_party_share_score():
    actual = _actual(0.6)
    actual["actual_dem_win"] = False
    result = sp.score(_inputs(_registration(), actual))
    assert result["chamber"]["realised_dem_seats_among_scored"] == 0
    ordinary = sp.score(_inputs(_registration(), _actual(0.6)))
    assert ordinary["chamber"]["realised_dem_seats_among_scored"] == N


# ---- what the registration promised and the first version did not keep (December 2026) ---


def _with(actual: pd.DataFrame, **changes) -> pd.DataFrame:
    """The frame with single cells changed: ``column=[(row, value), ...]``."""
    out = actual.astype({c: object for c in changes if c in actual})
    for column, cells in changes.items():
        if column not in out:
            out[column] = False
            out[column] = out[column].astype(object)
        for row, value in cells:
            out.loc[row, column] = value
    return out


def _comparator_frame(naive=0.5, lean=0.5, sigma=0.15) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "assumption": a,
                "geography_id": f"g{i}",
                "office": "us_house",
                "naive_prior_dem_share": naive,
                "naive_prior_uncontested": False,
                "state_lean_share": lean,
                "state_lean_sigma": sigma,
            }
            for a in ("shrinkage=0.25", "shrinkage=1")
            for i in range(N)
        ]
    )


def _score(actual, reg=None, comparators=None, as_of="2026-12-01"):
    return sp.score(
        sp.ScoringInputs(reg or _registration(), actual, as_of, void_geographies={}, comparators=comparators)
    )


def test_an_unopposed_seat_without_votes_is_scored_on_its_winner_and_completes_the_house():
    """Florida 10: a certified winner, no count. It has an outcome, but no share."""
    actual = _actual(0.52)
    actual["actual_dem_win"] = True
    actual = _with(actual, actual_dem_share=[(3, np.nan)], uncontested=[(3, True)])
    out = _score(actual)
    entry = out["results"]["shrinkage=0.25"]["overall"]
    assert entry["n"] == N and entry["n_vote_share"] == N - 1
    assert out["audit"]["winner_scored_without_a_vote_share"] == ["g3"]
    assert out["audit"]["unscored_missing_vote_share"] == 0
    assert out["chamber"]["complete"] is True
    assert out["chamber"]["realised_dem_seats_among_scored"] == N


def test_an_uncontested_share_of_one_never_enters_a_share_metric():
    """The registration: "uncontested races handled as in the backtest, never as 100-0"."""
    contested = _actual(np.linspace(0.35, 0.65, N))
    without = _score(contested)["results"]["shrinkage=0.25"]["overall"]
    assert without["mae_vote_share"] == pytest.approx(0.0)
    out = _score(_with(contested, actual_dem_share=[(0, 1.0)], uncontested=[(0, True)]))
    entry = out["results"]["shrinkage=0.25"]
    assert entry["overall"]["mae_vote_share"] == pytest.approx(0.0)
    assert entry["overall"]["coverage_90"] == 1.0
    assert entry["overall"]["n"] == N  # its winner is still scored
    assert entry["overall"]["brier"] > without["brier"]
    unc = entry["uncontested"]
    assert (unc["included"]["n"], unc["alone"]["n"], unc["excluded"]["n"]) == (N, 1, N - 1)
    assert unc["alone"]["mae_vote_share"] is None


def test_a_flag_on_partly_reported_results_does_not_break_the_scorer():
    """The join leaves gaps for seats without a result, and `~` on such a column failed."""
    actual = _actual(0.52, n=N - 5)
    actual["uncontested"] = [i < 2 for i in range(N - 5)]
    unc = _score(actual)["results"]["shrinkage=0.25"]["uncontested"]
    assert (unc["included"]["n"], unc["alone"]["n"], unc["excluded"]["n"]) == (N - 5, 2, N - 7)


def test_a_contest_with_one_large_party_is_kept_as_in_the_backtest_and_also_left_out():
    shares = np.linspace(0.35, 0.65, N)
    out = _score(_with(_actual(shares), actual_dem_share=[(N - 1, 1.0)]))
    entry = out["results"]["shrinkage=0.25"]["overall"]
    assert entry["n_vote_share"] == N
    assert entry["mae_vote_share"] == pytest.approx(0.35 / N)
    assert entry["both_large_parties"]["n_vote_share"] == N - 1
    assert entry["both_large_parties"]["mae_vote_share"] == pytest.approx(0.0)


def test_an_uncertified_unopposed_seat_is_still_not_scored():
    actual = _actual(0.52)
    actual["actual_dem_win"] = True
    actual = _with(
        actual, actual_dem_share=[(3, np.nan)], uncontested=[(3, True)], certified_on=[(3, np.nan)]
    )
    out = _score(actual)
    assert out["audit"]["scored"] == N - 1 and out["audit"]["unscored_not_certified"] == 1
    assert out["chamber"]["complete"] is False
    assert out["failure_condition"]["triggered"] is None


def test_a_certified_seat_without_an_outcome_is_counted_not_scored():
    actual = _actual(0.52)
    actual["actual_dem_win"] = True
    # Neither does a contested seat whose count is missing, even if the winner is named.
    for won, unopposed in ((None, True), (True, False)):
        cells = {"actual_dem_win": [(3, won)], "uncontested": [(3, unopposed)]}
        out = _score(_with(actual, actual_dem_share=[(3, np.nan)], **cells))
        assert out["audit"]["unscored_missing_vote_share"] == 1
        assert out["chamber"]["complete"] is False


def test_a_blank_or_unclear_winner_beside_a_share_is_refused():
    actual = _actual(0.52)
    actual["actual_dem_win"] = True
    for bad in (None, "perhaps"):
        with pytest.raises(ValueError, match="explicit boolean"):
            _score(_with(actual, actual_dem_win=[(3, bad)]))
    with pytest.raises(ValueError, match="uncontested must be an explicit boolean"):
        _score(actual.assign(uncontested="perhaps"))


def test_comparators_and_model_are_scored_on_the_same_seats():
    """A 2024 race without an opponent is no share to repeat: left out, counted, and shown."""
    frame = _comparator_frame(naive=0.50, lean=0.60)
    unopposed = frame["geography_id"].eq("g0")
    frame.loc[unopposed, "naive_prior_dem_share"] = 1.0
    frame.loc[unopposed, "naive_prior_uncontested"] = True
    frame.loc[frame["geography_id"].eq("g1"), "naive_prior_dem_share"] = np.nan
    frame.loc[frame["geography_id"].eq("g1"), "naive_prior_uncontested"] = True
    out = _score(_actual(0.55), comparators=frame)["results"]["shrinkage=0.25"]
    naive, lean = out["comparators"]["naive_persistence"], out["comparators"]["state_lean_all_seats"]
    model = np.abs(np.linspace(0.35, 0.65, N) - 0.55)
    assert naive["n"] == N - 2 and naive["left_out_unopposed_or_no_count_in_2024"] == 2
    assert naive["mae"] == pytest.approx(0.05)
    assert naive["model_mae_same_seats"] == pytest.approx(model[2:].mean())
    kept = naive["repeating_unopposed_2024_shares_too"]
    assert kept["n"] == N - 1 and kept["mae"] == pytest.approx((0.05 * (N - 2) + 0.45) / (N - 1))
    assert lean["n"] == N and lean["mae"] == pytest.approx(0.05)
    assert lean["model_mae_same_seats"] == pytest.approx(model.mean())
    assert 0 < lean["brier"] < 0.25 and lean["coverage_95"] == 1.0
    by_source = out["comparators_by_source"]
    assert sum(c["state_lean_all_seats"]["n"] for c in by_source.values()) == N


def test_the_audit_says_whether_the_registered_comparators_were_there():
    assert _score(_actual(0.52))["audit"]["registered_comparators_supplied"] is False
    out = _score(_actual(0.52), comparators=_comparator_frame())
    assert out["audit"]["registered_comparators_supplied"] is True
    with pytest.raises(ValueError, match="comparators miss"):
        _score(_actual(0.52), comparators=_comparator_frame().iloc[1:])


def _registration_with(band: dict | None = None, senate: bool = False) -> dict:
    reg = _registration()
    if senate:
        for a in ("shrinkage=0.25", "shrinkage=1"):
            for i in range(3):
                row = dict(reg["predictions"]["seats"][0])
                row |= {"assumption": a, "office": "us_senate", "geography_id": f"s{i}", "source": "model"}
                row["boundary_confidence"] = "n/a"
                reg["predictions"]["seats"].append(row)
    for entry in reg["predictions"]["band"]:
        entry |= band or {}
    reg["predictions_sha256"] = prereg._digest(reg["predictions"])
    return reg


def test_the_directional_claim_holds_only_with_a_democratic_majority():
    reg = _registration_with({"house_p_dem": 0.6})
    for seats, held in ((N // 2 + 1, True), (N // 2, False)):
        claim = _score(_actual(np.where(np.arange(N) < seats, 0.6, 0.4)), reg)["directional_claim"]
        assert (claim["status"], claim["held"], claim["majority"]) == ("evaluated", held, N // 2 + 1)


def test_the_directional_claim_waits_for_every_house_seat():
    reg = _registration_with({"house_p_dem": 0.6})
    claim = _score(_actual(0.9, n=N - 1), reg)["directional_claim"]
    assert claim["status"] == "not_evaluable_incomplete_chamber" and claim["held"] is None
    # A band that does not favour one party at every assumption made no such claim.
    for reg in (_registration(), _registration_with({"house_p_dem": 0.5})):
        assert _score(_actual(0.9), reg)["directional_claim"]["status"] == "no_such_claim_registered"


def test_the_senate_seat_error_is_reported_and_no_interval_is_invented():
    reg = _registration_with({"sen_dem_seats_up": 1.4}, senate=True)
    senate = _actual(0.6, n=3).assign(geography_id=["s0", "s1", "s2"], office="us_senate")
    # An independent wins the third seat: the share stands, the Democratic win does not.
    senate["actual_dem_win"] = [True, True, False]
    house = _actual(0.52).assign(actual_dem_win=True)
    out = _score(pd.concat([house, senate], ignore_index=True), reg)["senate_chamber"]
    assert out["complete"] is True and out["realised_dem_wins_among_scored"] == 2
    assert out["by_assumption"]["shrinkage=1"]["absolute_error"] == pytest.approx(0.6)
    assert "none registered" in out["interval"]
    part = _score(pd.concat([house, senate.iloc[:2]], ignore_index=True), reg)["senate_chamber"]
    assert part["complete"] is False and part["by_assumption"]["shrinkage=1"]["absolute_error"] is None


def test_a_seat_with_only_write_ins_against_it_is_no_contest_of_two_parties():
    """Arizona 3: 2,020 Republican write-in votes make a share of 0.985, not a contest."""
    shares = np.linspace(0.35, 0.65, N)
    actual = _with(_actual(shares), actual_dem_share=[(N - 1, 0.985)], one_large_party=[(N - 1, True)])
    entry = _score(actual)["results"]["shrinkage=0.25"]["overall"]
    assert entry["n_vote_share"] == N  # three names were printed: contested, and its share stays
    assert entry["both_large_parties"]["n_vote_share"] == N - 1
    assert entry["both_large_parties"]["mae_vote_share"] == pytest.approx(0.0)


def test_the_published_split_shows_texas_apart_for_a_run_that_did_not():
    """Post 7: the 262, the 38 and the 135 are reported separately, for both runs."""
    reg = _registration()
    for seat in reg["predictions"]["seats"]:
        i = int(seat["geography_id"].removeprefix("g"))
        seat["source"] = "model" if i < 3 else "fallback_state_lean"
        if i in (3, 4):
            seat["geography_id"] = f"state:48|district:cong_{i:02d}"
    reg["predictions_sha256"] = prereg._digest(reg["predictions"])
    actual = _with(_actual(0.52), geography_id=[(i, f"state:48|district:cong_{i:02d}") for i in (3, 4)])
    entry = _score(actual, reg)["results"]["shrinkage=0.25"]
    assert {k: m["n"] for k, m in entry["house_by_source"].items()} == {
        "model": 3,
        "fallback_state_lean": N - 3,
    }
    assert {k: m["n"] for k, m in entry["house_by_published_group"].items()} == {
        "own_history": 3,
        "texas_redrawn": 2,
        "other_redrawn": N - 5,
    }
