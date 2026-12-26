"""Missouri "Results by County" text layer and the per-file choice of Missouri reader (synthetic)."""

from pathlib import Path

import pypdf
import pytest

from election_prediction.data import state_extraction as se
from election_prediction.data import state_parsers
from election_prediction.data.state_layouts import mo_county

TOP = ["Missouri Office of Secretary of State", "OFFICIAL RESULTS", "General Election - November 3, 2026"]
PARTIES_1 = "Republican Democratic Libertarian"
NAMES_1 = "Arr Ee Dee Em Ell Bee Total"
PARTIES_2 = "Republican Democratic Libertarian Write-In"
NAMES_2 = "Arr Two Dee Two Ell Two Wright Inn Total"
# A state office that runs on to other pages: pages without a federal contest are not read.
STATE_PAGE = [*TOP, PARTIES_1, "Aud Arr Aud Dee Aud Ell Total", "Alpha 10 5 1 99", "Auditor"]
# Two tables, then their contest names in the same order; the second table runs on. The
# "St. Louis City" row is what confirms that the first table is District 1.
HOUSE_PAGE = [
    *TOP,
    PARTIES_1,
    NAMES_1,
    "Alpha 100 300 10 410",
    "St. Louis City 50 200 5 255",
    "Total 150 500 15 665",
    PARTIES_2,
    NAMES_2,
    "Gamma 400 100 20 3 523",
    "De Delta 250 50 5 0 305",
    "U.S. Representative",
    "District 1",
    "U.S. Representative",
    "District 2",
]
# The continuation prints the contest name before its rows.
CONTINUED_PAGE = [
    *TOP,
    PARTIES_2,
    NAMES_2,
    "U.S. Representative",
    "District 2",
    "Epsilon 50 100 5 1 156",
    "Total 700 250 30 4 984",
]
# The contest name can also be printed straight after the name row's "Total".
SENATE_PAGE = [
    *TOP,
    "Republican Democratic Better Party Independent",
    "Sen Arr Sen Dee Sen Bee Sen Eye TotalU.S. Senator",
    "Alpha 300 280 15 5 600",
    "Gamma 200 240 5 5 450",
    "Total 500 520 20 10 1050",
]
PAGES = [STATE_PAGE, HOUSE_PAGE, CONTINUED_PAGE, SENATE_PAGE]


def _by_race(rows: list[dict]) -> dict:
    return {(r["office"], r["district_num"]): r for r in rows}


def _votes(row: dict) -> tuple[int, int, int]:
    return row["dem_votes"], row["rep_votes"], row["other_votes"]


def _swap(page: list[str], old: str, *new: str) -> list[str]:
    assert old in page
    return [line for ln in page for line in (new if ln == old else (ln,))]


def test_tables_are_paired_with_contest_names_and_checked_against_the_total_row() -> None:
    races = _by_race(mo_county.missouri_county_pages(PAGES, source="county.pdf"))
    assert set(races) == {("us_house", 1), ("us_house", 2), ("us_senate", None)}  # not the auditor
    first, second, senate = races[("us_house", 1)], races[("us_house", 2)], races[("us_senate", None)]
    assert _votes(first) == (500, 150, 15)
    assert first["winner_party"] == "DEMOCRAT"
    assert _votes(second) == (250, 700, 34)  # over two pages; Libertarian and write-in are other
    assert second["winner_party"] == "REPUBLICAN"
    assert _votes(senate) == (520, 500, 30)  # a two-word party name and an independent
    assert senate["winner_party"] == "DEMOCRAT"
    assert all(r["state_po"] == "MO" for r in races.values())


def test_the_votes_are_the_printed_total_row_by_header_party() -> None:
    page = [
        *TOP,
        "Democratic Republican Republican Write-In Write-In",
        "Dee Em Arr Ee Arr Too Wright Inn Rita Inn Total",
        "Alpha 45 30 25 0 1 101",
        "Total 45 30 25 0 1 101",
        "U.S. Senator",
    ]
    (row,) = mo_county.missouri_county_pages([page])
    assert _votes(row) == (45, 55, 1)
    assert row["winner_party"] == "DEMOCRAT"  # the top single column, not the party total


def test_a_contest_name_joined_to_the_name_row_takes_the_district_line_after_it() -> None:
    page = [*TOP, PARTIES_1, NAMES_1 + "U.S. Representative", "District 7", "Alpha 100 300 10 410"]
    (row,) = mo_county.missouri_county_pages([[*page, "Total 100 300 10 410"]])
    assert (row["office"], row["district_num"]) == ("us_house", 7)
    assert _votes(row) == (300, 100, 10)


def test_unofficial_and_other_election_headings_are_page_furniture() -> None:
    top = [
        "Missouri Office of Secretary of State",
        "UNOFFICIAL RESULTS",
        "Special General Election - August 4, 2026",
    ]
    pages = [[*top, *page[len(TOP) :]] for page in PAGES]
    assert mo_county.missouri_county_pages(pages) == mo_county.missouri_county_pages(PAGES)


def test_a_page_whose_tables_and_contest_names_differ_in_number_is_refused() -> None:
    with pytest.raises(ValueError, match="county.pdf page 2: 2 tables but 1 contest names"):
        mo_county.missouri_county_pages([STATE_PAGE, HOUSE_PAGE[:-2]], source="county.pdf")
    with pytest.raises(ValueError, match="page 1: 1 tables but 2 contest names"):
        mo_county.missouri_county_pages([[*SENATE_PAGE, "Auditor"]])
    # A county row with a thousands separator is not a county row.
    with pytest.raises(ValueError, match="page 1: 1 tables but 2 contest names"):
        mo_county.missouri_county_pages(
            [_swap(SENATE_PAGE, "Total 500 520 20 10 1050", "Total 500 520 20 10 1,050")]
        )


def _two_tables(first: list[str], second: list[str], *names: str) -> list[str]:
    """A page of two complete three-column tables, then the contest names as given."""
    return [*TOP, PARTIES_1, NAMES_1, *first, PARTIES_1, "Arr Too Dee Too Ell Too Total", *second, *names]


CITY_ROWS = ["Alpha 100 300 10 410", "St. Louis City 50 200 5 255", "Total 150 500 15 665"]
OTHER_ROWS = ["Gamma 400 100 20 520", "Total 400 100 20 520"]
SHARED = "2 tables share the page and no St. Louis City row confirms which contest name belongs to which"


def test_contest_names_printed_in_the_other_order_than_their_tables_are_refused() -> None:
    house = "U.S. Representative"
    in_order = _two_tables(CITY_ROWS, OTHER_ROWS, house, "District 1", house, "District 2")
    races = _by_race(mo_county.missouri_county_pages([in_order]))
    assert _votes(races[("us_house", 1)]) == (500, 150, 15)
    assert _votes(races[("us_house", 2)]) == (100, 400, 20)
    # The same tables with the two names the other way round: every count still adds up, and
    # only the county row shows that the first table cannot be District 2.
    reversed_names = _two_tables(CITY_ROWS, OTHER_ROWS, house, "District 2", house, "District 1")
    with pytest.raises(ValueError, match=f"county.pdf page 1: {SHARED}"):
        mo_county.missouri_county_pages([reversed_names], source="county.pdf")
    with pytest.raises(ValueError, match=f"page 2: {SHARED}"):
        mo_county.missouri_county_pages([STATE_PAGE, _swap(HOUSE_PAGE, "District 1", "District 3")])
    # The tables in the other order with the names following them are confirmed as well.
    moved = _two_tables(OTHER_ROWS, CITY_ROWS, house, "District 2", house, "District 1")
    assert _by_race(mo_county.missouri_county_pages([moved])) == races


def test_two_tables_on_a_page_are_refused_when_no_county_row_tells_them_apart() -> None:
    house = "U.S. Representative"
    plain = ["Alpha 100 300 10 410", "St. Beta City 50 200 5 255", "Total 150 500 15 665"]
    # Neither table holds the row, e.g. two other districts.
    with pytest.raises(ValueError, match=SHARED):
        mo_county.missouri_county_pages(
            [_two_tables(plain, OTHER_ROWS, house, "District 3", house, "District 4")]
        )
    with pytest.raises(ValueError, match=SHARED):
        mo_county.missouri_county_pages(
            [_two_tables(plain, OTHER_ROWS, house, "District 1", house, "District 2")]
        )
    # Both hold it: the row tells nothing apart.
    with pytest.raises(ValueError, match=SHARED):
        mo_county.missouri_county_pages(
            [_two_tables(CITY_ROWS, CITY_ROWS, house, "District 1", house, "District 2")]
        )
    # A statewide table prints the row too, so beside another office it confirms nothing.
    with pytest.raises(ValueError, match=SHARED):
        mo_county.missouri_county_pages([_two_tables(CITY_ROWS, OTHER_ROWS, house, "District 1", "Auditor")])
    with pytest.raises(ValueError, match=SHARED):
        mo_county.missouri_county_pages(
            [_two_tables(CITY_ROWS, OTHER_ROWS, "U.S. Senator", house, "District 1")]
        )
    # Three tables: one row cannot settle the order of the other two.
    three = [
        *_two_tables(CITY_ROWS, OTHER_ROWS),
        PARTIES_1,
        "Arr Three Dee Three Ell Three Total",
        "Zeta 1 1 1 3",
        "Total 1 1 1 3",
        *(house, "District 1", house, "District 2", house, "District 3"),
    ]
    with pytest.raises(ValueError, match="3 tables share the page and no St. Louis City row confirms"):
        mo_county.missouri_county_pages([three])
    # A page of several tables that names no federal contest is not read at all.
    assert mo_county.missouri_county_pages([_two_tables(plain, OTHER_ROWS, "Auditor", "Treasurer")]) == []


def test_a_house_table_needs_a_district_and_a_senate_table_must_not_have_one() -> None:
    with pytest.raises(ValueError, match="page 1: U.S. Representative with district None"):
        mo_county.missouri_county_pages([_swap(HOUSE_PAGE, "District 1")])
    with pytest.raises(ValueError, match="page 1: U.S. Senator with district 4"):
        mo_county.missouri_county_pages([[*SENATE_PAGE, "District 4"]])


def test_a_contest_cannot_continue_under_other_candidates() -> None:
    other = _swap(CONTINUED_PAGE, NAMES_2, "Arr Two Dee Too Ell Two Wright Inn Total")
    with pytest.raises(
        ValueError, match="page 2: U.S. Representative 2 continues under different candidates"
    ):
        mo_county.missouri_county_pages([HOUSE_PAGE, other])
    other = _swap(CONTINUED_PAGE, PARTIES_2, "Democratic Republican Libertarian Write-In")
    with pytest.raises(ValueError, match="continues under different candidates"):
        mo_county.missouri_county_pages([HOUSE_PAGE, other])


def test_a_seat_printed_again_after_its_total_row_is_refused() -> None:
    again = [*TOP, PARTIES_1, NAMES_1, "Zeta 1 1 1 3", "U.S. Representative", "District 1"]
    with pytest.raises(ValueError, match="page 3: U.S. Representative 1 continues after its Total row"):
        mo_county.missouri_county_pages([HOUSE_PAGE, CONTINUED_PAGE, again])
    with pytest.raises(ValueError, match=r"U\.S\. Senator\s+continues after its Total row"):
        mo_county.missouri_county_pages([SENATE_PAGE, SENATE_PAGE])


def test_an_unknown_party_in_the_header_is_refused() -> None:
    page = _swap(
        SENATE_PAGE,
        "Republican Democratic Better Party Independent",
        "Republican Democratic Whig Independent",
    )
    with pytest.raises(ValueError, match="county.pdf us_senate: unknown party in header"):
        mo_county.missouri_county_pages([page], source="county.pdf")


def test_a_contest_needs_county_rows_and_a_total_row_of_the_right_width() -> None:
    message = "us_house 2: needs county rows and a Total row with 5 columns"
    with pytest.raises(ValueError, match=message):  # the page with the Total row is missing
        mo_county.missouri_county_pages([HOUSE_PAGE])
    narrow = _swap(CONTINUED_PAGE, "Total 700 250 30 4 984", "Total 700 250 34 984")
    with pytest.raises(ValueError, match=message):
        mo_county.missouri_county_pages([HOUSE_PAGE, narrow])
    only_total = [*TOP, PARTIES_1, NAMES_1, "Total 150 500 15 665", "U.S. Representative", "District 1"]
    with pytest.raises(ValueError, match="us_house 1: needs county rows and a Total row with 4 columns"):
        mo_county.missouri_county_pages([only_total])


def test_a_repeated_county_or_a_row_of_the_wrong_width_is_refused() -> None:
    message = "us_house 2: repeated county or a row of the wrong width"
    rows_page = [*TOP, PARTIES_2, NAMES_2, "U.S. Representative", "District 2", "Gamma 400 100 20 3 523"]
    with pytest.raises(ValueError, match=message):  # the same page of counties twice
        mo_county.missouri_county_pages([rows_page, rows_page, CONTINUED_PAGE])
    narrow = _swap(CONTINUED_PAGE, "Epsilon 50 100 5 1 156", "Epsilon 50 100 6 156")
    with pytest.raises(ValueError, match=message):
        mo_county.missouri_county_pages([HOUSE_PAGE, narrow])


def test_counties_must_add_up_to_the_printed_total_row() -> None:
    message = "counties do not add up to the printed Total row"
    pages = [_swap(HOUSE_PAGE, "Alpha 100 300 10 410", "Alpha 100 310 10 420"), CONTINUED_PAGE]
    with pytest.raises(ValueError, match=f"county.pdf us_house 1: {message}"):
        mo_county.missouri_county_pages(pages, source="county.pdf")
    with pytest.raises(ValueError, match=f"us_house 2: {message}"):  # a page of counties is missing
        mo_county.missouri_county_pages([_swap(HOUSE_PAGE, "De Delta 250 50 5 0 305"), CONTINUED_PAGE])
    # Every column adds up, but the Total row's own last column is not the sum of the others.
    page = _swap(SENATE_PAGE, "Alpha 300 280 15 5 600", "Alpha 300 280 15 5 601")
    page = _swap(page, "Total 500 520 20 10 1050", "Total 500 520 20 10 1051")
    with pytest.raises(ValueError, match=f"us_senate: {message}"):
        mo_county.missouri_county_pages([page])


# --- state_parsers.missouri: which reader a file is handed to ------------------------------

CANVASS = [
    "U.S. Senator (10 of 10 Precincts Reported)",
    "Sen Arr Republican 1,200 54.5%",
    "Sen Dee Democratic 900 40.9%",
    "Sen Ell Libertarian 100 4.5%",
    "Total Votes 2,200",
    "Governor (10 of 10 Precincts Reported)",
]


class _Page:
    def __init__(self, lines: list[str]) -> None:
        self._lines = lines

    def extract_text(self) -> str:
        return "\n\n".join(f"  {line} " for line in self._lines) + "\n"


def _stub_reader(monkeypatch: pytest.MonkeyPatch, texts: dict[str, list[list[str]]]) -> None:
    """Stand in for the PDF text layer: file name -> pages of lines (padded, with blank lines)."""

    class Reader:
        def __init__(self, path: Path) -> None:
            self.pages = [_Page(lines) for lines in texts[Path(path).name]]

    monkeypatch.setattr(pypdf, "PdfReader", Reader)


def _races(out) -> list[tuple]:
    return [
        (
            r.office,
            None if r.office == "us_senate" else int(r.district_num),
            r.dem_votes,
            r.rep_votes,
            r.other_votes,
        )
        for r in out.itertuples()
    ]


def test_each_file_goes_to_the_reader_of_its_own_layout(monkeypatch: pytest.MonkeyPatch) -> None:
    texts = {
        "2026GeneralElection.pdf": [CANVASS[:3], CANVASS[3:]],
        "ActualResults-November32026.pdf": [STATE_PAGE, HOUSE_PAGE, CONTINUED_PAGE],
    }
    _stub_reader(monkeypatch, texts)
    out = se.extract("MO", [Path(name) for name in texts])
    assert _races(out) == [
        ("us_house", 1, 500, 150, 15),  # from the county tables
        ("us_house", 2, 250, 700, 34),
        ("us_senate", None, 900, 1200, 100),  # from the canvass lines
    ]
    assert list(out["winner_party"]) == ["DEMOCRAT", "REPUBLICAN", "REPUBLICAN"]


def test_a_county_file_naming_the_senate_is_not_taken_for_the_canvass(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _stub_reader(monkeypatch, {"county.pdf": [SENATE_PAGE], "canvass.pdf": [CANVASS]})
    assert _races(se.extract("MO", [Path("county.pdf")])) == [("us_senate", None, 520, 500, 30)]
    assert _races(se.extract("MO", [Path("canvass.pdf")])) == [("us_senate", None, 900, 1200, 100)]
    # The same seat from both layouts in one call is a duplicate, not a sum.
    with pytest.raises(ValueError, match="duplicate races"):
        se.extract("MO", [Path("county.pdf"), Path("canvass.pdf")])


def test_the_county_guards_reach_the_registered_parser(monkeypatch: pytest.MonkeyPatch) -> None:
    _stub_reader(
        monkeypatch, {"county.pdf": [HOUSE_PAGE], "state.pdf": [STATE_PAGE], "canvass.pdf": [CANVASS[:4]]}
    )
    with pytest.raises(ValueError, match="county.pdf us_house 2: needs county rows and a Total row"):
        state_parsers.missouri([Path("county.pdf")])
    with pytest.raises(ValueError, match="canvass.pdf: contest .* has no Total Votes line"):
        state_parsers.missouri([Path("canvass.pdf")])
    # A file with no federal contest in either layout yields no rows and is refused by extract.
    assert state_parsers.missouri([Path("state.pdf")]).empty
    with pytest.raises(ValueError, match="extracted frame missing"):
        se.extract("MO", [Path("state.pdf")])


# --- what the files print about themselves -------------------------------------------------

RETURNS_TOP = [
    "Election Results",
    "Official Election Returns",
    "State of Missouri - General Election, November 03, 2026, Tuesday, November 3, 2026",
    "As announced by the Board of State Canvassers on Tuesday, January 5, 2027",
    "Office/Candidate Name/Ballot Issue Party Votes % of Votes",
]


def test_the_county_layout_prints_its_election_date_and_status_word_on_every_page() -> None:
    lines = [ln for page in PAGES for ln in page]
    assert mo_county.missouri_printed(lines) == ({2026}, {"official"})
    earlier = ["General Election - November 5, 2024" if ln == TOP[2] else ln for ln in lines]
    assert mo_county.missouri_printed(earlier) == ({2024}, {"official"})
    unofficial = ["UNOFFICIAL RESULTS" if ln == TOP[1] else ln for ln in lines]
    assert mo_county.missouri_printed(unofficial) == ({2026}, {"unofficial"})
    # Pages of two elections or of two statuses in one file are all reported.
    mixed = [*lines, TOP[0], "UNOFFICIAL RESULTS", "General Election - November 5, 2024"]
    assert mo_county.missouri_printed(mixed) == ({2024, 2026}, {"official", "unofficial"})
    assert mo_county.missouri_printed([TOP[0], *STATE_PAGE[3:]]) == (set(), set())


def test_the_grand_totals_layout_prints_its_election_date_once() -> None:
    # The announcement date on the next line (here in the following year) is not the election's.
    assert mo_county.missouri_printed([*RETURNS_TOP, *CANVASS]) == ({2026}, {"official"})
    earlier = [ln.replace("November 03, 2026", "November 05, 2024") for ln in RETURNS_TOP]
    assert mo_county.missouri_printed([*earlier, *CANVASS])[0] == {
        2024,
        2026,
    }  # the line disagrees with itself
    earlier = [ln.replace("November 3, 2026", "November 5, 2024") for ln in earlier]
    assert mo_county.missouri_printed([*earlier, *CANVASS]) == ({2024}, {"official"})
    unofficial = ["Unofficial Election Returns" if ln == RETURNS_TOP[1] else ln for ln in RETURNS_TOP]
    assert mo_county.missouri_printed([*unofficial, *CANVASS]) == ({2026}, {"unofficial"})
    # Contest lines without the opening lines: the layout, but nothing printed about the election.
    assert mo_county.missouri_printed(CANVASS) == (set(), set())


def test_a_file_in_neither_missouri_layout_has_no_printed_facts() -> None:
    with pytest.raises(ValueError, match="other.pdf: neither Missouri results layout"):
        mo_county.missouri_printed(["Some other report", "November 3, 2026"], source="other.pdf")


def test_the_registered_reader_handles_both_layouts(monkeypatch: pytest.MonkeyPatch) -> None:
    texts = {
        "county.pdf": PAGES,
        "county_2024.pdf": [[TOP[0], TOP[1], "General Election - November 5, 2024", *HOUSE_PAGE[3:]]],
        "county_unofficial.pdf": [[TOP[0], "UNOFFICIAL RESULTS", TOP[2], *HOUSE_PAGE[3:]]],
        "returns.pdf": [[*RETURNS_TOP, *CANVASS[:3]], CANVASS[3:]],
        "bare.pdf": [CANVASS],
        "other.pdf": [["Some other report"]],
    }
    _stub_reader(monkeypatch, texts)
    official = {"election_years": {2026}, "label": "official"}
    assert se.printed_facts("MO", [Path("county.pdf")]) == official
    assert se.printed_facts("MO", [Path("returns.pdf")]) == official
    assert se.printed_facts("MO", [Path("returns.pdf"), Path("county.pdf")]) == official
    assert se.printed_facts("MO", [Path("county_2024.pdf")]) == {
        "election_years": {2024},
        "label": "official",
    }
    assert se.printed_facts("MO", [Path("county.pdf"), Path("county_2024.pdf")])["election_years"] == {
        2024,
        2026,
    }
    assert se.printed_facts("MO", [Path("county_unofficial.pdf")])["label"] == "unofficial"
    assert (
        se.printed_facts("MO", [Path("returns.pdf"), Path("county_unofficial.pdf")])["label"] == "unofficial"
    )
    assert se.printed_facts("MO", [Path("bare.pdf")]) == {}
    with pytest.raises(ValueError, match="other.pdf: neither Missouri results layout"):
        se.printed_facts("MO", [Path("county.pdf"), Path("other.pdf")])
