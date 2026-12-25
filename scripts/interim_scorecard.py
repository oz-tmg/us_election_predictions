#!/usr/bin/env python
"""Interim scorecard: every frozen run, scored on the seats certified so far.

    python scripts/interim_scorecard.py --as-of 2026-11-20

Scores each run in ``reports/comparison_set_2026-11-03.json`` (the sealed registration,
both refreshes and the scenario) with the registered scorer
(``evaluation.score_preregistration.score``) on the same as-of ledger. Nothing is
selected: every assumption of every run is reported, with its denominators.

- Only seats the ledger observed as **certified** (and resolved) by ``--as-of`` are
  scored. Unofficial counts are never scored.
- The seal is verified by its own digest. The other runs are not sealed registrations:
  their files must match the SHA-256 recorded in the comparison set, or the run stops.
- Chamber error, the directional claim and the registered failure condition stay
  ``not_evaluable`` until every registered House seat has a scoreable outcome (the scorer
  enforces this). An uncontested seat has an outcome, its winner, but no vote share.
- The page is called interim until every House **and** every Senate seat is scored.
- What a reader could miss is said on the page: seats that lost their certification since an
  earlier day, seats decided in a runoff, one-party seats that nobody has looked up.
- The registered comparators (``evaluation.comparators``) are scored beside the model on the
  same seats, for the whole House and for each prior source.
- The registered plan and its failure condition bind the October runs too (post 7); the
  scenario is scored for information only.
- A scorecard is never overwritten; a later as-of date is a new file.

Writes ``reports/scorecards/scorecard_asof_<date>.json`` and ``.md``.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, "src")

from election_prediction.build_results_2026 import _state_fips_map  # noqa: E402
from election_prediction.data import results_2026  # noqa: E402
from election_prediction.data.manifest import sha256_file  # noqa: E402
from election_prediction.evaluation import comparators  # noqa: E402
from election_prediction.evaluation import score_preregistration as sp  # noqa: E402
from election_prediction.reporting import preregistration as prereg  # noqa: E402

COMPARISON_SET = Path("reports/comparison_set_2026-11-03.json")
OUT_DIR = Path("reports/scorecards")
TEXAS_POLLS = Path("reports/poll_cross_check_texas_2026-10-29/poll_average.json")
SCENARIO_ROLE = "scenario"
#: One line per state whose map was in court when the forecast was sealed: did it change?
MAPS_USED = Path("data/reference/house_maps_used_2026-11-03.csv")
SOURCE_NAMES = {
    "model": "own history",
    "model_transferred": "transferred",
    "fallback_state_lean": "state-lean fallback",
}


class FrozenRunChanged(ValueError):
    """A frozen comparison run no longer matches its recorded checksum."""


def registered_plan(frozen: dict) -> dict:
    """The evaluation plan of the sealed run. Post 7: the rules "bind both runs"."""
    sealed = next(run for run in frozen["runs"] if "predictions_sha256" in run)
    return load_run(sealed)[0]["evaluation_plan"]


def load_run(run: dict, plan: dict | None = None) -> tuple[dict, str]:
    """A registration-shaped dict for one comparison-set run, and how it was verified.

    ``plan`` is the sealed evaluation plan, attached to a run that carries none of its own.
    """
    for name, digest in run["sha256"].items():
        if sha256_file(Path(name)) != digest:
            raise FrozenRunChanged(f"{name} does not match the comparison set; refusing to score it")
    files = [Path(f) for f in run["files"]]
    if "predictions_sha256" in run:
        registration = sp.load_registration(files[0])
        sp.verify_seal(registration)
        return registration, "sealed registration: digest verified"
    seats = pd.read_csv(next(f for f in files if f.suffix == ".csv"))
    band = json.loads(next(f for f in files if f.suffix == ".json").read_text())
    predictions = {"band": band["band_results"], "seats": seats.to_dict(orient="records")}
    registration = {
        "election_date": "2026-11-03",
        "registered_on": band.get("generated_on"),
        "predictions": predictions,
        # Not a seal: the digest only satisfies the scorer's self-check. The guarantee
        # for this run is the file checksum verified above.
        "predictions_sha256": prereg._digest(predictions),
        "evaluation_plan": plan or {},
        "declared_defects": [],
    }
    return registration, "frozen run: file SHA-256 verified against the comparison set"


def void_seats(registration: dict, path: Path = MAPS_USED) -> dict[str, str]:
    """House seats whose map changed after the seal, each with its source. None did."""
    maps = pd.read_csv(path, dtype=str)
    if not maps["changed_after_seal"].isin(["yes", "no"]).all() or maps["source_url"].isna().any():
        raise ValueError(f"{path}: every state needs yes or no, and a source")
    moved = maps[maps["changed_after_seal"].eq("yes")]
    fips = _state_fips_map()
    sources = {
        f"state:{fips[s]}|": url for s, url in zip(moved["state_po"], moved["source_url"], strict=True)
    }
    seats = {s["geography_id"] for s in registration["predictions"]["seats"] if s["office"] == "us_house"}
    return {seat: url for seat in sorted(seats) for start, url in sources.items() if seat.startswith(start)}


def _seat_name(state: str, district: object) -> str:
    return state if pd.isna(district) else f"{state}-{int(district):02d}"


def _no_longer_certified(snapshots: pd.DataFrame, ledger: pd.DataFrame, as_of: str) -> list[str]:
    """Seats that an earlier day held as certified and settled, and this day does not.

    A seat that was open on every day its state was certified was never counted.
    """
    held = snapshots[pd.to_datetime(snapshots["observed_on"]) <= pd.Timestamp(as_of)]
    settled = held.get("outcome_resolved", pd.Series(True, index=held.index)).fillna(True)
    held = held[
        results_2026._boolean(held["certified"], "certified")
        & results_2026._boolean(settled, "outcome_resolved")
    ]
    before = {_seat_name(s, d) for s, d in zip(held["state_po"], held["district_num"], strict=True)}
    now = ledger[ledger["certified_on"].isna()]
    return sorted(
        before & {_seat_name(s, d) for s, d in zip(now["state_po"], now["district_num"], strict=True)}
    )


def actual_frame(ledger_dir: Path | None, as_of: str) -> tuple[pd.DataFrame, dict]:
    snapshots = results_2026.read_snapshots(ledger_dir)
    if not len(snapshots):
        raise SystemExit("no snapshots in the ledger; nothing to score")
    ledger = results_2026.certification_ledger(snapshots, as_of=as_of)
    frame = results_2026.mark_uncontested(results_2026.to_actual(ledger, state_fips=_state_fips_map()))
    certified = pd.to_datetime(frame["certified_on"], errors="coerce")
    certified_by_then = certified.notna() & (certified <= pd.Timestamp(as_of))
    # The scorer's own rule: a share, or an uncontested seat whose winner is known.
    outcome = frame["actual_dem_share"].notna() | (frame["uncontested"] & frame["actual_dem_win"].notna())
    scoreable = certified_by_then & outcome
    rounds = ledger.get("election_round", pd.Series("", index=ledger.index)).astype(str).str.lower()
    in_runoff = ledger[rounds.eq("runoff") & ledger["certified_on"].notna()]
    observed = pd.to_datetime(snapshots["observed_on"]) <= pd.Timestamp(as_of)
    coverage = {
        "seats_observed": int(len(frame)),
        "seats_certified_by_as_of": int(scoreable.sum()),
        "certified_without_a_scoreable_outcome": sorted(
            frame.loc[certified_by_then & ~outcome, "geography_id"]
        ),
        "seats_no_longer_certified": _no_longer_certified(snapshots, ledger, as_of),
        "open_seats_of_certified_states": sorted(
            _seat_name(r.state_po, r.district_num)
            for r in ledger[ledger["certified"] & ~ledger["outcome_resolved"]].itertuples()
        ),
        "seats_decided_in_a_runoff": sorted(
            _seat_name(s, d) for s, d in zip(in_runoff["state_po"], in_runoff["district_num"], strict=True)
        ),
        "states_observed": sorted(frame["state_po"].unique()),
        "states_with_certified_seats": sorted(frame.loc[scoreable, "state_po"].unique()),
        "one_party_seats_to_review": sorted(frame.loc[frame["one_party_unreviewed"], "geography_id"]),
        "snapshots_used": sorted(snapshots.loc[observed, "observed_on"].astype(str).unique().tolist()),
    }
    return frame, coverage


def texas_poll_cross_check(actual: pd.DataFrame, as_of: str, path: Path = TEXAS_POLLS) -> dict:
    """The frozen Texas Senate poll average against the certified result, for information only.

    The comparison set lists it under ``also_reported``. The same file's governor average is
    not scored: the results ledger holds House and Senate seats only.
    """
    averages = comparators.texas_senate_polls(path)
    row = actual[actual["geography_id"].eq("state:48") & actual["office"].eq("us_senate")]
    certified = pd.to_datetime(row["certified_on"], errors="coerce")
    known = bool(len(row)) and bool((certified <= pd.Timestamp(as_of)).all())
    share = float(row["actual_dem_share"].iloc[0]) if known else None
    return {
        "role": "poll average, for information only; not a forecast of this project",
        "status": "scored" if known else "not certified yet",
        "poll_mean_dem_share": averages,
        "actual_dem_share": share,
        "absolute_error": {k: abs(v - share) for k, v in averages.items()} if share is not None else None,
    }


def build(*, as_of: str, ledger_dir: Path | None, comparison_set: Path = COMPARISON_SET) -> dict:
    frozen = json.loads(comparison_set.read_text())
    actual, coverage = actual_frame(ledger_dir, as_of)
    plan = registered_plan(frozen)
    loaded = {run["run_id"]: load_run(run, plan) for run in frozen["runs"]}
    senate = {
        run_id: {
            s["geography_id"] for s in registration["predictions"]["seats"] if s["office"] == "us_senate"
        }
        for run_id, (registration, _) in loaded.items()
    }
    postal = {f"state:{fips}": state for state, fips in _state_fips_map().items()}
    runs: dict[str, dict] = {}
    void: dict[str, str] = {}
    for run in frozen["runs"]:
        registration, verified = loaded[run["run_id"]]
        void |= void_seats(registration)
        result = sp.score(
            sp.ScoringInputs(
                registration,
                actual,
                as_of,
                void_geographies=void_seats(registration),
                comparators=comparators.load(run["run_id"]),
            )
        )
        runs[run["run_id"]] = {
            "role": run["role"],
            "verified": verified,
            "information_only": run["role"].startswith(SCENARIO_ROLE),
            "senate_races_only_in_other_runs": sorted(
                postal[s] for s in set().union(*senate.values()) - senate[run["run_id"]]
            ),
            **result,
        }
    house_complete = all(run["chamber"].get("complete") for run in runs.values())
    complete = house_complete and all(run["senate_chamber"].get("complete") for run in runs.values())
    return {
        "as_of": as_of,
        "interim": not complete,
        "what_this_is": (
            "Every registered seat of both chambers has a certified outcome, so the chamber measures "
            "and the registered failure condition are evaluated. Scores use certified results only."
            if complete
            else "Every registered House seat has a certified outcome, so the House measures and the "
            "registered failure condition are evaluated. The Senate is not complete: its figures cover "
            "the certified races only. Scores use certified results only."
            if house_complete
            else "Scores on seats certified by the as-of date only. Not a verdict on any run: the "
            "certified subset is not a random sample of seats, and chamber-level error and the "
            "registered failure condition are not evaluable until every House seat is scoreable."
        ),
        "void_geographies": void or f"none: no map changed after the seal (sources in {MAPS_USED})",
        "coverage": coverage,
        "scoring_rule": frozen["scoring"],
        "comparator_files": comparators.verify(comparators.DIRECTORY)["files"],
        "texas_poll_cross_check": texas_poll_cross_check(actual, as_of),
        "runs": runs,
    }


def _f(value: float | None, digits: int = 4) -> str:
    return "-" if value is None else f"{value:.{digits}f}"


def _table(head: list[str], rows: list[list[str]], text_columns: int = 1) -> list[str]:
    rule = "|" + "---|" * text_columns + "---:|" * (len(head) - text_columns)
    lines = [f"| {' | '.join(cells)} |" for cells in (head, *rows)]
    return [lines[0], rule, *lines[1:], ""]


METRIC_HEAD = ["Winners", "Shares", "MAE", "Brier", "Log score", "ECE", "90% cov.", "95% cov.", "Called"]
SHARE_HEAD = ["Shares", "MAE", "90% cov.", "95% cov."]


def _metric_cells(m: dict) -> list[str]:
    if not m.get("n"):
        return ["0"] + ["-"] * (len(METRIC_HEAD) - 1)
    return [
        str(m["n"]),
        str(m["n_vote_share"]),
        _f(m["mae_vote_share"]),
        _f(m["brier"]),
        _f(m["log_score"]),
        _f(m["ece"]),
        _f(m["coverage_90"], 3),
        _f(m["coverage_95"], 3),
        _f(m["winner_accuracy"], 3),
    ]


def _share_cells(m: dict) -> list[str]:
    return [str(m["n_vote_share"]), _f(m["mae_vote_share"]), _f(m["coverage_90"], 3), _f(m["coverage_95"], 3)]


def _both_parties_rows(assumption: str, entry: dict) -> list[list[str]]:
    """Each group of the tables above, without the races that had only one large party."""
    groups = [("House, all", entry["by_office"].get("us_house", {})), *_seat_groups(entry, "house")]
    groups.append(("Senate", entry["by_office"].get("us_senate", {})))
    rows = []
    for name, m in groups:
        if not m.get("n"):
            continue
        both, votes = m["both_large_parties"], m["votes_for_both_large_parties"]
        rows.append([assumption, name, *_share_cells(both)])
        if name == "House, all" and votes["n_vote_share"] != both["n_vote_share"]:
            rows.append([assumption, "House, all, by votes", *_share_cells(votes)])
    return rows


def _comparator_rows(results: dict) -> list[list[str]]:
    rows = []
    for assumption, entry in results.items():
        groups = {"all House seats": entry["comparators"]}
        groups |= dict(_seat_groups(entry, "comparators"))
        for name, c in groups.items():
            if not c:
                continue
            naive, lean = c["naive_persistence"], c["state_lean_all_seats"]
            rows.append(
                [
                    assumption,
                    name,
                    str(naive["n"]),
                    _f(naive["model_mae_same_seats"]),
                    _f(naive["mae"]),
                    str(lean["n"]),
                    _f(lean["model_mae_same_seats"]),
                    _f(lean["mae"]),
                    str(lean.get("n_winner", 0)),
                    _f(lean.get("model_brier_same_seats")),
                    _f(lean.get("brier")),
                ]
            )
    return rows


def _by_source(entry: dict, key: str) -> list[tuple[str, dict]]:
    """The prior sources of one entry, best informed first."""
    order = [*SOURCE_NAMES]
    items = entry.get(key, {}).items()
    return sorted(items, key=lambda kv: order.index(kv[0]) if kv[0] in order else len(order))


def _seat_groups(entry: dict, prefix: str) -> list[tuple[str, dict]]:
    """The seat groups to print: by prior source, and the two parts of the sealed fallback.

    Post 7 promised Texas's 38 seats apart from the other 135 for both runs. The October runs
    have them as a source of their own; the sealed run projected all 173 the same way.
    """
    groups = [(SOURCE_NAMES.get(k, k), v) for k, v in _by_source(entry, f"{prefix}_by_source")]
    published = entry.get(f"{prefix}_by_published_group", {})
    transferred = "model_transferred" in entry.get(f"{prefix}_by_source", {})
    if "texas_redrawn" in published and not transferred:
        groups.append(("- of which Texas", published["texas_redrawn"]))
        if "other_redrawn" in published:
            groups.append(("- of which other states", published["other_redrawn"]))
    return groups


def _run_section(run_id: str, run: dict) -> list[str]:
    lines = [f"## {run_id}", "", f"{run['role']}. {run['verified']}.", ""]
    results = run["results"]
    if not results:
        return [*lines, "No certified seats to score yet.", ""]
    head = ["Assumption", "Seats", *METRIC_HEAD]
    offices = {"us_house": "House, all", "us_senate": "Senate"}
    rows = [
        [a, label, *_metric_cells(entry["by_office"][office])]
        for office, label in offices.items()
        for a, entry in results.items()
        if office in entry["by_office"]
    ]
    lines += [*_table(head, rows, 2), "House seats by what the forecast knew about them:", ""]
    rows = [
        [a, group, *_metric_cells(m)]
        for a, entry in results.items()
        for group, m in _seat_groups(entry, "house")
    ]
    lines += [*_table(head, rows, 2)]
    lines += [
        "House seats by how races without a real opponent are treated. The first row of each "
        "assumption repeats the table above; the share error never uses an uncontested seat.",
        "",
    ]
    rows = [
        [a, f"uncontested {key}", *_metric_cells(entry["uncontested"][key])]
        for a, entry in results.items()
        if entry["uncontested"]["included"]["n"]
        for key in ("included", "alone", "excluded")
    ]
    lines += [*_table(head, rows, 2)]
    lines += [
        "The share figures again, without every race that had only one large party on the ballot. The "
        "backtest behind the reference 0.0787 kept such races. A write-in candidate does not count as "
        'an opponent here; a row "by votes" appears where counting them changes the seats.',
        "",
    ]
    rows = [row for a, entry in results.items() for row in _both_parties_rows(a, entry)]
    lines += _table(["Assumption", "Seats", *SHARE_HEAD], rows, 2)
    lines += [
        "The comparators named in the registration, each beside the model on the same House seats. "
        "The first repeats a seat's own 2024 share and leaves out the seats without an opponent in "
        "2024, whose share would be 100-0; the second uses only the state's lean. The in-sample "
        f"reference, {sp.BACKTEST_HOUSE_MAE:.4f}, comes from seats with an earlier result on the same "
        'lines, so it belongs beside "own history".',
        "",
    ]
    comparator_head = ["Assumption", "Seats", "Shares", "Model MAE", "Own 2024 share MAE"]
    comparator_head += ["Shares", "Model MAE", "State lean MAE", "Winners", "Model Brier", "State lean Brier"]
    lines += _table(comparator_head, _comparator_rows(results), 2)
    literal = [
        [a, str(c["n"]), _f(c["model_mae_same_seats"]), _f(c["mae"])]
        for a, entry in results.items()
        if entry["comparators"]
        for c in [entry["comparators"]["naive_persistence"]["repeating_unopposed_2024_shares_too"]]
    ]
    if literal:
        lines += [
            'The registration says "each seat". Read to the letter, with the unopposed 2024 seats '
            "repeated as 100-0, all House seats:",
            "",
            *_table(["Assumption", "Shares", "Model MAE", "Own 2024 share MAE"], literal),
        ]
    chamber, claim, failure = run["chamber"], run["directional_claim"], run["failure_condition"]
    senate = run["senate_chamber"]
    scored, registered = chamber.get("scored_seats", 0), chamber.get("registered_house_seats", 435)
    lines += [f"House seats with a certified winner: {scored} of {registered}.", ""]
    others = run["senate_races_only_in_other_runs"]
    lines += [
        f"Senate seats with a certified winner: {senate.get('scored_seats', 0)} of "
        f"{senate.get('registered_senate_seats', 0)}."
        + (
            f" This run made no forecast for the special elections in {' and '.join(others)}."
            if others
            else ""
        )
        + ("" if senate.get("complete") else " The Senate seat error waits for all of them."),
        "",
    ]
    if chamber.get("complete"):
        rows = [
            [a, str(v["predicted_mean_seats"]), str(chamber["realised_dem_seats_among_scored"])]
            + [_f(v["absolute_error"], 1), "yes" if v["inside_90_interval"] else "no"]
            for a, v in chamber.items()
            if isinstance(v, dict)
        ]
        lines += _table(["Assumption", "Mean seats", "Won", "Error", "Inside 90% range"], rows)
    if senate.get("complete"):
        rows = [
            [a, str(v["predicted_mean_wins"]), str(senate["realised_dem_wins_among_scored"])]
            + [_f(v["absolute_error"], 1)]
            for a, v in senate["by_assumption"].items()
        ]
        lines += _table(["Assumption", "Mean Senate wins", "Won", "Error"], rows)
    held = {True: " It held.", False: " It did not hold."}.get(claim["held"], "")
    triggered = {True: " It was met: the forecast failed.", False: " It was not met."}
    lines += [
        f"Directional claim (House favoured Democratic at every assumption): `{claim['status']}`.{held}",
        "",
        f"Chamber-level failure condition: `{failure['status']}`.{triggered.get(failure['triggered'], '')}",
        "",
    ]
    if run.get("information_only"):
        lines += ["A scenario, scored for information only: nothing here counts for or against it.", ""]
    return lines


def to_markdown(card: dict) -> str:
    cov = card["coverage"]
    lines = [
        f"# {'Interim scorecard' if card['interim'] else 'Scorecard'}, as of {card['as_of']}",
        "",
        card["what_this_is"],
        "",
        f"Seats observed: {cov['seats_observed']} in {len(cov['states_observed'])} states. "
        f"**Certified and scoreable: {cov['seats_certified_by_as_of']}** "
        f"({', '.join(cov['states_with_certified_seats']) or 'none'}). "
        f"Ledger snapshots used: {len(cov['snapshots_used'])}.",
        "",
        "Every assumption is shown and none is preferred. MAE is the mean error of the two-party "
        "Democratic share; Brier, log score and ECE (calibration over ten bins) judge the win "
        "probability; lower is better for all four. The coverage columns should be near 0.90 and 0.95. "
        '"Called" is the part of the winners called right; it is not a registered measure. The '
        "calibration curves and the other figures of the comparators are in the JSON file beside this page.",
        "",
    ]
    if cov.get("seats_no_longer_certified"):
        lines += [
            "**No longer certified:** an earlier day counted these seats and this page does not: "
            f"{', '.join(cov['seats_no_longer_certified'])}.",
            "",
        ]
    if cov.get("open_seats_of_certified_states"):
        lines += [
            "**Not counted:** the state is certified, but the outcome of the seat is open: "
            f"{', '.join(cov['open_seats_of_certified_states'])}.",
            "",
        ]
    if cov.get("seats_decided_in_a_runoff"):
        lines += [f"Scored on the votes of the runoff: {', '.join(cov['seats_decided_in_a_runoff'])}.", ""]
    if cov.get("one_party_seats_to_review"):
        lines += [
            "**To review:** the votes and the list of one-party seats "
            f"(`{results_2026.UNCONTESTED_REVIEW}`) do not agree: "
            f"{', '.join(cov['one_party_seats_to_review'])}. Either one large party has almost no votes "
            "and nobody has looked at the ballot (scored as contested until then; without any votes, "
            "not scored), or the list calls a seat uncontested that has votes for both.",
            "",
        ]
    for run_id, run in card["runs"].items():
        lines += _run_section(run_id, run)
    polls = card["texas_poll_cross_check"]
    lines += [
        "## Texas Senate polls",
        "",
        f"For information only. Status: {polls['status']}."
        + (
            f" Certified share {polls['actual_dem_share']:.4f}; error of the poll averages: "
            + ", ".join(f"{k} {v:.4f}" for k, v in polls["absolute_error"].items())
            + "."
            if polls["absolute_error"]
            else ""
        ),
    ]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--as-of", required=True, help="UTC date; only certifications observed by then count")
    ap.add_argument("--ledger-dir", type=Path, default=None, help="default: the production ledger")
    ap.add_argument("--out-dir", type=Path, default=OUT_DIR)
    args = ap.parse_args(argv)
    card = build(as_of=args.as_of, ledger_dir=args.ledger_dir)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    base = args.out_dir / f"scorecard_asof_{args.as_of}"
    for suffix, text in (
        (".json", json.dumps(card, indent=2, default=str) + "\n"),
        (".md", to_markdown(card)),
    ):
        with base.with_suffix(suffix).open("x") as handle:  # never overwrite a scorecard
            handle.write(text)
    print(to_markdown(card).split("##")[0])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
