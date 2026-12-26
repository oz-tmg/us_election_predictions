"""The comparators fixed in September: committed once, checked against the frozen runs."""

from __future__ import annotations

import importlib.util
import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from election_prediction.data.manifest import sha256_file
from election_prediction.evaluation import comparators as cmp

SPEC = importlib.util.spec_from_file_location(
    "build_registered_comparators", Path("scripts/build_registered_comparators.py")
)
assert SPEC and SPEC.loader
builder = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(builder)

SEALED = "preregistration_2026-11-03"
RUN_SEATS = {
    SEALED: "reports/preregistration_2026-11-03_seats.csv",
    "refresh_2026-10-22": "reports/refresh_2026-10-22/projection_seats.csv",
    "refresh_2026-10-29": "reports/refresh_2026-10-29/projection_seats.csv",
}


@pytest.mark.parametrize("run_id", RUN_SEATS)
def test_the_state_lean_comparator_repeats_the_seats_the_run_projected_that_way(run_id: str) -> None:
    frame = cmp.load(run_id)
    assert len(frame) == 5 * 435 and list(frame) == cmp.COMPARATOR_COLUMNS
    assert cmp.check_reproduction(frame, pd.read_csv(RUN_SEATS[run_id])) <= 1e-12


def test_a_comparator_that_misses_the_frozen_seats_is_refused() -> None:
    frame = cmp.load(SEALED)
    seats = pd.read_csv(RUN_SEATS[SEALED])
    with pytest.raises(ValueError, match="does not reproduce"):
        cmp.check_reproduction(frame.assign(state_lean_share=frame["state_lean_share"] + 0.001), seats)


def test_a_changed_or_missing_file_is_refused(tmp_path: Path) -> None:
    copy = tmp_path / "comparators"
    shutil.copytree(cmp.DIRECTORY, copy)
    assert len(cmp.load(SEALED, copy)) == 5 * 435
    with (copy / cmp.OWN_2024_FILE).open("a") as handle:
        handle.write("\n")
    with pytest.raises(cmp.ComparatorChanged, match="does not match its manifest"):
        cmp.load(SEALED, copy)
    (copy / cmp.MANIFEST_FILE).unlink()
    with pytest.raises(cmp.ComparatorChanged, match="missing"):
        cmp.load(SEALED, copy)
    with pytest.raises(cmp.ComparatorChanged, match="no state-lean comparator"):
        cmp.load("some_other_run")


def test_own_2024_shares_are_the_corrected_ones_and_name_every_unopposed_seat() -> None:
    own = pd.read_csv(cmp.DIRECTORY / cmp.OWN_2024_FILE).set_index(["state_po", "district_num"])
    assert len(own) == 435 and "DC" not in own.index.get_level_values(0)
    # Corrected on December 23, 2026: a party line had been read as a candidate.
    assert own.loc[("CT", 5), "dem_share_2024"] == pytest.approx(0.534086, abs=1e-6)
    # Unopposed, though the history counts blank ballots as an opponent.
    assert own.loc[[("MA", d) for d in (3, 4, 5, 6, 7)], "uncontested_2024"].all()
    assert not own.loc[("MA", 1), "uncontested_2024"]
    assert own.loc[("FL", 20), "uncontested_2024"] and pd.isna(own.loc[("FL", 20), "dem_share_2024"])
    assert int(own["uncontested_2024"].sum()) == 22
    share = own["dem_votes_2024"] / (own["dem_votes_2024"] + own["rep_votes_2024"])
    assert (share - own["dem_share_2024"]).abs().max() < 1e-12


def test_published_coefficients_are_the_frozen_ones_and_carry_standard_errors() -> None:
    fits = json.loads((cmp.DIRECTORY / cmp.COEFFICIENTS_FILE).read_text())
    seal = json.loads(Path("reports/preregistration_2026-11-03.json").read_text())
    october = json.loads(Path("reports/refresh_2026-10-29/national_environment_2026-10-29.json").read_text())
    for office in ("house", "senate"):
        frozen = seal["coverage"][office]["resid_sigma"]
        assert fits[office][SEALED]["residual_sigma"] == pytest.approx(frozen, abs=1e-12)
    v1 = fits["senate"]["refresh_2026-10-29 (v1_open_seat_holder)"]["terms"]
    for name, value in october["senate_specification"]["coefficients"].items():
        assert v1[name]["coefficient"] == pytest.approx(value, abs=1e-12)
    for office in fits["house"], fits["senate"]:
        for fit in office.values():
            assert all(t["standard_error"] > 0 for t in fit["terms"].values())


def test_the_holder_term_is_read_back_only_when_the_numbers_allow_one_answer() -> None:
    fit = json.loads((cmp.DIRECTORY / cmp.COEFFICIENTS_FILE).read_text())["house"][SEALED]
    national = [0.51, 0.55]
    frozen = {n: cmp.house_share(fit, lean=0.1, national=n, holder="R") for n in national}
    assert cmp.holder_of(fit, frozen, [0.1]) == "R"
    with pytest.raises(ValueError, match="no holder term"):
        cmp.holder_of(fit, frozen, [0.2])
    assert cmp.house_share(fit, lean=5.0, national=0.5, holder="D") == 1.0


def test_texas_poll_averages_are_the_senate_ones() -> None:
    polls = cmp.texas_senate_polls(Path("reports/poll_cross_check_texas_2026-10-29/poll_average.json"))
    assert polls["half_life_21d_all"] == pytest.approx(0.5127035, abs=1e-6)
    assert all(share > 0.5 for share in polls.values())  # the governor averages are below 0.5


def test_the_builder_never_overwrites_and_refuses_a_fit_that_is_not_the_frozen_one(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="never overwritten"):
        builder.main(["--sealed-panels", str(tmp_path)])
    with pytest.raises(SystemExit, match="nothing written"):
        builder.require("a sigma", 0.112, 0.113)


def test_the_builder_takes_each_input_by_its_checksum_not_by_its_place(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A rebuild writes other tables under the names of October; the copy still has the frozen ones."""
    gold, copy, sealed = tmp_path / "gold", tmp_path / "copy", tmp_path / "sealed"
    for folder in (gold, copy / "gold", copy / "silver", sealed):
        folder.mkdir(parents=True)
    names = ["house_panel", "senate_panel", "presidential_panel", "plan_transfer_tx_2024", "race_results"]
    for name in names:
        (copy / "gold" / f"{name}.parquet").write_text(f"frozen {name}")
        (gold / f"{name}.parquet").write_text(f"rebuilt {name}")
    # Not rebuilt, so the usual place still has the right one.
    (gold / "plan_transfer_tx_2024.parquet").write_text("frozen plan_transfer_tx_2024")
    (copy / "silver/election_returns.parquet").write_text("frozen returns")
    for office in ("house", "senate"):
        (sealed / f"{office}_panel_sealed.parquet").write_text(f"sealed {office}")
    keys = ["october_house_panel", "october_senate_panel", "presidential_panel", "texas_transfer"]
    checksums = {
        key: sha256_file(copy / "gold" / f"{name}.parquet")
        for key, name in zip([*keys, "race_results_corrected"], names, strict=True)
    }
    checksums["election_returns_corrected"] = sha256_file(copy / "silver/election_returns.parquet")
    for office in ("house", "senate"):
        checksums[f"sealed_{office}_panel"] = sha256_file(sealed / f"{office}_panel_sealed.parquet")
    monkeypatch.setattr(cmp, "verify", lambda: {"inputs": checksums})

    found = builder.find_inputs(sealed, gold, tmp_path / "no_returns.parquet", copy)
    assert {name: sha256_file(path) for name, path in found.items()} == checksums
    assert found["texas_transfer"].parent == gold
    assert found["october_house_panel"].parent == copy / "gold"
    # The manifest written from these paths keeps the order of the committed one.
    committed = json.loads((cmp.DIRECTORY / cmp.MANIFEST_FILE).read_text())["inputs"]
    assert list(found) == list(committed)

    (copy / "gold/house_panel.parquet").unlink()
    with pytest.raises(SystemExit, match=r"october_house_panel .* is another file .* is not there; nothing"):
        builder.find_inputs(sealed, gold, tmp_path / "no_returns.parquet", copy)


def test_standard_errors_match_the_textbook_case() -> None:
    """One regressor: the classical error is sigma over the root of the centred squares."""
    rng = np.random.default_rng(0)
    x = rng.normal(size=400)
    panel = pd.DataFrame({"x": x, "cycle": np.repeat(range(2000, 2040, 2), 20)})
    panel["two_party_dem_share"] = 0.5 + 0.1 * x + rng.normal(0, 0.05, 400)
    fit = builder.fit_with_errors(panel, ["x"])
    term = fit["terms"]["x"]
    assert (fit["n_races"], fit["n_cycles"]) == (400, 20)
    assert term["standard_error"] == pytest.approx(
        fit["residual_sigma"] / np.sqrt(((x - x.mean()) ** 2).sum())
    )
    assert term["standard_error_clustered_by_cycle"] == pytest.approx(term["standard_error"], rel=0.6)
