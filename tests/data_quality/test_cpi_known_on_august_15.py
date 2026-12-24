"""The list of prices for the 2028 plan: what was known on August 15, and the proof of each."""

from pathlib import Path

import pandas as pd

from election_prediction.features.economics_2028 import CYCLES, is_midterm, term_start

ROOT = Path(__file__).resolve().parents[2]
TABLE = pd.read_csv(ROOT / "data/reference/cpi_known_on_august_15.csv")


def test_three_prices_for_each_election():
    assert list(TABLE["cycle"]) == sorted([*CYCLES] * 3)
    for cycle, rows in TABLE.groupby("cycle"):
        months = [f"{term_start(cycle)}-01", f"{cycle - 1}-06", f"{cycle}-06"]
        assert list(rows["month"]) == months
        assert set(rows["series"]) == {"CUUR0000AA0" if cycle < 1988 else "CUUR0000SA0"}
        assert is_midterm(cycle) == (term_start(cycle) == cycle - 1)


def test_every_price_names_its_document_and_the_open_ones_are_named():
    assert TABLE["sha256"].str.fullmatch(r"[0-9a-f]{64}").all()
    assert TABLE["url"].str.startswith("https://fraser.stlouisfed.org/files/").all()
    assert TABLE["file_page"].notna().all()
    assert TABLE["evidence"].value_counts().to_dict() == {
        "print of the election year": 36,
        "statement of BLS": 36,
        "earlier print": 5,
        "later print": 3,
        "open": 3,
        "printed change": 1,
    }
    assert set(TABLE.loc[TABLE["evidence"].eq("open"), "month"]) == {"1971-06", "1972-06", "1973-01"}


def test_every_document_has_a_receipt():
    receipts = {p.name.split("__")[0].rsplit("_", 1)[-1] for p in (ROOT / "data/manifests").glob("*.json")}
    assert {value[:12] for value in TABLE["sha256"]} <= receipts
