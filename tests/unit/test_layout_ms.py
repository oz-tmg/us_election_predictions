"""Mississippi recapitulation table: bands of county columns, bold headings, TOTAL check (synthetic)."""

from collections.abc import Iterable, Sequence
from pathlib import Path

import pytest

from election_prediction.data import state_extraction as se
from election_prediction.data.state_layouts import ms
from election_prediction.data.state_layouts.ms import Page, Row

FOOTER = "Statewide Election Management System"
COLUMNS = (*(f"County {n:02d}" for n in range(1, 83)), "TOTAL")
EVERYWHERE = range(82)
WEST, EAST = range(41), range(40, 82)  # two districts that share County 41
HEADER = (
    "Official Recapitulation",
    "Federal and Judicial Election",
    "Names of Counties",
    "Votes cast in the State of Mississippi on the 3rd",
    "day of November 2026",
)
COVER = Page(
    (
        "Official Results",
        "Total Votes Reported by Counties for Federal and Judicial Election",
        "Date of Election: 11/3/2026",
        f"{FOOTER} Page : 1",
    ),
    (),
    (),
)


def _head(text: str) -> Row:
    return Row(True, (text,), ("",) * 83)


def _line(name: str, party: str, counties: Iterable[int], each: int, total: int | None = None) -> Row:
    """A candidate with ``each`` votes in every one of ``counties`` and X under the others."""
    inside = set(counties)
    cells = [str(each) if k in inside else "X" for k in range(82)]
    return Row(False, (name, party), (*cells, str(each * len(inside) if total is None else total)))


def _band(rows: Sequence[Row], columns: Sequence[str] = COLUMNS) -> list[Page]:
    """One band of the table: its rows cut into pages of eleven columns, as the report prints them."""
    pages = []
    for start in range(0, len(columns), 11):
        names = tuple(columns[start : start + 11])
        footer = Row(False, (FOOTER,), (*("",) * (len(names) - 1), "Page : 2"))
        cut = [row._replace(cells=row.cells[start : start + 11]) for row in rows]
        pages.append(Page(HEADER, names, (*cut, footer)))
    return pages


SENATE = [
    _head("United States-Senate"),
    _line("Dee Em", "Democrat", EVERYWHERE, 50),
    _line("Arr Ee", "Republican", EVERYWHERE, 60),
    _line("Eye En", "Independent", EVERYWHERE, 5),
]
HOUSE_1 = [
    _head("US House Of Rep 01-1st Congressional"),  # the heading wraps
    _head("District"),
    _line("Ell Bee", "Libertarian", WEST, 1),
    _line("Dee Two", "Democrat", WEST, 20),
    _line("Arr Two", "Republican", WEST, 30),
]
HOUSE_2 = [
    _head("US House Of Rep 02-2nd Congressional"),
    _head("District"),
    _line("Arr Three", "Republican", EAST, 10),
    _line("Dee Three", "Democrat", EAST, 40),
]
# Other contests are not read, so nothing in them is checked (these rows do not add up).
STATE_HOUSE = [
    _head("State House Of Rep 70-District 70"),
    _line("Eye Two", "Independent", range(3), 7, total=1),
    Row(False, ("Eye Three",), ("?",) * 83),
]
JUDGE = [
    _head("Court Of Appeals 01-District 1  Position 1"),
    _line("Jay Ess", "Nonpartisan", range(5), 9, total=2),
    Row(False, ("a name that wrapped",), ("",) * 83),
]
BAND_1 = [*SENATE, *HOUSE_1]
BAND_2 = [*HOUSE_2, *STATE_HOUSE, *JUDGE]
REPORT = [COVER, *_band(BAND_1), *_band(BAND_2)]


def _report(*bands: Sequence[Row]) -> list[Page]:
    return [COVER, *(page for band in bands for page in _band(band))]


def _swap(rows: Sequence[Row], old: Row, new: Row) -> list[Row]:
    assert old in rows
    return [new if row == old else row for row in rows]


def _by_race(rows: list[dict]) -> dict:
    return {(r["office"], r["district_num"]): r for r in rows}


def _votes(row: dict) -> tuple[int, int, int]:
    return row["dem_votes"], row["rep_votes"], row["other_votes"]


def test_federal_contests_are_read_from_the_total_column() -> None:
    assert len(REPORT) == 17  # a cover and two bands of eight pages
    races = _by_race(ms.mississippi_pages(REPORT, source="recap.pdf"))
    assert set(races) == {("us_senate", None), ("us_house", 1), ("us_house", 2)}  # no state contest
    assert _votes(races[("us_senate", None)]) == (4100, 4920, 410)
    assert races[("us_senate", None)]["winner_party"] == "REPUBLICAN"
    assert _votes(races[("us_house", 1)]) == (820, 1230, 41)
    assert _votes(races[("us_house", 2)]) == (1680, 420, 0)
    assert races[("us_house", 2)]["winner_party"] == "DEMOCRAT"
    assert all(r["state_po"] == "MS" for r in races.values())


def test_a_contest_carries_on_in_the_next_band() -> None:
    # The heading and the first candidate end one band; the other candidates open the next.
    races = _by_race(ms.mississippi_pages(_report([*SENATE, *HOUSE_1[:3]], [*HOUSE_1[3:], *BAND_2])))
    assert _votes(races[("us_house", 1)]) == (820, 1230, 41)
    # A heading alone at the foot of a band, even cut in the middle of its wrap.
    races = _by_race(ms.mississippi_pages(_report([*SENATE, *HOUSE_1[:1]], [*HOUSE_1[1:], *BAND_2])))
    assert _votes(races[("us_house", 1)]) == (820, 1230, 41)


def test_figures_may_carry_thousands_separators() -> None:
    row = SENATE[1]
    with_commas = row._replace(cells=(*row.cells[:-1], "4,100"))
    races = _by_race(ms.mississippi_pages(_report(_swap(BAND_1, row, with_commas), BAND_2)))
    assert _votes(races[("us_senate", None)]) == (4100, 4920, 410)


@pytest.mark.parametrize(
    "heading",
    [
        "United States-Senate Special",
        "United States-Senate Unexpired Term",
        "United States Senate",
        "US Senate Special Election-Statewide",
        "U.S. Senate",
        "US House Of Rep 02-2nd Congressional District Special",
        "US House Of Rep 2-2nd Congressional District",
        "Congress 02-2nd Congressional District",
        "Senate 12-District 12",
    ],
)
def test_a_federal_heading_in_other_words_is_refused(heading: str) -> None:
    special = [_head(heading), _line("Dee Four", "Democrat", EVERYWHERE, 3)]
    with pytest.raises(ValueError, match="recap.pdf: unknown federal contest wording: ") as e:
        ms.mississippi_pages(_report(BAND_1, [*BAND_2, *special]), source="recap.pdf")
    assert repr(heading) in str(e.value)


def test_state_seats_and_the_presidency_are_not_federal_contests() -> None:
    others = [
        _head("State Senate 12-District 12"),
        _line("Dee Four", "Democrat", range(2), 3, total=0),
        _head("United States-President"),
        _line("Arr Four", "Republican", EVERYWHERE, 3, total=0),
        _head("Supreme Court 01-District 1 Position 3"),
        _line("Jay Two", "Nonpartisan", range(9), 3, total=0),
    ]
    races = _by_race(ms.mississippi_pages(_report(BAND_1, [*others, *BAND_2])))
    assert set(races) == {("us_senate", None), ("us_house", 1), ("us_house", 2)}


def test_district_numbers_that_disagree_are_refused() -> None:
    band = [_head("US House Of Rep 01-2nd Congressional District"), *HOUSE_2[2:]]
    with pytest.raises(ValueError, match="recap.pdf: district numbers disagree in 'US House Of Rep 01-2nd"):
        ms.mississippi_pages(_report(BAND_1, band), source="recap.pdf")


def test_county_figures_must_add_up_to_the_total_column() -> None:
    row = HOUSE_1[4]
    low = _line("Arr Two", "Republican", WEST, 30, total=1229)
    message = "recap.pdf us_house 1: Arr Two: county figures do not add up to the printed 1229"
    with pytest.raises(ValueError, match=message):
        ms.mississippi_pages(_report(_swap(BAND_1, row, low), BAND_2), source="recap.pdf")
    one_off = row._replace(cells=("31", *row.cells[1:]))
    with pytest.raises(
        ValueError, match="us_house 1: Arr Two: county figures do not add up to the printed 1230"
    ):
        ms.mississippi_pages(_report(_swap(BAND_1, row, one_off), BAND_2))
    no_total = row._replace(cells=(*row.cells[:-1], "X"))
    with pytest.raises(ValueError, match="us_house 1: Arr Two: no figure in the TOTAL column"):
        ms.mississippi_pages(_report(_swap(BAND_1, row, no_total), BAND_2))


@pytest.mark.parametrize("cell", ["5O", "", "x", "50 50", "-50", "50.0", "1,00", "Page : 2", "５０", "٥٠"])
def test_a_cell_that_is_not_a_number_is_refused(cell: str) -> None:
    row = SENATE[1]
    bad = row._replace(cells=(*row.cells[:7], cell, *row.cells[8:]))
    with pytest.raises(ValueError, match="recap.pdf us_senate: Dee Em: .* is not a number") as e:
        ms.mississippi_pages(_report(_swap(BAND_1, row, bad), BAND_2), source="recap.pdf")
    assert repr(cell) in str(e.value)


def test_a_candidate_without_a_party_is_refused() -> None:
    row = SENATE[2]
    with pytest.raises(ValueError, match="recap.pdf us_senate: candidate without a party: 'Arr Ee'"):
        bare = row._replace(labels=("Arr Ee",))
        ms.mississippi_pages(_report(_swap(BAND_1, row, bare), BAND_2), source="recap.pdf")
    for labels in [("Arr", "Ee", "Republican"), (), ("Arr Ee", "60"), ("Arr Ee", "X")]:
        with pytest.raises(ValueError, match="us_senate: unreadable candidate line: "):
            ms.mississippi_pages(_report(_swap(BAND_1, row, row._replace(labels=labels)), BAND_2))


@pytest.mark.parametrize("party", ["Republican Nominee", "Republican-", "Democrat Party", "republicans"])
def test_a_major_party_in_other_words_is_refused(party: str) -> None:
    # Counted as written it would land among the other candidates.
    row = SENATE[2]
    odd = row._replace(labels=("Arr Ee", party))
    with pytest.raises(ValueError, match="recap.pdf us_senate: Arr Ee: unknown wording of a major party: "):
        ms.mississippi_pages(_report(_swap(BAND_1, row, odd), BAND_2), source="recap.pdf")


def test_two_candidates_of_one_major_party_are_refused() -> None:
    # A general election has one nominee a party: two are a primary, or a misprinted label.
    second = SENATE[1]._replace(labels=("Dee Em", "Republican"))
    with pytest.raises(ValueError, match="recap.pdf us_senate: two candidates of one major party"):
        ms.mississippi_pages(_report(_swap(BAND_1, SENATE[1], second), BAND_2), source="recap.pdf")


def test_a_contest_without_a_democrat_or_republican_is_refused() -> None:
    # A special election is printed under the regular heading with its candidates as Independent.
    special = [
        HOUSE_2[0],
        HOUSE_2[1],
        *(row._replace(labels=(row.labels[0], "Independent")) for row in HOUSE_2[2:]),
    ]
    with pytest.raises(ValueError, match="recap.pdf us_house 2: no Democrat and no Republican"):
        ms.mississippi_pages(_report(BAND_1, [*special, *STATE_HOUSE]), source="recap.pdf")
    # One major party alone is an ordinary contest.
    alone = [*HOUSE_2[:3], _line("Ell Two", "Libertarian", EAST, 40)]
    races = _by_race(ms.mississippi_pages(_report(BAND_1, alone)))
    assert _votes(races[("us_house", 2)]) == (0, 420, 1680)


def test_a_line_without_figures_in_a_federal_contest_is_refused() -> None:
    # A name wrapped onto a line of its own is not taken for the next heading.
    wrapped = Row(False, ("Arr Ee the",), ("",) * 83)
    band = [*SENATE[:2], wrapped, *SENATE[2:], *HOUSE_1]
    message = "recap.pdf us_senate: line without figures in a federal contest: 'Arr Ee the'"
    with pytest.raises(ValueError, match=message):
        ms.mississippi_pages(_report(band, BAND_2), source="recap.pdf")


def test_a_federal_heading_that_is_not_bold_is_refused() -> None:
    # After another contest a line without figures is skipped, unless it words a federal contest.
    plain = Row(False, ("United States-Senate",), ("",) * 83)
    with pytest.raises(
        ValueError, match="recap.pdf: federal heading not printed as a heading: 'United States-"
    ):
        ms.mississippi_pages(_report(HOUSE_1, [*BAND_2, plain, *SENATE[1:]]), source="recap.pdf")
    special = Row(False, ("United States-Senate Special",), ("",) * 83)
    with pytest.raises(ValueError, match="unknown federal contest wording: 'United States-Senate Special'"):
        ms.mississippi_pages(
            _report(BAND_1, [*BAND_2, special, _line("Dee Four", "Democrat", EVERYWHERE, 3)])
        )


def test_a_contest_printed_twice_is_refused() -> None:
    with pytest.raises(ValueError, match="recap.pdf: 'United States-Senate' appears twice"):
        ms.mississippi_pages(_report(BAND_1, BAND_2, SENATE), source="recap.pdf")
    message = "'US House Of Rep 02-2nd Congressional District' appears twice"
    with pytest.raises(ValueError, match=message):
        ms.mississippi_pages(_report(BAND_1, [*BAND_2, *HOUSE_2]))


def test_a_candidate_listed_twice_is_refused() -> None:
    with pytest.raises(ValueError, match="recap.pdf us_senate: a candidate is listed twice"):
        ms.mississippi_pages(_report([*SENATE, SENATE[3], *HOUSE_1], BAND_2), source="recap.pdf")


def test_a_federal_heading_without_candidates_is_refused() -> None:
    with pytest.raises(ValueError, match="recap.pdf us_house 2: no candidate lines"):
        ms.mississippi_pages(_report(BAND_1, [*STATE_HOUSE, *HOUSE_2[:2]]), source="recap.pdf")
    # Two headings in a row read as one, which is no known wording.
    with pytest.raises(ValueError, match="unknown federal contest wording: 'United States-Senate US House"):
        ms.mississippi_pages(_report([SENATE[0], *HOUSE_1], BAND_2))


def test_a_report_without_a_federal_contest_is_refused() -> None:
    with pytest.raises(ValueError, match="recap.pdf: no U.S. House or Senate contest found"):
        ms.mississippi_pages(_report([*STATE_HOUSE, *JUDGE]), source="recap.pdf")
    with pytest.raises(ValueError, match="no U.S. House or Senate contest found"):
        ms.mississippi_pages([COVER])


def test_candidates_of_a_contest_must_show_x_under_the_same_counties() -> None:
    shifted = _line("Dee Two", "Democrat", range(1, 42), 20)
    band = _swap(BAND_1, HOUSE_1[3], shifted)
    with pytest.raises(ValueError, match="recap.pdf us_house 1: candidates do not show X under the same"):
        ms.mississippi_pages(_report(band, BAND_2), source="recap.pdf")


def test_a_statewide_contest_shows_no_x_and_a_district_some_county() -> None:
    partial = [SENATE[0], *(_line(r.labels[0], r.labels[1], range(81), 50) for r in SENATE[1:])]
    with pytest.raises(ValueError, match="recap.pdf us_senate: X under a county in a statewide contest"):
        ms.mississippi_pages(_report([*partial, *HOUSE_1], BAND_2), source="recap.pdf")
    nowhere = [*HOUSE_1[:2], *(_line(r.labels[0], r.labels[1], (), 0) for r in HOUSE_1[2:])]
    with pytest.raises(ValueError, match="us_house 1: no county has figures"):
        ms.mississippi_pages(_report([*SENATE, *nowhere], BAND_2))


def test_every_county_is_in_some_house_district() -> None:
    short = [*HOUSE_2[:2], *(_line(r.labels[0], r.labels[1], range(42, 82), 10) for r in HOUSE_2[2:])]
    with pytest.raises(ValueError, match="recap.pdf: a county has no figures in any U.S. House district"):
        ms.mississippi_pages(_report(BAND_1, short), source="recap.pdf")  # County 42 is in neither
    races = _by_race(ms.mississippi_pages(_report(SENATE)))  # no House contest at all: nothing to check
    assert set(races) == {("us_senate", None)}


def test_every_band_shows_the_82_counties_and_total_in_one_order() -> None:
    first, second = _band(BAND_1), _band(BAND_2)
    with pytest.raises(ValueError, match="recap.pdf: pages 2-8 show 71 county columns, 71 different, not 82"):
        ms.mississippi_pages([COVER, *first[:3], *first[4:], *second], source="recap.pdf")  # a page lost
    doubled = (*COLUMNS[:5], COLUMNS[0], *COLUMNS[6:])
    with pytest.raises(ValueError, match="pages 2-9 show 82 county columns, 81 different, not 82 counties"):
        ms.mississippi_pages([COVER, *_band(BAND_1, doubled), *second])
    with pytest.raises(ValueError, match="pages 10-17 list the counties in another order"):
        ms.mississippi_pages([COVER, *first, second[1], second[0], *second[2:]])
    with pytest.raises(ValueError, match="recap.pdf: the report ends at page 16 without a TOTAL column"):
        ms.mississippi_pages([COVER, *first, *second[:-1]], source="recap.pdf")
    with pytest.raises(ValueError, match="pages 2-16 show 159 county columns, 82 different, not 82"):
        ms.mississippi_pages([COVER, *first[:-1], *second])  # the first band's last page lost


def test_every_page_of_a_band_lists_the_same_rows() -> None:
    first, second = _band(BAND_1), _band(BAND_2)
    with pytest.raises(ValueError, match="recap.pdf: page 5 does not list the same rows as page 2"):
        ms.mississippi_pages([COVER, *first[:3], second[3], *first[4:], *second], source="recap.pdf")
    page = first[2]
    renamed = page._replace(
        rows=(page.rows[0], page.rows[1]._replace(labels=("Dee Emm", "Democrat")), *page.rows[2:])
    )
    with pytest.raises(ValueError, match="page 4 does not list the same rows as page 2"):
        ms.mississippi_pages([COVER, *first[:2], renamed, *first[3:], *second])


def test_a_page_of_the_table_without_county_names_is_refused() -> None:
    page = Page(("Official Recapitulation",), (), (SENATE[1],))
    with pytest.raises(ValueError, match="recap.pdf: page 2 has a table but no county names"):
        ms.mississippi_pages([COVER, page, *REPORT[1:]], source="recap.pdf")
    # A page read without its sideways names has every line in its header, the table's title too:
    # a whole band of such pages is not passed over like a cover.
    unnamed = [Page((*page.header, "United States-Senate"), (), ()) for page in _band(BAND_2)]
    with pytest.raises(ValueError, match="recap.pdf: page 10 has a table but no county names"):
        ms.mississippi_pages([COVER, *_band(BAND_1), *unnamed], source="recap.pdf")


@pytest.mark.parametrize("title", ["Democratic Primary Election", "General Election Runoff"])
def test_a_primary_or_runoff_report_is_refused(title: str) -> None:
    pages = [
        page._replace(header=(HEADER[0], title, *HEADER[2:])) if page.columns else page for page in REPORT
    ]
    with pytest.raises(ValueError, match=f"recap.pdf: not a general election report: '{title}'"):
        ms.mississippi_pages(pages, source="recap.pdf")
    cover = COVER._replace(header=(COVER.header[0], f"Total Votes Reported by Counties for {title}"))
    with pytest.raises(ValueError, match="not a general election report: 'Total Votes Reported"):
        ms.mississippi_pages([cover, *REPORT[1:]])


def _dated(cover_date: str, day: str, month_and_year: str) -> list[Page]:
    """REPORT with another election date on the cover and in the page headers."""
    cover = COVER._replace(header=(*COVER.header[:2], f"Date of Election: {cover_date}", COVER.header[3]))
    header = (*HEADER[:3], f"Votes cast in the State of Mississippi on the {day}", f"day of {month_and_year}")
    return [cover, *(page._replace(header=header) for page in REPORT[1:])]


def test_only_a_november_general_election_day_is_read() -> None:
    # The Tuesday after the first Monday of November: 3 November 2026, 5 November 2024.
    races = _by_race(ms.mississippi_pages(_dated("11/5/2024", "5th", "November 2024")))
    assert _votes(races[("us_senate", None)]) == (4100, 4920, 410)
    # A primary, a runoff or a special election on another day, whatever the report is called.
    with pytest.raises(
        ValueError, match="recap.pdf: page 1: not a general election day: 'Date of Election: 3"
    ):
        ms.mississippi_pages(_dated("3/10/2026", "10th", "March 2026"), source="recap.pdf")
    with pytest.raises(ValueError, match="recap.pdf: page 2: not a general election day: '24 November 2026'"):
        ms.mississippi_pages(_dated("11/3/2026", "24th", "November 2026"), source="recap.pdf")
    with pytest.raises(ValueError, match="page 2: not a general election day: '3 November 2024'"):
        ms.mississippi_pages(_dated("11/5/2024", "3rd", "November 2024"))  # a Sunday
    with pytest.raises(ValueError, match="page 1: not a general election day: 'Date of Election: 12/1/2026'"):
        ms.mississippi_pages(_dated("12/1/2026", "3rd", "November 2026"))
    undated = [page._replace(header=page.header[:1]) for page in REPORT]
    with pytest.raises(ValueError, match="recap.pdf: no election date printed"):
        ms.mississippi_pages(undated, source="recap.pdf")


def test_runs_are_laid_out_under_the_sideways_column_names() -> None:
    sideways = [(192.0, 400.0, "TOTAL"), (100.0, 400.0, "County 01"), (146.0, 400.0, "County 02")]
    upright = [
        (184.0, 359.0, False, "123456"),  # right-aligned: a long figure starts left of its column name
        (10.0, 360.5, False, "Dee Em"),  # the name sits a little above its figures
        (60.0, 359.0, False, "Democrat"),
        (103.0, 359.0, False, "1234"),
        (164.0, 359.0, False, "X"),
        (30.0, 380.0, True, "United States-Senate"),
        (20.0, 450.0, True, "Official Recapitulation"),
        (15.0, 420.0, False, "day of November 2026"),
        (10.0, 20.0, False, FOOTER),
        (300.0, 20.0, False, "Page : 2"),
    ]
    page = ms.page_from_runs(upright, sideways)
    assert page.header == ("Official Recapitulation", "day of November 2026")
    assert page.columns == ("County 01", "County 02", "TOTAL")
    assert page.rows == (
        Row(True, ("United States-Senate",), ("", "", "")),
        Row(False, ("Dee Em", "Democrat"), ("1234", "X", "123456")),
        Row(False, (FOOTER,), ("", "", "Page : 2")),
    )
    # Two runs under one column share its cell; a missing figure leaves its cell empty.
    crowded = [(10.0, 359.0, False, "Dee Em"), (103.0, 359.0, False, "12"), (115.0, 359.0, False, "34")]
    assert ms.page_from_runs(crowded, sideways).rows == (Row(False, ("Dee Em",), ("12 34", "", "")),)
    # Without sideways names the page has no table: every line is a header line.
    cover = ms.page_from_runs(
        [(10.0, 300.0, False, "Date of Election: 11/3/2026"), (10.0, 350.0, False, "Official Results")], []
    )
    assert cover == Page(("Official Results", "Date of Election: 11/3/2026"), (), ())


def _files(monkeypatch: pytest.MonkeyPatch, files: dict[str, list[Page]]) -> list[Path]:
    monkeypatch.setattr(ms, "_read_pages", lambda path: files[path.name])
    return [Path(name) for name in files]


@pytest.mark.parametrize("content", [b"", b"not a PDF", b"%PDF-1.7\n1 0 obj\n<< /Type /Catalog >>\n"])
def test_a_file_that_is_not_a_readable_pdf_is_refused(tmp_path: Path, content: bytes) -> None:
    path = tmp_path / "recap.pdf"
    path.write_bytes(content)
    with pytest.raises(ValueError, match="recap.pdf: not a readable PDF"):
        se.extract("MS", [path])
    with pytest.raises(ValueError, match="recap.pdf: not a readable PDF"):
        se.printed_facts("MS", [path])


def test_registered_parser_returns_the_capture_columns(monkeypatch: pytest.MonkeyPatch) -> None:
    (path,) = _files(monkeypatch, {"recap.pdf": REPORT})
    frame = se.extract("MS", [path])
    assert list(frame["office"]) == ["us_house", "us_house", "us_senate"]
    assert list(frame["district_num"].astype("Int64").fillna(0)) == [1, 2, 0]
    assert list(frame["dem_votes"]) == [820, 1680, 4100]
    assert list(frame["rep_votes"]) == [1230, 420, 4920]
    assert list(frame["other_votes"]) == [41, 0, 410]
    assert set(frame["state_po"]) == {"MS"}


def test_printed_facts_are_the_election_year_and_status_word(monkeypatch: pytest.MonkeyPatch) -> None:
    earlier = [
        Page(tuple(line.replace("2026", "2024") for line in page.header), page.columns, page.rows)
        for page in REPORT
    ]
    paths = _files(monkeypatch, {"recap.pdf": REPORT, "earlier.pdf": earlier})
    assert se.printed_facts("MS", paths[:1]) == {"election_years": {2026}, "label": "official"}
    assert se.printed_facts("MS", paths[1:]) == {"election_years": {2024}, "label": "official"}
    assert se.printed_facts("MS", paths) == {"election_years": {2024, 2026}, "label": "official"}


def test_printed_facts_leave_out_what_the_report_does_not_print(monkeypatch: pytest.MonkeyPatch) -> None:
    bare_cover = COVER._replace(header=(COVER.header[1], COVER.header[3]))
    bare_pages = [page._replace(header=("Names of Counties",)) for page in REPORT[1:]]
    unofficial_cover = COVER._replace(header=("Unofficial Results", *COVER.header[1:]))
    files = {
        "pages-only.pdf": [bare_cover, *REPORT[1:]],
        "cover-only.pdf": [COVER, *bare_pages],
        "neither.pdf": [bare_cover, *bare_pages],
        "unofficial.pdf": [unofficial_cover, *REPORT[1:]],
        "other.pdf": [Page(("Official Results", "Date of Election: 11/3/2026"), (), ())],
    }
    pages_only, cover_only, neither, unofficial, other = _files(monkeypatch, files)
    assert se.printed_facts("MS", [pages_only]) == {"election_years": {2026}, "label": "official"}
    assert se.printed_facts("MS", [cover_only]) == {"election_years": {2026}, "label": "official"}
    assert se.printed_facts("MS", [neither]) == {}
    # The page headers still say "Official Recapitulation": one "Unofficial" is enough.
    assert se.printed_facts("MS", [unofficial]) == {"election_years": {2026}, "label": "unofficial"}
    with pytest.raises(ValueError, match="other.pdf: not a Statewide Election Management System recap"):
        se.printed_facts("MS", [other])
