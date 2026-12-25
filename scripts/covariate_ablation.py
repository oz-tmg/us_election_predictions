#!/usr/bin/env python
"""What each covariate adds: leave it out, predict the same past races again, compare the error.

    python scripts/covariate_ablation.py            # writes reports/covariate_ablation.json
    python scripts/covariate_ablation.py --check    # compares with the stored file, writes nothing

Uses the project's forward-only test (``evaluation.chronological``): every election is predicted
from earlier ones. All versions of a model are scored on the same races. Reads no 2026 result and
changes no model. This describes the models in use; it is not a gate for promoting one.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from election_prediction.evaluation import chronological  # noqa: E402
from election_prediction.models.baseline import house, presidential, senate  # noqa: E402
from election_prediction.models.baseline.presidential import OLSModel  # noqa: E402

INCUMBENT = ["incumbent_dem", "incumbent_rep"]
HOLDER = ["open_dem_held", "open_rep_held"]
DROPS: dict[str, dict[str, list[str]]] = {
    "house": {
        "district's past lean": ["district_lean"],
        "incumbent running": INCUMBENT,
        "national vote": ["national_dem_share"],
    },
    "senate": {
        "state's presidential lean": ["state_pres_lean"],
        "incumbent running": INCUMBENT,
        "party that holds an open seat": HOLDER,
        "midterm": ["midterm_penalty"],
    },
    "president": {
        "state's last result": ["lag_dem_share"],
        "national vote": ["national_dem_share"],
    },
}


def _score(predictions: pd.DataFrame) -> dict:
    error = predictions["error"].abs()
    named = (predictions["pred_dem_share"] > 0.5) == (predictions["two_party_dem_share"] > 0.5)
    inside = error <= 1.645 * predictions["resid_sigma"]
    return {
        "error_points": round(100 * float(error.mean()), 3),
        "winners_named_percent": round(100 * float(named.mean()), 1),
        "inside_90_percent": round(100 * float(inside.mean()), 1),
    }


def _with_true_national(panel: pd.DataFrame, scored: pd.DataFrame, features: list[str], naive: str) -> float:
    """Error if the national vote of the predicted election had been known."""
    usable = panel.dropna(subset=[*features, "two_party_dem_share", naive])
    if "uncontested_flag" in usable:
        usable = usable[~usable["uncontested_flag"].fillna(False).astype(bool)]
    usable = usable[usable["two_party_dem_share"].between(0, 1, inclusive="neither")]
    errors = []
    for cycle in sorted(scored["cycle"].unique()):
        test = usable[usable["cycle"] == cycle]
        model = OLSModel(features).fit(usable[usable["cycle"] < cycle])
        errors.append(pd.Series(model.predict(test) - test["two_party_dem_share"]).abs())
    joined = pd.concat(errors)
    if len(joined) != len(scored):
        raise ValueError("the two tests did not score the same races")
    return round(100 * float(joined.mean()), 3)


def ablate(panel: pd.DataFrame, features: list[str], naive: str, drops: dict[str, list[str]]) -> dict:
    """Score the full model, then the model without each covariate, on the same races."""
    full, metrics = chronological.backtest(panel, features=features, naive_feature=naive)
    races = set(full["race_id"])
    by_cycle = full["error"].abs().groupby(full["cycle"]).mean()
    out: dict = {
        "features": features,
        "races": len(full),
        "elections": int(full["cycle"].nunique()),
        "first_election": int(full["cycle"].min()),
        "last_election": int(full["cycle"].max()),
        "simple_rule_error_points": round(100 * metrics["naive_mae"], 3),
        "full_model": _score(full),
        "without": {},
    }
    if "national_dem_share" in features:
        out["error_points_if_national_vote_were_known"] = _with_true_national(panel, full, features, naive)
    for label, columns in drops.items():
        kept = [f for f in features if f not in columns]
        reduced, _ = chronological.backtest(panel, features=kept, naive_feature=naive)
        if set(reduced["race_id"]) != races:
            raise ValueError(f"without {label}: other races were scored")
        cycles = reduced["error"].abs().groupby(reduced["cycle"]).mean()
        score = _score(reduced)
        score["covariate_lowers_error_by"] = round(
            score["error_points"] - out["full_model"]["error_points"], 3
        )
        score["elections_in_which_it_helped"] = int((cycles > by_cycle).sum())
        out["without"][label] = score
    return out


def run(gold: Path) -> dict:
    pres = pd.read_parquet(gold / "presidential_panel.parquet")
    lagged = chronological.lag_senate_presidential_reference(
        pd.read_parquet(gold / "senate_panel.parquet"), pres
    )
    return {
        "what_this_is": "Leave-one-out test of the covariates. Average error in points of two-party share.",
        "house": ablate(
            pd.read_parquet(gold / "house_panel.parquet"),
            house.DEFAULT_FEATURES,
            house.NAIVE_FEATURE,
            DROPS["house"],
        ),
        "senate": ablate(lagged, senate.HOLDER_FEATURES, senate.NAIVE_FEATURE, DROPS["senate"]),
        "president": ablate(pres, presidential.DEFAULT_FEATURES, "lag_dem_share", DROPS["president"]),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--gold", type=Path, default=Path("data/gold"))
    parser.add_argument("--out", type=Path, default=Path("reports/covariate_ablation.json"))
    parser.add_argument("--check", action="store_true", help="compare with --out and write nothing")
    args = parser.parse_args()
    text = json.dumps(run(args.gold), indent=2) + "\n"
    if args.check:
        same = args.out.is_file() and args.out.read_text() == text
        print("same as the stored file" if same else "differs from the stored file")
        return 0 if same else 1
    args.out.write_text(text)
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
