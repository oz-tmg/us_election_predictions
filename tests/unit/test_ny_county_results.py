"""The New York county-breakdown reader refuses pages that do not add up."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location("ny_county_results", Path("scripts/ny_county_results.py"))
assert SPEC and SPEC.loader
ny = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ny)


def _row(votes: int, *, party: str = "", candidate: str | None = None, span: int = 1) -> str:
    lead = f'<td class="resultsColumnData" rowspan="{span}">{candidate}</td>' if candidate else ""
    cells = f"<td>{party}</td><td></td><td>1 %</td><td>{votes:,}</td><td></td><td></td><td></td>"
    return f"<tr>{lead}{cells}</tr>"


def _table(county: str, dem: int, wor: int, rep: int, blank: int, *, total: int | None = None) -> str:
    total = dem + wor + rep + blank if total is None else total
    head = (
        '<tr><td colspan="8"><table><tr>'
        f'<td class="resultsHeaderCountyBreakdown"><span>&nbsp;1st Congressional District > {county} '
        "(Active Registered Voters: 1,000)</span></td>"
        '<td class="resultsHeaderCountyBreakdownRight"><span>Election Districts Reporting: 3 of 4</span></td>'
        "</tr></table></td></tr>"
    )
    body = (
        _row(dem, party="DEM", candidate="Ann A", span=2)
        + _row(wor, party="WOR")
        + _row(rep, party="REP", candidate="Bob B")
        + _row(blank, candidate="Blank")
        + f'<tr><td colspan="7">Total Votes</td><td>{total:,}</td></tr>'
    )
    return f'<table class="datatable">{head}{body}</table>'


def _page(*tables: str) -> str:
    banner = '<table class="datatable"><tr><td class="resultsHeader">11/21/2026 11:42:41 AM</td></tr></table>'
    return (
        "<html><body>New York State Unofficial Election Night Results"
        + banner
        + "".join(tables)
        + "</body></html>"
    )


def test_party_lines_are_kept_and_fusion_is_summed_per_candidate() -> None:
    page = _page(
        _table("All Counties", 1_500, 300, 1_100, 20),
        _table("Part of Suffolk", 1_000, 200, 700, 15),
        _table("Part of Nassau", 500, 100, 400, 5),
    )
    long = ny.parse_page(page, "test")
    assert len(long) == 12 and set(long.row_type) == {"candidate", "blank"}
    assert long.eds_total.eq(4).all() and long.active_registered_voters.eq(1_000).all()
    people = ny.by_candidate(long).set_index(["county", "candidate"])
    assert people.loc[("All Counties", "Ann A"), "votes"] == 1_800
    assert people.loc[("All Counties", "Ann A"), "party"] == "DEMOCRAT"
    assert people.loc[("All Counties", "Ann A"), "party_lines"] == "DEM+WOR"
    assert people.loc[("Part of Nassau", "Bob B"), "party"] == "REPUBLICAN"
    assert ny.page_status(page)["labelled"] == "unofficial"
    assert ny.page_status(page)["site_last_updated"] == "11/21/2026 11:42:41 AM"


def test_a_table_that_misses_its_printed_total_is_refused() -> None:
    with pytest.raises(ValueError, match="do not add up to Total Votes"):
        ny.parse_page(_page(_table("All Counties", 10, 1, 5, 0, total=99)), "test")


def test_counties_that_miss_the_statewide_row_are_refused() -> None:
    page = _page(
        _table("All Counties", 1_500, 300, 1_100, 20), _table("Part of Suffolk", 1_000, 200, 700, 15)
    )
    with pytest.raises(ValueError, match="differ from All Counties"):
        ny.parse_page(page, "test")
