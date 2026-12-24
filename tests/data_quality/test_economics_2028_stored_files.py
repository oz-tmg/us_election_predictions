"""The 69 source files of the 2028 test are not in git. Where they are kept, they must all be there."""

import json
from collections import Counter
from pathlib import Path

import pytest

from election_prediction.data.economics_2028 import SOURCES
from election_prediction.data.manifest import sha256_file

ROOT = Path(__file__).resolve().parents[2]
RECEIPTS = [
    json.loads(path.read_text())
    for source in SOURCES
    for path in sorted((ROOT / "data/manifests").glob(f"{source}_*.json"))
]


def test_the_registry_counts_the_receipts():
    assert set(SOURCES) == {receipt["raw_path"].split("source=")[1].split("/")[0] for receipt in RECEIPTS}
    assert len({receipt["raw_path"] for receipt in RECEIPTS}) == len(RECEIPTS) == 69
    text = " ".join((ROOT / "docs/dataset-registry.md").read_text().split())
    assert "The 69 source files belong under `data/raw/`" in text


def test_the_stored_files_are_complete_and_unchanged():
    state = Counter()
    for receipt in RECEIPTS:
        path = ROOT / receipt["raw_path"]
        if not path.is_file():
            state["missing"] += 1
        else:
            state["same" if sha256_file(path) == receipt["checksum_sha256"] else "changed"] += 1
    if state["missing"] == len(RECEIPTS):
        pytest.skip("the 69 source files are not in this folder")
    assert state == {"same": len(RECEIPTS)}
