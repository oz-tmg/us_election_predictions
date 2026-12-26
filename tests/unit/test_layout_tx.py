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
REPORT = [
    *FURNITURE,
    *SENATE,
    *GOVERNOR,
    *HOUSE_1,
    *HOUSE_12,
    "Total Races 4",
    "12/02/2026 09:21 AM Page 2 of 2",
]
#: The 2024 print: another election name and total wording, and percentages without trailing zeros.
REPORT_2024 = [
    "Texas Secretary of State",
    "Official Canvass Report",
    "2024 NOVEMBER 5TH GENERAL ELECTION",
    "November 05, 2024",
    *FURNITURE[4:],
    "PRESIDENT/VICE-PRESIDENT 20,000 50 %",
    "PRES ARR/VICE ARR REP 9,999 99.99 %",
    "PRES INN/VICE INN WRI 1 0.01 %",
    "Total Votes 10,000",
    "U. S. SENATOR 20,000 50 %",
    "SEN ARR (I) REP 5,000 50 %",
    "SEN DEE DEM 4,860 48.6 %",
    "LIB BEE LIB 140 1.4 %",
    "WRIGHT INN WRI 0 0 %",
    "Total Votes 10,000",
    "U. S. REPRESENTATIVE DISTRICT 9 20,000 1.5 %",
    "SOL OH (I) DEM 300 100 %",
    "Total Votes 300",
    "Page 1 of 1",
    "01/07/2025 10:42 AM",
]
REPORT_2024.insert(-2, "Total Offices = 3")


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
        "U. S. SENATOR - UNEXPIRED TERM 10,000 1.00 %",
        "SPE SHALL REP 9 100.00 %",
        "Total 9",
    ]
    races = _by_race(tx.texas_rows([*REPORT, *special]))
    assert len(races) == 3
    assert _votes(races[("us_house", 12)]) == (100, 0, 0)
    assert _votes(races[("us_senate", None)]) == (2400, 2600, 200)
    # The ending on a second row would leave the first row reading as the regular contest.
    wrapped = ["U. S. REPRESENTATIVE DISTRICT 7 10,000 1.00 %", "UNEXPIRED TERM", *special[1:4]]
    with pytest.raises(
        ValueError, match="'U. S. REPRESENTATIVE DISTRICT 7 10,000 1.00 %' goes on in a second row, 'UNEXP"
    ):
        tx.texas_rows(wrapped)


@pytest.mark.parametrize(
    "title",
    [
        "SPECIAL ELECTION U. S. SENATOR",
        "U. S. SENATOR, UNEXPIRED TERM",
        "U. S. REPRESENTATIVE DISTRICT 12 - UNEXPIRED",
        "U. S. REPRESENTATIVE DISTRICT 12 A",
        "U. S. REPRESENTATIVE",
        "UNITED STATES SENATOR",
        "UNITED STATES REPRESENTATIVE DISTRICT 12",
        "US REPRESENTATIVE DISTRICT 12",
        "REPRESENTATIVE DISTRICT 12",
        "CONGRESSIONAL DISTRICT 12",
        "United States Senator",
        "Representative District 12",
        "SENATE",
        "HOUSE OF REPRESENTATIVES, DISTRICT 12",
        "MEMBER, HOUSE DISTRICT 12",
        "REP. DISTRICT 12",
    ],
)
def test_a_federal_title_in_other_words_is_refused(title: str) -> None:
    rows = [f"{title} 10,000 1.00 %", "SOL OH DEM 100 100.00 %", "Total 100"]
    with pytest.raises(ValueError, match="is not a federal contest title the report is known to use"):
        tx.texas_rows([*HOUSE_12, *rows], source="canvass.pdf")


def test_the_contests_of_the_state_are_passed_over() -> None:
    titles = [
        "STATE SENATOR, DISTRICT 9 10,000 1.00 %",
        "STATE REPRESENTATIVE DISTRICT 12 10,000 1.00 %",
        "MEMBER, STATE BOARD OF EDUCATION, 10,000 1.00 %",
    ]
    state = [row for title in titles for row in (title, "SOL OH DEM 100 100.00 %", "Total 100")]
    state.insert(7, "DISTRICT 13 - UNEXPIRED TERM")
    assert tx.texas_rows([*state, *HOUSE_12]) == tx.texas_rows(HOUSE_12)


def test_the_2024_wording_is_read() -> None:
    races = _by_race(tx.texas_rows(REPORT_2024, source="canvass.pdf"))
    assert set(races) == {("us_senate", None), ("us_house", 9)}
    assert _votes(races[("us_senate", None)]) == (4860, 5000, 140)
    assert _votes(races[("us_house", 9)]) == (300, 0, 0)
    assert races[("us_house", 9)]["winner_party"] == "DEMOCRAT"
    tx.check_complete(REPORT_2024)
    assert tx.printed_rows(REPORT_2024) == ({2024}, {"official"})


@pytest.mark.parametrize("total", ["Totals 300", "Total Vote 300", "Total votes 300", "300 Total Votes"])
def test_a_total_row_in_other_words_is_not_taken_for_one(total: str) -> None:
    with pytest.raises(ValueError, match="'U. S. REPRESENTATIVE DISTRICT 9 20,000 1.5 %' has no Total row"):
        tx.texas_rows(_swap(REPORT_2024, "Total Votes 300", total))


def test_votes_that_are_not_the_printed_percentage_are_refused() -> None:
    # The votes of two candidates changed over still add up to the total.
    rows = _swap(REPORT_2024, "SEN DEE DEM 4,860 48.6 %", "SEN DEE DEM 140 48.6 %")
    rows = _swap(rows, "LIB BEE LIB 140 1.4 %", "LIB BEE LIB 4,860 1.4 %")
    with pytest.raises(ValueError, match="us_senate: a candidate's votes are not the printed percentage"):
        tx.texas_rows(rows, source="canvass.pdf")


def test_a_candidate_row_that_has_lost_its_heading_is_refused() -> None:
    rows = [row for row in REPORT if not row.startswith("U. S. REPRESENTATIVE DISTRICT 12")]
    with pytest.raises(ValueError, match="candidate row outside a contest: 'SOL OH DEM 100 100.00 %'"):
        tx.texas_rows(rows, source="canvass.pdf")


def test_a_heading_that_has_lost_its_title_is_refused() -> None:
    """On the rotated pages title and figures are two text runs: the figures alone still open a contest."""
    for report, title in (
        (REPORT, "U. S. REPRESENTATIVE DISTRICT 12 "),
        (REPORT_2024, "U. S. REPRESENTATIVE DISTRICT 9 "),
    ):
        rows = [row.removeprefix(title) for row in report]
        assert rows != report
        with pytest.raises(ValueError, match="canvass.pdf: a contest heading has figures but no title: '"):
            tx.texas_rows(rows, source="canvass.pdf")


def test_the_pages_and_contests_must_be_as_many_as_the_report_prints() -> None:
    tx.check_complete(REPORT)
    first, last = PAGE_END, "12/02/2026 09:21 AM Page 2 of 2"
    for lost in (first, last):
        with pytest.raises(ValueError, match="canvass.pdf: the page footers do not run from the first"):
            tx.check_complete([row for row in REPORT if row != lost], source="canvass.pdf")
    for rows in ([*REPORT, last], _swap(REPORT, last, "12/02/2026 09:21 AM Page 2 of 3"), SENATE):
        with pytest.raises(ValueError, match="the page footers do not run from the first page to the last"):
            tx.check_complete(rows)
    with pytest.raises(ValueError, match="4 contests were read, and the report counts \\[5\\]"):
        tx.check_complete(_swap(REPORT, "Total Races 4", "Total Races 5"))
    with pytest.raises(ValueError, match="2 contests were read, and the report counts \\[3\\]"):
        tx.check_complete([row for row in REPORT_2024 if row != "Total Votes 300"])
    with pytest.raises(ValueError, match="4 contests were read, and the report counts none"):
        tx.check_complete([row for row in REPORT if row != "Total Races 4"])
    # The count at the end does not hide a contest left open.
    with pytest.raises(ValueError, match="has no Total row before 'Total Races 4'"):
        tx.texas_rows([row for row in REPORT if row != "Total 100"])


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
        (_rotated(220, 20), "Total Races 2"),
        (_rotated(560, 20), "12/02/2026 09:21 AM"),
        (_rotated(560, 500), "Page 2 of 2"),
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
        "Total Races 2",
        "12/02/2026 09:21 AM Page 2 of 2",
    ]


def _upright(across: float, height: float) -> str:
    """Text matrix of a run on the upright pages of 2024: rows run down the page."""
    return f"10 0 0 10 {across} {height}"


def _page_2024(number: int, of: int, *contests: list[tuple[float, float, str]]) -> list[tuple[str, str]]:
    """An upright page; the runs arrive as in the real file, column headings before the page's title."""
    runs = [
        (20, 714.2, "OFFICE NAME"),
        (292.78, 712.95, "CANVASS"),
        (306.1, 701.45, "VOTES"),
        (376.78, 712.95, "CANVASS"),
        (376.22, 701.45, "PERCENT"),
        (481.44, 718.7, "VOTER"),
        (439.21, 707.2, "REGISTRATION"),
        (480.89, 695.7, "COUNT"),
        (525, 714.2, "TURNOUT"),
        (235.35, 810.54, "Texas Secretary of State"),
        (235.84, 776.54, "Official Canvass Report"),
        (171.15, 759.54, "2024 NOVEMBER 5TH GENERAL ELECTION"),
        (248.34, 742.54, "November 05, 2024"),
        *(run for contest in contests for run in contest),
        (266.34, 28.54, f"Page {number} of"),
        (313, 28.54, str(of)),
        (30, 25.44, "01/07/2025 10:42 AM"),
    ]
    return [(_upright(across, height), text) for across, height, text in runs]


SENATE_2024 = [
    (20, 666.45, "U. S. SENATOR"),
    (472, 666.45, "20,000"),
    (540, 666.45, "50 %"),
    (20, 639.45, "SEN ARR"),
    (202, 639.45, "REP"),
    (307.5, 639.45, "5,140"),
    (390.67, 639.45, "51.4 %"),
    (20, 617.45, "SEN DEE"),
    (202, 617.45, "DEM"),
    (307.5, 617.45, "4,860"),
    (390.67, 617.45, "48.6 %"),
    (286, 587.94, "10,000"),  # the figure comes before the words of the total row
    (173, 587.94, "Total Votes"),
]
HOUSE_2024 = [
    (20, 666.45, "U. S. REPRESENTATIVE DISTRICT 9"),
    (472, 666.45, "20,000"),
    (545, 666.45, "1.5 %"),
    (20, 639.45, "SOL OH (I)"),
    (202, 639.45, "DEM"),
    (307.5, 639.45, "300"),
    (398.17, 639.45, "100 %"),
    (301, 610.94, "300"),
    (173, 610.94, "Total Votes"),
    (20, 560, "Total Offices = 2"),
]
PAGES_2024 = [_page_2024(1, 2, SENATE_2024), _page_2024(2, 2, HOUSE_2024)]


def test_the_upright_pages_of_2024_are_read(tmp_path: Path) -> None:
    path = tmp_path / "OfficialCanvassReport.pdf"
    _pdf(path, PAGES_2024)
    rows = tx.visual_rows(path)
    assert rows[:4] == [
        "Texas Secretary of State",
        "Official Canvass Report",
        "2024 NOVEMBER 5TH GENERAL ELECTION",
        "November 05, 2024",
    ]
    assert [row for row in rows if not tx._FURNITURE.match(row)] == [
        "U. S. SENATOR 20,000 50 %",
        "SEN ARR REP 5,140 51.4 %",
        "SEN DEE DEM 4,860 48.6 %",
        "Total Votes 10,000",
        "U. S. REPRESENTATIVE DISTRICT 9 20,000 1.5 %",
        "SOL OH (I) DEM 300 100 %",
        "Total Votes 300",
        "Total Offices = 2",
    ]
    out = se.extract("TX", [path])
    assert list(out["dem_votes"]) == [300, 4860]
    assert list(out["rep_votes"]) == [0, 5140]
    assert se.printed_facts("TX", [path]) == {"election_years": {2024}, "label": "official"}


def test_an_upright_page_that_is_missing_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "OfficialCanvassReport.pdf"
    for pages in (PAGES_2024[:1], PAGES_2024[1:], [PAGES_2024[0], *PAGES_2024]):
        _pdf(path, pages)
        with pytest.raises(ValueError, match="page footers|appears twice"):
            se.extract("TX", [path])
    # A page without the report's titles is passed over, and then its number is missing.
    bare = [run for run in PAGES_2024[1] if run[1] != "Official Canvass Report"]
    _pdf(path, [PAGES_2024[0], bare])
    with pytest.raises(ValueError, match="the page footers do not run from the first page to the last"):
        se.extract("TX", [path])


def _moved(page: list[tuple[str, str]], text: str, *places: str) -> list[tuple[str, str]]:
    """``page`` with the runs reading ``text`` put, one after another, at other places."""
    left = list(places)
    out = [(left.pop(0) if run == text and left else matrix, run) for matrix, run in page]
    assert not left
    return out


def test_figures_are_checked_against_the_column_headings(tmp_path: Path) -> None:
    path = tmp_path / "OfficialCanvassReport.pdf"

    def refused(page: list[tuple[str, str]], message: str) -> None:
        _pdf(path, [page])
        with pytest.raises(ValueError, match=f"OfficialCanvassReport.pdf: {message}"):
            tx.visual_rows(path)

    page = PAGES_2024[0]
    refused([run for run in page if run[1] != "VOTES"], "the column headings of a page are not those")
    refused([*page, (_upright(560, 690), "TURNOUT")], "the column headings of a page are not those")
    # The percentage and the registration columns change places.
    swapped = _moved(page, "REGISTRATION", _upright(376.22, 707.2))
    swapped = _moved(swapped, "PERCENT", _upright(480, 701.45))
    refused(
        _moved(swapped, "CANVASS", _upright(292.78, 712.95), _upright(480, 712.95)), "the columns of a page"
    )
    # A candidate's votes under the registration count, an office's turnout under the percentage.
    message = "the figures of 'SEN DEE DEM 48.6 % 4,860' are not under the headings expected"
    refused(_moved(page, "4,860", _upright(472, 617.45)), message)
    message = "the figures of 'U. S. SENATOR 50 % 20,000' are not under the headings expected"
    refused(_moved(page, "50 %", _upright(390.67, 666.45)), message)
    # An office whose last word is a party code is still an office.
    office = [(matrix, "OFFICE REP" if text == "U. S. SENATOR" else text) for matrix, text in page]
    refused(office, "the figures of 'OFFICE REP 20,000 50 %' are not under the headings expected")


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
