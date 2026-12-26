"""Build and test the economic formulas of docs/economics-2028-plan.md.

The steps are kept apart so that nobody sees a score while the inputs are still being repaired:

    python -m election_prediction.build_economics_2028 inputs --data data --work build/economics
    python -m election_prediction.build_economics_2028 run --data data --gold data/gold --date 2026-12-24
    python -m election_prediction.build_economics_2028 run ... --number 2 --reason "..." --earlier <folder>
    python -m election_prediction.build_economics_2028 page

``inputs`` reads the stored files, checks them and writes the input tables. It opens no election
result except the Clerk comparison of 1976 to 1984. ``run`` does the whole test once. It stops
when the plan or the code is not committed, and when a report of that date is there already.
A later run needs a number, a reason and the folder of the run before it, with which it is compared.
``page`` writes the text and the figure again from the stored results; it calculates nothing.
"""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

import pandas as pd

from .data import economics_2028 as read
from .data.manifest import sha256_file
from .evaluation import chronological
from .evaluation import economics_2028 as test
from .evaluation import economics_2028_description as description
from .features import economics_2028 as features
from .models.baseline import house, presidential, senate
from .reporting import economics_2028 as reporting

PLAN = "docs/economics-2028-plan.md"
CLERK = Path("data/reference/house_clerk_national_totals.csv")
PRICES = Path("data/reference/cpi_known_on_august_15.csv")
CODE = [
    "src/election_prediction/build_economics_2028.py",
    "src/election_prediction/data/economics_2028.py",
    "src/election_prediction/features/economics_2028.py",
    "src/election_prediction/evaluation/economics_2028.py",
    "src/election_prediction/evaluation/economics_2028_description.py",
    "src/election_prediction/reporting/economics_2028.py",
]
RULES = "src/election_prediction/evaluation/economics_2028.py"
CLERK_LIMIT_POINTS = 0.5


def stored(data: Path, source_id: str, pattern: str) -> list[Path]:
    """Files of one source, each checked against the checksum in its receipt."""
    found = sorted((data / "raw" / f"source={source_id}").rglob(pattern))
    if not found:
        raise read.EconomicInputError(f"no stored file {pattern} of {source_id}")
    receipts = {}
    for path in (data / "manifests").glob(f"{source_id}_*.json"):
        receipt = json.loads(path.read_text())
        receipts[receipt["raw_path"].split("data/", 1)[-1]] = receipt["checksum_sha256"]
    for path in found:
        if receipts.get(str(path.relative_to(data))) != sha256_file(path):
            raise read.EconomicInputError(f"{path.name}: no receipt with this checksum")
    return found


def national_inputs(data: Path) -> tuple[pd.DataFrame, list[dict]]:
    """E1 to E5 for all elections. A missing value makes a gap and a note, never a guess."""
    income, prices = (
        stored(data, "phil_fed_rtdsm_income", f"{name}.xlsx")[-1] for name in ("ndpiQvQd", "pconQvQd")
    )
    jobless = stored(data, "phil_fed_rtdsm_unemployment", "rucQvMd.xlsx")[-1]
    cpi = read.read_cpi(stored(data, "bls_cpi_u_unadjusted", "*.json"))
    rows, missing = [], []
    for cycle in features.CYCLES:
        try:
            rows.append(
                features.national_row(
                    cycle,
                    income=read.read_vintage_column(income, cycle=cycle),
                    prices=read.read_vintage_column(prices, cycle=cycle),
                    jobless=read.read_vintage_column(jobless, cycle=cycle),
                    cpi=cpi,
                )
            )
        except read.EconomicInputError as exc:
            rows.append({"cycle": cycle, "midterm": int(features.is_midterm(cycle))})
            missing.append({"cycle": cycle, "reason": str(exc)})
    return pd.DataFrame(rows), missing


def state_releases(data: Path) -> pd.DataFrame:
    frames = []
    for cycle, day in read.STATE_RELEASE_DATES.items():
        path = stored(data, "bls_state_employment_june_releases", f"laus_{day.replace('-', '')}.pdf")[-1]
        frames.append(read.read_state_release(path, cycle=cycle))
        print(f"state release {cycle}: {len(frames[-1])} rows", flush=True)
    return pd.concat(frames, ignore_index=True)


def write_inputs(data: Path, work: Path) -> None:
    work.mkdir(parents=True, exist_ok=True)
    national, missing = national_inputs(data)
    states = state_releases(data)
    national.to_csv(work / "inputs_national.csv", index=False)
    states.to_csv(work / "inputs_states.csv", index=False)
    print(f"national: {len(national)} elections, {len(missing)} with a gap; states: {len(states)} rows")
    for item in missing:
        print(f"gap {item['cycle']}: {item['reason']}")


# ------------------------------------------------------------------------------ the run
def _git(*words: str) -> str:
    return subprocess.run(["git", *words], capture_output=True, text=True, check=True).stdout.strip()


def committed() -> dict[str, str]:
    """Commits of the plan and of the code. Stops when one of the files has open changes."""
    open_changes = _git("status", "--porcelain", "--", PLAN, *CODE, str(CLERK), str(PRICES))
    if open_changes:
        raise SystemExit(f"commit these files before the run:\n{open_changes}")
    return {
        "plan_commit": _git("log", "-1", "--format=%H", "--", PLAN),
        "plan_first_commit": _git("log", "--diff-filter=A", "--format=%H", "--", PLAN).split("\n")[-1],
        "plan_commit_time": _git("log", "-1", "--format=%cI", "--", PLAN),
        "code_commit": _git("log", "-1", "--format=%H", "--", *CODE),
        "rules_commit": _git("log", "-1", "--format=%H", "--", RULES),
        "branch_commit": _git("rev-parse", "HEAD"),
    }


def present_models(gold: Path) -> dict[str, pd.DataFrame]:
    """The present model of each office in the order of time, as in the forward-only test."""
    panels = {n: pd.read_parquet(gold / f"{n}_panel.parquet") for n in ("house", "senate", "presidential")}
    for name, panel in panels.items():
        if int(panel["cycle"].max()) > read.LAST_CYCLE:
            raise SystemExit(f"{name} panel holds an election after {read.LAST_CYCLE}")
    lagged = chronological.lag_senate_presidential_reference(panels["senate"], panels["presidential"])
    out = {}
    for office, panel, inputs, naive in (
        ("us_senate", lagged, senate.HOLDER_FEATURES, senate.NAIVE_FEATURE),
        ("us_house", panels["house"], house.DEFAULT_FEATURES, house.NAIVE_FEATURE),
        ("president", panels["presidential"], presidential.DEFAULT_FEATURES, "lag_dem_share"),
    ):
        out[office], _ = chronological.backtest(panel, features=inputs, naive_feature=naive)
    return out


def evaluate(
    national: pd.DataFrame,
    targets: pd.DataFrame,
    states: pd.DataFrame,
    present: dict[str, pd.DataFrame],
) -> tuple[dict, pd.DataFrame, pd.DataFrame]:
    """The whole test. Returns the results, the national and the state predictions."""
    panel = targets.merge(national, on="cycle", how="left")
    predictions = pd.concat(
        [test.walk_national(panel, office) for office in ("us_house", "president")], ignore_index=True
    )
    without_2020 = pd.concat(
        [test.walk_national(panel, office, leave_out=2020) for office in ("us_house", "president")],
        ignore_index=True,
    )
    party = dict(zip(targets["cycle"], targets["president_party"], strict=True))
    inputs = features.state_inputs(states, party)
    by_state = {
        (name, office): test.walk_state(present[office], inputs, name, office)
        for name in test.STATE
        for office in ("us_senate", "us_house", "president")
    }
    state_scores = {f"{n}_{o}": test.state_scores(rows) for (n, o), rows in by_state.items()}
    results = {
        "national": {
            "scores": test.national_scores(predictions),
            "decision": test.national_decision(predictions),
            "gain_over_midterm_rule_by_election": {
                name: {int(str(k)): float(v) for k, v in column.dropna().items()}
                for name, column in test.national_gains(predictions).items()
            },
            "without_2020_information_only": test.national_scores(without_2020),
            "direction_information_only": description.direction(predictions),
            "all_elections_information_only": description.all_elections(panel),
        },
        "states": {
            "decision": test.state_decision(by_state),
            "by_election": {name: rows.to_dict("records") for name, rows in state_scores.items()},
            "midterms_and_presidential_years": {
                name: {
                    kind: test.state_summary(rows, rows["cycle"][rows["cycle"].mod(4).eq(rest)])
                    for kind, rest in (("presidential_years", 0), ("midterms", 2))
                    if rows["cycle"].mod(4).eq(rest).any()
                }
                for name, rows in state_scores.items()
            },
        },
    }
    return results, predictions, pd.concat(by_state.values(), ignore_index=True)


def _scores_of(before: dict, folder: str) -> dict:
    """What a stored run had scored, in the few numbers that the page shows beside the present run."""
    decision = before["national"]["decision"]["formulas"]
    return {
        "folder": folder,
        "run_date": before["run_date"],
        "branch_commit": before["branch_commit"],
        "result_tables": before["result_tables"],
        "average_error": {
            office: {name: m["all"]["average_error"] for name, m in methods.items()}
            for office, methods in before["national"]["scores"].items()
        },
        "conditions_met": {n: sum(row.get("conditions", {}).values()) for n, row in decision.items()},
        "states": {
            name: {
                "present": row["present"]["average_error_within"],
                "corrected": row["corrected"]["average_error_within"],
                "relative_gain_within": row["relative_gain_within"],
            }
            for name, row in before["states"]["decision"].items()
        },
        "promoted": before["national"]["decision"]["promoted"],
        "states_promoted": [k for k, row in before["states"]["decision"].items() if row["promoted"]],
    }


def runs_before(earlier: Path) -> list[dict]:
    """All stored runs up to this folder, the first one first. Each folder names the run before it."""
    before = json.loads((earlier / f"{reporting.STEM}.json").read_text())
    change = before.get("earlier_run")
    chain = runs_before(earlier.parent / change["folder"]) if change else []
    entry = _scores_of(before, earlier.name)
    entry["changed_since_the_run_before"] = change["changed_national_inputs"] if change else []
    return [*chain, entry]


def against_earlier(
    earlier: Path, national: pd.DataFrame, targets: pd.DataFrame, states: pd.DataFrame
) -> dict:
    """What the run before this one had scored, and every input that is different now."""
    before = json.loads((earlier / f"{reporting.STEM}.json").read_text())
    changed = []
    for name, now in (("inputs_national.csv", national), ("targets_national.csv", targets)):
        table = pd.read_csv(earlier / name).set_index("cycle")
        current = now.set_index("cycle")
        for column in [c for c in table if pd.api.types.is_numeric_dtype(table[c])]:
            both = pd.DataFrame({"before": table[column], "now": current[column]}).astype(float).dropna()
            for item in both[(both["before"] - both["now"]).abs() > 1e-9].itertuples():
                changed.append({"cycle": item.Index, "input": column, "before": item.before, "now": item.now})
    old_states = pd.read_csv(earlier / "inputs_states.csv")
    columns = [c for c in old_states if c not in ("data_vintage", "known_by_date")]
    pd.testing.assert_frame_equal(old_states[columns], states[columns].reset_index(drop=True))
    return {
        **_scores_of(before, earlier.name),
        "changed_national_inputs": changed,
        "state_releases_changed": False,
    }


def run(
    data: Path,
    gold: Path,
    day: str,
    reports: Path,
    *,
    number: int = 1,
    reason: str = "",
    earlier: Path | None = None,
) -> Path:
    commits = committed()
    folder = reports / (f"economics_2028_{day}" + (f"_run{number}" if number > 1 else ""))
    if folder.exists():
        raise SystemExit(f"{folder} is there already. A second run needs a number and a stated reason.")
    if number > 1 and (not reason or earlier is None):
        raise SystemExit("a later run needs --reason and --earlier")
    races = pd.read_parquet(gold / "race_results.parquet")
    clerk = pd.read_csv(CLERK)
    gaps = features.clerk_gap_points(races, clerk)
    if gaps["gap_points"].abs().max() > CLERK_LIMIT_POINTS:
        raise SystemExit("the Clerk comparison failed; the plan then uses 1976 to 2024 only")
    national, missing = national_inputs(data)
    states = state_releases(data)
    targets = features.national_target(races, clerk)
    results, predictions, by_state = evaluate(national, targets, states, present_models(gold))
    document = {
        "title": "Economic data in the 2028 forecast: held-out test",
        "run_date": day,
        "run_number": number,
        "reason_for_this_run": reason,
        "folder": folder.name,
        "earlier_run": against_earlier(earlier, national, targets, states) if earlier else None,
        "runs_before": runs_before(earlier) if earlier else [],
        "plan": PLAN,
        **commits,
        "information_date": "August 15 of each election year",
        "elections_used": [int(c) for c in targets["cycle"]],
        "elections_of_2026_used": False,
        "units": "points of vote share; coverage and shares of estimates between 0 and 1",
        "gaps": missing,
        "proof_of_the_prices": {
            str(k): int(v) for k, v in pd.read_csv(PRICES)["evidence"].value_counts().items()
        },
        "clerk_comparison_1976_1984": gaps.to_dict("records"),
        **results,
        "input_files": {
            path.name: sha256_file(path)
            for source in read.SOURCES
            for path in sorted((data / "raw" / f"source={source}").rglob("*"))
            if path.is_file()
        },
        "result_tables": {
            name: sha256_file(gold / name)
            for name in (
                "race_results.parquet",
                "house_panel.parquet",
                "senate_panel.parquet",
                "presidential_panel.parquet",
            )
        },
    }
    folder.mkdir(parents=True)
    national.to_csv(folder / "inputs_national.csv", index=False)
    states.to_csv(folder / "inputs_states.csv", index=False)
    targets.to_csv(folder / "targets_national.csv", index=False)
    predictions.to_csv(folder / "predictions_national.csv", index=False)
    by_state.to_csv(folder / "predictions_states.csv", index=False)
    (folder / "commits.json").write_text(json.dumps(commits, indent=2) + "\n")
    reporting.write(document, reports)
    return folder


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("step", choices=["inputs", "run", "page"])
    parser.add_argument("--data", type=Path, default=Path("data"), help="folder with raw/ and manifests/")
    parser.add_argument("--gold", type=Path, default=Path("data/gold"), help="folder with the panels")
    parser.add_argument("--work", type=Path, default=Path("build/economics_2028"))
    parser.add_argument("--reports", type=Path, default=Path("reports"))
    parser.add_argument("--date", help="date of the run, YYYY-MM-DD")
    parser.add_argument("--number", type=int, default=1, help="2 or 3: a later run after a corrected error")
    parser.add_argument("--reason", default="", help="why the test runs again")
    parser.add_argument("--earlier", type=Path, help="folder of the run before this one")
    args = parser.parse_args()
    if args.step == "inputs":
        write_inputs(args.data, args.work)
        return 0
    if args.step == "page":
        reporting.write_page(args.reports)
        return 0
    if not args.date:
        parser.error("run needs --date")
    more = {"number": args.number, "reason": args.reason, "earlier": args.earlier}
    print(f"wrote {run(args.data, args.gold, args.date, args.reports, **more)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
