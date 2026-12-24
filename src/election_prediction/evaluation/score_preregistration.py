"""Grade a sealed forecast against what actually happened — written before the outcome.

``reporting.preregistration`` fixed the scoring rules in prose. Prose is not executable, and
the gap between the two is where a forecast quietly gets graded on a curve. Writing this
module after election day would mean every judgement inside it — which seats count, when
"certified" starts, what to do with a race still being recounted — was made by someone who
had already seen the answer. That is the same garden of forking paths the registration
exists to close, moved one month downstream.

So the ambiguities the plan left open are resolved **here and now**, before any result
exists. Each one is a decision that could flatter or damn the forecast, and each is settled
in the only state where that choice is honest — ignorance:

1. **When is it scored?** The caller must pass ``as_of``. A seat with no certified result by
   that date is **excluded and counted** in ``unscored``, never silently dropped. Some states
   certify in a week, some take a month, Georgia and Louisiana can run to a December runoff.
   Reporting the as-of date and the unscored count alongside every metric is what stops the
   scoring date becoming a free parameter.
2. **Uncontested seats?** Scored, **and** reported separately, **and** reported again with
   them excluded. Both numbers, always, so neither can be chosen afterwards. The backtest
   excluded them from fitting because an unopposed candidate measures ballot access rather
   than preference; here we *did* make a prediction, so refusing to score it would be
   marking our own homework.
3. **A map moved after sealing?** Thirty seats sit in states with live litigation. If a
   court changes a map after the registration date, the prediction describes districts that
   no longer exist. Those seats are **void**: excluded, counted, and requiring a stated
   source. Void is not a silent drop and not a failure — it is a seat the test cannot reach.
4. **Retirements and primary losses?** Scored normally, with **no carve-out**. The forecast
   assumed renomination for everyone and declared that as a defect. Excusing it afterwards
   would convert a declared weakness into a free pass.
5. **A third party wins?** Two-party share is still defined, so the share metrics stand; the
   Democratic-win indicator is 0. The forecast was wrong about the winner and is scored as
   wrong.

**Added in December 2026, after the election.** The five decisions above are unchanged; the
code below did not keep all of them. What was added, and the words it rests on:

* An uncontested seat has a winner and no share. The registration says "uncontested races
  handled as in the backtest, never as 100-0", so its share enters no metric. Its winner is
  scored, and reported three ways as decision 2 says: included, alone, excluded. It also
  counts in the House total, which needs winners, not shares.
* A contested seat where only one large party ran has a share of exactly 0 or 1. The
  backtest behind the registered 0.078694 kept such races (557 of its 7,638), so they stay,
  and every share metric is also given without them (``both_large_parties``).
* The two seat-level comparators come from ``evaluation.comparators``. The model is scored
  on the same seats beside each of them; a comparison on different seats is not one.
* The registered directional claim and the Senate seat error are reported.

Every metric is computed through ``evaluation.forecast_eval`` — the same functions the
backtest used. A holdout scored by different machinery than the backtest is not comparable
to it, and comparability is the entire point.

The seal is verified before anything is scored. A registration whose hash does not match
its own predictions is not evidence of anything.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from ..reporting import preregistration as prereg
from . import comparators
from . import forecast_eval as fe

ACTUAL_COLUMNS = ["geography_id", "office", "actual_dem_share", "certified_on"]
# Optional on the actual-results frame. When absent, the "excluded" variant equals the
# "included" one rather than silently dropping rows -- the asymmetry would be invisible.
# ``audit.uncontested_flag_supplied`` says which of the two happened.
OPTIONAL_ACTUAL_COLUMNS = ["uncontested", "one_large_party", "naive_prior_dem_share", "state_lean_share"]

#: The backtest's own leave-one-cycle-out House error, one-party contests included.
BACKTEST_HOUSE_MAE = 0.078694

# Pre-specified splits. Every metric below is reported for each of these groups as well as
# overall, because a pooled number hides which part of the chamber the model understood.
# ``source`` and ``boundary_confidence`` are the sealed words (262 and 173). ``published_group``
# is the split post 7 promised for both runs: 262, Texas's 38, and the other 135 redrawn seats.
# The sealed run projected Texas like the other redrawn states, so its ``source`` cannot show it.
SPLITS = ("source", "boundary_confidence", "published_group")
TEXAS = "state:48|"


class SealBroken(ValueError):
    """The registration's stored digest does not match its own predictions."""


@dataclass(frozen=True)
class ScoringInputs:
    """Everything the scorer needs, with nothing left to decide at scoring time."""

    registration: dict
    actual: pd.DataFrame
    as_of: str
    void_geographies: dict[str, str]  # geography_id -> source for why the map moved
    #: ``evaluation.comparators.COMPARATOR_COLUMNS``, one row per assumption and House seat.
    comparators: pd.DataFrame | None = None


def verify_seal(registration: dict) -> None:
    """Recompute the digest. A registration that cannot prove it is unmodified is not evidence."""
    stored = registration.get("predictions_sha256")
    recomputed = prereg._digest(registration["predictions"])
    if stored != recomputed:
        raise SealBroken(
            f"predictions_sha256 {stored!r} does not match the predictions it covers "
            f"({recomputed!r}). The registration has been modified since sealing and cannot "
            "be scored as a holdout."
        )


def _prepare(inputs: ScoringInputs) -> tuple[pd.DataFrame, dict]:
    """Join predictions to outcomes and apply the four pre-specified exclusions."""
    verify_seal(inputs.registration)

    preds = pd.DataFrame(inputs.registration["predictions"]["seats"])
    actual = inputs.actual.copy()
    missing = set(ACTUAL_COLUMNS) - set(actual.columns)
    if missing:
        raise ValueError(f"actual results are missing column(s) {sorted(missing)}")
    if actual.duplicated(["geography_id", "office"]).any():
        raise ValueError("actual results contain duplicate seat keys")
    if "actual_dem_win" in actual:
        unknown = actual["actual_dem_win"].isna()
        values = actual["actual_dem_win"].astype(str).str.upper()
        # Blank means that nobody is known to have won; only a seat without a share may say so.
        blank_allowed = unknown & actual["actual_dem_share"].isna()
        if not (values.isin(["TRUE", "FALSE", "1", "0"]) | blank_allowed).all():
            raise ValueError("actual_dem_win must be an explicit boolean when provided")
        actual["actual_dem_win"] = values.isin(["TRUE", "1"]).astype(object).where(~unknown, None)
    flagged = "uncontested" in actual
    if flagged:
        values = actual["uncontested"].astype(str).str.upper()
        if not values.isin(["TRUE", "FALSE", "1", "0"]).all():
            raise ValueError("uncontested must be an explicit boolean when provided")
        actual["uncontested"] = values.isin(["TRUE", "1"])

    merged = preds.merge(actual, on=["geography_id", "office"], how="left")
    if inputs.comparators is not None:
        key = ["assumption", "geography_id", "office"]
        overlap = [c for c in inputs.comparators if c in merged and c not in key]
        merged = merged.drop(columns=overlap).merge(
            inputs.comparators, on=key, how="left", validate="one_to_one"
        )
        gaps = merged.loc[merged["office"].eq("us_house"), "state_lean_share"].isna()
        if gaps.any():
            raise ValueError(f"the comparators miss {int(gaps.sum())} House prediction(s) of this run")
    # A seat that is not in the results yet leaves a gap in the column, and `~` on a column
    # with a gap is arithmetic, not logic: fill it before anything selects on it.
    merged["uncontested"] = merged["uncontested"].eq(True) if flagged else False
    listed = "one_large_party" in merged
    merged["one_large_party"] = merged["one_large_party"].eq(True) if listed else False
    if "source" in merged:
        texas = merged["geography_id"].astype(str).str.startswith(TEXAS)
        merged["published_group"] = np.where(
            merged["source"].eq("model"), "own_history", np.where(texas, "texas_redrawn", "other_redrawn")
        )

    as_of = pd.Timestamp(inputs.as_of)
    certified = pd.to_datetime(merged["certified_on"], errors="coerce")

    merged["is_void"] = merged["geography_id"].isin(inputs.void_geographies)
    merged["is_uncertified"] = certified.isna() | (certified > as_of)
    eligible = ~merged["is_void"] & ~merged["is_uncertified"]
    # A seat without a share is scored only if it was uncontested and its winner is known. A
    # contested seat whose count is missing stays unscored and counted, as before.
    has_outcome = merged["actual_dem_share"].notna()
    if "actual_dem_win" in merged:
        has_outcome |= merged["uncontested"] & merged["actual_dem_win"].notna()
    merged["is_scored"] = eligible & has_outcome
    # Never 100-0: the share of an uncontested seat is no measurement and enters no metric.
    merged["has_share"] = merged["is_scored"] & merged["actual_dem_share"].notna() & ~merged["uncontested"]

    n_assumptions = max(merged["assumption"].nunique(), 1)
    without_share = merged.loc[merged["is_scored"] & ~merged["has_share"], "geography_id"]
    audit = {
        "as_of": inputs.as_of,
        "seats_registered": int(len(merged) / n_assumptions),
        "scored": int(merged["is_scored"].sum() / n_assumptions),
        "scored_with_a_vote_share": int(merged["has_share"].sum() / n_assumptions),
        "winner_scored_without_a_vote_share": sorted(set(without_share)),
        "unscored_not_certified": int(merged["is_uncertified"].sum() / n_assumptions),
        "unscored_missing_vote_share": int((eligible & ~has_outcome).sum() / n_assumptions),
        "void_map_changed_after_sealing": int(merged["is_void"].sum() / n_assumptions),
        "void_sources": dict(inputs.void_geographies),
        "uncontested_flag_supplied": flagged,
        "registered_comparators_supplied": inputs.comparators is not None,
        "no_carve_out_for": "retirements, primary losses, candidate quality -- scored as predicted",
    }
    return merged, audit


def _share_metrics(frame: pd.DataFrame) -> dict:
    """Vote-share error and interval coverage. ``None`` where no seat has a usable share."""
    if not len(frame):
        return {"n_vote_share": 0, "mae_vote_share": None, "coverage_90": None, "coverage_95": None}
    mean = frame["mean_dem_share"].to_numpy(float)
    sigma = frame["sigma"].to_numpy(float)
    actual = frame["actual_dem_share"].to_numpy(float)
    return {
        "n_vote_share": int(len(frame)),
        "mae_vote_share": float(np.abs(mean - actual).mean()),
        "coverage_90": fe.interval_coverage(mean, sigma, actual, level=0.90),
        "coverage_95": fe.interval_coverage(mean, sigma, actual, level=0.95),
    }


def _both_large_parties(frame: pd.DataFrame) -> pd.DataFrame:
    """Seats where the Democratic and the Republican party both stood.

    A handful of write-ins does not make a race a contest of two parties (the backtest's own
    flag, ``medsl._uncontested``, counts printed candidates only). So a seat from the reviewed
    list is left out even where write-ins give it a share just short of 0 or 1: Arizona 3.

    ``evaluation.chronological`` reads "both parties" by votes alone and would keep that seat.
    ``_metrics`` reports that reading beside this one (``votes_for_both_large_parties``).
    """
    by_votes = _votes_for_both(frame)
    return by_votes[~by_votes["one_large_party"]]


def _votes_for_both(frame: pd.DataFrame) -> pd.DataFrame:
    share = frame["actual_dem_share"].astype(float)
    return frame[frame["has_share"] & (share > 0) & (share < 1)]


def _metrics(frame: pd.DataFrame) -> dict:
    """The registered metric set, through the same code path as the backtest.

    ``n`` counts the seats whose winner is scored. ``n_vote_share`` counts those with a vote
    share; it is smaller by the uncontested seats. ``winner_accuracy`` is not a registered
    metric and is kept for orientation only.
    """
    if not len(frame):
        return {"n": 0}
    prob = frame["dem_win_prob"].to_numpy(float)
    outcome = _dem_wins(frame).to_numpy(float)
    return {
        "n": int(len(frame)),
        "brier": fe.brier_score(prob, outcome),
        "log_score": fe.log_score(prob, outcome),
        "ece": fe.expected_calibration_error(prob, outcome),
        **_share_metrics(frame[frame["has_share"]]),
        "both_large_parties": _share_metrics(_both_large_parties(frame)),
        "votes_for_both_large_parties": _share_metrics(_votes_for_both(frame)),
        "calibration_curve": fe.calibration_curve(prob, outcome).to_dict(orient="records"),
        "winner_accuracy": float(((prob > 0.5).astype(float) == outcome).mean()),
    }


def _paired(frame: pd.DataFrame, column: str) -> dict:
    """A comparator's error and the model's own error, on exactly the same seats."""
    frame = frame[frame[column].notna()]
    if not len(frame):
        return {"n": 0, "mae": None, "model_mae_same_seats": None}
    actual = frame["actual_dem_share"].to_numpy(float)
    return {
        "n": int(len(frame)),
        "mae": float(np.abs(frame[column].to_numpy(float) - actual).mean()),
        "model_mae_same_seats": float(np.abs(frame["mean_dem_share"].to_numpy(float) - actual).mean()),
    }


def _comparators(house: pd.DataFrame) -> dict:
    """The three comparators fixed at registration time. No others are added afterwards.

    House seats only. No Senate seat repeats a 2024 result of its own (Nebraska's apart, all
    were last filled in 2020 or 2022), the fallback is a House projection, and the backtest
    figure is a House figure.
    """
    if not len(house):
        return {}
    shares = house[house["has_share"]]
    both = _both_large_parties(house)
    out: dict = {}
    if "naive_prior_dem_share" in house:
        # A 2024 race without an opponent would be repeated as 100-0, which the registration
        # forbids. The primary figure leaves such seats out; the other one keeps them.
        unopposed = (
            house["naive_prior_uncontested"].eq(True)
            if "naive_prior_uncontested" in house
            else pd.Series(False, index=house.index)
        )
        usable = shares[~unopposed.loc[shares.index]]
        prior = both["naive_prior_dem_share"].astype(float)
        naive = _paired(usable, "naive_prior_dem_share")
        out["naive_persistence"] = {
            **naive,
            "left_out_unopposed_or_no_count_in_2024": int(len(shares) - naive["n"]),
            "both_large_parties_in_both_years": _paired(
                both[(prior > 0) & (prior < 1)], "naive_prior_dem_share"
            ),
            "repeating_unopposed_2024_shares_too": _paired(shares, "naive_prior_dem_share"),
        }
        out["naive_persistence_mae"] = naive["mae"]
    if "state_lean_share" in house:
        lean = {
            **_paired(shares, "state_lean_share"),
            "both_large_parties": _paired(both, "state_lean_share"),
        }
        if "state_lean_sigma" in house and house["state_lean_sigma"].notna().all():
            mean = house["state_lean_share"].to_numpy(float)
            sigma = house["state_lean_sigma"].to_numpy(float)
            prob = fe.win_prob_from_normal(mean, sigma)
            won = _dem_wins(house).to_numpy(float)
            lean["n_winner"] = int(len(house))
            lean["brier"] = fe.brier_score(prob, won)
            lean["model_brier_same_seats"] = fe.brier_score(house["dem_win_prob"].to_numpy(float), won)
            lean["log_score"] = fe.log_score(prob, won)
            lean["ece"] = fe.expected_calibration_error(prob, won)
            as_forecast = shares.assign(
                mean_dem_share=shares["state_lean_share"], sigma=shares["state_lean_sigma"]
            )
            lean["coverage_90"] = _share_metrics(as_forecast)["coverage_90"]
            lean["coverage_95"] = _share_metrics(as_forecast)["coverage_95"]
        out["state_lean_all_seats"] = lean
        out["state_lean_all_seats_mae"] = lean["mae"]
    out["backtest_reference_house_mae"] = BACKTEST_HOUSE_MAE
    return out


def score(inputs: ScoringInputs) -> dict:
    """Grade every registered assumption. None is singled out, now or ever."""
    merged, audit = _prepare(inputs)
    scored = merged[merged["is_scored"]]

    plan = inputs.registration.get("evaluation_plan", {})
    results = {}
    for assumption, grp in scored.groupby("assumption", sort=False):
        house = grp[grp["office"] == "us_house"]
        entry = {
            "overall": _metrics(grp),
            "by_office": {o: _metrics(g) for o, g in grp.groupby("office")},
            "comparators": _comparators(house),
            "uncontested": {
                "included": _metrics(house),
                "alone": _metrics(house[house["uncontested"]]),
                "excluded": _metrics(house[~house["uncontested"]]),
            },
        }
        for split in SPLITS:
            if split in house.columns:
                groups = {str(k): g for k, g in house.groupby(split)}
                entry[f"house_by_{split}"] = {k: _metrics(g) for k, g in groups.items()}
                entry[f"comparators_by_{split}"] = {k: _comparators(g) for k, g in groups.items()}
        results[assumption] = entry

    return {
        "registration": {
            "election_date": inputs.registration["election_date"],
            "registered_on": inputs.registration["registered_on"],
            "predictions_sha256": inputs.registration["predictions_sha256"],
            "seal_verified": True,
        },
        "audit": audit,
        "declared_defects": inputs.registration.get("declared_defects", []),
        "every_assumption_scored": sorted(results),
        "results": results,
        "chamber": _chamber(inputs.registration, scored),
        "directional_claim": _directional_claim(inputs.registration, scored),
        "senate_chamber": _senate_chamber(inputs.registration, scored),
        "failure_condition": _failure_condition(inputs.registration, scored, plan),
    }


def _dem_wins(frame: pd.DataFrame) -> pd.Series:
    if "actual_dem_win" in frame:
        return frame["actual_dem_win"].astype(bool)
    return frame["actual_dem_share"] > 0.5


def _chamber(registration: dict, scored: pd.DataFrame) -> dict:
    """Seat-count error and whether the realised count fell inside each 90% interval."""
    band = {r["assumption"]: r for r in registration["predictions"]["band"]}
    house = scored[scored["office"] == "us_house"]
    if not len(house):
        return {}
    one = house[house["assumption"] == house["assumption"].iloc[0]]
    realised = int(_dem_wins(one).sum())
    registered_house = pd.DataFrame(registration["predictions"]["seats"])
    expected = registered_house.loc[registered_house.office.eq("us_house"), "geography_id"].nunique()
    complete = len(one) == expected
    out: dict = {
        "realised_dem_seats_among_scored": realised,
        "scored_seats": int(len(one)),
        "registered_house_seats": int(expected),
        "complete": complete,
    }
    for a, row in band.items():
        lo, hi = row.get("house_5th"), row.get("house_95th")
        out[a] = {
            "predicted_mean_seats": row.get("house_mean_seats"),
            "absolute_error": None
            if row.get("house_mean_seats") is None or not complete
            else abs(float(row["house_mean_seats"]) - realised),
            "inside_90_interval": None if lo is None or not complete else bool(lo <= realised <= hi),
        }
    return out


def _directional_claim(registration: dict, scored: pd.DataFrame) -> dict:
    """The registered claim "House favoured Democratic at every assumption", against the result.

    It held if Democrats won a majority of the House. Like the other chamber measures it waits
    for every House seat, even once the majority is beyond doubt.
    """
    band = registration["predictions"]["band"]
    probabilities = {r["assumption"]: r.get("house_p_dem") for r in band}
    known = [p for p in probabilities.values() if p is not None]
    if not known or len(known) != len(band) or not all(p > 0.5 for p in known):
        return {"status": "no_such_claim_registered", "held": None, "house_p_dem": probabilities}
    chamber = _chamber(registration, scored)
    out: dict = {
        "claim": "House favoured Democratic at every assumption",
        "house_p_dem": probabilities,
        "status": "not_evaluable_incomplete_chamber",
        "held": None,
    }
    if chamber.get("complete"):
        majority = chamber["registered_house_seats"] // 2 + 1
        realised = chamber["realised_dem_seats_among_scored"]
        out |= {
            "status": "evaluated",
            "majority": majority,
            "realised_dem_seats": realised,
            "held": bool(realised >= majority),
        }
    return out


def _senate_chamber(registration: dict, scored: pd.DataFrame) -> dict:
    """Error on the mean number of Democratic wins among the Senate seats on the ballot.

    Counted on the run's own registered seats and on the ballot label, so an independent who
    wins is not a Democratic win. No Senate interval was registered, so none is scored.
    """
    seats = pd.DataFrame(registration["predictions"]["seats"])
    expected = seats.loc[seats["office"].eq("us_senate"), "geography_id"].nunique()
    if not expected:
        return {}
    senate = scored[scored["office"].eq("us_senate")]
    one = senate[senate["assumption"].eq(senate["assumption"].iloc[0])] if len(senate) else senate
    realised = int(_dem_wins(one).sum()) if len(one) else 0
    complete = len(one) == expected
    return {
        "realised_dem_wins_among_scored": realised,
        "scored_seats": int(len(one)),
        "registered_senate_seats": int(expected),
        "complete": complete,
        "interval": "none registered; not scored",
        "by_assumption": {
            r["assumption"]: {
                "predicted_mean_wins": r.get("sen_dem_seats_up"),
                "absolute_error": abs(float(r["sen_dem_seats_up"]) - realised)
                if complete and r.get("sen_dem_seats_up") is not None
                else None,
            }
            for r in registration["predictions"]["band"]
        },
    }


def _failure_condition(registration: dict, scored: pd.DataFrame, plan: dict) -> dict:
    """The condition declared before the event: outside the 90% interval under EVERY assumption."""
    chamber = _chamber(registration, scored)
    checks = [v["inside_90_interval"] for k, v in chamber.items() if isinstance(v, dict)]
    known = [c for c in checks if c is not None]
    return {
        "declared": plan.get("failure_condition"),
        "assumptions_whose_interval_contained_the_truth": int(sum(bool(c) for c in known)),
        "assumptions_checked": len(known),
        "status": "evaluated" if known else "not_evaluable_incomplete_chamber",
        "triggered": not any(known) if known else None,
    }


def load_registration(path: str | Path) -> dict:
    return json.loads(Path(path).read_text())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score the sealed forecast against as-of certified results.")
    parser.add_argument("--registration", type=Path, default=Path("reports/preregistration_2026-11-03.json"))
    parser.add_argument("--actual", type=Path, required=True)
    parser.add_argument("--as-of", required=True, type=date.fromisoformat)
    parser.add_argument("--out", type=Path, required=True)
    voids = parser.add_mutually_exclusive_group(required=True)
    voids.add_argument("--no-void-geographies", action="store_true")
    voids.add_argument("--void-geographies", type=Path, help="JSON geography -> official source URL mapping")
    against = parser.add_mutually_exclusive_group(required=True)
    against.add_argument(
        "--comparators-run",
        help="run_id of this registration in reports/registered_comparators_2026-11-03",
    )
    against.add_argument(
        "--no-comparators",
        action="store_true",
        help="say on purpose that the two registered seat-level comparators are not reported",
    )
    args = parser.parse_args(argv)
    reasons = json.loads(args.void_geographies.read_text()) if args.void_geographies else {}
    if not isinstance(reasons, dict) or any(
        not isinstance(v, str) or not v.strip() for v in reasons.values()
    ):
        raise ValueError("each void geography needs a nonempty source URL")
    result = score(
        ScoringInputs(
            registration=load_registration(args.registration),
            actual=pd.read_csv(args.actual),
            as_of=args.as_of.isoformat(),
            void_geographies=reasons,
            comparators=comparators.load(args.comparators_run) if args.comparators_run else None,
        )
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x") as handle:
        json.dump(result, handle, indent=2, default=str)
    print(f"Scored {result['audit']['scored']} registered seats -> {args.out}")
    if not args.comparators_run:
        print("NOT reported: the two registered seat-level comparators (--no-comparators was given)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
