"""Wisconsin: the WEC canvass "County by County Report" workbook.

The Wisconsin Elections Commission posts two workbooks of the same canvass: the "Ward by
Ward Report by Congressional District" that ``state_parsers.wisconsin`` reads, and this
one, which carries one row per county. ``state_parsers.wisconsin`` hands a workbook that
``is_county_report`` recognises to ``wisconsin_county_report``. This module registers no
parser. It registers Wisconsin's printed-facts reader, which covers both workbooks: each
prints the election (``2026 General Election``) on every contest sheet, in cell B2 of
this report and in cell A5 of the ward report, and neither prints a status word.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from pathlib import Path

import pandas as pd

from ..state_extraction import from_candidates, register_printed_facts

Sheet = tuple[str, Sequence[Sequence[object]]]

_WI_BANNER = "WEC Canvass Reporting System County by County Report"
_WI_MAP = "County by County Report"
_WI_SENATE = "UNITED STATES SENATOR"
_WI_HOUSE = "REPRESENTATIVE IN CONGRESS"
_WI_HOUSE_REGULAR = re.compile(r"^REPRESENTATIVE IN CONGRESS DISTRICT (\d{1,2})(?: \(Term [^()]+\))?$")
_WI_TOTALS = "Office Totals:"
_WI_SCATTERING = "SCATTERING"
_WI_WARD_BANNER = ("WEC Canvass Reporting System", "Ward by Ward Report")  # cells A1 and A3
_WI_ELECTION_YEAR = re.compile(r"^(\d{4}) ")


def _text(value: object) -> str:
    """A cell as one line of text: line breaks and runs of spaces become a single space."""
    return " ".join(str(value).split()) if value is not None else ""


def _cell(row: Sequence[object], index: int) -> object:
    return row[index] if index < len(row) else None


def _is_contest_sheet(rows: Sequence[Sequence[object]]) -> bool:
    return bool(rows) and _text(_cell(rows[0], 1)) == _WI_BANNER


def is_county_report(sheets: Sequence[Sheet]) -> bool:
    """Whether a workbook is a County by County Report: cell B1 of a contest sheet says so."""
    return any(_is_contest_sheet(rows) for _, rows in sheets)


def county_report_election(sheets: Sequence[Sheet], *, source: str = "") -> str:
    """The election named in cell B2 of the contest sheets, e.g. ``2026 General Election``.

    The workbook prints the election but neither a date nor a status, so this label is the
    only thing in it that tells one year's report from another's.
    """
    labels = {
        _text(_cell(rows[1], 1)) if len(rows) > 1 else "" for _, rows in sheets if _is_contest_sheet(rows)
    }
    if len(labels) != 1 or "" in labels:
        raise ValueError(f"{source}: contest sheets must name one election in B2, found {sorted(labels)}")
    return labels.pop()


def _federal_contest(title: str, *, where: str) -> tuple[str, int | None] | None:
    """The office and district a title stands for; ``None`` for a contest that is not read.

    A title with "Term ending" is the election for an unexpired term, a special election,
    and is not read; any other federal title that is not exactly a regular contest is
    refused.
    """
    if not title.startswith((_WI_SENATE, _WI_HOUSE)) or "TERM ENDING" in title.upper():
        return None
    if title == _WI_SENATE:
        return "us_senate", None
    if match := _WI_HOUSE_REGULAR.match(title):
        return "us_house", int(match.group(1))
    raise ValueError(f"{where}: unrecognised federal contest title {title!r}")


def _count(value: object, *, where: str) -> int:
    number = value if isinstance(value, (int, float)) and not isinstance(value, bool) else None
    if number is None or number < 0 or (isinstance(number, float) and not number.is_integer()):
        raise ValueError(f"{where}: {value!r} is not a vote count")
    return int(number)


def _contest_candidates(rows: Sequence[Sequence[object]], header: int, *, where: str) -> pd.DataFrame:
    """One federal contest sheet as candidate rows (``party``, ``votes``), fully checked."""
    parties, names = rows[header], rows[header + 1] if header + 1 < len(rows) else ()
    if _text(_cell(parties, 1)) or _text(_cell(parties, 2)) != "Total Votes Cast":
        raise ValueError(f"{where}: header row must read County, blank, Total Votes Cast")
    if any(_text(_cell(names, i)) for i in range(3)):
        raise ValueError(f"{where}: the row under the header must hold candidate names only")
    width = max(len(parties), len(names))
    columns = [i for i in range(3, width) if _text(_cell(names, i))]
    for i in range(3, width):
        if i not in columns and _text(_cell(parties, i)):
            raise ValueError(f"{where}: party {_cell(parties, i)!r} over a column with no candidate name")
    labels = [_text(names[i]) for i in columns]
    if labels.count(_WI_SCATTERING) != 1 or len(labels) < 2 or len(set(labels)) != len(labels):
        raise ValueError(f"{where}: needs distinct candidate columns and one SCATTERING column")
    for i, label in zip(columns, labels, strict=True):
        named = label != _WI_SCATTERING and "(write-in)" not in label.lower()
        if named and not _text(_cell(parties, i)):
            raise ValueError(f"{where}: no party code over candidate column {i + 1}")

    body = [
        (n, row) for n, row in enumerate(rows[header + 2 :], start=header + 3) if any(_text(v) for v in row)
    ]
    totals = [k for k, (_, row) in enumerate(body) if _text(_cell(row, 0)) == _WI_TOTALS]
    if len(totals) != 1:
        raise ValueError(f"{where}: expected one 'Office Totals:' row, found {len(totals)}")
    if totals[0] != len(body) - 1:
        raise ValueError(f"{where}: rows follow the 'Office Totals:' row")
    if len(body) < 2:
        raise ValueError(f"{where}: no county rows")
    used = {0, 2, *columns}
    counts: list[tuple[str, list[int]]] = []
    for number, row in body:
        county = _text(_cell(row, 0))
        if not county or any(_text(_cell(row, i)) for i in range(len(row)) if i not in used):
            raise ValueError(f"{where}: row {number} is not a county row")
        cells = [_count(_cell(row, i), where=f"{where} row {number}") for i in (2, *columns)]
        if cells[0] != sum(cells[1:]):
            raise ValueError(f"{where}: {county} Total Votes Cast {cells[0]} is not the sum of its columns")
        counts.append((county, cells))
    (_, office_totals), counties = counts[-1], counts[:-1]
    if len({name for name, _ in counties}) != len(counties):
        raise ValueError(f"{where}: a county is listed twice")
    sums = [sum(cells[k] for _, cells in counties) for k in range(len(office_totals))]
    if sums != office_totals:
        raise ValueError(f"{where}: county rows add up to {sums}, 'Office Totals:' prints {office_totals}")
    party = [_text(_cell(parties, i)) for i in columns]
    return pd.DataFrame({"party": party, "votes": office_totals[1:]})


def wisconsin_county_sheets(sheets: Sequence[Sheet], *, source: str = "") -> list[dict[str, object]]:
    """The County by County Report sheets, one row per U.S. Senate / regular U.S. House contest.

    ``sheets`` holds every sheet of the workbook as (sheet name, rows of cell values). One
    sheet is a "Document map" listing the contest titles; every other sheet is one
    contest: B1 the report banner, B2 the election, the contest title alone in column A
    above the header row (``County``, blank, ``Total Votes Cast``, then one party code per
    candidate), the candidate names under it with one ``SCATTERING`` column, one row per
    county and an ``Office Totals:`` row. Contests are found by title, never by sheet
    number. A sheet that is neither is refused, and so is a document map that does not
    list exactly the titles the sheets carry.

    For a federal contest every county row and the totals row must have ``Total Votes
    Cast`` equal to the sum of the candidate columns, and the county rows must add up to
    the totals row column by column. A blank party code is accepted over ``SCATTERING``
    and write-in columns only; those votes count as other.
    """
    county_report_election(sheets, source=source)
    mapped: list[str] | None = None
    titles: list[str] = []
    contests: dict[tuple[str, int | None], dict[str, object]] = {}
    for name, rows in sheets:
        where = f"{source} / {name}"
        if not any(_text(v) for row in rows for v in row):
            continue
        if not _is_contest_sheet(rows):
            if mapped is not None or _text(_cell(rows[0], 0)) != _WI_MAP:
                raise ValueError(f"{where}: neither a contest sheet nor the document map")
            mapped = [_text(_cell(row, 1)) for row in rows[1:] if _text(_cell(row, 1))]
            continue
        headers = [n for n, row in enumerate(rows) if _text(_cell(row, 0)) == "County"]
        found = [_text(_cell(row, 0)) for row in rows[2 : headers[0]]] if len(headers) == 1 else []
        found = [t for t in found if t]
        if len(found) != 1:
            raise ValueError(f"{where}: expected one contest title above one 'County' header row")
        title = found[0]
        titles.append(title)
        contest = _federal_contest(title, where=where)
        if contest is None:
            continue
        if contest in contests:
            raise ValueError(f"{where}: second regular contest for {title!r}")
        office, district = contest
        frame = _contest_candidates(rows, headers[0], where=f"{where} / {title}")
        contests[contest] = from_candidates(frame, state_po="WI", office=office, district_num=district)
    if mapped is not None and sorted(mapped) != sorted(titles):
        raise ValueError(f"{source}: the document map and the contest sheets list different contests")
    if not contests:
        raise ValueError(f"{source}: no U.S. Senate or regular U.S. House contest")
    return list(contests.values())


def _read_sheets(path: Path, *, max_row: int | None = None) -> list[Sheet]:
    import openpyxl

    book = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        return [
            (sheet.title, list(sheet.iter_rows(values_only=True, max_row=max_row)))
            for sheet in book.worksheets
        ]
    finally:
        book.close()


def is_county_report_file(path: Path) -> bool:
    """``is_county_report`` for a workbook on disk; only the first row of each sheet is read."""
    return is_county_report(_read_sheets(path, max_row=1))


def wisconsin_county_report(path: Path) -> list[dict[str, object]]:
    """``wisconsin_county_sheets`` for a workbook on disk."""
    return wisconsin_county_sheets(_read_sheets(path), source=path.name)


def _printed_elections(sheets: Sequence[Sheet]) -> set[str]:
    """The election labels on the contest sheets of either workbook (first five rows)."""
    labels = set()
    for _, rows in sheets:
        if _is_contest_sheet(rows):
            labels.add(_text(_cell(rows[1], 1)) if len(rows) > 1 else "")
        elif len(rows) > 4 and (_text(_cell(rows[0], 0)), _text(_cell(rows[2], 0))) == _WI_WARD_BANNER:
            labels.add(_text(_cell(rows[4], 0)))
    return labels


@register_printed_facts("WI")
def wisconsin_printed_facts(paths: Sequence[Path]) -> dict[str, object]:
    """The election year both WEC canvass workbooks print on their contest sheets.

    The label starts with the year (``2026 General Election``): cell B2 under the County by
    County Report banner, cell A5 under the Ward by Ward Report banner. Every year found
    is returned; a workbook with neither banner, or a label that does not start with a
    year, adds nothing.
    """
    years: set[int] = set()
    for path in paths:
        for label in _printed_elections(_read_sheets(path, max_row=5)):
            if match := _WI_ELECTION_YEAR.match(label):
                years.add(int(match.group(1)))
    return {"election_years": years} if years else {}
