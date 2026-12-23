"""Wisconsin: the two workbooks of the WEC canvass, by county and by ward.

The Wisconsin Elections Commission posts the same canvass as a "County by County Report"
(one row per county) and as a "Ward by Ward Report" (one row per ward or group of wards).
``state_parsers.wisconsin`` hands every file to ``wisconsin_workbook``, which tells the two
apart by the banner on their sheets; this module registers no parser. It registers
Wisconsin's printed-facts reader, which covers both workbooks: each prints the election
(``2026 General Election``) on every contest sheet, in cell B2 of the county report and in
cell A5 of the ward report, and neither prints a status word.

Both are built the same way. A "Document map" sheet lists the contest titles and every
other sheet is one contest: the banner and the election, the contest title alone in column
A, a row of party codes with ``Total Votes Cast`` in front of them, a row of candidate names
with one ``SCATTERING`` column, the body and an ``Office Totals:`` row. The last sheet may
hold the banner and the election only.

Neither the rows nor the columns stay in place. The first contest sheet of a workbook has
its title one row lower than the others, an empty column stands among the candidates of
long ballots, and the ward report has two columns of labels in front of ``Total Votes Cast``
(county, ward) in 2026 and three (congressional district, county, ward) in 2024. The
candidates are therefore the named columns after the one headed ``Total Votes Cast``,
wherever that is, and every row of a federal contest has to have that total equal to the
sum of its candidate columns.

A workbook does not say what part of the state it covers, and one cut down to a few counties
adds up just as well. The Senate contest and the House contests together must therefore each
name all 72 counties.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from ..state_extraction import from_candidates, register_printed_facts

Row = Sequence[object]
Sheet = tuple[str, Sequence[Row]]

_WI_BANNER = "WEC Canvass Reporting System County by County Report"
_WI_WARD_BANNER = ("WEC Canvass Reporting System", "Ward by Ward Report")  # cells A1 and A3
_WI_SENATE = "UNITED STATES SENATOR"
_WI_HOUSE_REGULAR = re.compile(r"^REPRESENTATIVE IN CONGRESS DISTRICT (\d{1,2})(?: \(Term [^()]+\))?$")
_WI_HOUSE_UNEXPIRED = re.compile(
    r"^REPRESENTATIVE IN CONGRESS DISTRICT \d{1,2}: Term ending [A-Z][a-z]+\.? \d{1,2}, \d{4}$"
)
_WI_PRESIDENT = "PRESIDENT OF THE UNITED STATES"
# Any other title that could be a federal contest is refused, not skipped. The state's own
# legislators are STATE SENATOR and REPRESENTATIVE TO THE ASSEMBLY.
_WI_FEDERAL = re.compile(
    r"\bCONGRESS|\bUNITED STATES\b|\bU\.? ?S\b|\bFEDERAL\b"
    r"|(?<!\bSTATE )\bSENAT|\bREPRESENTATIVE\b(?! TO THE ASSEMBLY\b)",
    re.IGNORECASE,
)
_WI_TOTAL_VOTES = "Total Votes Cast"
_WI_TOTALS = "Office Totals:"
_WI_SCATTERING = "SCATTERING"
_WI_PARTY = re.compile(r"[A-Z]{2,3}")
_WI_BLOCK_DISTRICT = re.compile(r"^U\.S\. Congressional District: (\d{1,2})$")
_WI_COUNTIES = 72
_WI_ELECTION_YEAR = re.compile(r"^(\d{4}) ")
_WI_GENERAL = re.compile(r"^\d{4} General Election$")


def _text(value: object) -> str:
    """A cell as one line of text: line breaks and runs of spaces become a single space."""
    return " ".join(str(value).split()) if value is not None else ""


def _cell(row: Row, index: int) -> object:
    return row[index] if index < len(row) else None


def _is_contest_sheet(rows: Sequence[Row]) -> bool:
    return bool(rows) and _text(_cell(rows[0], 1)) == _WI_BANNER


def _is_ward_sheet(rows: Sequence[Row]) -> bool:
    return len(rows) > 2 and (_text(_cell(rows[0], 0)), _text(_cell(rows[2], 0))) == _WI_WARD_BANNER


def is_county_report(sheets: Sequence[Sheet]) -> bool:
    """Whether a workbook is a County by County Report: cell B1 of a contest sheet says so."""
    return any(_is_contest_sheet(rows) for _, rows in sheets)


def is_ward_report(sheets: Sequence[Sheet]) -> bool:
    """Whether a workbook is a Ward by Ward Report: cells A1 and A3 of a contest sheet say so."""
    return any(_is_ward_sheet(rows) for _, rows in sheets)


def _printed_elections(sheets: Sequence[Sheet]) -> set[str]:
    """The election labels on the contest sheets of either workbook (first five rows)."""
    labels = set()
    for _, rows in sheets:
        if _is_contest_sheet(rows):
            labels.add(_text(_cell(rows[1], 1)) if len(rows) > 1 else "")
        elif _is_ward_sheet(rows):
            labels.add(_text(_cell(rows[4], 0)) if len(rows) > 4 else "")
    return labels


def canvass_election(sheets: Sequence[Sheet], *, source: str = "") -> str:
    """The election the contest sheets name, e.g. ``2026 General Election``.

    A workbook prints the election but neither a date nor a status, so this label is the
    only thing in it that tells one year's report from another's. The printed-facts reader
    takes its year from the same cells, so a workbook that names two elections, a sheet that
    names none and an election other than a general one are all refused here.
    """
    labels = _printed_elections(sheets)
    if len(labels) != 1 or not all(_WI_GENERAL.match(label) for label in labels):
        raise ValueError(
            f"{source}: contest sheets must all name one '<year> General Election', found {sorted(labels)}"
        )
    return labels.pop()


def _federal_contest(title: str, *, where: str) -> tuple[str, int | None] | None:
    """The office and district a title stands for; ``None`` for a contest that is not read.

    A House title with "Term ending" is the election for an unexpired term, a special
    election, and is not read; any other title that could be a federal contest and is not
    exactly a regular one is refused.
    """
    if title == _WI_SENATE:
        return "us_senate", None
    if match := _WI_HOUSE_REGULAR.match(title):
        return "us_house", int(match.group(1))
    if title == _WI_PRESIDENT or _WI_HOUSE_UNEXPIRED.match(title) or not _WI_FEDERAL.search(title):
        return None
    raise ValueError(f"{where}: unrecognised federal contest title {title!r}")


def _count(value: object, *, where: str) -> int:
    number = value if isinstance(value, (int, float)) and not isinstance(value, bool) else None
    if number is None or number < 0 or (isinstance(number, float) and not number.is_integer()):
        raise ValueError(f"{where}: {value!r} is not a vote count")
    return int(number)


def _header(rows: Sequence[Row], *, where: str) -> tuple[int, int]:
    """The row and the column of the one ``Total Votes Cast`` heading."""
    found = [(n, i) for n, row in enumerate(rows) for i, v in enumerate(row) if _text(v) == _WI_TOTAL_VOTES]
    if len(found) != 1:
        raise ValueError(f"{where}: expected one {_WI_TOTAL_VOTES!r} heading, found {len(found)}")
    return found[0]


def _candidate_columns(rows: Sequence[Row], header: int, total: int, *, where: str) -> dict[int, str]:
    """The candidate columns, all to the right of ``Total Votes Cast``, with their party codes.

    A blank party code is accepted over ``SCATTERING`` and write-in columns only; those
    votes count as other. A code is two or three capital letters: anything else in that row
    would be counted as another party without a word.
    """
    parties, names = rows[header], rows[header + 1] if header + 1 < len(rows) else ()
    if any(_text(_cell(names, i)) for i in range(total + 1)):
        raise ValueError(f"{where}: the row under the header must hold candidate names only")
    columns = {}
    labels = []
    for i in range(total + 1, max(len(parties), len(names))):
        code, label = _text(_cell(parties, i)), _text(_cell(names, i))
        if not label:
            if code:
                raise ValueError(f"{where}: party {code!r} over a column with no candidate name")
            continue
        named = label != _WI_SCATTERING and "(write-in)" not in label.lower()
        if named and not code:
            raise ValueError(f"{where}: no party code over candidate column {i + 1}")
        if code and not _WI_PARTY.fullmatch(code):
            raise ValueError(f"{where}: {code!r} over candidate column {i + 1} is not a party code")
        columns[i] = code
        labels.append(label)
    if labels.count(_WI_SCATTERING) != 1 or len(labels) < 2 or len(set(labels)) != len(labels):
        raise ValueError(f"{where}: needs distinct candidate columns and one SCATTERING column")
    return columns


def _body(rows: Sequence[Row], header: int, *, where: str) -> list[tuple[int, Row]]:
    """The rows under the candidate names with their numbers; the last one is ``Office Totals:``."""
    body = [
        (n, row) for n, row in enumerate(rows[header + 2 :], start=header + 3) if any(_text(v) for v in row)
    ]
    totals = [k for k, (_, row) in enumerate(body) if _text(_cell(row, 0)) == _WI_TOTALS]
    if len(totals) != 1:
        raise ValueError(f"{where}: expected one 'Office Totals:' row, found {len(totals)}")
    if totals[0] != len(body) - 1:
        raise ValueError(f"{where}: rows follow the 'Office Totals:' row")
    return body


def _row_votes(row: Row, total: int, columns: Sequence[int], *, name: str, where: str) -> list[int]:
    """``Total Votes Cast`` and the candidates' votes of one row, which must add up to it."""
    if any(_text(_cell(row, i)) for i in range(total + 1, len(row)) if i not in columns):
        raise ValueError(f"{where}: a value in a column with no candidate name")
    votes = [_count(_cell(row, i), where=where) for i in (total, *columns)]
    if votes[0] != sum(votes[1:]):
        raise ValueError(f"{where}: {name} {_WI_TOTAL_VOTES} {votes[0]} is not the sum of its columns")
    return votes


def _county_totals(
    rows: Sequence[Row], header: int, total: int, columns: Sequence[int], district: int | None, *, where: str
) -> tuple[list[int], set[str]]:
    """The ``Office Totals:`` row of a county report sheet, which its county rows add up to,
    and the counties named."""
    if [_text(_cell(rows[header], i)) for i in range(total)] != ["County", *[""] * (total - 1)]:
        raise ValueError(f"{where}: header row must read County, blank, {_WI_TOTAL_VOTES}")
    body = _body(rows, header, where=where)
    counts: list[tuple[str, list[int]]] = []
    for number, row in body:
        county = _text(_cell(row, 0))
        if not county or any(_text(_cell(row, i)) for i in range(1, total)):
            raise ValueError(f"{where}: row {number} is not a county row")
        counts.append((county, _row_votes(row, total, columns, name=county, where=f"{where} row {number}")))
    (_, office), counties = counts[-1], counts[:-1]
    if not counties:
        raise ValueError(f"{where}: no county rows")
    if len({name for name, _ in counties}) != len(counties):
        raise ValueError(f"{where}: a county is listed twice")
    sums = [sum(column) for column in zip(*(votes for _, votes in counties), strict=True)]
    if sums != office:
        raise ValueError(f"{where}: county rows add up to {sums}, 'Office Totals:' prints {office}")
    return office, {name for name, _ in counties}


def _ward_totals(
    rows: Sequence[Row], header: int, total: int, columns: Sequence[int], district: int | None, *, where: str
) -> tuple[list[int], set[str]]:
    """The ``Office Totals:`` row of a ward report sheet, which its ward rows add up to, and
    the counties named.

    The columns in front of ``Total Votes Cast`` are county and ward, or congressional
    district, county and ward. A county is printed on its first ward row only, and its block
    ends with ``County Totals:`` or ``<COUNTY> County Subtotals:``; a district likewise, with
    ``U.S. Congressional District <n> Totals:``. The wards of every block must add up to the
    totals row that closes it. In a House contest the only district is the contest's own.
    """
    if total not in (2, 3) or any(_text(_cell(rows[header], i)) for i in range(total)):
        raise ValueError(
            f"{where}: {_WI_TOTAL_VOTES!r} must follow two or three label columns without a heading"
        )
    by_district = total == 3
    *body, (last, office_row) = _body(rows, header, where=where)
    in_county, in_district, in_office = ([0] * (len(columns) + 1) for _ in range(3))
    county: str | None = None  # the block a ward row belongs to, None between two blocks
    block: str | None = None
    seen: set[tuple[str | None, str]] = set()

    def close(name: str, votes: list[int], added: list[int], *, at: str) -> None:
        if votes != added:
            raise ValueError(f"{at}: ward rows add up to {added}, {name!r} prints {votes}")
        added[:] = [0] * len(added)

    for number, row in body:
        at = f"{where} row {number}"
        labels = [_text(_cell(row, i)) for i in range(total)]
        name = next((label for label in reversed(labels) if label), "")
        votes = _row_votes(row, total, columns, name=name, where=at)
        printed_district, printed_county, ward = labels if by_district else ("", *labels)
        if name.endswith("otals:"):
            closing_county = f"{county} County Subtotals:" if by_district else "County Totals:"
            if county is not None and labels == [*[""] * (total - 1), closing_county]:
                close(name, votes, in_county, at=at)
                county = None
            elif by_district and block is not None and county is None:
                if labels != ["", f"U.S. Congressional District {block} Totals:", ""]:
                    raise ValueError(f"{at}: {name!r} is not the totals row of district {block}")
                close(name, votes, in_district, at=at)
                block = None
            else:
                raise ValueError(f"{at}: {name!r} closes no block of ward rows")
            continue
        if printed_district:
            match = _WI_BLOCK_DISTRICT.match(printed_district)
            if not match or county is not None or block is not None or not printed_county:
                raise ValueError(f"{at}: {printed_district!r} does not open a district")
            block = match.group(1)
            if district is not None and int(block) != district:
                raise ValueError(f"{at}: wards of district {block} in the contest of district {district}")
        if printed_county:
            if county is not None or (block, printed_county) in seen:
                raise ValueError(f"{at}: {printed_county!r} does not open a county")
            county = printed_county
            seen.add((block, county))
        if not ward or county is None or (by_district and block is None):
            raise ValueError(f"{at}: not a ward row of a county")
        for added in (in_county, in_district, in_office):
            added[:] = [a + b for a, b in zip(added, votes, strict=True)]
    at = f"{where} row {last}"
    if any(_text(_cell(office_row, i)) for i in range(1, total)) or county or block or not seen:
        raise ValueError(f"{at}: {_WI_TOTALS!r} does not follow a finished block of ward rows")
    office = _row_votes(office_row, total, columns, name=_WI_TOTALS, where=at)
    close(_WI_TOTALS, office, in_office, at=at)
    return office, {name for _, name in seen}


@dataclass(frozen=True)
class _Layout:
    """What differs between the two workbooks."""

    maps: tuple[str, ...]  # cell A1 of the document map
    is_sheet: Callable[[Sequence[Row]], bool]
    title_from: int  # the first row that is below the banner and the election
    totals: Callable[..., tuple[list[int], set[str]]]


_WI_COUNTY_REPORT = _Layout(("County by County Report",), _is_contest_sheet, 2, _county_totals)
_WI_WARD_REPORT = _Layout(
    ("Ward by Ward Report", "Ward by Ward Report by Congressional District"), _is_ward_sheet, 5, _ward_totals
)


def _contest_sheets(sheets: Sequence[Sheet], layout: _Layout, *, source: str) -> list[dict[str, object]]:
    canvass_election(sheets, source=source)
    mapped: list[str] | None = None
    titles: list[str] = []
    contests: dict[tuple[str, int | None], dict[str, object]] = {}
    counties: dict[str, set[str]] = {}  # by office
    for name, rows in sheets:
        where = f"{source} / {name}"
        if not any(_text(v) for row in rows for v in row):
            continue
        if not layout.is_sheet(rows):
            if mapped is not None or _text(_cell(rows[0], 0)) not in layout.maps:
                raise ValueError(f"{where}: neither a contest sheet nor the document map")
            mapped = [_text(_cell(row, 1)) for row in rows[1:] if _text(_cell(row, 1))]
            continue
        if not any(_text(v) for row in rows[layout.title_from :] for v in row):
            continue  # the closing sheet: banner and election only
        header, total = _header(rows, where=where)
        above = [
            (i, _text(v)) for row in rows[layout.title_from : header] for i, v in enumerate(row) if _text(v)
        ]
        if len(above) != 1 or above[0][0] != 0:
            raise ValueError(f"{where}: expected one contest title in column A above the header row")
        title = above[0][1]
        titles.append(title)
        contest = _federal_contest(title, where=where)
        if contest is None:
            continue
        if contest in contests:
            raise ValueError(f"{where}: second regular contest for {title!r}")
        office, district = contest
        where = f"{where} / {title}"
        columns = _candidate_columns(rows, header, total, where=where)
        votes, named = layout.totals(rows, header, total, list(columns), district, where=where)
        counties.setdefault(office, set()).update(named)
        frame = pd.DataFrame({"party": list(columns.values()), "votes": votes[1:]})
        contests[contest] = from_candidates(frame, state_po="WI", office=office, district_num=district)
    if mapped is not None and sorted(mapped) != sorted(titles):
        raise ValueError(f"{source}: the document map and the contest sheets list different contests")
    if not contests:
        raise ValueError(f"{source}: no U.S. Senate or regular U.S. House contest")
    for office, named in counties.items():
        if len(named) < _WI_COUNTIES:
            raise ValueError(
                f"{source}: the {office} sheets name {len(named)} of the state's {_WI_COUNTIES} counties; "
                "a report of a part of the state is not read"
            )
    return list(contests.values())


def wisconsin_county_sheets(sheets: Sequence[Sheet], *, source: str = "") -> list[dict[str, object]]:
    """The County by County Report sheets, one row per U.S. Senate / regular U.S. House contest.

    ``sheets`` holds every sheet of the workbook as (sheet name, rows of cell values).
    Contests are found by title, never by sheet number. A sheet that is neither a contest
    nor the document map is refused, and so is a document map that does not list exactly
    the titles the sheets carry.

    For a federal contest every county row and the totals row must have ``Total Votes
    Cast`` equal to the sum of the candidate columns, and the county rows must add up to
    the totals row column by column.
    """
    return _contest_sheets(sheets, _WI_COUNTY_REPORT, source=source)


def wisconsin_ward_sheets(sheets: Sequence[Sheet], *, source: str = "") -> list[dict[str, object]]:
    """The Ward by Ward Report sheets under the same rules as ``wisconsin_county_sheets``.

    Here the ward rows must add up to the totals row of their county, to that of their
    congressional district where the workbook prints one, and to ``Office Totals:``.
    """
    return _contest_sheets(sheets, _WI_WARD_REPORT, source=source)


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


def wisconsin_workbook(path: Path) -> list[dict[str, object]]:
    """Either workbook on disk, told apart by the banner on its contest sheets."""
    sheets = _read_sheets(path)
    if is_county_report(sheets):
        return wisconsin_county_sheets(sheets, source=path.name)
    if is_ward_report(sheets):
        return wisconsin_ward_sheets(sheets, source=path.name)
    raise ValueError(f"{path.name}: neither a County by County Report nor a Ward by Ward Report")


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
