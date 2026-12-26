"""Kentucky: the Secretary of State's "Official <year> General Election Results" (PDF).

The State Board of Elections posts one file for the whole ballot; 2024 and 2026 have one layout.
Each office has a title page (``For the office of``) with the date of the election, then one table
per contest: a line of party headings, the candidates' names, one row per county and a
``Total Votes`` row. A long table goes on over several pages and repeats its heading on each.

The text layer holds each cell as one piece of text with its place on the page. The order of the
pieces misleads: the names come column by column, and the heading of a continued page comes last
though it stands on top. So the place is used and the order is not. Every table with up to five
candidates, for every office in both files, is centred on the page, with a fixed room for the
county names and columns of one fixed width, and every cell ends at the right edge of its column.

A results row is given only if all of this holds:

* every page is a title page or has the page heading; all title pages name one November general
  election, and the page headings its year; no page has a word such as "unofficial";
* a federal office is known by its title page and a contest by its title; any other title that names
  Congress or a United States office is refused, also under another office;
* a contest has a party, first names and a last name for each candidate, and every row a vote for
  each, and all of them stand in the column where a table of that many candidates has them. So a
  party belongs to the votes under it, and a table that lost a column is refused, because its other
  columns are not where they would be with one candidate less;
* the candidates stand in falling order of their votes, as in every table of both files. So columns
  of votes that changed places are refused;
* a county appears once in a contest and has votes, and the counties add up to the total row in
  every column;
* a contest has at most one Democratic and one Republican candidate, and at least one of them;
* the U.S. House contests are the six districts, each with its number of counties (the same in both
  files; new district lines need new numbers here), which together cover the state's 120 counties.
  So a title over the table of another district is refused, and a county that was lost;
* a U.S. Senate contest has the same 120 counties, and is there in each year in which one of the
  state's two regular terms ends (2026, 2028, 2032 and so on, not 2024 or 2030).

Both parties are not required: in 2024 districts 4 and 5 had no Democratic candidate. A table of
more than five candidates has other columns (the president's has 17) and is refused until one has
been read.

The file cannot show everything. If the parties, with or without the names, changed places over the
votes on every page of a contest, or a party had a wrong name, only a list of the candidates would
show it. Nor can the file show a wrong figure if the total row was made to match, a candidate whom
the state left out of the table, or a special U.S. Senate election that is missing.

The word "Official" is the only status the pages print. They print no signature, no date of a
certification and no word that they were certified or amended; only the names of the files say so.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import NamedTuple

import pandas as pd

from ..state_extraction import from_candidates, party_bucket, register, register_printed_facts

COUNTIES = 120
#: The number of counties in each U.S. House district; six counties lie in two districts.
DISTRICT_COUNTIES = (35, 20, 1, 21, 33, 16)
_STATE = "Commonwealth of Kentucky"
_TITLE_PAGE = re.compile(
    _STATE + r"\n[^\n]+, Secretary of State\nNovember (?P<day>\d{1,2}), (?P<year>\d{4})\n"
    r"Official (?P=year) General Election Results\n"
    r"(?:For the office of\n(?P<office>[^\n]+)|For the Constitutional Amendment)"
)
_PAGE_HEADING = re.compile(_STATE + r" .+, Secretary of State (\d{4}) General Election Results")
_NOT_OFFICIAL = re.compile(r"unofficial|preliminary|incomplete", re.IGNORECASE)
_PRESIDENT = "President and Vice President of the United States"
_OFFICES = {"United States Senator": "us_senate", "United States Representative in Congress": "us_house"}
#: A federal office on a title page, and the title of a federal contest under another office.
_FEDERAL = re.compile(r"United States|\bU\.? ?S\b|Congress|(?<!State )\b(?:Senator|Representative)\b", re.I)
_FEDERAL_CONTEST = re.compile(r"^(?:US|U\.S\.|United States) (?:Senator|Repr)|Congressional District$", re.I)
_ORDINALS = ("1st", "2nd", "3rd", "4th", "5th", "6th")

Seat = tuple[str, int | None]
#: The title lines over a contest. The first House contest prints the office in full.
_SEATS: dict[tuple[str, ...], Seat] = {("United States Senator",): ("us_senate", None)} | {
    (title, f"{ordinal} Congressional District"): ("us_house", number)
    for title in ("United States Representative in Congress", "US Representative")
    for number, ordinal in enumerate(_ORDINALS, start=1)
}
_PARTY = re.compile(r"^(?:[A-Z][A-Za-z ]* Party|Independent|Write-In)$")
_MAJOR = re.compile(r"democrat|republican", re.IGNORECASE)
_VOTES = re.compile(r"^\d{1,3}(?:,\d{3})*$")
_TOTAL = "Total Votes"

#: The form of a table, in points: the page, the room for the county names, and the width of a
#: column by the number of candidates. A cell may be this far from its place.
_PAGE_WIDTH, _NAME_ROOM, _NEAR = 792.0, 86.4, 1.0
_COLUMN_WIDTH = {1: 108.0, 2: 108.0, 3: 108.0, 4: 93.6, 5: 93.6}
#: The width of a digit and of a comma in the file's typeface (Arial), for a size of one point.
_DIGIT, _COMMA = 0.556, 0.278


class Cell(NamedTuple):
    """A piece of text, where it starts on the page (from the left, from below) and its size."""

    x: float
    y: float
    size: float
    text: str


Line = list[Cell]


@dataclass
class Contest:
    candidates: list[tuple[str, str]]  # party and name, from left to right
    counties: dict[str, list[int]]
    total: list[int] | None = None


def lines_of(cells: Sequence[Cell]) -> list[Line]:
    """The lines of a page from the top, each from left to right."""
    lines: list[Line] = []
    for cell in sorted(cells, key=lambda c: -c.y):
        if lines and lines[-1][0].y - cell.y < 2:
            lines[-1].append(cell)
        else:
            lines.append([cell])
    return [sorted(line) for line in lines]


def _text(line: Line) -> str:
    return " ".join(cell.text for cell in line)


def kentucky_sections(
    pages: Sequence[Sequence[Cell]], *, source: str
) -> tuple[date, dict[str, list[list[Line]]]]:
    """The election date, and the pages of tables under each federal office."""
    days: set[date] = set()
    sections: dict[str, list[list[Line]]] = {}
    office: str | None = None
    for number, cells in enumerate(pages, start=1):
        where = f"{source} page {number}"
        lines = lines_of(cells)
        texts = [_text(line) for line in lines]
        if word := _NOT_OFFICIAL.search(" ".join(texts)):
            raise ValueError(f"{where}: the page says {word[0]!r}")
        if texts and texts[0] == _STATE:
            if not (title := _TITLE_PAGE.fullmatch("\n".join(texts))):
                raise ValueError(f"{where}: not the title page of an office: {texts[1:]}")
            day = date(int(title["year"]), 11, int(title["day"]))
            if day.weekday() != 1 or not 2 <= day.day <= 8:
                raise ValueError(f"{where}: {day} is not a November general election day")
            days.add(day)
            office = title["office"] or ""
            if office in _OFFICES:
                if office in sections:
                    raise ValueError(f"{where}: a second title page for {office}")
                sections[office] = []
            elif office != _PRESIDENT and _FEDERAL.search(office):
                raise ValueError(f"{where}: unrecognised federal office {office!r}")
            continue
        headings = [m for text in texts if (m := _PAGE_HEADING.fullmatch(text))]
        if office is None or len(headings) != 1:
            raise ValueError(f"{where}: neither a title page nor a page of results under one")
        if {int(headings[0][1])} != {day.year for day in days}:
            raise ValueError(f"{where}: results of {headings[0][1]}, title pages of {sorted(map(str, days))}")
        if office in _OFFICES:
            sections[office].append([line for line in lines if not _PAGE_HEADING.fullmatch(_text(line))])
        elif stray := [text for text in texts if _FEDERAL_CONTEST.search(text)]:
            raise ValueError(f"{where}: federal contest {stray[0]!r} under {office or 'an amendment'}")
    if len(days) != 1:
        raise ValueError(f"{source}: title pages of {len(days)} elections, expected one")
    return days.pop(), sections


def _is_row(line: Line) -> bool:
    label, *votes = (cell.text for cell in line)
    return bool(votes) and not _VOTES.match(label) and all(_VOTES.match(text) for text in votes)


def _tables(lines: list[Line]) -> Iterator[tuple[tuple[str, ...], list[Line], list[Line]]]:
    """The tables of a page: the title lines, none on a continued page, the heading and the rows."""
    at = 0
    while at < len(lines):
        start = at
        while at < len(lines) and not _is_row(lines[at]):
            at += 1
        first = at
        while at < len(lines) and _is_row(lines[at]):
            at += 1
        parties = (n for n in range(start, first) if all(_PARTY.match(cell.text) for cell in lines[n]))
        top = next(parties, first)
        yield tuple(_text(line) for line in lines[start:top]), lines[top:first], lines[first:at]


def _candidates(heading: list[Line], rows: list[Line], *, where: str) -> list[tuple[str, str]]:
    """Party and name of each candidate, after every cell was found in its column."""
    if not heading or not rows:
        raise ValueError(f"{where}: a table without its party headings or without a row")
    count = len(heading[0])
    if count not in _COLUMN_WIDTH:
        raise ValueError(f"{where}: {count} candidates; no table of more than five has been read")
    width = _COLUMN_WIDTH[count]
    left = (_PAGE_WIDTH - _NAME_ROOM - count * width) / 2
    edges = [left + _NAME_ROOM + width * (n + 1) for n in range(count)]
    for label, *votes in rows:
        if len(votes) != count:
            raise ValueError(f"{where}: {label.text} has {len(votes)} votes, expected {count}")
        ends = [
            c.x + c.size * (_DIGIT * sum(ch.isdigit() for ch in c.text) + _COMMA * c.text.count(","))
            for c in votes
        ]
        if abs(label.x - left) > _NEAR or any(abs(a - b) > _NEAR for a, b in zip(ends, edges, strict=True)):
            raise ValueError(f"{where}: {label.text} is not where a table of {count} candidates has it")
    for line in heading:
        if len(line) != count or not all(
            edge - width < cell.x < edge for cell, edge in zip(line, edges, strict=True)
        ):
            raise ValueError(f"{where}: heading {_text(line)!r} does not fit the {count} columns")
    if len(heading) != 3:
        raise ValueError(f"{where}: {len(heading)} lines of heading, expected party, first and last names")
    return [(party.text, f"{first.text} {last.text}") for party, first, last in zip(*heading, strict=True)]


def kentucky_contests(pages: Sequence[Sequence[Cell]], *, source: str = "KY") -> dict[Seat, Contest]:
    """Every federal contest of a file, after all checks."""
    contests: dict[Seat, Contest] = {}
    day, sections = kentucky_sections(pages, source=source)
    for office, section in sections.items():
        contest: Contest | None = None
        where = f"{source} {office}"
        for title, heading, rows in (table for lines in section for table in _tables(lines)):
            if title:
                seat = _SEATS.get(title)
                if seat is None or seat[0] != _OFFICES[office] or seat in contests:
                    raise ValueError(f"{where}: unrecognised or repeated contest {title}")
                if contest and contest.total is None:
                    raise ValueError(f"{where}: no {_TOTAL} row")
                where = f"{source} {seat[0]} {seat[1] or ''}".rstrip()
                contest = contests[seat] = Contest(_candidates(heading, rows, where=where), {})
            elif contest is None or contest.total is not None:
                raise ValueError(f"{where}: a table without a title after the end of a contest")
            elif _candidates(heading, rows, where=where) != contest.candidates:
                raise ValueError(f"{where}: another heading on a continued page")
            for label, *cells in rows:
                votes = [int(cell.text.replace(",", "")) for cell in cells]
                if contest.total is not None or label.text in contest.counties:
                    raise ValueError(f"{where}: {label.text} appears twice or after the {_TOTAL} row")
                if label.text == _TOTAL:
                    contest.total = votes
                else:
                    contest.counties[label.text] = votes
        if contest is None or contest.total is None:
            raise ValueError(f"{where}: no {_TOTAL} row")
    _check(contests, year=day.year, source=source)
    return contests


def _check(contests: dict[Seat, Contest], *, year: int, source: str) -> None:
    for (office, district), contest in contests.items():
        where = f"{source} {office} {district or ''}".rstrip()
        sums = [sum(column) for column in zip(*contest.counties.values(), strict=True)]
        if sums != contest.total:
            raise ValueError(f"{where}: the counties add up to {sums}, printed {contest.total}")
        if sums != sorted(sums, reverse=True):
            raise ValueError(f"{where}: the candidates are not in falling order of votes: {sums}")
        if district and len(contest.counties) != (expected := DISTRICT_COUNTIES[district - 1]):
            raise ValueError(f"{where}: {len(contest.counties)} counties, expected {expected}")
        if empty := [county for county, votes in contest.counties.items() if not any(votes)]:
            raise ValueError(f"{where}: no votes in {', '.join(empty)}")
        if len({name for _, name in contest.candidates}) != len(contest.candidates):
            raise ValueError(f"{where}: one name over two columns")
        parties = [party for party, _ in contest.candidates]
        buckets = [party_bucket(party) for party in parties if _MAJOR.search(party)]
        if not buckets or "OTHER" in buckets or len(set(buckets)) != len(buckets):
            raise ValueError(f"{where}: expected one Democratic or Republican candidate or both: {parties}")
    districts = sorted(number for _, number in contests if number is not None)
    if districts != list(range(1, len(_ORDINALS) + 1)):
        raise ValueError(f"{source}: U.S. House districts {districts}, expected 1 to {len(_ORDINALS)}")
    counties = {name for (_, number), c in contests.items() if number is not None for name in c.counties}
    if len(counties) != COUNTIES:
        raise ValueError(f"{source}: the six districts cover {len(counties)} counties, expected {COUNTIES}")
    senate = contests.get(("us_senate", None))
    if senate is None and year % 6 != 2:  # terms end in 2026, 2032 and in 2028, 2034; none in 2024, 2030
        raise ValueError(f"{source}: no U.S. Senate contest in {year}")
    if senate and set(senate.counties) != counties:
        raise ValueError(f"{source} us_senate: other counties than the House, {len(senate.counties)}")


def kentucky_rows(pages: Sequence[Sequence[Cell]], *, source: str = "KY") -> list[dict[str, object]]:
    """One race row per U.S. Senate and U.S. House contest."""
    return [
        from_candidates(
            pd.DataFrame({"party": [party for party, _ in contest.candidates], "votes": contest.total}),
            state_po="KY",
            office=office,
            district_num=district,
        )
        for (office, district), contest in kentucky_contests(pages, source=source).items()
    ]


def pdf_pages(path: Path) -> list[list[Cell]]:
    """Every page's pieces of text with their places."""
    from pypdf import PdfReader
    from pypdf.errors import PyPdfError

    pages: list[list[Cell]] = []

    def visit(text: str, cm: Sequence[float], tm: Sequence[float], _font: object, size: float) -> None:
        if words := " ".join(text.split()):
            x = tm[4] * cm[0] + tm[5] * cm[2] + cm[4]
            y = tm[4] * cm[1] + tm[5] * cm[3] + cm[5]
            pages[-1].append(Cell(x, y, size * tm[0] * cm[0], words))

    try:
        for page in PdfReader(path).pages:
            pages.append([])
            page.extract_text(visitor_text=visit)
    except PyPdfError as error:
        raise ValueError(f"{path.name}: not a readable PDF ({error})") from error
    return pages


@register("KY")
def kentucky(paths: Sequence[Path]) -> pd.DataFrame:
    """The certification PDF of a general election."""
    return pd.DataFrame([row for path in paths for row in kentucky_rows(pdf_pages(path), source=path.name)])


@register_printed_facts("KY")
def kentucky_printed_facts(paths: Sequence[Path]) -> dict[str, object]:
    """The year of the title pages, and the word "Official" that each of them prints."""
    days = {kentucky_sections(pdf_pages(path), source=path.name)[0] for path in paths}
    return {"election_years": {day.year for day in days}, "label": "official"}
