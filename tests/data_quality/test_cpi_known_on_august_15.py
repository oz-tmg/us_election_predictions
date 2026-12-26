"""The list of prices for the 2028 plan: what was known on August 15, and the proof of each."""

import re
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


def test_every_price_names_its_document_and_none_is_open():
    assert TABLE["sha256"].str.fullmatch(r"[0-9a-f]{64}").all()
    assert TABLE["url"].str.startswith("https://fraser.stlouisfed.org/files/").all()
    assert TABLE["file_page"].notna().all()
    assert TABLE["evidence"].value_counts().to_dict() == {
        "print of the election year": 40,
        "statement of BLS": 36,
        "earlier print": 5,
        "later print": 3,
    }
    assert set(TABLE.loc[TABLE["evidence"].eq("later print"), "cycle"]) == {1970}


def test_the_last_three_prices_stand_in_two_prints_each():
    """In a dated print of the election year, and in the first print of BLS, which the note names."""
    last = {(1972, "1971-06"): 121.5, (1972, "1972-06"): 125.0, (1974, "1973-01"): 127.7}
    receipts = {p.name.split("__")[0].rsplit("_", 1)[-1] for p in (ROOT / "data/manifests").glob("*.json")}
    for (cycle, month), value in last.items():
        row = TABLE[TABLE["cycle"].eq(cycle) & TABLE["month"].eq(month)].iloc[0]
        assert row["value_in_bls_file"] == row["value_used"] == value
        assert row["note"].startswith(f"Printed {value}.")
        first_print = re.findall(r"sha256 ([0-9a-f]{64})", row["note"])
        assert len(first_print) == 1 and first_print[0][:12] in receipts


def test_a_line_on_the_old_base_does_not_claim_to_be_printed():
    """The report of June 2000 prints 1982-84 = 100, one decimal. Values with 1967 = 100 only fit it."""
    old_base = 2.9956  # average of the 36 months of 1982 to 1984 with 1967 = 100, divided by 100
    proof = TABLE["document"].eq("BLS, CPI Detailed Report, June 2000")
    same_base = TABLE["series"].eq("CUUR0000SA0")
    assert TABLE.loc[proof & same_base & TABLE["cycle"].lt(2000), "note"].str.startswith("Equal in").all()
    lines = TABLE[proof & ~same_base]
    assert len(lines) == 18 and set(lines["cycle"]) == {*range(1976, 1988, 2)}
    assert not lines["note"].str.contains("Equal in").any()
    printed = lines["note"].str.extract(r"prints ([0-9]+\.[0-9]) with 1982-84 = 100")[0].astype(float)
    assert (lines["value_used"] / old_base - printed).abs().max() <= 0.05


def test_every_document_has_a_receipt():
    receipts = {p.name.split("__")[0].rsplit("_", 1)[-1] for p in (ROOT / "data/manifests").glob("*.json")}
    assert {value[:12] for value in TABLE["sha256"]} <= receipts
