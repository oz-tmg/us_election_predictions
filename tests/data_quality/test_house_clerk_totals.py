"""The national totals read by hand from the Clerk's statistics (data/reference)."""

from pathlib import Path

import pandas as pd

TABLE = Path(__file__).resolve().parents[2] / "data/reference/house_clerk_national_totals.csv"


def test_rows_add_up_as_the_table_says():
    table = pd.read_csv(TABLE)
    parts = table["dem_votes"] + table["rep_votes"] + table["other_votes"]
    assert (parts - table["printed_total"] == table["sum_minus_printed_total"]).all()
    # Where the print itself does not add up, a note says so.
    odd = table["sum_minus_printed_total"].ne(0)
    assert (table["note"].notna() == odd).all()
    assert table["sum_minus_printed_total"].abs().div(table["printed_total"]).max() < 0.002


def test_offices_years_and_sources():
    table = pd.read_csv(TABLE)
    assert not table.duplicated(["cycle", "office"]).any()
    assert set(table.loc[table["office"].eq("us_house"), "cycle"]) == set(range(1970, 1986, 2))
    assert set(table.loc[table["office"].eq("president"), "cycle"]) == {1972, 1976, 1980, 1984}
    assert table["sha256"].str.fullmatch(r"[0-9a-f]{64}").all()
    assert table["source_url"].str.startswith("https://").all()
    assert (table["pdf_page"] == table["printed_page"] + 1).all()
