"""``ep-export-dashboard``: turn committed build artefacts into dashboard run bundles.

Each subcommand reads artefacts that an existing build already wrote and re-shapes them;
nothing here fits, simulates or re-derives a number. In particular seat distributions and
chamber-control probabilities are copied from the correlated simulation's own output, never
recomputed from per-seat probabilities (that would treat seats as independent — CLAUDE.md
§2.6).

    ep-export-dashboard refresh reports/refresh_2026-10-22
    ep-export-dashboard preregistration reports/preregistration_2026-11-03.json
    ep-export-dashboard backtest reports/p1_results.json --as-of 2026-09-01
    ep-export-dashboard history data/gold/race_results.parquet
    ep-export-dashboard scenario reports/scenario_south_texas_2026-10-29
    ep-export-dashboard polls reports/poll_cross_check_texas_2026-10-29
    ep-export-dashboard context reports/texas_context_2026-10-29
    ep-export-dashboard results "data/raw/source=state_canvass/dataset=us_house_2026" --as-of 2026-11-14

The results bundle counts its seats from a seat list (``--universe``, by default the frozen
final refresh that the daily capture checks every state against); no seat total is typed here.

Bundles are written to ``data/gold/dashboard_bundles/<tier>/<run_id>/`` (git-ignored with
the rest of gold) and are immutable: re-exporting an existing run raises unless
``--replace`` is given. Upload with ``gcloud storage rsync`` (docs/deployment-plan.md).
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import pandas as pd

from election_prediction.dashboard.bundle import (
    MANIFEST_NAME,
    PUBLISHED_REFRESHES,
    TABLE_COLUMNS,
    BundleError,
    RunKind,
    RunManifest,
    Tier,
)

DEFAULT_OUT = Path("data/gold/dashboard_bundles")

#: The seat list the 2026 results ledger is captured against: the final pre-election refresh,
#: frozen on 2026-10-29. ``scripts/capture_daily.py`` refuses a state whose contests differ
#: from this file, so it is the denominator of "seats observed". The registration sealed on
#: 2026-09-30 is a shorter list (it has no row for the Florida or Ohio special Senate
#: election), which is why the total is counted from this file and never typed.
DEFAULT_UNIVERSE = Path("reports/refresh_2026-10-29/projection_seats.csv")

#: What a seat looks like in a seat list. Any other row would be counted as a seat.
SEAT_IDS = {"us_house": r"state:\d{2}\|district:cong_\d{2}", "us_senate": r"state:\d{2}"}

# Columns a source may lack; every other declared column is required.
OPTIONAL_COLUMNS = {"seats": {"incumbent_party", "litigation_risk", "boundary_confidence"}}

CORRELATION_CAVEAT = (
    "The national/regional/state error split is asserted, not estimated; the seat range is "
    "sensitive to it (PROJECT_CONTEXT.md §16)."
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _source_key(path: Path) -> str:
    """Repo-relative where possible, so a manifest never records a home-directory path."""
    try:
        return str(path.resolve().relative_to(Path.cwd().resolve()))
    except ValueError:
        return path.name


def _sources(*paths: Path) -> dict[str, str]:
    return {_source_key(p): sha256_file(p) for p in paths if p.exists()}


def _git_commit(path: Path) -> str | None:
    try:
        out = subprocess.run(
            ["git", "-C", str(path if path.is_dir() else path.parent), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    return out.stdout.strip() or None


def _select_columns(name: str, df: pd.DataFrame) -> pd.DataFrame:
    declared = TABLE_COLUMNS[name]
    optional = OPTIONAL_COLUMNS.get(name, set())
    missing = [c for c in declared if c not in df.columns and c not in optional]
    if missing:
        raise BundleError(f"table {name!r} is missing required columns {missing}")
    out = df.reindex(columns=list(declared))
    return out.reset_index(drop=True)


def write_bundle(
    out_root: Path,
    manifest: RunManifest,
    tables: Mapping[str, pd.DataFrame] | None = None,
    documents: Mapping[str, Any] | None = None,
    *,
    replace: bool = False,
) -> Path:
    """Write one bundle atomically. Only the declared columns of each table are kept."""
    tables = dict(tables or {})
    documents = dict(documents or {})
    if set(tables) != set(manifest.tables):
        raise BundleError(f"tables {sorted(tables)} != manifest {sorted(manifest.tables)}")
    if set(documents) != set(manifest.documents):
        raise BundleError(f"documents {sorted(documents)} != manifest {sorted(manifest.documents)}")

    target = out_root / manifest.tier.value / manifest.run_id
    if target.exists() and not replace:
        raise BundleError(f"{target} exists; bundles are immutable (pass --replace to rebuild)")
    target.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=f".{manifest.run_id}-", dir=target.parent))
    try:
        for name, df in tables.items():
            _select_columns(name, df).to_parquet(staging / f"{name}.parquet", index=False)
        for name, doc in documents.items():
            (staging / f"{name}.json").write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n")
        (staging / MANIFEST_NAME).write_text(manifest.to_json())
        if target.exists():
            shutil.rmtree(target)
        staging.rename(target)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    return target


# --- projections ------------------------------------------------------------------------


def _band_document(
    band_results: Sequence[Mapping[str, Any]],
    conclusions: Sequence[str],
    national_environment: Mapping[str, Any],
    **extra: Any,
) -> dict[str, Any]:
    if not band_results:
        raise BundleError("a projection bundle needs at least one band assumption")
    ne_keys = ("estimator", "status", "identified", "band", "assumptions", "caveats", "provenance")
    return {
        "band_results": list(band_results),
        "conclusions": list(conclusions),
        "national_environment": {k: national_environment.get(k) for k in ne_keys},
        **extra,
    }


def _coverage_sentence(house_coverage: Mapping[str, Any] | None) -> str:
    by_source = (house_coverage or {}).get("seats_by_source") or {}
    if not by_source:
        return ""
    parts = [
        f"{by_source.get('model', 0)} on unchanged boundaries",
        f"{by_source.get('model_transferred', 0)} with a transferred prior",
        f"{by_source.get('fallback_state_lean', 0)} on a state-lean fallback (least informed)",
    ]
    return " House seats: " + ", ".join(parts) + "."


def export_refresh(
    refresh_dir: Path,
    out_root: Path = DEFAULT_OUT,
    *,
    kind: RunKind = RunKind.REFRESH,
    run_id: str | None = None,
    replace: bool = False,
) -> Path:
    """A dated refresh, or (``kind=scenario``) a scenario run written in the same layout.

    A scenario directory carries ``scenario_summary.json`` and its projection payload names
    the scenario; both are required for ``kind=scenario`` and the scenario's own
    description becomes a bundle document, so the assumption travels with the numbers.
    """
    name = run_id or refresh_dir.name
    if name != refresh_dir.name and {name, refresh_dir.name} & set(PUBLISHED_REFRESHES):
        # The "published" status line goes by the run's name, so that name cannot be lent.
        raise BundleError(
            f"{refresh_dir}: cannot be exported as {name!r}; a published run keeps its own name"
        )
    seats_path = refresh_dir / "projection_seats.csv"
    band_paths = sorted(refresh_dir.glob("national_environment_*.json"))
    if len(band_paths) != 1:
        raise BundleError(f"{refresh_dir}: expected one national_environment_*.json, got {band_paths}")
    band_path = band_paths[0]
    summary_name = "scenario_summary.json" if kind is RunKind.SCENARIO else "refresh_summary.json"
    summary_path = refresh_dir / summary_name

    ne = json.loads(band_path.read_text())
    summary = json.loads(summary_path.read_text()) if summary_path.exists() else {}
    scenario = ne.get("scenario")
    if kind is RunKind.SCENARIO and not (scenario and summary):
        raise BundleError(f"{refresh_dir}: a scenario bundle needs the payload's scenario and {summary_name}")
    if kind is not RunKind.SCENARIO and scenario:
        raise BundleError(f"{refresh_dir}: this run describes a scenario; export it with --kind scenario")
    as_of = summary.get("as_of") or ne["generated_on"]
    shares_path = refresh_dir / "district_region_shares.csv"
    gate_path = refresh_dir / "senate_specification_gate.json"
    sources = _sources(seats_path, band_path, summary_path, shares_path, gate_path)

    doc = _band_document(
        ne["band_results"],
        ne.get("conclusions", []),
        ne["national_environment"],
        correlation_parameters=ne.get("correlation_parameters"),
        house_coverage=ne.get("house_coverage"),
        senate_coverage=ne.get("senate_coverage"),
        senate_specification=ne.get("senate_specification"),
        senate_specification_gate=json.loads(gate_path.read_text()) if gate_path.exists() else None,
    )
    caveats = (*ne["national_environment"].get("caveats", []), CORRELATION_CAVEAT)
    tables: dict[str, pd.DataFrame] = {"seats": pd.read_csv(seats_path)}
    documents: dict[str, Any] = {"band": doc}
    if kind is RunKind.SCENARIO:
        assert scenario is not None
        title = f"Scenario: {scenario.get('name', 'unnamed').replace('_', ' ')} (as of {as_of})"
        summary_text = f"{scenario['assumption']} " + " ".join(doc["conclusions"])
        caveats = (scenario.get("not_measured", ""), *caveats)
        documents["scenario"] = scenario
        if shares_path.exists():
            tables["region_shares"] = pd.read_csv(shares_path)
    else:
        title = f"Refresh as of {as_of}"
        summary_text = " ".join(doc["conclusions"]) + _coverage_sentence(ne.get("house_coverage"))
    manifest = RunManifest(
        run_id=name,
        kind=kind,
        tier=Tier.VAULT,
        title=title,
        as_of=as_of,
        summary=summary_text,
        tables=tuple(tables),
        documents=tuple(documents),
        offices=("us_house", "us_senate"),
        caveats=tuple(c for c in caveats if c),
        sources=sources,
        source_git_commit=summary.get("git_commit"),
        exporter_git_commit=_git_commit(Path.cwd()),
        exported_on=dt.date.today().isoformat(),
    )
    return write_bundle(out_root, manifest, tables, documents, replace=replace)


def export_poll_cross_check(check_dir: Path, out_root: Path = DEFAULT_OUT, *, replace: bool = False) -> Path:
    """Hand-compiled polls and their average, exported as a cross-check (never blended)."""
    payload_path = check_dir / "poll_average.json"
    polls_path = check_dir / "polls.csv"
    payload = json.loads(payload_path.read_text())
    if "not blended" not in payload.get("status", ""):
        raise BundleError(f"{check_dir}: a poll cross-check must declare that it is not blended")
    polls = pd.read_csv(polls_path)
    offices = tuple(sorted(polls["office"].unique()))
    manifest = RunManifest(
        run_id=check_dir.name,
        kind=RunKind.CROSS_CHECK,
        tier=Tier.VAULT,
        title=f"Texas poll cross-check as of {payload['as_of']}",
        as_of=payload["as_of"],
        summary=(
            f"{len(polls)} toplines from {polls['pollster'].nunique()} pollsters, each read on the "
            "pollster's own release and cited, averaged with time decay and sample-size weights. "
            "Shown beside the fundamentals band, never blended into it."
        ),
        tables=("polls",),
        documents=("poll_average",),
        offices=offices,
        caveats=(
            "No pollster house effects are estimated or applied.",
            "The average's interval covers sampling and between-poll spread plus a 2.5-point floor; "
            "it does not include historical state polling error.",
            f"Excluded from the average: {', '.join(payload['excluded_from_average']) or 'none'}.",
        ),
        sources=_sources(payload_path, polls_path),
        source_git_commit=payload.get("git_commit"),
        exporter_git_commit=_git_commit(Path.cwd()),
        exported_on=dt.date.today().isoformat(),
    )
    return write_bundle(out_root, manifest, {"polls": polls}, {"poll_average": payload}, replace=replace)


def export_texas_context(context_dir: Path, out_root: Path = DEFAULT_OUT, *, replace: bool = False) -> Path:
    """Certified regional history (vault per the owner's instruction, though Tier 0)."""
    history_path = context_dir / "region_history.csv"
    meta_path = context_dir / "context.json"
    meta = json.loads(meta_path.read_text())
    history = pd.read_csv(history_path)
    manifest = RunManifest(
        run_id=context_dir.name,
        kind=RunKind.HISTORICAL,
        tier=Tier.VAULT,
        title=f"Texas regional history (as of {meta['as_of']})",
        as_of=meta["as_of"],
        summary=(
            "Two-party Democratic share for governor (2018, 2022) and president (2020, 2024) by "
            "named county group, from certified returns."
        ),
        tables=("region_history",),
        documents=("context",),
        offices=tuple(sorted(history["office"].unique())),
        caveats=(meta["caveat"],),
        sources=_sources(history_path, meta_path),
        exporter_git_commit=_git_commit(Path.cwd()),
        exported_on=dt.date.today().isoformat(),
    )
    return write_bundle(out_root, manifest, {"region_history": history}, {"context": meta}, replace=replace)


def export_preregistration(
    prereg_json: Path,
    out_root: Path = DEFAULT_OUT,
    *,
    seats_csv: Path | None = None,
    replace: bool = False,
) -> Path:
    seats_path = seats_csv or prereg_json.with_name(prereg_json.stem + "_seats.csv")
    reg = json.loads(prereg_json.read_text())
    doc = _band_document(
        reg["predictions"]["band"],
        reg.get("conclusions", []),
        reg["national_environment"],
        house_coverage=(reg.get("coverage") or {}).get("house"),
        seal={
            "status": reg.get("status"),
            "what_this_is": reg.get("what_this_is"),
            "registered_on": reg.get("registered_on"),
            "election_date": reg.get("election_date"),
            "evaluation_plan": reg.get("evaluation_plan"),
            "predictions_sha256": reg.get("predictions_sha256"),
            "data_snapshots": reg.get("data_snapshots"),
        },
    )
    manifest = RunManifest(
        run_id=prereg_json.stem,
        kind=RunKind.PREREGISTRATION,
        tier=Tier.VAULT,
        title=f"Pre-registered prediction, sealed {reg['registered_on']}",
        as_of=reg["registered_on"],
        summary=" ".join(doc["conclusions"]) + _coverage_sentence(doc["house_coverage"]),
        tables=("seats",),
        documents=("band",),
        offices=("us_house", "us_senate"),
        caveats=(*reg.get("declared_defects", []), CORRELATION_CAVEAT),
        sources=_sources(prereg_json, seats_path),
        source_git_commit=reg.get("git_commit_at_registration"),
        exporter_git_commit=_git_commit(Path.cwd()),
        exported_on=dt.date.today().isoformat(),
    )
    seats = pd.read_csv(seats_path)
    return write_bundle(out_root, manifest, {"seats": seats}, {"band": doc}, replace=replace)


# --- 2026 results ledger ----------------------------------------------------------------


def seat_universe(seats_csv: Path) -> pd.DataFrame:
    """One row per contest in a seat list.

    A projection file repeats every seat once per assumption, so its row count is not a
    seat count: a seat is a distinct ``(office, geography_id)`` pair. A row that is not a
    House or Senate seat (blank, another office, an id written another way) is refused, since
    it would raise the total.
    """
    if not seats_csv.is_file():
        raise BundleError(f"{seats_csv}: seat list not found")
    seats = pd.read_csv(seats_csv)
    missing = [c for c in ("office", "geography_id") if c not in seats.columns]
    if missing:
        raise BundleError(f"{seats_csv}: seat list is missing columns {missing}")
    if seats.empty:
        raise BundleError(f"{seats_csv}: seat list is empty")
    ids = seats["geography_id"].astype("string")
    is_seat = pd.Series(False, index=seats.index)
    for office, pattern in SEAT_IDS.items():
        is_seat |= seats["office"].eq(office) & ids.str.fullmatch(pattern).fillna(False).astype(bool)
    if not is_seat.all():
        first = seats.loc[~is_seat, ["office", "geography_id"]].iloc[0].tolist()
        raise BundleError(
            f"{seats_csv}: {int((~is_seat).sum())} row(s) are not a House or Senate seat (first: {first})"
        )
    return seats[["office", "geography_id"]].drop_duplicates().reset_index(drop=True)


def export_results(
    ledger_dir: Path,
    out_root: Path = DEFAULT_OUT,
    *,
    as_of: str,
    universe: Path = DEFAULT_UNIVERSE,
    replace: bool = False,
) -> Path:
    """The 2026 results ledger as of one UTC date, for display beside the frozen runs.

    Status comes only from the ledger: a seat is ``certified`` if a snapshot observed it
    certified with a resolved outcome by ``as_of``; otherwise it is ``unofficial``. A
    seat with an unresolved outcome (a first round headed to a runoff, or a seat under
    recount) carries no winner. Nothing here scores anything.

    The number of seats the ledger is measured against is counted from ``universe``, and
    an observed seat that is not in that list is refused, so "observed of total" is always
    a share of one seat list.
    """
    from election_prediction.build_results_2026 import _state_fips_map
    from election_prediction.data import results_2026

    snapshots = results_2026.read_snapshots(ledger_dir)
    ledger = results_2026.certification_ledger(snapshots, as_of=as_of)
    if not len(ledger):
        raise BundleError(f"{ledger_dir}: no observation on or before {as_of}")
    actual = results_2026.to_actual(ledger, state_fips=_state_fips_map())
    frame = ledger.reset_index(drop=True)
    frame["geography_id"] = actual["geography_id"].to_numpy()
    frame["two_party_dem_share"] = actual["actual_dem_share"].to_numpy()
    certified = pd.to_datetime(frame["certified_on"], errors="coerce").notna()
    frame["status"] = certified.map({True: "certified", False: "unofficial"})
    resolved = frame["outcome_resolved"].astype(bool)
    frame["winner_party"] = frame.get("winner_party", pd.Series("", index=frame.index)).where(resolved, "")
    for column in ("election_round",):
        if column not in frame:
            frame[column] = "general"
    frame["certified_on"] = frame["certified_on"].astype("string")
    frame["observed_on"] = frame["observed_on"].astype("string")

    listed = seat_universe(universe)
    known = set(zip(listed["office"], listed["geography_id"], strict=True))
    outside = sorted(set(zip(frame["office"], frame["geography_id"], strict=True)) - known)
    if outside:
        raise BundleError(
            f"{ledger_dir}: {len(outside)} observed seat(s) are not in the seat list {universe} "
            f"(first: {outside[0]}); the observed count would not be a share of that list"
        )

    seats_by_state = frame.groupby("state_po").size()
    snapshot_dates = sorted(snapshots["observed_on"].astype(str).unique().tolist())
    coverage: dict[str, Any] = {
        "as_of": as_of,
        "seats_observed": int(len(frame)),
        "seats_in_universe": int(len(listed)),
        "universe_source": _source_key(universe),
        "seats_certified": int(certified.sum()),
        "seats_unresolved": int((~resolved).sum()),
        "states_observed": {k: int(v) for k, v in seats_by_state.items()},
        "states_with_certified_seats": sorted(frame.loc[certified, "state_po"].unique()),
        "snapshots": [d for d in snapshot_dates if d <= as_of],
        "latest_observation": str(frame["observed_on"].max()),
    }
    manifest = RunManifest(
        run_id=f"results_2026_asof_{as_of}",
        kind=RunKind.RESULTS,
        tier=Tier.VAULT,
        title=f"2026 results as observed through {as_of}",
        as_of=as_of,
        summary=(
            f"{coverage['seats_observed']} of {coverage['seats_in_universe']} House and Senate "
            f"seats observed in {len(seats_by_state)} states; {coverage['seats_certified']} "
            "certified, the rest unofficial. Shares are two-party Democratic vote share."
        ),
        tables=("results_2026",),
        documents=("coverage",),
        offices=tuple(sorted(frame["office"].unique())),
        caveats=(
            "Unofficial counts change until certification and are never scored.",
            "States not listed have not been captured; absence is not a result.",
            "Certification is recorded when first observed in the ledger; no observation "
            "exists for 2026-11-03 through 2026-11-11.",
        ),
        sources={
            **_sources(universe),
            **{
                f"ledger snapshot {d}": sha256_file(Path(ledger_dir) / f"snapshot={d}.csv")
                for d in snapshot_dates
                if d <= as_of
            },
        },
        exporter_git_commit=_git_commit(Path.cwd()),
        exported_on=dt.date.today().isoformat(),
    )
    return write_bundle(out_root, manifest, {"results_2026": frame}, {"coverage": coverage}, replace=replace)


# --- diagnostics ------------------------------------------------------------------------

_BACKTEST_OFFICES = {
    "president": ("presidential", "demographics_eval", "demographics_backtest"),
    "us_house": ("house", "evaluation", "backtest"),
    "us_senate": ("senate", "evaluation", "backtest"),
}


def export_backtest(
    p1_json: Path,
    out_root: Path = DEFAULT_OUT,
    *,
    as_of: str | None = None,
    replace: bool = False,
) -> Path:
    p1 = json.loads(p1_json.read_text())
    as_of = as_of or dt.date.fromtimestamp(p1_json.stat().st_mtime).isoformat()
    offices: dict[str, Any] = {}
    for office, (key, eval_key, bt_key) in _BACKTEST_OFFICES.items():
        ev, bt = p1[key][eval_key], p1[key][bt_key]
        offices[office] = {
            "n": ev["n"],
            "mae_vote_share": ev["mae_vote_share"],
            "naive_persistence_mae": bt["naive_persistence_mae"],
            "winner_accuracy": bt["winner_accuracy"],
            "brier": ev["brier"],
            "log_score": ev["log_score"],
            "ece": ev["ece"],
            "coverage_90": ev["coverage_90"],
            "coverage_95": ev["coverage_95"],
            "calibration_curve": ev["calibration_curve"],
        }
    manifest = RunManifest(
        run_id=f"backtest_{as_of}",
        kind=RunKind.BACKTEST,
        tier=Tier.VAULT,
        title=f"Leave-one-cycle-out backtest ({as_of})",
        as_of=as_of,
        summary=(
            "Fundamentals baselines scored on held-out cycles of certified returns. Each office "
            "is compared with naive persistence; win probabilities are scored by Brier, log "
            "score, calibration error and interval coverage."
        ),
        documents=("diagnostics",),
        offices=tuple(offices),
        caveats=(
            "Historical backtest only: it measures held-out past cycles, not 2026.",
            "Quarantined races are excluded; see the quarantine sensitivity test.",
        ),
        sources=_sources(p1_json),
        exporter_git_commit=_git_commit(Path.cwd()),
        exported_on=dt.date.today().isoformat(),
    )
    doc = {"offices": offices, "quarantine_sensitivity": p1.get("quarantine_sensitivity")}
    return write_bundle(out_root, manifest, documents={"diagnostics": doc}, replace=replace)


# --- historical results -----------------------------------------------------------------


def export_history(race_results: Path, out_root: Path = DEFAULT_OUT, *, replace: bool = False) -> Path:
    df = pd.read_parquet(race_results)
    df["race_type"] = df["race_id"].str.rsplit("_", n=1).str[-1]
    snapshot = str(df["snapshot_date"].max())
    cycles = f"{int(df['cycle'].min())}–{int(df['cycle'].max())}"
    manifest = RunManifest(
        run_id=f"certified_results_{snapshot}",
        kind=RunKind.HISTORICAL,
        tier=Tier.PUBLIC,
        title=f"Certified results {cycles}",
        as_of=snapshot,
        summary=(
            f"Certified presidential, Senate and House returns, {cycles}, as standardised by "
            "MIT Election Data and Science Lab. Shares are two-party Democratic vote share."
        ),
        tables=("results",),
        offices=tuple(sorted(df["office"].unique())),
        caveats=(
            "Uncontested races are shown as uncontested, never as a 100–0 share.",
            "Third-party votes are excluded from the two-party share.",
        ),
        sources=_sources(race_results),
        exporter_git_commit=_git_commit(Path.cwd()),
        exported_on=dt.date.today().isoformat(),
    )
    return write_bundle(out_root, manifest, {"results": df}, replace=replace)


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="ep-export-dashboard", description=__doc__.split("\n")[0])
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT, help="bundle root")
    ap.add_argument("--replace", action="store_true", help="rebuild an existing bundle")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("refresh", help="a reports/refresh_<date>/ directory")
    p.add_argument("path", type=Path)
    p.add_argument("--run-id")
    p = sub.add_parser("scenario", help="a reports/scenario_<name>_<date>/ directory")
    p.add_argument("path", type=Path)
    p = sub.add_parser("polls", help="a reports/poll_cross_check_<name>_<date>/ directory")
    p.add_argument("path", type=Path)
    p = sub.add_parser("context", help="a reports/texas_context_<date>/ directory")
    p.add_argument("path", type=Path)
    p = sub.add_parser("results", help="the 2026 results ledger directory (snapshot=*.csv)")
    p.add_argument("path", type=Path)
    p.add_argument("--as-of", required=True, help="UTC date of the latest observation to include")
    p.add_argument(
        "--universe",
        type=Path,
        default=DEFAULT_UNIVERSE,
        help="seat list the ledger is captured against (the seat total is counted from it)",
    )
    p = sub.add_parser("preregistration", help="a reports/preregistration_<date>.json seal")
    p.add_argument("path", type=Path)
    p = sub.add_parser("backtest", help="reports/p1_results.json")
    p.add_argument("path", type=Path)
    p.add_argument("--as-of", help="date the backtest was generated (default: file mtime)")
    p = sub.add_parser("history", help="data/gold/race_results.parquet")
    p.add_argument("path", type=Path)
    args = ap.parse_args(argv)

    try:
        if args.cmd == "refresh":
            out = export_refresh(args.path, args.out, run_id=args.run_id, replace=args.replace)
        elif args.cmd == "scenario":
            out = export_refresh(args.path, args.out, kind=RunKind.SCENARIO, replace=args.replace)
        elif args.cmd == "polls":
            out = export_poll_cross_check(args.path, args.out, replace=args.replace)
        elif args.cmd == "context":
            out = export_texas_context(args.path, args.out, replace=args.replace)
        elif args.cmd == "results":
            out = export_results(
                args.path, args.out, as_of=args.as_of, universe=args.universe, replace=args.replace
            )
        elif args.cmd == "preregistration":
            out = export_preregistration(args.path, args.out, replace=args.replace)
        elif args.cmd == "backtest":
            out = export_backtest(args.path, args.out, as_of=args.as_of, replace=args.replace)
        else:
            out = export_history(args.path, args.out, replace=args.replace)
    except BundleError as exc:
        print(f"ep-export-dashboard: {exc}", file=sys.stderr)
        return 1
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
