"""Texas Official Canvass Report: visual rows of the rotated tabulation, checked against Total (synthetic)."""

from pathlib import Path

import pytest

from election_prediction.data import state_extraction as se
from election_prediction.data.state_layouts import tx

FURNITURE = [
    "Texas Secretary of State",
    "Official Canvass Report",
    "2026 NOVEMBER GENERAL ELECTION",
    "November 03, 2026",
    "VOTER",
    "OFFICE NAME CANVASS TURNOUT",
    "CANVASS",
    "REGISTRATION",
    "VOTES PERCENT",
    "COUNT",
]
PAGE_END = "12/02/2026 09:21 AM Page 1 of 2"
SENATE = [
    "U. S. SENATOR 10,000 52.00 %",
    "LIB BEE LIB 190 3.65 %",
    "SEN ARR REP 2,600 50.00 %",
    "SEN DEE (I) DEM 2,400 46.15 %",
    "WRIGHT INN WRI 10 0.19 %",
    "Total 5,200",
]
HOUSE_1 = [
    "U. S. REPRESENTATIVE DISTRICT 1 10,000 5.00 %",
    "ARR EE (I) REP 200 40.00 %",
    PAGE_END,  # the page breaks inside the contest: furniture, then the heading again
    *FURNITURE,
    "U. S. REPRESENTATIVE DISTRICT 1 10,000 5.00 %",
    "A VERY LONG NAME THAT WRAPS ONTO",  # a wrapped name: the votes are on the row below
    "A SECOND ROW DEM 300 60.00 %",
    "Total 500",
]
HOUSE_12 = [
    "U. S. REPRESENTATIVE DISTRICT 12 10,000 1.00 %",
    "SOL OH DEM 100 100.00 %",
    "Total 100",
]
GOVERNOR = [
    "GOVERNOR 10,000 52.00 %",
    "GOV ARR REP 2,000 40.00 %",
    "GOV DEE DEM 3,000 60.00 %",
    "Total 5,000",
]
REPORT = [*FURNITURE, *SENATE, *GOVERNOR, *HOUSE_1, *HOUSE_12, "12/02/2026 09:21 AM Page 2 of 2"]


def _by_race(rows: list[dict]) -> dict:
    return {(r["office"], r["district_num"]): r for r in rows}


def _votes(row: dict) -> tuple[int, int, int]:
    return row["dem_votes"], row["rep_votes"], row["other_votes"]


def _swap(rows: list[str], old: str, new: str) -> list[str]:
    assert rows.count(old) == 1
    return [new if row == old else row for row in rows]


def test_federal_contests_are_kept_and_checked_against_their_total_rows() -> None:
    races = _by_race(tx.texas_rows(REPORT, source="canvass.pdf"))
    assert set(races) == {("us_senate", None), ("us_house", 1), ("us_house", 12)}  # not the governor
    senate, first, twelfth = races[("us_senate", None)], races[("us_house", 1)], races[("us_house", 12)]
    assert _votes(senate) == (2400, 2600, 200)  # LIB 190 + write-in 10
    assert senate["winner_party"] == "REPUBLICAN"
    assert _votes(first) == (300, 200, 0)
    assert first["winner_party"] == "DEMOCRAT"
    assert _votes(twelfth) == (100, 0, 0)
    assert twelfth["winner_party"] == "DEMOCRAT"
    assert {r["state_po"] for r in races.values()} == {"TX"}


@pytest.mark.parametrize(
    ("heading", "race"),
    [
        ("U.S. SENATOR 10,000 1.00 %", ("us_senate", None)),
        ("U. S. REPRESENTATIVE, DISTRICT 7 10,000 1.00 %", ("us_house", 7)),
        ("U.S. REPRESENTATIVE DISTRICT 38", ("us_house", 38)),
    ],
)
def test_office_headings_are_read_with_or_without_the_space_and_comma(heading: str, race: tuple) -> None:
    (row,) = tx.texas_rows([heading, "ARR EE REP 7 70.00 %", "DEE EM DEM 3 30.00 %", "Total 10"])
    assert (row["office"], row["district_num"]) == race
    assert _votes(row) == (3, 7, 0)


def test_a_special_election_for_the_same_seat_is_skipped() -> None:
    special = [
        "U. S. REPRESENTATIVE DISTRICT 12 - UNEXPIRED TERM 10,000 1.00 %",
        "SPE SHALL REP 60 60.00 %",
        "SOL OH DEM 40 40.00 %",
        "Total 100",
        "SPECIAL ELECTION U. S. SENATOR 10,000 1.00 %",
        "SPE SHALL REP 9 100.00 %",
        "Total 9",
    ]
    races = _by_race(tx.texas_rows([*REPORT, *special]))
    assert len(races) == 3
    assert _votes(races[("us_house", 12)]) == (100, 0, 0)
    assert _votes(races[("us_senate", None)]) == (2400, 2600, 200)


def test_candidates_that_do_not_add_up_to_the_total_row_are_refused() -> None:
    with pytest.raises(
        ValueError, match="us_senate: candidates do not add up to the printed Total \\(5300\\)"
    ):
        tx.texas_rows(_swap(REPORT, "Total 5,200", "Total 5,300"), source="canvass.pdf")
    # A candidate row that cannot be read is not counted, so the total no longer matches.
    with pytest.raises(ValueError, match="us_house 12: candidates do not add up to the printed Total"):
        tx.texas_rows(_swap(REPORT, "SOL OH DEM 100 100.00 %", "SOL OH DEM 100"), source="canvass.pdf")
    with pytest.raises(ValueError, match="candidates do not add up to the printed Total \\(5200\\)"):
        tx.texas_rows(_swap(REPORT, "LIB BEE LIB 190 3.65 %", "LIB BEE LIB 180 3.65 %"))


def test_a_missing_total_row_is_refused() -> None:
    # The next contest's heading arrives while this one is still open.
    rows = [row for row in REPORT if row != "Total 500"]
    with pytest.raises(
        ValueError,
        match="canvass.pdf: 'U. S. REPRESENTATIVE DISTRICT 1 10,000 5.00 %' has no Total row "
        "before 'U. S. REPRESENTATIVE DISTRICT 12 10,000 1.00 %'",
    ):
        tx.texas_rows(rows, source="canvass.pdf")
    with pytest.raises(ValueError, match="\\('us_house', 12\\) has no Total row"):
        tx.texas_rows([*SENATE, *HOUSE_12[:-1]], source="canvass.pdf")


def test_a_federal_contest_is_not_lost_behind_a_contest_left_open() -> None:
    # A state contest without its Total row: the federal contest after it would be skipped
    # as part of it, and its Total row would close both.
    with pytest.raises(
        ValueError,
        match="'GOVERNOR 10,000 52.00 %' has no Total row before 'U. S. REPRESENTATIVE DISTRICT 12",
    ):
        tx.texas_rows([*SENATE, *GOVERNOR[:-1], *HOUSE_12], source="canvass.pdf")
    # A stray row at the top of a page opens a contest that nothing closes.
    with pytest.raises(
        ValueError, match="'A STRAY ROW' has no Total row before 'U. S. SENATOR 10,000 52.00 %'"
    ):
        tx.texas_rows(["A STRAY ROW", *SENATE, *HOUSE_12])
    # A federal heading is refused there even when its row carries no figures.
    with pytest.raises(ValueError, match="has no Total row before 'U.S. REPRESENTATIVE DISTRICT 38'"):
        tx.texas_rows(
            [*GOVERNOR[:-1], "U.S. REPRESENTATIVE DISTRICT 38", "SOL OH DEM 5,000 100.00 %", "Total 5,000"]
        )
    with pytest.raises(ValueError, match="has no Total row before 'U. S. SENATOR'"):
        tx.texas_rows([*HOUSE_12[:-1], "U. S. SENATOR", "Total 100"])


def test_the_page_footer_is_furniture_either_way_round() -> None:
    # Printed page number first at the top of a page, it must not open a contest.
    rows = ["Page 12 of 90 12/02/2026 09:21 AM", *FURNITURE, *HOUSE_12, "Page 13 of 90 12/02/2026 09:21 AM"]
    (row,) = tx.texas_rows(rows)
    assert (row["office"], row["district_num"], _votes(row)) == ("us_house", 12, (100, 0, 0))


@pytest.mark.parametrize(
    "bad",
    [
        "DEE DOE 2,400 46.15 %",  # no party code: the surname must not be read as one
        "SEN DEE (I) XYZ 2,400 46.15 %",  # a code the report does not use
        "SEN DEE (I) Dem 2,400 46.15 %",
        "SEN DEE (I) DEMOCRAT 2,400 46.15 %",
    ],
)
def test_a_candidate_row_without_a_known_party_code_is_refused(bad: str) -> None:
    rows = _swap(REPORT, "SEN DEE (I) DEM 2,400 46.15 %", bad)
    with pytest.raises(
        ValueError, match="canvass.pdf: 'U. S. SENATOR 10,000 52.00 %' has no Total row before"
    ) as e:
        tx.texas_rows(rows, source="canvass.pdf")
    assert repr(bad) in str(e.value) and "a party code the report uses" in str(e.value)
    # The same holds in a contest that is not kept: its rows decide where the next one starts.
    with pytest.raises(
        ValueError, match="'GOVERNOR 10,000 52.00 %' has no Total row before 'GOV DEE 3,000 60.00 %'"
    ):
        tx.texas_rows(_swap(REPORT, "GOV DEE DEM 3,000 60.00 %", "GOV DEE 3,000 60.00 %"))


def test_every_party_code_of_the_report_is_read() -> None:
    codes = ["DEM", "GRE", "IND", "LIB", "REP", "WRI"]
    assert sorted(tx._PARTIES) == codes
    rows = ["U. S. SENATOR 10,000 1.00 %", *(f"CAN {code} {code} 10 16.67 %" for code in codes), "Total 60"]
    (row,) = tx.texas_rows(rows)
    assert _votes(row) == (10, 10, 40)


def test_a_total_row_outside_a_contest_is_refused() -> None:
    with pytest.raises(ValueError, match="'Total' row outside a contest: 'Total 9'"):
        tx.texas_rows([*SENATE, "Total 9", *HOUSE_12])


def test_a_contest_that_appears_twice_is_refused() -> None:
    with pytest.raises(ValueError, match="us_house 12: contest appears twice"):
        tx.texas_rows([*REPORT, *HOUSE_12], source="canvass.pdf")


def test_a_report_without_a_federal_contest_is_refused() -> None:
    with pytest.raises(ValueError, match="canvass.pdf: no U.S. House or Senate contest found"):
        tx.texas_rows([*FURNITURE, *GOVERNOR], source="canvass.pdf")


def _pdf(path: Path, pages: list[list[tuple[str, str]]]) -> None:
    """A minimal PDF: each page is a list of (text matrix, text) runs in one built-in font."""
    kids = " ".join(f"{4 + 2 * n} 0 R" for n in range(len(pages)))
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>".encode(),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    for n, runs in enumerate(pages):
        stream = "\n".join(f"BT /F1 10 Tf {matrix} Tm ({text}) Tj ET" for matrix, text in runs).encode()
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 845 595] /Rotate 90 "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {5 + 2 * n} 0 R >>".encode()
        )
        objects.append(b"<< /Length %d >>\nstream\n%s\nendstream" % (len(stream), stream))
    body, offsets = b"%PDF-1.4\n", []
    for number, content in enumerate(objects, start=1):
        offsets.append(len(body))
        body += b"%d 0 obj\n%s\nendobj\n" % (number, content)
    xref = b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    xref += b"".join(b"%010d 00000 n \n" % offset for offset in offsets)
    trailer = b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, len(body))
    path.write_bytes(body + xref + trailer)


def _rotated(row: float, across: float) -> str:
    """Text matrix of a run on the rotated tabulation pages: rows run along x, cells along y."""
    return f"0 10 -10 0 {row} {across}"


PAGES = [
    [("12 0 0 12 72 500", "STATEMENT OF CANVASS U. S. SENATOR")],  # upright statement page: not read
    [
        (_rotated(31.14, 235), "Texas Secretary of State"),
        (_rotated(140.78, 376.2), "PERCENT"),  # cells arrive in any order
        (_rotated(140.78, 306.1), "VOTES"),
        (_rotated(160.4, 380), "52.00 %"),
        (_rotated(160.2, 20), "U. S. SENATOR"),
        (_rotated(160.2, 300), "10,000"),
        (_rotated(184, 300), "2,600"),
        (_rotated(184, 380), "52.00 %"),
        (_rotated(184, 200), "REP"),
        (_rotated(184, 20), "SEN  ARR"),
        (_rotated(172, 20), "SEN DEE (I)"),
        (_rotated(172, 200), "DEM"),
        (_rotated(172, 300), "2,400"),
        (_rotated(172, 380), "48.00 %"),
        (_rotated(196, 20), "Total"),
        (_rotated(196, 300), "5,000"),
        (_rotated(560, 20), "12/02/2026 09:21 AM"),
        (_rotated(560, 500), "Page 1 of 2"),
    ],
    [
        (_rotated(160, 20), "U. S. REPRESENTATIVE DISTRICT 4"),
        (_rotated(172, 20), "ARR EE"),
        (_rotated(172, 200), "REP"),
        (_rotated(172, 300), "70"),
        (_rotated(172, 380), "70.00 %"),
        (_rotated(184, 20), "DEE EM"),
        (_rotated(184, 200), "DEM"),
        (_rotated(184, 300), "30"),
        (_rotated(184, 380), "30.00 %"),
        (_rotated(196, 20), "Total"),
        (_rotated(196, 300), "100"),
    ],
]


def test_visual_rows_rebuild_each_printed_row_from_the_rotated_runs(tmp_path: Path) -> None:
    path = tmp_path / "statement-of-canvass.pdf"
    _pdf(path, PAGES)
    assert tx.visual_rows(path) == [
        "Texas Secretary of State",
        "VOTES PERCENT",
        "U. S. SENATOR 10,000 52.00 %",
        "SEN DEE (I) DEM 2,400 48.00 %",
        "SEN ARR REP 2,600 52.00 %",
        "Total 5,000",
        "12/02/2026 09:21 AM Page 1 of 2",
        "U. S. REPRESENTATIVE DISTRICT 4",
        "ARR EE REP 70 70.00 %",
        "DEE EM DEM 30 30.00 %",
        "Total 100",
    ]


def test_the_pdf_is_read_through_the_registered_parser(tmp_path: Path) -> None:
    path = tmp_path / "statement-of-canvass.pdf"
    _pdf(path, PAGES)
    out = se.extract("TX", [path])
    assert list(out["district_num"].astype("Int64").fillna(-1)) == [4, -1]
    assert list(out["dem_votes"]) == [30, 2400]
    assert list(out["rep_votes"]) == [70, 2600]
    assert list(out["winner_party"]) == ["REPUBLICAN", "REPUBLICAN"]


def test_printed_rows_are_the_header_year_and_status_word() -> None:
    assert tx.printed_rows(REPORT) == ({2026}, {"official"})
    # The title row and the election date row are both read; the footer's print date is not.
    title = [row.replace("2026 NOVEMBER GENERAL", "2024 NOVEMBER GENERAL") for row in REPORT]
    assert tx.printed_rows(title) == ({2024, 2026}, {"official"})
    earlier = [row.replace("November 03, 2026", "November 05, 2024") for row in title]
    assert "12/02/2026 09:21 AM Page 2 of 2" in earlier
    assert tx.printed_rows(earlier) == ({2024}, {"official"})
    unofficial = [row.replace("Official Canvass", "Unofficial Canvass") for row in REPORT]
    assert tx.printed_rows(unofficial) == ({2026}, {"unofficial"})
    assert tx.printed_rows(["Texas Secretary of State", *SENATE]) == (set(), set())
    with pytest.raises(ValueError, match="notes.pdf: not a Texas Secretary of State canvass report"):
        tx.printed_rows(["Official Canvass Report", "2026 NOVEMBER GENERAL ELECTION"], source="notes.pdf")


def test_printed_facts_are_read_through_the_registered_reader(tmp_path: Path) -> None:
    header = [
        (_rotated(31, 235), "Texas Secretary of State"),
        (_rotated(43, 235), "Official Canvass Report"),
        (_rotated(55, 235), "2026 NOVEMBER GENERAL ELECTION"),
        (_rotated(67, 235), "November 03, 2026"),
    ]
    path, bare = tmp_path / "statement-of-canvass.pdf", tmp_path / "bare.pdf"
    _pdf(path, [PAGES[0], [*header, *PAGES[1][1:]], PAGES[2]])
    _pdf(bare, PAGES)  # the tabulation without its title rows
    assert se.printed_facts("TX", [path]) == {"election_years": {2026}, "label": "official"}
    assert se.printed_facts("TX", [bare]) == {}
    assert se.printed_facts("TX", [bare, path]) == {"election_years": {2026}, "label": "official"}
    _pdf(bare, PAGES[:1])  # only an upright page: no tabulation rows at all
    with pytest.raises(ValueError, match="bare.pdf: not a Texas Secretary of State canvass report"):
        se.printed_facts("TX", [bare])
