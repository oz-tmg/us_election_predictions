#!/usr/bin/env python
"""Build the two seat-level comparators the registration fixed, and the model coefficients.

    python scripts/build_registered_comparators.py --sealed-panels <dir>

Run once; the output is committed and never overwritten. Reads no 2026 result. To check it, give
another ``--out``: the files must come out the same, byte for byte.

Every input is found by the checksum in the committed manifest, not by its place. The tables of
October lay in ``data/gold`` and ``data/silver``; a rebuild with a corrected history writes others
under the same names. So the script looks there first and then in ``--frozen-copy``, the copy made
on December 24, 2026 before the first such rebuild. If neither place has the file, it stops.

Writes ``reports/registered_comparators_2026-11-03/``:

- ``own_2024_house_share.csv``: each House seat's own 2024 two-party share, from the
  certified history as corrected on December 23, 2026 (four party-line corrections).
- ``state_lean_all_house_seats.csv``: the state-lean fallback for all 435 seats, once per
  frozen run and assumption.
- ``model_coefficients.json``: the fitted coefficients of the sealed and the October models
  with standard errors, which post 7 promises for the post-mortem.
- ``manifest.json``: checksums of the files and of every input.

Every fit must reproduce its frozen residual sigma, and every frozen House number must be
reproduced from the coefficients (``comparators.holder_of``, ``check_reproduction``), or
nothing is written.

``--sealed-panels`` holds ``house_panel_sealed.parquet`` and ``senate_panel_sealed.parquet``,
the panels the sealed run was fitted on. They are not in the repository. To make them:
export commit 9e4e512 (``git archive``), put the three raw MIT files under its ``data/raw``,
run its ``pipelines_cli.build`` on the local files, then its ``house.build_house_panel`` and
``senate.build_senate_panel``. The result is right if the sigmas match the seal exactly.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, "src")

from election_prediction.data.manifest import find_by_checksum, sha256_file  # noqa: E402
from election_prediction.evaluation import comparators as cmp  # noqa: E402
from election_prediction.models.baseline import house, senate  # noqa: E402

COMPARISON_SET = Path("reports/comparison_set_2026-11-03.json")
SEALED = "preregistration_2026-11-03"
SCENARIO = "scenario_south_texas_2026-10-29"
SCENARIO_BASE = "refresh_2026-10-29"
FROZEN_COPY = Path("data/raw/_backups/gold_and_silver_before_history_corrections_2026-12-24")
#: Rows of the 2024 MIT file that count ballots without a choice, not a candidate. The
#: backtest's flag took them for an opponent, so five unopposed Massachusetts seats of 2024
#: read as contested (docs/data-peculiarities.md, "Blank and spoiled ballots").
NOT_A_CANDIDATE = r"^(?:BLANKS?|BLANK VOTES|VOID|OVER ?VOTES|UNDER ?VOTES|SCATTERING|ALL OTHERS|OTHER WRITE-INS|EXHAUSTED BALLOTS?)$"  # noqa: E501


def fit_with_errors(panel: pd.DataFrame, features: list[str]) -> dict:
    """The frozen OLS fit with classical standard errors, and errors clustered by cycle.

    Classical errors match the published model (independent errors, one sigma). Seats of one
    election share the national environment, so the errors clustered by cycle are larger and
    are given beside them.
    """
    data = panel.dropna(subset=[*features, "two_party_dem_share"])
    x = np.column_stack([np.ones(len(data)), data[features].to_numpy(float)])
    y = data["two_party_dem_share"].to_numpy(float)
    beta = np.linalg.lstsq(x, y, rcond=None)[0]
    resid = y - x @ beta
    n, k = x.shape
    variance = float(resid @ resid) / (n - k)
    inverse = np.linalg.inv(x.T @ x)
    cycles = data["cycle"].to_numpy()
    groups = sorted(set(cycles))
    scores = [x[cycles == c].T @ resid[cycles == c] for c in groups]
    meat = sum(np.outer(s, s) for s in scores)
    correction = len(groups) / (len(groups) - 1) * (n - 1) / (n - k)
    classical = np.sqrt(np.diag(variance * inverse))
    clustered = np.sqrt(np.diag(inverse @ meat @ inverse) * correction)
    return {
        "n_races": n,
        "n_cycles": len(groups),
        "residual_sigma": float(np.sqrt(variance)),
        "terms": {
            name: {
                "coefficient": float(b),
                "standard_error": float(s),
                "standard_error_clustered_by_cycle": float(c),
            }
            for name, b, s, c in zip(["intercept", *features], beta, classical, clustered, strict=True)
        },
    }


def house_fit(panel: pd.DataFrame) -> dict:
    fit = fit_with_errors(panel[~panel["uncontested_flag"].fillna(False)], house.DEFAULT_FEATURES)
    national = panel.groupby("cycle")["national_dem_share"].first()
    fit["national_house_share"] = {str(c): float(national.loc[c]) for c in (2022, 2024)}
    return fit


def require(name: str, got: float, frozen: float) -> None:
    if abs(got - frozen) > 1e-12:
        raise SystemExit(f"{name}: refitted {got!r}, frozen {frozen!r}; nothing written")


def load_run(run: dict) -> tuple[pd.DataFrame, dict]:
    for name, digest in run["sha256"].items():
        if sha256_file(Path(name)) != digest:
            raise SystemExit(f"{name} does not match the comparison set")
    files = [Path(f) for f in run["files"]]
    seats = pd.read_csv(next(f for f in files if f.suffix == ".csv"))
    return seats, json.loads(next(f for f in files if f.suffix == ".json").read_text())


def state_lean_rows(
    run_id: str, seats: pd.DataFrame, meta: dict, fit: dict, shares: pd.DataFrame, transferred: pd.Series
) -> pd.DataFrame:
    """The fallback mean of every House seat under every assumption of one run."""
    coverage = meta["coverage"]["house"] if "coverage" in meta else meta["house_coverage"]
    national = {b["assumption"]: b["national_dem_share"] for b in meta["national_environment"]["band"]}
    base = float(fit["national_house_share"]["2024"])
    sigma = cmp.fallback_sigma(fit, float(coverage["fallback_lean_sd"]))
    require(f"{run_id} fallback sigma", sigma, float(coverage["fallback_sigma"]))
    rows = []
    for gid, group in seats[seats["office"].eq("us_house")].groupby("geography_id"):
        frozen = {national[a]: m for a, m in zip(group["assumption"], group["mean_dem_share"], strict=True)}
        source, state = group["source"].iloc[0], group["state_po"].iloc[0]
        state_lean = float(shares["state_presidential"][state]) - float(fit["national_presidential_2024"])
        if source == "fallback_state_lean":
            leans = [state_lean]
        elif source == "model_transferred":
            leans = [float(transferred[gid]) - base]
        else:
            # The 2024 result, or the 2022 one where 2024 was missing. The sealed run measured
            # both against the 2022 national share, the October runs each against its own year's.
            leans = [
                float(shares[c][gid]) - float(n)
                for c in ("2024", "2022")
                if gid in shares[c] and np.isfinite(shares[c][gid])
                for n in fit["national_house_share"].values()
            ]
        try:
            holder = cmp.holder_of(fit, frozen, leans)
        except ValueError as exc:
            raise SystemExit(f"{run_id} {state} {gid} ({source}): {exc}; nothing written") from exc
        row = {
            "run_id": run_id,
            "geography_id": gid,
            "state_po": state,
            "district_num": int(group["district_num"].iloc[0]),
            "source": source,
            "holder_term": holder,
            "state_lean_sigma": sigma,
        }
        for assumption, n in national.items():
            row[assumption] = cmp.house_share(fit, lean=state_lean, national=n, holder=holder)
        rows.append(row)
    out = pd.DataFrame(rows)
    if len(out) != house.VOTING_SEATS:
        raise SystemExit(f"{run_id}: {len(out)} House seats, expected {house.VOTING_SEATS}")
    return out


def own_2024(races: pd.DataFrame, returns: pd.DataFrame) -> pd.DataFrame:
    """Each voting seat's 2024 votes, two-party share, and whether anyone opposed the winner."""
    r = races[races["office"].eq("us_house") & races["cycle"].eq(2024) & ~races["state_po"].eq("DC")]
    if len(r) != house.VOTING_SEATS or r["geography_id"].duplicated().any():
        raise SystemExit("the 2024 House history must hold 435 distinct voting seats")
    names = returns[returns["race_id"].isin(r["race_id"]) & ~returns["writein"].astype(bool)]
    names = names[(names["candidatevotes"] > 0).fillna(False) & names["candidate"].ne("")]
    names = names[~names["candidate"].str.upper().str.match(NOT_A_CANDIDATE)]
    people = names.groupby("race_id")["candidate"].nunique()
    n = r["race_id"].map(people).fillna(0).astype(int)
    out = pd.DataFrame(
        {
            "geography_id": r["geography_id"],
            "state_po": r["state_po"],
            "district_num": r["district_num"].astype(int),
            "dem_votes_2024": pd.to_numeric(r["dem_votes"]).astype("Int64"),
            "rep_votes_2024": pd.to_numeric(r["rep_votes"]).astype("Int64"),
            "dem_share_2024": r["two_party_dem_share"],
            "candidates_2024": n,
            "uncontested_2024": n < 2,
        }
    )
    if (r["uncontested_flag"].astype(bool) & ~out["uncontested_2024"]).any():
        raise SystemExit("a seat the history marks as uncontested has two candidates")
    out["note"] = np.where(
        out["uncontested_2024"] & ~r["uncontested_flag"].astype(bool),
        "the history marks it contested because blank ballots count as a candidate",
        np.where(out["dem_share_2024"].isna(), "no count was published: unopposed", ""),
    )
    return out.sort_values(["state_po", "district_num"]).reset_index(drop=True)


def find_inputs(sealed_panels: Path, gold: Path, returns: Path, frozen_copy: Path) -> dict[str, Path]:
    """Each input of the committed manifest, found by its checksum."""
    tables = {
        "october_house_panel": "house_panel.parquet",
        "october_senate_panel": "senate_panel.parquet",
        "presidential_panel": "presidential_panel.parquet",
        "texas_transfer": "plan_transfer_tx_2024.parquet",
        "race_results_corrected": "race_results.parquet",
    }
    places = {
        "sealed_house_panel": [sealed_panels / "house_panel_sealed.parquet"],
        "sealed_senate_panel": [sealed_panels / "senate_panel_sealed.parquet"],
        **{name: [gold / file, frozen_copy / "gold" / file] for name, file in tables.items()},
        "election_returns_corrected": [returns, frozen_copy / "silver/election_returns.parquet"],
    }
    checksums = cmp.verify()["inputs"]
    if set(checksums) != set(places):
        raise SystemExit(f"the manifest names other inputs: {sorted(set(checksums) ^ set(places))}")
    try:
        return {name: find_by_checksum(name, checksums[name], places[name]) for name in places}
    except FileNotFoundError as exc:
        raise SystemExit(f"{exc}; nothing written") from exc


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--sealed-panels", type=Path, required=True)
    ap.add_argument("--gold", type=Path, default=Path("data/gold"))
    ap.add_argument("--returns", type=Path, default=Path("data/silver/election_returns.parquet"))
    ap.add_argument("--frozen-copy", type=Path, default=FROZEN_COPY)
    ap.add_argument("--out", type=Path, default=cmp.DIRECTORY)
    args = ap.parse_args(argv)
    if args.out.exists():
        raise SystemExit(f"{args.out} exists; the comparators are built once and never overwritten")
    paths = find_inputs(args.sealed_panels, args.gold, args.returns, args.frozen_copy)
    panel = pd.read_parquet(paths["october_house_panel"])
    pres = pd.read_parquet(paths["presidential_panel"])
    pres = pres[pres["cycle"].eq(2024)]
    runs = {r["run_id"]: load_run(r) for r in json.loads(COMPARISON_SET.read_text())["runs"]}

    sealed = house_fit(pd.read_parquet(paths["sealed_house_panel"]))
    october = house_fit(panel)
    october["national_presidential_2024"] = float(pres["national_dem_share"].iloc[0])
    # At sealing New York's presidential votes were set aside too, so the national share the
    # state leans were measured from was another one. It is read back from the sealed seats
    # of one state and then has to reproduce all 173.
    seal_seats, seal_meta = runs[SEALED]
    one = seal_seats[
        seal_seats["state_po"].eq("CA") & seal_seats["assumption"].eq("shrinkage=0.25")
    ].nlargest(1, "mean_dem_share")
    beta = {k: v["coefficient"] for k, v in sealed["terms"].items()}
    lean = (
        float(one["mean_dem_share"].iloc[0])
        - beta["intercept"]
        - beta["incumbent_dem"]
        - beta["national_dem_share"] * seal_meta["national_environment"]["band"][0]["national_dem_share"]
    ) / beta["district_lean"]
    state_presidential = pres.set_index("state_po")["two_party_dem_share"]
    sealed["national_presidential_2024"] = float(state_presidential["CA"]) - lean

    sealed_senate = fit_with_errors(pd.read_parquet(paths["sealed_senate_panel"]), senate.DEFAULT_FEATURES)
    senate_panel = pd.read_parquet(paths["october_senate_panel"])
    senate_v0 = fit_with_errors(senate_panel, senate.DEFAULT_FEATURES)
    senate_v1 = fit_with_errors(senate_panel, senate.HOLDER_FEATURES)
    october_22, october_29 = runs["refresh_2026-10-22"][1], runs["refresh_2026-10-29"][1]
    sigma_of = lambda meta, office: float(  # noqa: E731
        (meta["coverage"][office] if "coverage" in meta else meta[f"{office}_coverage"])["resid_sigma"]
    )
    require("sealed House sigma", sealed["residual_sigma"], sigma_of(seal_meta, "house"))
    require("sealed Senate sigma", sealed_senate["residual_sigma"], sigma_of(seal_meta, "senate"))
    require("October 22 House sigma", october["residual_sigma"], sigma_of(october_22, "house"))
    require("October 22 Senate sigma", senate_v0["residual_sigma"], sigma_of(october_22, "senate"))
    require("October 29 House sigma", october["residual_sigma"], sigma_of(october_29, "house"))
    for name, value in october_29["senate_specification"]["coefficients"].items():
        require(f"October 29 Senate {name}", senate_v1["terms"][name]["coefficient"], value)

    past = panel.drop_duplicates(["cycle", "geography_id"]).set_index("geography_id")
    shares = {
        "state_presidential": state_presidential,
        "2024": past.loc[past["cycle"].eq(2024), "two_party_dem_share"],
        "2022": past.loc[past["cycle"].eq(2022), "two_party_dem_share"],
    }
    texas = pd.read_parquet(paths["texas_transfer"])
    transferred = pd.Series(
        texas["transferred_dem_share"].to_numpy(),
        index=[f"state:48|district:cong_{int(d):02d}" for d in texas["new_district"]],
    )
    fits = {SEALED: sealed, "refresh_2026-10-22": october, SCENARIO_BASE: october}
    frames, gaps = [], {}
    for run_id, fit in fits.items():
        seats, meta = runs[run_id]
        rows = state_lean_rows(run_id, seats, meta, fit, shares, transferred)
        long = rows.melt(
            id_vars=["geography_id", "state_lean_sigma"],
            value_vars=[c for c in rows if c.startswith("shrinkage=")],
            var_name="assumption",
            value_name="state_lean_share",
        )
        gaps[run_id] = cmp.check_reproduction(long, seats)
        frames.append(rows)
    # The scenario only moves the Texas means of the October 29 run; its fallback is the same.
    frames.append(frames[-1].assign(run_id=SCENARIO))
    own = own_2024(
        pd.read_parquet(paths["race_results_corrected"]), pd.read_parquet(paths["election_returns_corrected"])
    )

    args.out.mkdir(parents=True)
    pd.concat(frames, ignore_index=True).to_csv(args.out / cmp.STATE_LEAN_FILE, index=False)
    own.to_csv(args.out / cmp.OWN_2024_FILE, index=False)
    coefficients = {
        "what_this_is": (
            "Ordinary least squares fits behind the frozen runs. Associations in past results, not effects."
        ),
        "standard_errors": (
            "standard_error: classical, as the published model is written. "
            "standard_error_clustered_by_cycle: allows seats of one election to miss together."
        ),
        "house": {SEALED: sealed, "refresh_2026-10-22 and refresh_2026-10-29": october},
        "senate": {
            SEALED: sealed_senate,
            "refresh_2026-10-22": senate_v0,
            "refresh_2026-10-29 (v1_open_seat_holder)": senate_v1,
        },
    }
    with (args.out / cmp.COEFFICIENTS_FILE).open("x") as handle:
        json.dump(coefficients, handle, indent=2)
        handle.write("\n")
    cmp.write_manifest(
        args.out,
        inputs={k: sha256_file(p) for k, p in paths.items()},
        notes={
            "largest_gap_to_the_frozen_fallback_seats": gaps,
            "reads_2026_results": False,
            "seats_unopposed_or_without_a_count_in_2024": int(own["uncontested_2024"].sum()),
        },
    )
    print(json.dumps({"out": str(args.out), "gaps": gaps}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
