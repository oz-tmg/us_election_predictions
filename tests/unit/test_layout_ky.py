"""Synthetic checks for Kentucky's "Official <year> General Election Results" PDF."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from pathlib import Path

import pytest

from election_prediction.data import state_extraction as se
from election_prediction.data.state_layouts import ky
from election_prediction.data.state_layouts.ky import Cell

Pages = list[list[Cell]]
Candidate = tuple[str, str, str]
DAY = "November 3, 2026"
SENATE = "United States Senator"
HOUSE = "United States Representative in Congress"
R: Candidate = ("Republican Party", "Ann", "ARR")
D: Candidate = ("Democratic Party", "Dan", "DEE")
E: Candidate = ("Democratic Party", "Eve", "EAST")
K: Candidate = ("Kentucky Party", "Kay", "KENT")
W: Candidate = ("Write-In", "Will", "WRITE")
Y: Candidate = ("Write-In", "Yan", "YET")
COUNTIES = [f"County {chr(65 + n // 26)}{chr(65 + n % 26)}" for n in range(120)]
#: The first county of each district. Six counties lie in two districts.
STARTS = {1: 0, 2: 34, 3: 53, 4: 54, 5: 73, 6: 104}
#: The order of the two parties differs, a district has no Democrat, others have small parties.
HOUSE_CANDIDATES = {1: [R, D], 2: [R, D, W], 3: [E, R, W, Y], 4: [R, W], 5: [R], 6: [E, R, K, W, Y]}
VOTES = {"EAST": 3000, "ARR": 2000, "DEE": 900, "KENT": 40, "WRITE": 3, "YET": 1}


def _title_page(office: str, *, day: str = DAY, status: str = "Official 2026") -> list[Cell]:
    texts = ["Commonwealth of Kentucky", "Sam Sample, Secretary of State", day]
    texts += [f"{status} General Election Results", *office.split("\n")]
    return [Cell(300, 383 - 16 * n, 14.3, text) for n, text in enumerate(texts)]


def _page_heading(year: int = 2026) -> list[Cell]:
    texts = ["Commonwealth of Kentucky", "Sam Sample, Secretary of State", f"{year} General Election Results"]
    return [Cell(x, 547, 12, text) for x, text in zip((36, 290, 584), texts, strict=True)]


def _column_end(count: int, column: int) -> float:
    width = 108.0 if count < 4 else 93.6
    return (792 - 86.4 - count * width) / 2 + 86.4 + (column + 1) * width


def _row(label: str, votes: Sequence[int], y: float) -> list[Cell]:
    count = len(votes)
    cells = [Cell(_column_end(count, -1) - 86.4, y, 10, label)]
    for column, figure in enumerate(f"{v:,}" for v in votes):
        room = 10 * (0.556 * len(figure.replace(",", "")) + 0.278 * figure.count(","))
        cells.append(Cell(_column_end(count, column) - room, y, 10, figure))
    return cells


def _heading(candidates: Sequence[Candidate], y: float) -> list[Cell]:
    """In the order of the file: the parties, then the two name lines of one candidate after another."""
    ends = [_column_end(len(candidates), n) for n in range(len(candidates))]
    cells = [Cell(end - 75, y, 10, party) for end, (party, _, _) in zip(ends, candidates, strict=True)]
    for end, (_, first, last) in zip(ends, candidates, strict=True):
        cells += [Cell(end - 25, y - 26, 10, first), Cell(end - 35, y - 37, 10, last)]
    return cells


def _contest(titles: Sequence[str], candidates: Sequence[Candidate], counties: Sequence[str]) -> Pages:
    """The tables of one contest, 40 counties to a page; on a later page the heading comes last."""
    votes = [VOTES[last] for _, _, last in candidates]
    rows = [(county, votes) for county in counties]
    rows.append(("Total Votes", [v * len(counties) for v in votes]))
    pages = []
    for start in range(0, len(rows), 40):
        cells = _page_heading()
        if start == 0:
            cells += [Cell(330, 489 - 14 * n, 12, title) for n, title in enumerate(titles)]
            cells += _heading(candidates, 452)
        for n, (label, values) in enumerate(rows[start : start + 40]):
            cells += _row(label, values, 400 - 9 * n)
        if start:
            cells += _heading(candidates, 452)
        pages.append(cells)
    return pages


def _titles(number: int) -> list[str]:
    office = "US Representative" if number > 1 else HOUSE
    return [office, f"{ky._ORDINALS[number - 1]} Congressional District"]


def _counties(number: int) -> list[str]:
    return COUNTIES[STARTS[number] : STARTS[number] + ky.DISTRICT_COUNTIES[number - 1]]


def _house(number: int, candidates: Sequence[Candidate] | None = None) -> Pages:
    return _contest(_titles(number), candidates or HOUSE_CANDIDATES[number], _counties(number))


def _pages(*, senate: bool = True, house: dict[int, Pages] | None = None) -> Pages:
    pages = []
    if senate:
        pages += [_title_page(f"For the office of\n{SENATE}"), *_contest([SENATE], [R, D, K, W], COUNTIES)]
    pages.append(_title_page(f"For the office of\n{HOUSE}"))
    for number in range(1, 7):
        pages += (house or {}).get(number, _house(number))
    pages.append(_title_page("For the office of\nState Senator"))
    pages += _contest(["State Senator", "2nd Senatorial District"], [R], COUNTIES[:3])
    pages.append(_title_page("For the Constitutional Amendment"))
    return pages


def _changed(pages: Pages, old: str, new: str | None, *, count: int = -1) -> Pages:
    """Every cell of one text (or the first ``count``) with another text, or without the cell."""
    out: Pages = []
    for page in pages:
        out.append([])
        for cell in page:
            if cell.text == old and count:
                count -= 1
                if new is not None:
                    out[-1].append(cell._replace(text=new))
            else:
                out[-1].append(cell)
    assert out != pages
    return out


def _write_pdf(path: Path, pages: Pages) -> None:
    """A PDF with one piece of text per cell, on a page scaled a little, as in the state's files."""
    from pypdf import PdfWriter
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

    writer = PdfWriter()
    font = DictionaryObject({NameObject("/Type"): NameObject("/Font")})
    font[NameObject("/Subtype")] = NameObject("/Type1")
    font[NameObject("/BaseFont")] = NameObject("/Helvetica")
    fonts = DictionaryObject({NameObject("/F1"): font})
    for cells in pages:
        page = writer.add_blank_page(width=792, height=612)
        page[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): fonts})
        text = "1.002 0 0 1 0 0.15 cm\n" + "".join(
            f"BT /F1 {c.size / 1.002:.4f} Tf {c.x / 1.002:.4f} {c.y - 0.15:.4f} Td ({c.text}) Tj ET\n"
            for c in cells
        )
        content = DecodedStreamObject()
        content.set_data(text.encode("latin-1"))
        page[NameObject("/Contents")] = content
    writer.write(path)


def test_every_federal_contest_is_read_from_a_pdf(tmp_path: Path) -> None:
    path = tmp_path / "certification.pdf"
    _write_pdf(path, _pages())
    out = se.extract("KY", [path]).astype({"district_num": object}).to_dict(orient="records")
    assert [r["district_num"] for r in out[:6]] == [1, 2, 3, 4, 5, 6]
    columns = ("office", "dem_votes", "rep_votes", "other_votes", "winner_party")
    assert [tuple(r[c] for c in columns) for r in out] == [
        ("us_house", 31500, 70000, 0, "REPUBLICAN"),
        ("us_house", 18000, 40000, 60, "REPUBLICAN"),
        ("us_house", 3000, 2000, 4, "DEMOCRAT"),
        ("us_house", 0, 42000, 63, "REPUBLICAN"),
        ("us_house", 0, 66000, 0, "REPUBLICAN"),
        ("us_house", 48000, 32000, 704, "DEMOCRAT"),
        ("us_senate", 108000, 240000, 5160, "REPUBLICAN"),
    ]
    assert se.printed_facts("KY", [path]) == {"election_years": {2026}, "label": "official"}


def test_a_file_that_is_not_a_pdf_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "page.pdf"
    path.write_text("<html>Access denied</html>")
    with pytest.raises(ValueError, match="page.pdf: not a readable PDF"):
        se.extract("KY", [path])


def _in_year(pages: Pages, day: str) -> Pages:
    return _changed(
        [[c._replace(text=c.text.replace("2026 General", f"{day[-4:]} General")) for c in p] for p in pages],
        DAY,
        day,
    )


def test_only_a_year_without_a_regular_senate_term_is_read_without_that_contest() -> None:
    pages = _pages(senate=False)
    for day in ("November 5, 2024", "November 5, 2030"):
        assert [r["office"] for r in ky.kentucky_rows(_in_year(pages, day))] == ["us_house"] * 6
    for day in (DAY, "November 7, 2028", "November 2, 2032"):
        with pytest.raises(ValueError, match=f"no U.S. Senate contest in {day[-4:]}"):
            ky.kentucky_rows(_in_year(pages, day) if day != DAY else pages)


def test_the_place_on_the_page_counts_and_not_the_order_of_the_text() -> None:
    contests = ky.kentucky_contests(_pages())
    assert contests == ky.kentucky_contests([page[::-1] for page in _pages()])
    third = contests[("us_house", 3)]
    assert third.candidates == [(party, f"{first} {last}") for party, first, last in (E, R, W, Y)]
    assert third.total == [3000, 2000, 3, 1]
    assert len(contests[("us_senate", None)].counties) == 120


#: District 3 of the state's 2024 file: every cell with its place and size, in the file's order.
DISTRICT_3_OF_2024 = """
343.0 489.2 12.03 US Representative|320.8 475.4 12.03 3rd Congressional District
271.1 452.6 9.74 Democratic Party|365.3 452.6 9.74 Republican Party|498.2 452.6 9.74 Write-In
591.8 452.6 9.74 Write-In|312.7 426.4 9.74 Morgan|291.7 415.2 9.74 McGARVEY|418.7 426.4 9.74 Mike
398.8 415.2 9.74 CRAVEN|505.3 426.4 9.74 Daniel|492.0 415.2 9.74 COBBLE|602.0 426.4 9.74 Jared
580.6 415.2 9.74 RANDALL|165.6 399.5 9.74 Jefferson|310.4 399.5 9.74 203,100|404.0 399.5 9.74 124,713
522.0 399.5 9.74 27|615.6 399.5 9.74 24|165.6 383.8 9.74 Total Votes|310.4 383.8 9.74 203,100
404.0 383.8 9.74 124,713|522.0 383.8 9.74 27|615.6 383.8 9.74 24
"""


def test_the_places_are_those_of_the_real_file() -> None:
    parts = [part.split(maxsplit=3) for part in DISTRICT_3_OF_2024.strip().replace("\n", "|").split("|")]
    cells = [Cell(float(x), float(y), float(size), text) for x, y, size, text in parts]
    [(title, heading, rows)] = ky._tables(ky.lines_of(cells))
    assert ky._SEATS[title] == ("us_house", 3)
    assert ky._candidates(heading, rows, where="KY") == [
        ("Democratic Party", "Morgan McGARVEY"),
        ("Republican Party", "Mike CRAVEN"),
        ("Write-In", "Daniel COBBLE"),
        ("Write-In", "Jared RANDALL"),
    ]


def test_two_contests_may_stand_on_one_page() -> None:
    [first], [second] = _house(4), _house(5)
    lower = [c._replace(y=c.y - 400) for c in second if c not in _page_heading()]
    pages = _pages(house={4: [first + lower], 5: []})
    assert ky.kentucky_rows(pages) == ky.kentucky_rows(_pages())


def _without_column(pages: Pages, count: int, column: int) -> Pages:
    end = _column_end(count, column)
    width = 108.0 if count < 4 else 93.6
    return [[c for c in p if c.y > 455 or not end - width < c.x < end] for p in pages]


@pytest.mark.parametrize(
    ("number", "column"), [(n, k) for n, people in HOUSE_CANDIDATES.items() for k in range(len(people))]
)
def test_a_column_lost_from_heading_and_rows_is_refused(number: int, column: int) -> None:
    """No count and no total shows it: only the place of the columns that are left."""
    count = len(HOUSE_CANDIDATES[number])
    pages = _without_column(_house(number), count, column)
    message = f"not where a table of {count - 1} candidates" if count > 1 else "unrecognised or repeated"
    with pytest.raises(ValueError, match=message):
        ky.kentucky_rows(_pages(house={number: pages}))


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("900", None, "County AA has 1 votes, expected 2"),
        ("2,000", "20,000", "County AA is not where a table of 2"),
        ("2,000", "2,0OO", "heading 'County AA 2,0OO 900' does not fit"),
        ("2,000", "2,001", r"add up to \[70001, 31500\], printed \[70000, 31500\]"),
        ("Democratic Party", None, "County AA has 2 votes, expected 1"),
        ("Democratic Party", "Democrats", "unrecognised or repeated contest"),
        ("Democratic Party", "Democrat Party", "expected one Democratic or Republican"),
        ("Democratic Party", "Republican Party", "expected one Democratic or Republican"),
        ("County AB", "County AA", "County AA appears twice"),
        ("Total Votes", "County ZZ", "no Total Votes row"),
        ("County AT", "Total Votes", "appears twice or after"),
        ("1st Congressional District", "7th Congressional District", "unrecognised or repeated contest"),
        ("1st Congressional District", "2nd Congressional District", "unrecognised or repeated contest"),
        ("1st Congressional District", None, "unrecognised or repeated contest"),
        (HOUSE, SENATE, "unrecognised or repeated contest"),
    ],
)
def test_a_damaged_contest_is_refused(old: str, new: str | None, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        ky.kentucky_rows(_pages(house={1: _changed(_house(1), old, new, count=1)}))


def test_a_name_must_stand_over_its_column() -> None:
    def moved(where: Callable[[Cell], bool], by: float) -> Pages:
        return [[c._replace(x=c.x + by) if where(c) else c for c in page] for page in _house(1)]

    with pytest.raises(ValueError, match="'Republican Party Democratic Party' does not fit the 2 columns"):
        ky.kentucky_rows(_pages(house={1: moved(lambda c: c.text == "Democratic Party", 108)}))
    with pytest.raises(ValueError, match="'ARR DEE' does not fit"):
        ky.kentucky_rows(_pages(house={1: moved(lambda c: c.text == "DEE", -108)}))
    with pytest.raises(ValueError, match="'ARR' does not fit"):
        ky.kentucky_rows(_pages(house={1: _changed(_house(1), "DEE", None)}))
    same = _changed(_changed(_house(1), "Dan", "Ann"), "DEE", "ARR")
    with pytest.raises(ValueError, match="one name over two columns"):
        ky.kentucky_rows(_pages(house={1: same}))


def test_a_word_between_the_names_and_the_votes_is_refused() -> None:
    [table] = _house(1)
    for words in (["Withdrawn"], ["Withdrawn", "Withdrawn"]):
        line = [Cell(_column_end(2, n) - 60, 408, 10, word) for n, word in enumerate(words)]
        with pytest.raises(ValueError, match="does not fit the 2 columns|4 lines of heading"):
            ky.kentucky_rows(_pages(house={1: [table + line]}))


def test_columns_of_votes_that_changed_places_are_refused() -> None:
    """The headings, the counts and the totals all fit: only the falling order of the votes is lost."""
    [table] = _house(1)
    ends = [_column_end(2, n) for n in (0, 1)]
    moved = [c if c.y > 400 or c.x < ends[0] - 108 else c._replace(x=c.x + 108) for c in table]
    moved = [c if c.x < ends[1] else c._replace(x=c.x - 216) for c in moved]
    with pytest.raises(ValueError, match=r"not in falling order of votes: \[31500, 70000\]"):
        ky.kentucky_rows(_pages(house={1: [moved]}))


def test_titles_of_two_contests_that_changed_places_are_refused() -> None:
    fourth = _contest(_titles(4), HOUSE_CANDIDATES[5], _counties(5))
    fifth = _contest(_titles(5), HOUSE_CANDIDATES[4], _counties(4))
    with pytest.raises(ValueError, match="us_house 4: 33 counties, expected 21"):
        ky.kentucky_rows(_pages(house={4: fourth, 5: fifth}))


def test_a_county_name_must_stand_in_its_place() -> None:
    pages = [[c._replace(x=c.x - 5) if c.text == "County AC" else c for c in p] for p in _house(1)]
    with pytest.raises(ValueError, match="County AC is not where a table of 2 candidates"):
        ky.kentucky_rows(_pages(house={1: pages}))


def test_a_table_without_its_heading_or_its_rows_is_refused() -> None:
    [table] = _house(1)
    for part in ([c for c in table if c.y > 455 or c.y <= 400], [c for c in table if c.y > 400]):
        with pytest.raises(ValueError, match="without its party headings or without a row"):
            ky.kentucky_rows(_pages(house={1: [part]}))


def test_a_continued_page_must_repeat_the_heading() -> None:
    senate = _contest([SENATE], [R, D, K, W], COUNTIES)
    start = _title_page(f"For the office of\n{SENATE}")
    house = _pages(senate=False)
    assert len(senate) == 4
    other = [senate[0], *_changed(senate[1:2], "KENT", "OTHER"), *senate[2:]]
    for pages, message in [
        (other, "another heading on a continued page"),
        ([senate[0], *senate[2:]], "the counties add up to"),
        (senate[:-1], "no Total Votes row"),
        (senate[1:], "without a title"),
        ([*senate, senate[1]], "without a title after the end"),
        ([], "no Total Votes row"),
    ]:
        with pytest.raises(ValueError, match=message):
            ky.kentucky_rows([start, *pages, *house])


def test_a_lost_county_is_refused_even_if_the_total_agrees() -> None:
    short = _contest(_titles(6), [E, R], _counties(6)[1:])
    with pytest.raises(ValueError, match="us_house 6: 15 counties, expected 16"):
        ky.kentucky_rows(_pages(house={6: short}))
    other = _contest(_titles(6), [E, R], [COUNTIES[0], *_counties(6)[:-1]])
    with pytest.raises(ValueError, match="cover 119 counties, expected 120"):
        ky.kentucky_rows(_pages(house={6: other}))
    senate = [_title_page(f"For the office of\n{SENATE}"), *_contest([SENATE], [R, D], COUNTIES[1:])]
    with pytest.raises(ValueError, match="other counties than the House, 119"):
        ky.kentucky_rows(senate + _pages(senate=False))


def test_a_county_without_votes_is_refused() -> None:
    blank = [
        [c for c in page if c.y != 400] + (_row("County AA", [0, 0], 400) if page else [])
        for page in _changed(_changed(_house(1), "70,000", "68,000"), "31,500", "30,600")
    ]
    with pytest.raises(ValueError, match="us_house 1: no votes in County AA"):
        ky.kentucky_rows(_pages(house={1: blank}))


def test_a_missing_district_is_refused() -> None:
    with pytest.raises(ValueError, match=r"districts \[1, 2, 3, 4, 5\], expected 1 to 6"):
        ky.kentucky_rows(_pages(house={6: []}))


def test_neither_party_or_more_than_five_candidates_is_refused() -> None:
    with pytest.raises(ValueError, match="us_house 5: expected one Democratic or Republican"):
        ky.kentucky_rows(_pages(house={5: _house(5, [K, W])}))
    with pytest.raises(ValueError, match="6 candidates; no table of more than five"):
        ky.kentucky_rows(_pages(house={5: _house(5, [R, D, K, W, W, Y])}))


@pytest.mark.parametrize(
    "office",
    [
        "United States Senator\nUnexpired Term",
        "United States Senator (Unexpired Term)",
        "US Senator",
        "Senator",
        "Representative in Congress",
        "U.S. Representative",
    ],
)
def test_a_federal_office_in_other_words_is_refused(office: str) -> None:
    pages = [*_pages(), _title_page(f"For the office of\n{office}")]
    with pytest.raises(ValueError, match="unrecognised federal office|not the title page"):
        ky.kentucky_rows(pages)


def test_an_unexpired_term_is_refused() -> None:
    pages = _contest([SENATE, "Unexpired Term"], [R, D], COUNTIES)
    with pytest.raises(ValueError, match="unrecognised or repeated contest"):
        ky.kentucky_rows([_title_page(f"For the office of\n{SENATE}"), *pages, *_pages(senate=False)])


def test_a_federal_contest_without_its_own_title_page_is_refused() -> None:
    pages = _pages()
    house = next(n for n, page in enumerate(pages) if page[-1].text == HOUSE)
    with pytest.raises(ValueError, match="us_senate: unrecognised or repeated contest"):
        ky.kentucky_rows(pages[:house] + pages[house + 1 :])
    with pytest.raises(ValueError, match="page 1: neither a title page"):
        ky.kentucky_rows(pages[1:])
    president = _title_page(f"For the office of\n{ky._PRESIDENT}")
    with pytest.raises(ValueError, match="federal contest 'United States Senator' under President"):
        ky.kentucky_rows([president, *pages[1:]])
    with pytest.raises(ValueError, match="a second title page"):
        ky.kentucky_rows([*pages, _title_page(f"For the office of\n{HOUSE}")])


@pytest.mark.parametrize(
    ("page", "message"),
    [
        (_title_page("For the office of\nMayor", status="Unofficial 2026"), "page says 'Unofficial'"),
        ([*_page_heading(), Cell(40, 30, 10, "Preliminary")], "page says 'Preliminary'"),
        ([*_page_heading(), Cell(40, 547, 10, "UNOFFICIAL")], "page says 'UNOFFICIAL'"),
        (_title_page("For the office of\nMayor", status="Final 2026"), "not the title page"),
        (_title_page("For the office of\nMayor", status="Official 2024"), "not the title page"),
        (_title_page("For the office of\nMayor", day="May 19, 2026"), "not the title page"),
        (_title_page("For the office of\nMayor", day="November 10, 2026"), "not a November general election"),
        (_page_heading(2024), "results of 2024, title pages of"),
        ([], "neither a title page nor a page of results"),
        ([Cell(300, 300, 12, "Certificate")], "neither a title page nor a page of results"),
    ],
)
def test_a_page_of_another_election_or_of_another_kind_is_refused(page: list[Cell], message: str) -> None:
    with pytest.raises(ValueError, match=message):
        ky.kentucky_rows([*_pages(), page])


def test_title_pages_of_two_elections_are_refused() -> None:
    old = _title_page("For the office of\nMayor", day="November 5, 2024", status="Official 2024")
    with pytest.raises(ValueError, match="title pages of 2 elections"):
        ky.kentucky_rows([*_pages(), old])
    with pytest.raises(ValueError, match="title pages of 0 elections"):
        ky.kentucky_rows([])
