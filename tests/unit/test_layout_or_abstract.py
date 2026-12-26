"""Oregon Abstract of Votes: columns are placed by position, then every table check (synthetic)."""

import random
from collections.abc import Callable, Sequence
from pathlib import Path

import pandas as pd
import pytest

from election_prediction.data import state_extraction as se
from election_prediction.data.state_layouts import or_abstract as oregon
from election_prediction.data.state_layouts.or_abstract import Fragment

Line = Callable[[float], list[Fragment]]  # a printed line, given its height on the page

CHAR = 5.5  # the width every character of these pages is given
LEFT = 40.0  # where the county names start
EDGES = (200.0, 280.0, 360.0, 440.0)  # the right edges of the figure columns
KEY = (
    "Key | (D) Democratic | (L) Libertarian | (NAV) Nonaffiliated \n",
    "(PG) Pacific Green | (R) Republican ",
)


def cell(y: float, edge: float, text: str, *, whole: bool = False) -> list[Fragment]:
    """Right-aligned text: a piece per word (or one piece), blank pieces between, one at the edge."""
    x = edge - CHAR * len(text)
    if whole:
        return [(x, y, text), (edge, y, " ")]
    pieces: list[Fragment] = []
    for word in text.split(" "):
        pieces += [(x, y, word), (x + CHAR * len(word), y, " ")]
        x += CHAR * (len(word) + 1)
    return pieces


def name(y: float, text: str) -> list[Fragment]:
    return [(LEFT, y, text), (LEFT + CHAR * len(text), y, " ")]


def heading(text: str, x: float = 250.0) -> Line:
    return lambda y: [(x, y, text), (x + CHAR * len(text), y, " ")]


def district(text: str) -> Line:
    return heading(text, LEFT)


def head(*cells: tuple[int, str], county: bool = False, whole: bool = False) -> Line:
    return lambda y: [
        *(name(y, "County") if county else []),
        *(piece for k, text in cells for piece in cell(y, EDGES[k], text, whole=whole)),
    ]


def county(label: str, *figures: str) -> Line:
    return lambda y: [
        *name(y, label),
        *(piece for edge, figure in zip(EDGES, figures, strict=False) for piece in cell(y, edge, figure)),
    ]


def totals(*figures: str) -> Line:
    """The 2026 totals row: one piece of text outside the grid."""
    return lambda y: [(78.0, y, f"TOTALS {' '.join(figures)} \n")]


def page(*lines: Line, date: str | None = "November 3, 2026", key: Sequence[str] = KEY) -> list[Fragment]:
    out: list[Fragment] = [(36.0, 44.0, "** Elected \n"), (36.0, 30.0, key[0]), (36.0, 20.0, key[1])]
    top = 100.0 + 15.0 * len(lines)  # however many lines, the last one stays above the key
    if date:
        out.append((105.0, top + 40.0, f"{date}, General Election Abstract of Votes "))
    for i, line in enumerate(lines):
        out += line(top - 15.0 * i)
    return out


SENATE: list[Line] = [
    heading("US Senator"),
    head((0, "Arr"), (1, "**Dee"), (2, "Ell Bee")),
    head((0, "Ee (R)"), (1, "Em (D)"), (2, "Tee (L)"), (3, "Misc."), county=True),
    county("Baker", "1,200", "900", "50", "3"),
    county("Hood River", "800", "2,100", "0", "7"),
    # The statewide table lists every county; these fixtures give the other 34 no votes.
    *(county(other, "0", "0", "0", "0") for other in sorted(oregon._COUNTIES - {"Baker", "Hood River"})),
    totals("2,000", "3,000", "50", "10"),
]
HOUSE = heading("US Representative")
FIRST: list[Line] = [
    district("1st District"),
    head((0, "**Arr"), (1, "Dee")),
    head((0, "Won (R)"), (1, "Too (D)"), (2, "Misc."), county=True),
    county("Clatsop", "700", "500", "2"),
    county("Columbia", "500", "300", "1"),
    county("Yamhill", "0", "0", "0"),  # a county outside most of the district prints zeros
    totals("1,200", "800", "3"),
]
SECOND: list[Line] = [
    district("2nd District"),
    head((0, "**Dee"), (1, "Pee"), (2, "Arr")),
    head((0, "Three (D)"), (1, "Gee (PG)"), (2, "Three (R)"), (3, "Misc."), county=True),
    county("Crook", "600", "100", "400", "0"),
    county("Lake", "5", "0", "6", "1"),
    totals("605", "100", "406", "1"),
]
# State offices are not read, so nothing in them is checked: no party in the key, rows that
# do not add up, no totals row.
GOVERNOR: list[Line] = [
    heading("Governor"),
    head((0, "Gov"), (1, "**Gov")),
    head((0, "Arr (XX)"), (1, "Dee"), (2, "Misc."), county=True),
    county("Baker", "10", "30", "0"),
    totals("99", "99", "99"),
    district("4th District"),
    head((0, "**Jay Udge"), (1, "Misc."), county=True),
    county("Lane", "50", "1"),
]
ABSTRACT = [page(*SENATE), page(HOUSE, *FIRST, *SECOND), page(*GOVERNOR)]


def _by_race(rows: list[dict]) -> dict:
    return {(r["office"], r["district_num"]): r for r in rows}


def _votes(row: dict) -> tuple[int, int, int]:
    return row["dem_votes"], row["rep_votes"], row["other_votes"]


def _swap(lines: list[Line], index: int, *new: Line) -> list[Line]:
    return [*lines[:index], *new, *lines[index + 1 :]]


def test_federal_tables_are_read_from_their_totals_rows() -> None:
    races = _by_race(oregon.oregon_pages(ABSTRACT, source="abstract.pdf"))
    assert set(races) == {("us_senate", None), ("us_house", 1), ("us_house", 2)}  # not the governor
    senate, first, second = races[("us_senate", None)], races[("us_house", 1)], races[("us_house", 2)]
    assert _votes(senate) == (3000, 2000, 60)  # Libertarian 50 + Misc. 10
    assert senate["winner_party"] == "DEMOCRAT"
    assert _votes(first) == (800, 1200, 3)
    assert first["winner_party"] == "REPUBLICAN"
    assert _votes(second) == (605, 406, 101)  # the Pacific Green column sits between the two
    assert second["winner_party"] == "DEMOCRAT"
    assert {r["state_po"] for r in races.values()} == {"OR"}


def test_the_rows_pass_the_extraction_schema() -> None:
    out = se.validate_extracted(pd.DataFrame(oregon.oregon_pages(ABSTRACT)))
    assert list(out["district_num"].astype("Int64").fillna(-1)) == [1, 2, -1]
    assert "OR" in se.PARSERS


def test_columns_are_placed_by_position_whatever_order_the_text_comes_in() -> None:
    expected = oregon.oregon_pages(ABSTRACT)
    assert oregon.oregon_pages([list(reversed(fragments)) for fragments in ABSTRACT]) == expected
    shuffled = [
        random.Random(seed).sample(fragments, len(fragments)) for seed, fragments in enumerate(ABSTRACT)
    ]
    assert oregon.oregon_pages(shuffled) == expected
    # The same header text with the two code cells changing places changes the result.
    moved = _swap(FIRST, 2, head((0, "Too (D)"), (1, "Won (R)"), (2, "Misc."), county=True))
    race = _by_race(oregon.oregon_pages([page(HOUSE, *moved)]))[("us_house", 1)]
    assert _votes(race) == (1200, 800, 3)
    assert race["winner_party"] == "DEMOCRAT"


def test_a_figure_or_a_code_split_into_pieces_is_put_back_together() -> None:
    def split_row(y: float) -> list[Fragment]:
        whole = county("Clatsop", "700", "500", "2")(y)
        at = next(i for i, piece in enumerate(whole) if piece[2] == "700")
        x = whole[at][0]
        return [*whole[:at], (x, y, "70"), (x + 2 * CHAR, y, "0"), *whole[at + 1 :]]

    def split_code(y: float) -> list[Fragment]:
        whole = head((0, "Won (R)"), (1, "Too (D)"), (2, "Misc."), county=True)(y)
        at = next(i for i, piece in enumerate(whole) if piece[2] == "(R)")
        x = whole[at][0]
        return [*whole[:at], (x, y, "("), (x + CHAR, y, "R)"), *whole[at + 1 :]]

    lines = _swap(_swap(FIRST, 3, split_row), 2, split_code)
    assert _votes(_by_race(oregon.oregon_pages([page(HOUSE, *lines)]))[("us_house", 1)]) == (800, 1200, 3)


def test_the_2024_arrangement_is_read_the_same_way() -> None:
    """Surnames above first names and codes, a three-line cell, ``Total`` inside the grid,
    county names set against their column's right edge, a raised ordinal ending."""
    names_edge = 115.0

    def raised(y: float) -> list[Fragment]:
        return [
            (LEFT, y, "1"),
            (LEFT + 6.0, y + 5.0, "st"),
            (LEFT + 18.0, y, " "),
            (LEFT + 21.0, y, "District"),
        ]

    def label(text: str, *figures: str) -> Line:
        return lambda y: [
            *cell(y, names_edge, text),
            *(piece for edge, figure in zip(EDGES, figures, strict=False) for piece in cell(y, edge, figure)),
        ]

    lines = [
        HOUSE,
        raised,
        head((0, "Kay Jr"), (1, "**Em"), (2, "Ee"), (3, "Misc."), whole=True),
        label("County", "Wye", "Dee (D)", "Arr (R)"),
        head((0, "(NAV)"), whole=True),
        label("Benton", "148", "33,909", "14,187", "45"),
        label("Hood River", "8", "8,364", "3,854", "0"),
        label("Total", "156", "42,273", "18,041", "45"),
    ]
    old = page(*lines, date="November 5, 2024")
    race = _by_race(oregon.oregon_pages([old]))[("us_house", 1)]
    assert _votes(race) == (42273, 18041, 201)
    assert oregon.printed_years([old]) == {2024}


def test_a_nickname_in_parentheses_is_part_of_the_name() -> None:
    lines = _swap(FIRST, 1, head((0, "**Arr (Bud)"), (1, "Dee")))
    assert _votes(_by_race(oregon.oregon_pages([page(HOUSE, *lines)]))[("us_house", 1)]) == (800, 1200, 3)


@pytest.mark.parametrize(
    "wording",
    [
        "US Senator (Unexpired Term)",
        "United States Senator",
        "U.S. Senator",
        "US Representative At Large",
        "Representative in Congress",
        "Senator",
        "U S Senator",
        "USSenator",
        "Senator (2 Year Term)",
        "Representative, 1st District",
    ],
)
def test_unknown_federal_office_wording_is_refused(wording: str) -> None:
    with pytest.raises(ValueError, match="a.pdf page 2: unknown federal office wording"):
        oregon.oregon_pages([page(*SENATE), page(heading(wording), *SENATE[1:])], source="a.pdf")


def test_the_presidential_tables_are_passed_over() -> None:
    pages = [page(heading("US President"), *SENATE[1:]), page(heading("US Vice President")), page(*SENATE)]
    assert set(_by_race(oregon.oregon_pages(pages))) == {("us_senate", None)}


def test_the_legislative_tables_are_passed_over() -> None:
    pages = [page(heading("State Senator"), *FIRST), page(heading("State Representative"), *SECOND)]
    assert set(_by_race(oregon.oregon_pages([*pages, page(*SENATE)]))) == {("us_senate", None)}


@pytest.mark.parametrize("term", ["Unexpired Term", "To Fill Vacancy", "Special Election", "2-Year"])
def test_a_term_line_taken_into_a_candidate_cell_is_refused(term: str) -> None:
    """A line between the heading and the header that starts inside a candidate's column."""
    with pytest.raises(ValueError, match="US Senator: column 1 is headed .* needs review"):
        oregon.oregon_pages([page(SENATE[0], heading(term, 150.0), *SENATE[1:])])
    with pytest.raises(ValueError, match="1st District: column 2 is headed .* needs review"):
        oregon.oregon_pages([page(HOUSE, FIRST[0], heading(term, 230.0), *FIRST[1:])])


def test_anything_else_on_a_page_of_federal_tables_is_refused() -> None:
    """A second table under the Senate's totals row, however it is announced, and a line above the heading."""
    with pytest.raises(ValueError, match="a.pdf page 1: 'Unexpired Term' is printed on a page of federal"):
        oregon.oregon_pages([page(*SENATE, heading("Unexpired Term"), *SENATE[1:])], source="a.pdf")
    with pytest.raises(ValueError, match="page 1: 'Arr \\*\\*Dee Ell Bee' is printed on a page of federal"):
        oregon.oregon_pages([page(*SENATE, *SENATE[1:])])
    with pytest.raises(ValueError, match="page 1: 'To Fill A Vacancy' is printed on a page of federal"):
        oregon.oregon_pages([page(heading("To Fill A Vacancy"), *SENATE)])
    with pytest.raises(ValueError, match="page 1: 'Governor' is printed on a page of federal"):
        oregon.oregon_pages([page(heading("Governor"), HOUSE, *FIRST)])


def test_a_district_table_without_an_office_heading_is_refused() -> None:
    with pytest.raises(ValueError, match="a.pdf page 2: '1st District' has no office heading above it"):
        oregon.oregon_pages([page(*SENATE), page(*FIRST)], source="a.pdf")


def test_the_statewide_table_must_list_every_county() -> None:
    lines = [line for i, line in enumerate(SENATE) if i != len(SENATE) - 2]  # drops Yamhill, a row of zeros
    with pytest.raises(ValueError, match="US Senator: the statewide table leaves out Yamhill"):
        oregon.oregon_pages([page(*lines)])


def test_a_line_under_the_house_heading_that_is_not_a_district_is_refused() -> None:
    lines = _swap(FIRST, 0, district("District 1"))
    with pytest.raises(ValueError, match="'District 1' under 'US Representative' is not a district"):
        oregon.oregon_pages([page(HOUSE, *lines)])
    with pytest.raises(ValueError, match="'Governor' under 'US Representative' is not a district"):
        oregon.oregon_pages([page(HOUSE, *FIRST, *GOVERNOR)])


@pytest.mark.parametrize("index", [3, 4])
@pytest.mark.parametrize("row", [county("Clatsopp", "500", "300", "1"), county("Clatsop", "5OO", "300", "1")])
def test_a_row_that_is_not_a_county_with_its_figures_is_refused(index: int, row: Line) -> None:
    with pytest.raises(ValueError, match="1st District: .* is neither one of the 36 counties"):
        oregon.oregon_pages([page(HOUSE, *_swap(FIRST, index, row))])


def test_a_county_listed_twice_is_refused() -> None:
    lines = _swap(FIRST, 4, county("Clatsop", "500", "300", "1"))
    with pytest.raises(ValueError, match="Clatsop is listed twice"):
        oregon.oregon_pages([page(HOUSE, *lines)])


def test_county_rows_that_do_not_add_to_the_totals_row_are_refused() -> None:
    lines = _swap(FIRST, 4, county("Columbia", "500", "301", "1"))
    with pytest.raises(ValueError, match=r"county rows add to \[1200, 801, 3\], the totals row prints"):
        oregon.oregon_pages([page(HOUSE, *lines)])


def test_a_row_with_a_figure_too_few_or_too_many_is_refused() -> None:
    short = _swap(FIRST, 4, county("Columbia", "500", "300"))
    with pytest.raises(ValueError, match="Columbia has 2 figures, the totals row 3"):
        oregon.oregon_pages([page(HOUSE, *short)])
    long_totals = _swap(FIRST, 5, totals("1,200", "800", "3", "0"))
    with pytest.raises(ValueError, match="Clatsop has 3 figures, the totals row 4"):
        oregon.oregon_pages([page(HOUSE, *long_totals)])


@pytest.mark.parametrize(
    "cell_text",
    ["Won", "Won (R) (D)", "(R) Won", "Won(R)", "Won (R, D)", "Won (Rep)"],
)
def test_a_candidate_cell_must_end_with_exactly_one_party_code(cell_text: str) -> None:
    lines = _swap(FIRST, 2, head((0, cell_text), (1, "Too (D)"), (2, "Misc."), county=True))
    with pytest.raises(ValueError, match="column 1 is headed .* ends with exactly one party code"):
        oregon.oregon_pages([page(HOUSE, *lines)])


def test_a_party_code_the_key_does_not_define_is_refused() -> None:
    lines = _swap(FIRST, 2, head((0, "Won (WF)"), (1, "Too (D)"), (2, "Misc."), county=True))
    with pytest.raises(ValueError, match=r"party code \(WF\) is not in the page's key"):
        oregon.oregon_pages([page(HOUSE, *lines)])
    with pytest.raises(ValueError, match=r"party code \(R\) is not in the page's key"):
        oregon.oregon_pages([page(HOUSE, *FIRST, key=("Key | (D) Democratic \n", "(PG) Pacific Green "))])


@pytest.mark.parametrize(
    ("key", "message"),
    [
        (("Key | (D) Dee Party \n", "(R) Republican "), r"the page's key gives \(D\) as Dee Party"),
        (("Key | (D) Democratic \n", "(R) Reform "), r"the page's key gives \(R\) as Reform"),
        (
            ("Key | (D) Democratic | (R) Republican \n", "(R) Democratic "),
            r"the page's key gives \(R\) as Democratic and Republican",
        ),
    ],
)
def test_a_key_that_names_a_code_as_another_party_is_refused(key: tuple[str, str], message: str) -> None:
    with pytest.raises(ValueError, match=message):
        oregon.oregon_pages([page(HOUSE, *FIRST, key=key)])
    lines = _swap(FIRST, 2, head((0, "Won (R)"), (1, "Too (DPO)"), (2, "Misc."), county=True))
    with pytest.raises(ValueError, match=r"the page's key gives \(DPO\) as Democratic"):
        oregon.oregon_pages([page(HOUSE, *lines, key=("Key | (DPO) Democratic \n", "(R) Republican "))])


def test_the_last_column_must_be_misc() -> None:
    lines = _swap(FIRST, 2, head((0, "Won (R)"), (1, "Too (D)"), (2, "Ell (L)"), county=True))
    with pytest.raises(ValueError, match=r"the last column is headed 'Ell \(L\)', not 'Misc.'"):
        oregon.oregon_pages([page(HOUSE, *lines)])


@pytest.mark.parametrize(
    "names",
    [
        head((0, "Arr"), (1, "Dee")),  # nobody marked
        head((0, "**Arr"), (1, "**Dee")),  # two marked
        head((0, "*Arr"), (1, "Dee")),  # a single asterisk is some other mark
    ],
)
def test_exactly_one_candidate_must_be_marked_elected(names: Line) -> None:
    with pytest.raises(ValueError, match="exactly one candidate must carry"):
        oregon.oregon_pages([page(HOUSE, *_swap(FIRST, 1, names))])


def test_the_elected_mark_must_sit_on_the_largest_total() -> None:
    lines = _swap(FIRST, 1, head((0, "Arr"), (1, "**Dee")))
    with pytest.raises(ValueError, match="marked '\\*\\*' does not hold the largest total"):
        oregon.oregon_pages([page(HOUSE, *lines)])
    tie = [*FIRST[:3], county("Clatsop", "700", "700", "2"), totals("700", "700", "2")]
    with pytest.raises(ValueError, match="does not hold the largest total"):
        oregon.oregon_pages([page(HOUSE, *tie)])


def test_a_table_without_its_totals_row_is_refused() -> None:
    with pytest.raises(ValueError, match="1st District: the page ends before the table's totals row"):
        oregon.oregon_pages([page(HOUSE, *FIRST[:-1])])
    with pytest.raises(ValueError, match="'2nd District' is neither one of the 36 counties"):
        oregon.oregon_pages([page(HOUSE, *FIRST[:-1], *SECOND)])


def test_a_header_without_county_rows_is_refused() -> None:
    names = head((0, "**Arr"), (1, "Dee"))
    with pytest.raises(ValueError, match="no county row under the header"):
        oregon.oregon_pages([page(HOUSE, FIRST[0], names, names, names, names, names)])
    with pytest.raises(ValueError, match="'TOTALS 1,200 800 3' is neither one of the 36 counties"):
        oregon.oregon_pages([page(HOUSE, *FIRST[:3], FIRST[-1])])


def test_a_header_word_outside_the_columns_is_refused() -> None:
    def stray(y: float) -> list[Fragment]:
        return [*FIRST[1](y), (EDGES[2] + 30.0, y, "Stray")]

    with pytest.raises(ValueError, match="header word 'Stray' does not sit inside a column"):
        oregon.oregon_pages([page(HOUSE, *_swap(FIRST, 1, stray))])

    def on_the_edge(y: float) -> list[Fragment]:
        return [*FIRST[1](y), (EDGES[0] + 0.5, y, "Edge ")]

    with pytest.raises(ValueError, match="header word 'Edge' does not sit inside a column"):
        oregon.oregon_pages([page(HOUSE, *_swap(FIRST, 1, on_the_edge))])


def test_the_first_column_must_be_headed_county() -> None:
    lines = _swap(FIRST, 2, head((0, "Won (R)"), (1, "Too (D)"), (2, "Misc.")))
    with pytest.raises(ValueError, match="the first column is headed '', not 'County'"):
        oregon.oregon_pages([page(HOUSE, *lines)])

    def two_words(y: float) -> list[Fragment]:
        return [*FIRST[2](y)[2:], *name(y, "County Name")]

    with pytest.raises(ValueError, match="the first column is headed 'County Name', not 'County'"):
        oregon.oregon_pages([page(HOUSE, *_swap(FIRST, 2, two_words))])


def test_rows_whose_column_edges_cannot_be_read_or_do_not_line_up_are_refused() -> None:
    def no_blank(label: str) -> Line:  # the figures carry their own trailing space: no edge to read
        return lambda y: [
            *name(y, label),
            *(
                (edge - 20.0, y, f"{figure} ")
                for edge, figure in zip(EDGES, ("700", "500", "2"), strict=False)
            ),
        ]

    with pytest.raises(ValueError, match="the right edge of a column cannot be read from the first row"):
        oregon.oregon_pages([page(HOUSE, *_swap(FIRST, 3, no_blank("Clatsop")))])
    later = [*FIRST[:4], no_blank("Coos"), totals("1,400", "1,000", "4")]
    with pytest.raises(ValueError, match="Coos does not line up with the columns of the first row"):
        oregon.oregon_pages([page(HOUSE, *later)])

    def shifted(y: float) -> list[Fragment]:
        return [(x + 3.0 if text.strip() != "Columbia" else x, y_, text) for x, y_, text in FIRST[4](y)]

    with pytest.raises(ValueError, match="Columbia does not line up with the columns of the first row"):
        oregon.oregon_pages([page(HOUSE, *_swap(FIRST, 4, shifted))])

    def name_runs_on(y: float) -> list[Fragment]:
        return [(LEFT, y, "Clatsop "), *FIRST[3](y)[2:]]

    with pytest.raises(ValueError, match="where a county name ends cannot be read"):
        oregon.oregon_pages([page(HOUSE, *_swap(FIRST, 3, name_runs_on))])


def test_a_contest_printed_twice_is_refused() -> None:
    with pytest.raises(ValueError, match="page 2 US Senator: the contest is printed twice"):
        oregon.oregon_pages([page(*SENATE), page(*SENATE)], source="a.pdf")


def test_an_abstract_without_a_federal_table_is_refused() -> None:
    with pytest.raises(ValueError, match="a.pdf: no 'US Senator' or 'US Representative' table found"):
        oregon.oregon_pages([page(*GOVERNOR)], source="a.pdf")
    with pytest.raises(ValueError, match="no 'US Senator' or 'US Representative' table found"):
        oregon.oregon_pages([page(HOUSE)])  # the heading alone


def test_a_gap_in_the_congressional_districts_is_refused() -> None:
    third = _swap(SECOND, 0, district("3rd District"))
    with pytest.raises(ValueError, match=r"congressional districts \[1, 3\] are not 1 to 2"):
        oregon.oregon_pages([page(HOUSE, *FIRST, *third)])


def test_a_federal_table_needs_the_abstract_title_and_one_election_date() -> None:
    with pytest.raises(ValueError, match="US Senator: the page is not headed by one abstract title"):
        oregon.oregon_pages([page(*SENATE, date=None)])
    with pytest.raises(ValueError, match="the federal tables are under more than one election date"):
        oregon.oregon_pages([page(*SENATE), page(HOUSE, *FIRST, date="November 5, 2024")])


def test_printed_years_come_from_the_page_titles() -> None:
    assert oregon.printed_years(ABSTRACT) == {2026}
    assert oregon.printed_years([page(*SENATE, date="November 5, 2024")]) == {2024}
    split = [(105.0, 740.0, "November 3, 2026"), (240.0, 740.0, ", General Election Abstract of Votes")]
    assert oregon.printed_years([split]) == {2026}  # the 2024 file gives the title in two pieces
    for title in ("May 19, 2026, Primary Election Abstract of Votes", "General Election November 3, 2026"):
        with pytest.raises(ValueError, match="notes.pdf: not an Oregon General Election Abstract of Votes"):
            oregon.printed_years([[(105.0, 740.0, title)]], source="notes.pdf")


@pytest.mark.parametrize("content", [b"", b"County,Votes\nBaker,1\n", b"%PDF-1.7\n1 0 obj\n"])
def test_a_file_that_is_not_a_readable_pdf_is_refused(tmp_path: Path, content: bytes) -> None:
    path = tmp_path / "abstract.pdf"
    path.write_bytes(content)
    with pytest.raises(ValueError, match="abstract.pdf: not a readable PDF"):
        se.extract("OR", [path])
    with pytest.raises(ValueError, match="abstract.pdf: not a readable PDF"):
        se.printed_facts("OR", [path])


def test_the_registered_readers_go_through_the_page_text(monkeypatch: pytest.MonkeyPatch) -> None:
    files = {"2026.pdf": ABSTRACT, "2024.pdf": [page(*SENATE, date="November 5, 2024")]}
    monkeypatch.setattr(oregon, "_page_fragments", lambda path: files[path.name])
    this, earlier = (Path(file) for file in files)
    out = se.extract("OR", [this])
    assert list(out["office"]) == ["us_house", "us_house", "us_senate"]
    assert list(out["dem_votes"]) == [800, 605, 3000]
    # The pages print the election date and no status word, so no label is returned.
    assert se.printed_facts("OR", [this]) == {"election_years": {2026}}
    assert se.printed_facts("OR", [earlier]) == {"election_years": {2024}}
    assert se.printed_facts("OR", [this, earlier]) == {"election_years": {2024, 2026}}
