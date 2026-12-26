"""New York: State Board of Elections certified results workbook (one sheet per contest).

The Board posts ``<year> GE Accessible Results CERTIFIED <date>.xlsx`` after the State
Board certifies. A contest is found by the title in cell A1, never by sheet name or number.
The wording of the two files read so far is accepted, apart from spacing:

* 2026: ``Representative in Congress - District 1 - General Election - November 3, 2026``;
* 2024: ``Representative in Congress 1st Congressional District - General Election -
  November 5, 2024`` and ``US Senate - General Election - November 5, 2024``.

``United States Senator`` and ``U.S. Senator`` are accepted too, though neither file prints
them (New York elected no senator in 2026). A House or Senate title in any other wording is
refused, so a contest cannot be passed over because its title changed; a special election or
unexpired term is skipped. The sheets:

* a House sheet has one row per party line (``Name (DEM)``), a column per county, then
  ``Total Votes by Party`` and ``Total Votes by Candidate``; ``Blank``, ``Void``,
  ``Scattering`` and ``Total Votes by County`` rows follow the candidates.
* a statewide contest is laid out the other way round: a row per county, a column per party
  line, and ``Total Votes by Party`` / ``Total Votes by Candidate`` rows at the bottom. The
  2024 sheet breaks names over two lines and has an empty column at the right.

New York has fusion voting, so a candidate's votes are the sum of every line they appear
on, and the candidate's party is the major party among those lines. One line can stand for
two parties (``Name (CON, CS)``, 2024). ``Scattering`` is the write-in count (other votes).
``Blank`` and ``Void`` ballots are votes for no one and are dropped. Columns are found by
heading. Every row must add up across counties, every county to its printed total, every
candidate to the printed candidate total, and every contest to its printed total, or the
workbook is refused. The candidate total is printed once per candidate, beside or under the
candidate's first line; a sheet without the ``Total Votes by Candidate`` column or row, or a
candidate without a printed total, is refused, because only that total shows which lines
belong to one candidate.

The title of every contest sheet ends with the election date (``... - General Election -
November 3, 2026``). The workbook prints no status word; only its file name carries one.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from pathlib import Path

import pandas as pd

from ..state_extraction import from_candidates, register, register_printed_facts

_GENERAL = r"\s*-\s*General Election(?:\s*-\s*[A-Z][a-z]+ \d{1,2}, \d{4})?"
_HOUSE = re.compile(r"Representative in Congress\s*-\s*District (\d{1,2})" + _GENERAL)
_HOUSE_2024 = re.compile(
    r"Representative in Congress (\d{1,2})(st|nd|rd|th) Congressional District" + _GENERAL
)
_SENATE = re.compile(r"(?:(?:United States|U\.?\s?S\.?) Senator|US Senate)" + _GENERAL)
_FEDERAL = re.compile(r"CONGRESS|\bREP(?:RESENTATIVE)?S?\b|\bHOUSE\b|\bSENAT|\bCD\b", re.IGNORECASE)
_STATE_SENATE = re.compile(r"^State Senat(?:e|or)\b")
_SPECIAL = re.compile(r"SPECIAL|UNEXPIRED|VACANCY", re.IGNORECASE)
_ELECTION_DATE = re.compile(r"General Election\s*-\s*[A-Z][a-z]+ \d{1,2}, (\d{4})\b")
_LINE = re.compile(r"^(?P<name>.+?)\s*\((?P<line>[A-Z]{2,5})(?:, (?P<second>[A-Z]{2,5}))?\)$")
_NOT_VOTES = {"Blank", "Void"}
_WRITE_IN = "Scattering"
_MAJOR = {"DEM": "DEMOCRAT", "REP": "REPUBLICAN"}
#: The first heading of a district sheet and of a statewide one, which stand under the title.
_FIRST_HEADINGS = frozenset({"Candidate Name (Party)", "County"})
_BY_COUNTY = "Total Votes by County"
_BY_PARTY = "Total Votes by Party"
_BY_CANDIDATE = "Total Votes by Candidate"


def _label(cell: object) -> str:
    return " ".join(str(cell if cell is not None else "").split())


def _title(row: tuple | None) -> str:
    """The text in a row's first cell."""
    return _label(row[0]) if row else ""


def _count(cell: object, *, where: str) -> int:
    if cell is None or cell == "":
        return 0
    if isinstance(cell, bool) or not isinstance(cell, (int, float)) or cell != int(cell) or cell < 0:
        raise ValueError(f"{where}: vote count {cell!r} is not a whole number")
    return int(cell)


def _printed(cell: object, *, where: str) -> int:
    """A total the sheet prints; an empty cell is a missing total, not zero."""
    if not _label(cell):
        raise ValueError(f"{where}: no printed total")
    return _count(cell, where=where)


def _ordinal(number: int) -> str:
    suffix = "th" if 10 < number % 100 < 14 else {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    return f"{number}{suffix}"


def contest_of(title: str) -> tuple[str, int | None] | None:
    """``(office, district)`` for a federal general-election sheet title, ``None`` for other
    offices and special elections. Any other House or Senate title is an error."""
    if _SPECIAL.search(title):
        return None
    if match := _HOUSE.fullmatch(title):
        return "us_house", int(match.group(1))
    match = _HOUSE_2024.fullmatch(title)
    if match and match.group(1) + match.group(2) == _ordinal(int(match.group(1))):
        return "us_house", int(match.group(1))
    if _SENATE.fullmatch(title):
        return "us_senate", None
    if _FEDERAL.search(title) and not _STATE_SENATE.match(title):
        raise ValueError(f"NY: unrecognised federal contest title {title!r}")
    return None


def _table(rows: list[tuple], *, where: str) -> tuple[list[str], list[tuple]]:
    """The headings (second row) and the labelled rows below them, all of one length.

    Columns at the right that are empty from top to bottom are left out (the 2024 Senate
    sheet has one). A column with values but no heading, a heading printed twice and a row
    with values but no label are refused, so nothing is passed over.
    """
    width = max((j + 1 for row in rows[1:] for j, cell in enumerate(row) if _label(cell)), default=0)
    if not width:
        raise ValueError(f"{where}: unexpected header, the sheet is empty under its title")
    head, *body = [(*row, *[None] * (width - len(row)))[:width] for row in rows[1:]]
    headings = [_label(cell) for cell in head]
    if "" in headings:
        raise ValueError(f"{where}: unexpected header, no heading over column {headings.index('') + 1}")
    if len(set(headings)) != len(headings):
        raise ValueError(f"{where}: repeated column heading")
    for row in body:
        if not _label(row[0]) and any(_label(cell) for cell in row):
            raise ValueError(f"{where}: a row without a label holds {[c for c in row if _label(c)]}")
    return headings, [row for row in body if _label(row[0])]


def _lines_by_candidate_rows(rows: list[tuple], *, where: str) -> tuple[dict[str, int], int]:
    """District sheets: ``{row label: votes}`` and the printed contest total."""
    head, body = _table(rows, where=where)
    if head[0] != "Candidate Name (Party)" or _BY_PARTY not in head:
        raise ValueError(f"{where}: unexpected header {head[:3]}")
    if _BY_CANDIDATE not in head:
        raise ValueError(f"{where}: no {_BY_CANDIDATE!r} column")
    party_col, cand_col = head.index(_BY_PARTY), head.index(_BY_CANDIDATE)
    counties = [j for j in range(1, len(head)) if j not in (party_col, cand_col)]
    lines: dict[str, int] = {}
    printed_candidate: dict[str, int] = {}
    sums = dict.fromkeys(counties, 0)
    county_totals: dict[int, int] | None = None
    total = 0
    for row in body:
        label = _label(row[0])
        votes = _printed(row[party_col], where=f"{where} {label}")
        counts = {j: _count(row[j], where=f"{where} {label}") for j in counties}
        if sum(counts.values()) != votes:
            raise ValueError(f"{where}: {label!r} counties do not add up to its total ({votes})")
        if county_totals is not None or label in lines:
            raise ValueError(f"{where}: unexpected row {label!r}")
        if label == _BY_COUNTY:
            county_totals, total = counts, votes
        else:
            lines[label] = votes
            for j, count in counts.items():
                sums[j] += count
        if _label(row[cand_col]):
            printed_candidate[label] = _count(row[cand_col], where=f"{where} {label}")
    if county_totals is None:
        raise ValueError(f"{where}: no {_BY_COUNTY!r} row")
    for j in counties:
        if sums[j] != county_totals[j]:
            raise ValueError(f"{where}: {head[j]!r} adds up to {sums[j]}, printed {county_totals[j]}")
    _check_candidates(lines, printed_candidate, where=where)
    return lines, total


def _lines_by_county_rows(rows: list[tuple], *, where: str) -> tuple[dict[str, int], int]:
    """Statewide sheets: a column per party line, a row per county."""
    head, body = _table(rows, where=where)
    if head[0] != "County" or _BY_COUNTY not in head:
        raise ValueError(f"{where}: unexpected header {head[:2]} ... {head[-1:]}")
    total_col = head.index(_BY_COUNTY)
    columns = [j for j in range(1, len(head)) if j != total_col]
    sums = dict.fromkeys(range(1, len(head)), 0)
    by_party: tuple | None = None
    by_candidate: tuple | None = None
    seen: set[str] = set()
    for row in body:
        label = _label(row[0])
        if label in seen:
            raise ValueError(f"{where}: repeated row {label!r}")
        seen.add(label)
        if label == _BY_PARTY:
            by_party = row
        elif label == _BY_CANDIDATE:
            by_candidate = row
        elif by_party is not None or by_candidate is not None:
            raise ValueError(f"{where}: county row {label!r} after the totals")
        else:
            counts = {j: _count(row[j], where=f"{where} {label}") for j in columns}
            counts[total_col] = _printed(row[total_col], where=f"{where} {label}")
            if sum(counts[j] for j in columns) != counts[total_col]:
                raise ValueError(f"{where}: {label!r} does not add up to its county total")
            for j, votes in counts.items():
                sums[j] += votes
    if by_party is None:
        raise ValueError(f"{where}: no {_BY_PARTY!r} row")
    printed = {j: _printed(by_party[j], where=f"{where} {head[j]}") for j in sums}
    if printed != sums:
        raise ValueError(f"{where}: counties do not add up to the {_BY_PARTY!r} row")
    if by_candidate is None:
        raise ValueError(f"{where}: no {_BY_CANDIDATE!r} row")
    lines = {head[j]: printed[j] for j in columns}
    printed_candidate = {
        head[j]: _count(by_candidate[j], where=f"{where} {head[j]}") for j in sums if _label(by_candidate[j])
    }
    _check_candidates(lines, printed_candidate, where=where)
    return lines, printed[total_col]


def _check_candidates(lines: dict[str, int], printed: dict[str, int], *, where: str) -> None:
    """Every candidate has a printed candidate total, and their lines add up to it.

    ``printed`` holds each candidate total under the label it stands beside. The 2024
    Senate sheet also prints one for ``Blank`` and ``Void``, which must repeat that count.
    """
    names = {label: match.group("name") for label in lines if (match := _LINE.match(label))}
    totals = {names[label] for label in printed if label in names}
    for name in names.values():
        if name not in totals:
            raise ValueError(f"{where}: no printed candidate total for {name}")
    for label, votes in printed.items():
        if label not in lines:
            raise ValueError(f"{where}: unexpected candidate total {votes} beside {label!r}")
        name = names.get(label, label)
        own = sum(count for other, count in lines.items() if names.get(other, other) == name)
        if own != votes:
            raise ValueError(f"{where}: {name}'s lines add up to {own}, printed candidate total {votes}")


def candidates(lines: dict[str, int], total: int, *, where: str) -> pd.DataFrame:
    """One row per candidate (fusion lines combined) plus the write-in row."""
    if sum(lines.values()) != total:
        raise ValueError(f"{where}: rows add up to {sum(lines.values())}, printed total {total}")
    votes: dict[str, int] = {}
    held: dict[str, set[str]] = {}
    write_in = 0
    for label, count in lines.items():
        if label in _NOT_VOTES:
            continue
        if label == _WRITE_IN:
            write_in = count
            continue
        match = _LINE.match(label)
        if not match:
            raise ValueError(
                f"{where}: row {label!r} is not 'Name (PARTY)', 'Name (PARTY, PARTY)', "
                "Blank, Void or Scattering"
            )
        votes[match.group("name")] = votes.get(match.group("name"), 0) + count
        held.setdefault(match.group("name"), set()).update(match.group("line", "second"))
    if not votes:
        raise ValueError(f"{where}: no candidate rows")
    out = []
    for name, count in votes.items():
        major = sorted(_MAJOR[line] for line in held[name] if line in _MAJOR)
        if len(major) > 1:
            raise ValueError(f"{where}: {name} is on both major-party lines; review by hand")
        out.append({"candidate": name, "party": major[0] if major else "OTHER", "votes": count})
    out.append({"candidate": _WRITE_IN, "party": "OTHER", "votes": write_in})
    return pd.DataFrame(out)


@register("NY")
def new_york(paths: Sequence[Path]) -> pd.DataFrame:
    """The certified results workbook: every U.S. House sheet and, when there is one, the
    U.S. Senate sheet."""
    import openpyxl

    rows = []
    for path in paths:
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        try:
            for ws in wb.worksheets:
                values = [tuple(r) for r in ws.iter_rows(values_only=True)]
                if not any(_label(cell) for row in values for cell in row):
                    continue
                where = f"{path.name} / {ws.title}"
                title = _title(values[0])
                if not title:
                    raise ValueError(f"{where}: no contest title in cell A1")
                if title in _FIRST_HEADINGS:
                    raise ValueError(f"{where}: no contest title over the column headings")
                contest = contest_of(title)
                if contest is None:
                    continue
                office, district = contest
                by_county = len(values) > 1 and _title(values[1]) == "County"
                reader = _lines_by_county_rows if by_county else _lines_by_candidate_rows
                lines, total = reader(values, where=where)
                rows.append(
                    from_candidates(
                        candidates(lines, total, where=where)[["party", "votes"]],
                        state_po="NY",
                        office=office,
                        district_num=district,
                    )
                )
        finally:
            wb.close()
    if not rows:
        raise ValueError("NY: no U.S. House or Senate general-election sheet found")
    return pd.DataFrame(rows)


@register_printed_facts("NY")
def new_york_printed_facts(paths: Sequence[Path]) -> dict[str, object]:
    """The election year in the contest sheet titles (cell A1 of every sheet).

    Only a date that follows ``General Election -`` is read, on any contest sheet, so a
    workbook holding sheets of two years reports both. A workbook without a U.S. House or
    Senate general-election sheet is not this layout.
    """
    import openpyxl

    years: set[int] = set()
    federal = False
    for path in paths:
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        try:
            for ws in wb.worksheets:
                first = next(ws.iter_rows(values_only=True, max_row=1), None)
                title = _title(first)
                if contest_of(title) is not None:  # called for every sheet: it refuses unknown titles
                    federal = True
                years.update(int(year) for year in _ELECTION_DATE.findall(title))
        finally:
            wb.close()
    if not federal:
        raise ValueError("NY: no U.S. House or Senate general-election sheet found")
    return {"election_years": years} if years else {}
