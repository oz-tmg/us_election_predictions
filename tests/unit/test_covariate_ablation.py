"""The leave-one-out test finds a covariate that matters and one that does not."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

SPEC = importlib.util.spec_from_file_location("covariate_ablation", Path("scripts/covariate_ablation.py"))
assert SPEC and SPEC.loader
ablation = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ablation)

GOLD = Path("data/gold")
STORED = Path("reports/covariate_ablation.json")


def _panel() -> pd.DataFrame:
    rng = np.random.default_rng(7)
    rows = []
    for cycle in range(2000, 2020, 2):
        for seat in range(60):
            lean, noise = rng.normal(0, 0.1), rng.normal(0, 1)
            share = 0.5 + lean + rng.normal(0, 0.01)
            rows.append((f"{cycle}-{seat}", cycle, float(np.clip(share, 0.01, 0.99)), lean, noise, 0.5))
    return pd.DataFrame(rows, columns=["race_id", "cycle", "two_party_dem_share", "lean", "noise", "naive"])


def test_useful_covariate_lowers_the_error_and_noise_does_not():
    out = ablation.ablate(_panel(), ["lean", "noise"], "naive", {"lean": ["lean"], "noise": ["noise"]})
    assert out["elections"] == 6
    assert out["without"]["lean"]["covariate_lowers_error_by"] > 5
    assert out["without"]["lean"]["elections_in_which_it_helped"] == 6
    assert abs(out["without"]["noise"]["covariate_lowers_error_by"]) < 0.05


def test_versions_must_score_the_same_races():
    panel = _panel()
    panel.loc[panel["race_id"] == "2018-0", "noise"] = np.nan
    with pytest.raises(ValueError, match="other races"):
        ablation.ablate(panel, ["lean", "noise"], "naive", {"noise": ["noise"]})


@pytest.mark.skipif(not (GOLD / "house_panel.parquet").is_file(), reason="needs the built tables")
def test_stored_result_comes_out_again():
    assert ablation.run(GOLD) == json.loads(STORED.read_text())
