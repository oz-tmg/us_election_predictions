"""Mississippi: Secretary of State "Official Recapitulation" PDF for a general election.

The Statewide Election Management System prints one wide table and cuts it into pages. A
candidate is a row and a county is a column: eleven counties to a page, the county names
printed sideways above the figures, and after the last of the 82 counties a ``TOTAL``
column. A run of pages that ends with ``TOTAL`` is one band of the table and lists the same
rows on every page; the next band carries on with the rows that did not fit. A contest is a
heading in bold (``United States-Senate``, ``US House Of Rep 01-1st Congressional District``,
a long heading wrapped over two lines) followed by one row per candidate: name, party and a
figure for every county, or ``X`` where the county is not in the district. No write-in row
and no contest total is printed. The first page is a cover with ``Official Results`` and
``Date of Election: m/d/yyyy``.

The plain text layer puts the sideways county names after the figures, so the pages are
read with their positions: each figure is placed under the county name it is printed
beneath. The checks are the table's own. Every band must show 82 different counties and
``TOTAL``, in the same order as the first band, and every page of a band the same rows. In a
U.S. Senate or U.S. House contest every candidate's county figures must add up to the
``TOTAL`` column, every candidate must show ``X`` under the same counties, the Senate must
show no ``X`` at all and every county must have figures in at least one House district. A
federal heading in any other wording (a special election, an unexpired term) is refused
rather than read as the regular contest, and so is a primary or runoff report.

The report does not mark a special election in its heading (a state seat filled by one is
printed like any other, its candidates as ``Independent``), so three more things are
refused: an election date that is not the November general election day, two candidates
of one major party in a contest, and a contest with no Democrat and no Republican.
"""

from __future__ import annotations

import datetime
import re
from collections.abc import Sequence
from pathlib import Path
from typing import NamedTuple

import pandas as pd

from ..state_extraction import from_candidates, party_bucket, register, register_printed_facts

_COUNTIES = 82
_TOTAL = "TOTAL"
_FOOTER = "Statewide Election Management System"
_TABLE_TITLE = "Names of Counties"
_SENATE = "United States-Senate"
_HOUSE = re.compile(r"^US House Of Rep (\d{2})-(\d{1,2})(?:st|nd|rd|th) Congressional District$")
# A state legislative seat or the presidency is not a U.S. House or Senate contest.
_STATE_LEGISLATURE = re.compile(r"^State (House|Senate)\b")
_PRESIDENT = re.compile(r"\bpresident", re.IGNORECASE)
_CONGRESS_WORDS = re.compile(r"senat|congress|house of rep", re.IGNORECASE)
_FEDERAL_WORDS = re.compile(r"senat|congress|house of rep|united states|\bU\.?S\.?(?=\W|$)", re.IGNORECASE)
_NUMBER = re.compile(r"^(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)$")
_PARTY = re.compile(r"^[A-Za-z][A-Za-z .'-]*$")
_MAJOR_PARTY_WORDS = re.compile(r"democrat|republic", re.IGNORECASE)
_MAJOR_PARTIES = ("DEMOCRAT", "REPUBLICAN")
_OTHER_ELECTION = re.compile(r"\b(primary|runoff)\b", re.IGNORECASE)
_ELECTION_DATE = re.compile(r"^Date of Election: ([0-9]{1,2})/([0-9]{1,2})/([0-9]{4})$")
_VOTES_CAST = re.compile(
    r"Votes cast in the State of Mississippi on the "
    r"([0-9]{1,2})(?:st|nd|rd|th) day of ([A-Z][a-z]+) ([0-9]{4})\b"
)
_STATUS = re.compile(r"^(Official|Unofficial) (?:Results|Recapitulation)$")
# Runs whose baselines are closer than this are one printed line (a name sits a little above its figures).
_SAME_LINE = 3.0

Office = tuple[str, int | None]


class Row(NamedTuple):
    """One line of the table: the texts left of the county columns, then one cell per column."""

    bold: bool
    labels: tuple[str, ...]
    cells: tuple[str, ...]


class Page(NamedTuple):
    """A page: the lines above the table, the sideways column names, the lines of the table.

    A page without column names (the cover) has every line in ``header`` and no rows.
    """

    header: tuple[str, ...]
    columns: tuple[str, ...]
    rows: tuple[Row, ...]


class _Candidate(NamedTuple):
    label: tuple[str, str]  # name, party
    counties: tuple[int | None, ...]  # None where the report prints X
    total: int


def _office(heading: str, *, source: str) -> Office | None:
    """The U.S. Senate or House contest a heading opens; None for any other office."""
    if heading == _SENATE:
        return ("us_senate", None)
    if house := _HOUSE.match(heading):
        if int(house.group(1)) != int(house.group(2)):
            raise ValueError(f"{source}: district numbers disagree in {heading!r}")
        return ("us_house", int(house.group(1)))
    if _STATE_LEGISLATURE.match(heading):
        return None
    if _PRESIDENT.search(heading) and not _CONGRESS_WORDS.search(heading):
        return None
    if _FEDERAL_WORDS.search(heading):
        raise ValueError(f"{source}: unknown federal contest wording: {heading!r}")
    return None


def _general_election_day(year: int, month: int, day: int) -> bool:
    """Whether a date is the Tuesday after the first Monday of November."""
    if month != 11 or not 2 <= day <= 8 or year < datetime.MINYEAR:
        return False
    return datetime.date(year, month, day).weekday() == 1


def _election_dates(page: Page) -> list[tuple[str, int, bool]]:
    """Each election date a page prints: its wording, its year, whether it is a general election day."""
    dates = []
    for line in page.header:
        if cover := _ELECTION_DATE.match(line):
            month, day, year = (int(part) for part in cover.groups())
            dates.append((line, year, _general_election_day(year, month, day)))
    for day, month, year in _VOTES_CAST.findall(" ".join(page.header)):
        general = month == "November" and _general_election_day(int(year), 11, int(day))
        dates.append((f"{day} {month} {year}", int(year), general))
    return dates


def _table(pages: Sequence[Page], *, source: str) -> list[Row]:
    """The bands joined: every row once, top to bottom, with a cell for each county and ``TOTAL``."""
    table: list[Row] = []
    dated = False
    first_columns: tuple[str, ...] | None = None
    band: list[tuple[int, Page]] = []
    for number, page in enumerate(pages, start=1):
        if other := next((line for line in page.header if _OTHER_ELECTION.search(line)), None):
            raise ValueError(f"{source}: not a general election report: {other!r}")
        for printed, _year, general in _election_dates(page):
            if not general:
                raise ValueError(f"{source}: page {number}: not a general election day: {printed!r}")
            dated = True
        if not page.columns:
            if page.rows or _TABLE_TITLE in page.header:
                raise ValueError(f"{source}: page {number} has a table but no county names")
            continue
        band.append((number, page))
        if page.columns[-1] != _TOTAL:
            continue
        span = f"pages {band[0][0]}-{number}"
        columns = tuple(name for _n, p in band for name in p.columns)
        counties = columns[:-1]
        if len(counties) != _COUNTIES or len(set(counties)) != _COUNTIES or _TOTAL in counties:
            shown = f"{len(counties)} county columns, {len(set(counties))} different"
            raise ValueError(f"{source}: {span} show {shown}, not {_COUNTIES} counties")
        if first_columns is None:
            first_columns = columns
        elif columns != first_columns:
            raise ValueError(f"{source}: {span} list the counties in another order")
        bodies = [[row for row in p.rows if row.labels[:1] != (_FOOTER,)] for _n, p in band]
        listed = [(row.bold, row.labels) for row in bodies[0]]
        for (n, _p), body in zip(band[1:], bodies[1:], strict=True):
            if [(row.bold, row.labels) for row in body] != listed:
                raise ValueError(f"{source}: page {n} does not list the same rows as page {band[0][0]}")
        for parts in zip(*bodies, strict=True):
            table.append(parts[0]._replace(cells=tuple(cell for part in parts for cell in part.cells)))
        band = []
    if band:
        raise ValueError(f"{source}: the report ends at page {band[-1][0]} without a {_TOTAL} column")
    if not dated:
        raise ValueError(f"{source}: no election date printed")
    return table


def _candidate(row: Row, *, where: str) -> _Candidate:
    """A candidate row of a federal contest, checked against its own ``TOTAL`` cell."""
    printed = " ".join(row.labels)
    if not any(row.cells):
        raise ValueError(f"{where}: line without figures in a federal contest: {printed!r}")
    if len(row.labels) == 1:
        raise ValueError(f"{where}: candidate without a party: {printed!r}")
    if len(row.labels) != 2 or row.labels[1] == "X" or not _PARTY.match(row.labels[1]):
        raise ValueError(f"{where}: unreadable candidate line: {printed!r}")
    if party_bucket(row.labels[1]) not in _MAJOR_PARTIES and _MAJOR_PARTY_WORDS.search(row.labels[1]):
        raise ValueError(f"{where}: {row.labels[0]}: unknown wording of a major party: {row.labels[1]!r}")
    figures: list[int | None] = []
    for cell in row.cells:
        if cell != "X" and not _NUMBER.match(cell):
            raise ValueError(f"{where}: {row.labels[0]}: {cell!r} is not a number")
        figures.append(None if cell == "X" else int(cell.replace(",", "")))
    *counties, total = figures
    if total is None:
        raise ValueError(f"{where}: {row.labels[0]}: no figure in the {_TOTAL} column")
    if sum(figure for figure in counties if figure is not None) != total:
        raise ValueError(f"{where}: {row.labels[0]}: county figures do not add up to the printed {total}")
    return _Candidate((row.labels[0], row.labels[1]), tuple(counties), total)


def mississippi_pages(pages: Sequence[Page], *, source: str = "") -> list[dict[str, object]]:
    """The recapitulation table, one row per U.S. House / Senate contest.

    A bold line is a contest heading, or the rest of a wrapped one. Every other line that
    follows a federal heading must be a candidate row, until the next heading: a name that
    wrapped onto a line of its own, a row without a party and a cell that is neither a
    number nor ``X`` are refused. Rows of other contests are not looked at, except that a
    line without figures that words a federal contest is refused wherever it stands.
    """
    contests: dict[Office, list[_Candidate]] = {}
    current: Office | None = None
    heading: list[str] = []

    def open_contest() -> Office | None:
        title = " ".join(heading)
        heading.clear()
        office = _office(title, source=source)
        if office is not None:
            if office in contests:
                raise ValueError(f"{source}: {title!r} appears twice")
            contests[office] = []
        return office

    for row in _table(pages, source=source):
        if row.bold:
            heading.extend([*row.labels, *(cell for cell in row.cells if cell)])
            continue
        if heading:
            current = open_contest()
        if current is None:
            if not any(row.cells) and _office(" ".join(row.labels), source=source) is not None:
                raise ValueError(f"{source}: federal heading not printed as a heading: {row.labels[0]!r}")
            continue
        where = f"{source} {current[0]} {current[1] or ''}".strip()
        contests[current].append(_candidate(row, where=where))
    if heading:
        open_contest()

    rows = []
    for office, candidates in contests.items():
        where = f"{source} {office[0]} {office[1] or ''}".strip()
        if not candidates:
            raise ValueError(f"{where}: no candidate lines")
        if len({c.label for c in candidates}) != len(candidates):
            raise ValueError(f"{where}: a candidate is listed twice")
        parties = [party_bucket(c.label[1]) for c in candidates]
        if any(parties.count(major) > 1 for major in _MAJOR_PARTIES):
            raise ValueError(f"{where}: two candidates of one major party, as in a primary")
        if not set(parties) & set(_MAJOR_PARTIES):
            raise ValueError(f"{where}: no Democrat and no Republican, as in a special election")
        outside = {tuple(figure is None for figure in c.counties) for c in candidates}
        if len(outside) != 1:
            raise ValueError(f"{where}: candidates do not show X under the same counties")
        (marks,) = outside
        if all(marks):
            raise ValueError(f"{where}: no county has figures")
        if office[0] == "us_senate" and any(marks):
            raise ValueError(f"{where}: X under a county in a statewide contest")
        frame = pd.DataFrame(
            {"party": [c.label[1] for c in candidates], "votes": [c.total for c in candidates]}
        )
        rows.append(from_candidates(frame, state_po="MS", office=office[0], district_num=office[1]))
    if not rows:
        raise ValueError(f"{source}: no U.S. House or Senate contest found")
    house = [cs[0].counties for office, cs in contests.items() if office[0] == "us_house"]
    if house and any(all(figure is None for figure in county) for county in zip(*house, strict=True)):
        raise ValueError(f"{source}: a county has no figures in any U.S. House district")
    return rows


def page_from_runs(
    upright: Sequence[tuple[float, float, bool, str]], sideways: Sequence[tuple[float, float, str]]
) -> Page:
    """Lay one page's text runs out as a ``Page``.

    ``upright`` runs are ``(x, y, bold, text)`` and ``sideways`` runs ``(x, y, text)``, each at
    the point where the run starts. The sideways runs are the column names, left to right.
    Upright runs on one baseline make a line, and the lines above the foot of the column
    names are the page header. In a line of the table a run belongs to the column whose name
    starts nearest to it (the figures are right-aligned beneath the names) and a run left of
    the first column is a label. Two runs under one column, or a run beyond the last
    column, share a cell, which the reader refuses as not a number in a federal contest.
    """
    lines: list[tuple[float, list[tuple[float, bool, str]]]] = []
    for x, y, bold, text in sorted(upright, key=lambda run: (-run[1], run[0])):
        if not lines or lines[-1][0] - y > _SAME_LINE:
            lines.append((y, []))
        lines[-1][1].append((x, bold, text))
    for _y, runs in lines:
        runs.sort()
    names = sorted(sideways)
    if not names:
        return Page(tuple(" ".join(text for _x, _bold, text in runs) for _y, runs in lines), (), ())
    starts = [x for x, _y, _text in names]
    reach = min((b - a for a, b in zip(starts, starts[1:], strict=False)), default=46.0) / 2
    foot = min(y for _x, y, _text in names)
    header: list[str] = []
    rows: list[Row] = []
    for y, runs in lines:
        if y >= foot:
            header.append(" ".join(text for _x, _bold, text in runs))
            continue
        labels = [text for x, _bold, text in runs if x < starts[0] - reach]
        cells: list[list[str]] = [[] for _ in starts]
        for x, _bold, text in runs:
            if x >= starts[0] - reach:
                cells[min(range(len(starts)), key=lambda k: abs(x - starts[k]))].append(text)
        bold = all(is_bold for _x, is_bold, _text in runs)
        rows.append(Row(bold, tuple(labels), tuple(" ".join(cell) for cell in cells)))
    return Page(tuple(header), tuple(text for _x, _y, text in names), tuple(rows))


def _read_pages(path: Path) -> list[Page]:
    from pypdf.errors import PyPdfError

    try:
        return _pdf_pages(path)
    except PyPdfError as error:
        raise ValueError(f"{path.name}: not a readable PDF ({error})") from error


def _pdf_pages(path: Path) -> list[Page]:
    from pypdf import PdfReader

    pages = []
    for page in PdfReader(path).pages:
        upright: list[tuple[float, float, bool, str]] = []
        sideways: list[tuple[float, float, str]] = []

        def visit(  # pypdf visitor signature
            text: str,
            cm: Sequence[float],
            tm: Sequence[float],
            font: dict | None,
            _size: float,
            upright: list[tuple[float, float, bool, str]] = upright,
            sideways: list[tuple[float, float, str]] = sideways,
        ) -> None:
            if not text or not text.strip():
                return
            x = tm[4] * cm[0] + tm[5] * cm[2] + cm[4]
            y = tm[4] * cm[1] + tm[5] * cm[3] + cm[5]
            across = tm[0] * cm[0] + tm[1] * cm[2]
            up = tm[0] * cm[1] + tm[1] * cm[3]
            words = " ".join(text.split())
            if abs(across) < 0.01 and abs(up) > 0.5:
                sideways.append((x, y, words))
            else:
                upright.append((x, y, "Bold" in str((font or {}).get("/BaseFont", "")), words))

        page.extract_text(visitor_text=visit)
        pages.append(page_from_runs(upright, sideways))
    return pages


@register("MS")
def mississippi(paths: Sequence[Path]) -> pd.DataFrame:
    """The statewide recapitulation report of a general election (one PDF)."""
    rows: list[dict[str, object]] = []
    for path in paths:
        rows.extend(mississippi_pages(_read_pages(path), source=path.name))
    return pd.DataFrame(rows)


def _printed(pages: Sequence[Page], *, source: str = "") -> tuple[set[int], set[str]]:
    """The years of the election-date lines and the status words of the cover and page headers.

    The date is on the cover (``Date of Election: 11/3/2026``) and, over two lines, in every
    page header (``Votes cast in the State of Mississippi on the 3rd day of November 2026``).
    The status word opens the cover (``Official Results``) and every page header (``Official
    Recapitulation``). A file without the system's footer line is not this report.
    """
    footers = [row.labels[0] for page in pages for row in page.rows if row.labels]
    footers += [line for page in pages if not page.columns for line in page.header]
    if not any(line.startswith(_FOOTER) for line in footers):
        raise ValueError(f"{source}: not a Statewide Election Management System recapitulation report")
    years: set[int] = set()
    labels: set[str] = set()
    for page in pages:
        for line in page.header:
            if status := _STATUS.match(line):
                labels.add(status.group(1).lower())
        years.update(year for _printed_date, year, _general in _election_dates(page))
    return years, labels


@register_printed_facts("MS")
def mississippi_printed_facts(paths: Sequence[Path]) -> dict[str, object]:
    """What the cover and page headers print: the election's year and ``Official`` or ``Unofficial``.

    A file that prints ``Unofficial`` anywhere is reported as unofficial.
    """
    years: set[int] = set()
    labels: set[str] = set()
    for path in paths:
        file_years, file_labels = _printed(_read_pages(path), source=path.name)
        years |= file_years
        labels |= file_labels
    facts: dict[str, object] = {}
    if years:
        facts["election_years"] = years
    if labels:
        facts["label"] = "unofficial" if "unofficial" in labels else "official"
    return facts
