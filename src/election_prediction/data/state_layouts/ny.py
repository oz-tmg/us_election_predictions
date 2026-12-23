"""New York: State Board of Elections certified results workbook (one sheet per contest).

The Board posts ``<year> GE Accessible Results CERTIFIED <date>.xlsx`` after the State
Board certifies. A contest is found by the title in cell A1, never by sheet name or number:

* ``Representative in Congress - District N - General Election - ...`` — one row per party
  line (``Name (DEM)``), a column per county, then ``Total Votes by Party`` and ``Total
  Votes by Candidate``; ``Blank``, ``Void``, ``Scattering`` and ``Total Votes by County``
  rows follow the candidates.
* a statewide contest (``United States Senator - ...``) is laid out the other way round: a
  row per county, a column per party line, and ``Total Votes by Party`` / ``Total Votes by
  Candidate`` rows at the bottom.

New York has fusion voting, so a candidate's votes are the sum of every line they appear
on, and the candidate's party is the major party among those lines. ``Scattering`` is the
write-in count (other votes). ``Blank`` and ``Void`` ballots are votes for no one and are
dropped. Every row must add up across counties, every candidate to the printed candidate
total, and every contest to its printed total, or the workbook is refused. The candidate
total is printed once per candidate, beside or under the candidate's first line; a sheet
without the ``Total Votes by Candidate`` column or row, or a candidate without a printed
total, is refused, because only that total shows which lines belong to one candidate.

The title of every contest sheet ends with the election date (``... - General Election -
November 3, 2026``). The workbook prints no status word; only its file name carries one.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from pathlib import Path

import pandas as pd

from ..state_extraction import from_candidates, register, register_printed_facts

_HOUSE = re.compile(r"^Representative in Congress\s*-\s*District (\d{1,2})\s*-\s*General Election\b")
_SENATE = re.compile(r"^(United States|U\.?\s?S\.?) Senator\s*-\s*General Election\b")
_SPECIAL = re.compile(r"SPECIAL|UNEXPIRED|VACANCY", re.IGNORECASE)
_ELECTION_DATE = re.compile(r"General Election\s*-\s*[A-Z][a-z]+ \d{1,2}, (\d{4})\b")
_LINE = re.compile(r"^(?P<name>.+?)\s*\((?P<line>[A-Z]{2,5})\)$")
_NOT_VOTES = {"Blank", "Void"}
_WRITE_IN = "Scattering"
_MAJOR = {"DEM": "DEMOCRAT", "REP": "REPUBLICAN"}


def _label(cell: object) -> str:
    return " ".join(str(cell if cell is not None else "").split())


def _count(cell: object, *, where: str) -> int:
    if cell is None or cell == "":
        return 0
    if isinstance(cell, bool) or not isinstance(cell, (int, float)) or cell != int(cell) or cell < 0:
        raise ValueError(f"{where}: vote count {cell!r} is not a whole number")
    return int(cell)


def contest_of(title: str) -> tuple[str, int | None] | None:
    """``(office, district)`` for a federal general-election sheet title, else ``None``."""
    if _SPECIAL.search(title):
        return None
    if match := _HOUSE.match(title):
        return "us_house", int(match.group(1))
    if _SENATE.match(title):
        return "us_senate", None
    return None


def _lines_by_candidate_rows(rows: list[tuple], *, where: str) -> tuple[dict[str, int], int]:
    """District sheets: ``{row label: votes}`` and the printed contest total."""
    head = [_label(c) for c in rows[1]]
    if head[0] != "Candidate Name (Party)" or "Total Votes by Party" not in head:
        raise ValueError(f"{where}: unexpected header {head[:3]}")
    if "Total Votes by Candidate" not in head:
        raise ValueError(f"{where}: no 'Total Votes by Candidate' column")
    party_col, cand_col = head.index("Total Votes by Party"), head.index("Total Votes by Candidate")
    lines: dict[str, int] = {}
    printed_candidate: dict[str, int] = {}
    total: int | None = None
    for row in rows[2:]:
        label = _label(row[0])
        if not label:
            continue
        votes = _count(row[party_col], where=f"{where} {label}")
        if sum(_count(c, where=f"{where} {label}") for c in row[1:party_col]) != votes:
            raise ValueError(f"{where}: {label!r} counties do not add up to its total ({votes})")
        if label == "Total Votes by County":
            total = votes
            continue
        if total is not None or label in lines:
            raise ValueError(f"{where}: unexpected row {label!r}")
        lines[label] = votes
        if len(row) > cand_col and row[cand_col] is not None:
            if match := _LINE.match(label):
                printed_candidate[match.group("name")] = _count(row[cand_col], where=where)
    if total is None:
        raise ValueError(f"{where}: no 'Total Votes by County' row")
    _check_candidates(lines, printed_candidate, where=where)
    return lines, total


def _lines_by_county_rows(rows: list[tuple], *, where: str) -> tuple[dict[str, int], int]:
    """Statewide sheets: a column per party line, a row per county."""
    head = [_label(c) for c in rows[1]]
    if head[0] != "County" or head[-1] != "Total Votes by County":
        raise ValueError(f"{where}: unexpected header {head[:2]} ... {head[-1:]}")
    sums = [0] * len(head)
    by_party: tuple | None = None
    by_candidate: tuple | None = None
    for row in rows[2:]:
        label = _label(row[0])
        if not label:
            continue
        if label == "Total Votes by Party":
            by_party = row
        elif label == "Total Votes by Candidate":
            by_candidate = row
        elif by_party is not None:
            raise ValueError(f"{where}: county row {label!r} after the totals")
        else:
            counts = [_count(c, where=f"{where} {label}") for c in row[1 : len(head)]]
            if sum(counts[:-1]) != counts[-1]:
                raise ValueError(f"{where}: {label!r} does not add up to its county total")
            for i, votes in enumerate(counts, start=1):
                sums[i] += votes
    if by_party is None:
        raise ValueError(f"{where}: no 'Total Votes by Party' row")
    printed = [_count(c, where=where) for c in by_party[1 : len(head)]]
    if printed != sums[1:]:
        raise ValueError(f"{where}: counties do not add up to the 'Total Votes by Party' row")
    lines = dict(zip(head[1:-1], printed[:-1], strict=True))
    if len(lines) != len(head) - 2:
        raise ValueError(f"{where}: repeated column heading")
    if by_candidate is None:
        raise ValueError(f"{where}: no 'Total Votes by Candidate' row")
    printed_candidate = {}
    for heading, cell in zip(head[1:-1], by_candidate[1 : len(head) - 1], strict=True):
        if cell is not None and (match := _LINE.match(heading)):
            printed_candidate[match.group("name")] = _count(cell, where=where)
    _check_candidates(lines, printed_candidate, where=where)
    return lines, printed[-1]


def _check_candidates(lines: dict[str, int], printed: dict[str, int], *, where: str) -> None:
    """Every candidate has a printed candidate total, and their lines add up to it."""
    for label in lines:
        if (match := _LINE.match(label)) and match.group("name") not in printed:
            raise ValueError(f"{where}: no printed candidate total for {match.group('name')}")
    for name, votes in printed.items():
        own = sum(v for label, v in lines.items() if (m := _LINE.match(label)) and m.group("name") == name)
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
            raise ValueError(f"{where}: row {label!r} is not 'Name (PARTY)', Blank, Void or Scattering")
        votes[match.group("name")] = votes.get(match.group("name"), 0) + count
        held.setdefault(match.group("name"), set()).add(match.group("line"))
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
                if len(values) < 3:
                    continue
                contest = contest_of(_label(values[0][0]))
                if contest is None:
                    continue
                office, district = contest
                where = f"{path.name} / {ws.title}"
                reader = (
                    _lines_by_county_rows if _label(values[1][0]) == "County" else _lines_by_candidate_rows
                )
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
                title = _label(first[0]) if first else ""
                federal = federal or contest_of(title) is not None
                years.update(int(year) for year in _ELECTION_DATE.findall(title))
        finally:
            wb.close()
    if not federal:
        raise ValueError("NY: no U.S. House or Senate general-election sheet found")
    return {"election_years": years} if years else {}
