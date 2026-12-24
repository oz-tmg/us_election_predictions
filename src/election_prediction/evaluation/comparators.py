"""The comparators the registration fixed in advance, as numbers a scorecard can use.

``reports/preregistration_2026-11-03.json`` names three: naive persistence ("each seat
repeats its own 2024 two-party share"), the state-lean fallback "applied to ALL seats, not
just the 173 redrawn ones", and the backtest's own House error of 0.078694. The third is a
constant in the scorer. The other two need one number per seat, and this module holds them.

Neither uses a 2026 result, so both can be made at any time without knowing the outcome.
What could bend a comparison is *how* they are made, so the rules come from the text:

* **Every seat repeats its 2024 share**, by state and district number, also where the lines
  moved. A 2024 race with a single candidate has no share to repeat: "never as 100-0". Those
  seats are left out and counted, and the version that keeps them is reported beside.
* **The state-lean fallback is the run's own**: the coefficients, the holder term and the
  widened sigma the run used for its redrawn seats, with the state's 2024 presidential lean
  in the place of the district's. For a seat the run already projected that way, the
  comparator must equal the frozen prediction; ``check_reproduction`` refuses it otherwise.

The files are built once by ``scripts/build_registered_comparators.py``, committed, and read
back with their checksums. A file that changed is refused, as for a frozen run.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from ..data.manifest import sha256_file

DIRECTORY = Path("reports/registered_comparators_2026-11-03")
STATE_LEAN_FILE = "state_lean_all_house_seats.csv"
OWN_2024_FILE = "own_2024_house_share.csv"
COEFFICIENTS_FILE = "model_coefficients.json"
MANIFEST_FILE = "manifest.json"

#: One row per assumption and House seat, joined to the predictions by the scorer.
COMPARATOR_COLUMNS = [
    "assumption",
    "geography_id",
    "office",
    "naive_prior_dem_share",
    "naive_prior_uncontested",
    "state_lean_share",
    "state_lean_sigma",
]

#: The holder terms of the House model: a Democrat runs, a Republican runs, or neither.
HOLDER_TERMS = {"D": "incumbent_dem", "R": "incumbent_rep", "open": None}

#: A frozen prediction is matched to this many share points or it is not matched.
TOLERANCE = 1e-9


class ComparatorChanged(ValueError):
    """A committed comparator file is missing or no longer matches its recorded checksum."""


def _terms(fit: dict) -> dict[str, float]:
    return {name: float(entry["coefficient"]) for name, entry in fit["terms"].items()}


def house_share(fit: dict, *, lean: float, national: float, holder: str) -> float:
    """The House model's mean share for one seat, clipped to [0, 1] as the model does."""
    beta = _terms(fit)
    term = HOLDER_TERMS[holder]
    mean = (
        beta["intercept"]
        + beta["district_lean"] * lean
        + beta["national_dem_share"] * national
        + (beta[term] if term else 0.0)
    )
    return float(min(max(mean, 0.0), 1.0))


def fallback_sigma(fit: dict, lean_sd: float) -> float:
    """The widened sigma of a seat known only by its state (``projection.project_house``)."""
    return math.hypot(float(fit["residual_sigma"]), _terms(fit)["district_lean"] * lean_sd)


def holder_of(fit: dict, frozen: dict[float, float], leans: list[float], tolerance: float = TOLERANCE) -> str:
    """The holder term a run gave a seat, read back from the run's own numbers.

    ``frozen`` maps the national share of each assumption to the frozen mean share.
    ``leans`` are the district leans the seat can have been projected from (its 2024 result,
    or 2022 where 2024 was missing). Exactly one holder must reproduce every assumption.
    """
    found = {
        holder
        for holder in HOLDER_TERMS
        for lean in leans
        if all(
            abs(house_share(fit, lean=lean, national=n, holder=holder) - mean) <= tolerance
            for n, mean in frozen.items()
        )
    }
    if len(found) != 1:
        raise ValueError(f"the frozen numbers fit {sorted(found) or 'no'} holder term; expected exactly one")
    return found.pop()


def check_reproduction(
    comparator: pd.DataFrame, predictions: pd.DataFrame, tolerance: float = TOLERANCE
) -> float:
    """Largest gap between the comparator and the run on the seats the run itself projected
    from their state's lean. Those must be the same numbers; anything else is refused."""
    own = predictions[
        predictions["office"].eq("us_house") & predictions["source"].eq("fallback_state_lean")
    ].merge(comparator, on=["assumption", "geography_id"], how="left", validate="one_to_one")
    if not len(own):
        raise ValueError("the run has no state-lean seats to check the comparator against")
    gap = max(
        float((own["state_lean_share"] - own["mean_dem_share"]).abs().max()),
        float((own["state_lean_sigma"] - own["sigma"]).abs().max()),
    )
    if not gap <= tolerance or own["state_lean_share"].isna().any():
        raise ValueError(f"state-lean comparator does not reproduce the frozen seats (largest gap {gap})")
    return gap


def write_manifest(directory: Path, *, inputs: dict[str, str], notes: dict) -> Path:
    files = {
        name: sha256_file(directory / name) for name in (STATE_LEAN_FILE, OWN_2024_FILE, COEFFICIENTS_FILE)
    }
    path = directory / MANIFEST_FILE
    with path.open("x") as handle:
        json.dump({"files": files, "inputs": inputs, **notes}, handle, indent=2)
        handle.write("\n")
    return path


def verify(directory: Path = DIRECTORY) -> dict:
    """The manifest, after checking every file it names."""
    path = directory / MANIFEST_FILE
    if not path.is_file():
        raise ComparatorChanged(f"{path} is missing; the registered comparators cannot be reported")
    manifest = json.loads(path.read_text())
    for name, digest in manifest["files"].items():
        if not (directory / name).is_file() or sha256_file(directory / name) != digest:
            raise ComparatorChanged(f"{directory / name} does not match its manifest; refusing to use it")
    return manifest


def load(run_id: str, directory: Path = DIRECTORY) -> pd.DataFrame:
    """The comparator frame of one run (``COMPARATOR_COLUMNS``), checksums verified."""
    verify(directory)
    lean = pd.read_csv(directory / STATE_LEAN_FILE)
    lean = lean[lean["run_id"].eq(run_id)]
    if not len(lean):
        raise ComparatorChanged(f"no state-lean comparator for {run_id} in {directory}")
    assumptions = [c for c in lean.columns if c.startswith("shrinkage=")]
    long = lean.melt(
        id_vars=["geography_id", "state_lean_sigma"],
        value_vars=assumptions,
        var_name="assumption",
        value_name="state_lean_share",
    )
    own = pd.read_csv(directory / OWN_2024_FILE)
    own = own.rename(
        columns={"dem_share_2024": "naive_prior_dem_share", "uncontested_2024": "naive_prior_uncontested"}
    )
    out = long.merge(
        own[["geography_id", "naive_prior_dem_share", "naive_prior_uncontested"]],
        on="geography_id",
        how="left",
        validate="many_to_one",
    )
    out["naive_prior_uncontested"] = out["naive_prior_uncontested"].map(
        {True: True, False: False, "True": True, "False": False}
    )
    if out["naive_prior_uncontested"].isna().any() or out.duplicated(["assumption", "geography_id"]).any():
        raise ComparatorChanged(f"the comparator files in {directory} do not cover each seat exactly once")
    out["office"] = "us_house"
    return out[COMPARATOR_COLUMNS].sort_values(["assumption", "geography_id"]).reset_index(drop=True)


def texas_senate_polls(path: Path) -> dict[str, float]:
    """The Texas Senate poll averages of the frozen cross-check, by method (information only)."""
    averages = json.loads(path.read_text())["averages"]
    out = {}
    for method, rows in averages.items():
        shares = [r["poll_mean_dem_share"] for r in rows if r["office"] == "us_senate"]
        if len(shares) == 1 and np.isfinite(shares[0]):
            out[method] = float(shares[0])
    return out
