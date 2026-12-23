"""Tennessee: Secretary of State "Results by Precinct" workbook (``<date>...byPrecinct.xlsx``).

One sheet, one row per county, precinct and office. A row names its office (``United States
Senate``, ``United States House of Representatives District N``) and carries up to ten
candidates side by side: ``COLnHDG`` (the candidate's ballot position), ``RNAMEn``,
``PARTYn`` and ``PVTALLYn`` (votes in that precinct). The workbook prints no totals: a
candidate's votes are the precinct rows added up.

The 2026 sheet has a ``CANDGROUP`` column: ``0`` where a contest fits in one row per
precinct, and ``1``, ``2`` for the numbered rows of a contest with more than ten
candidates, whose ballot positions run on (the second row starts at position 11). The 2024
sheet has every other column and not this one. No 2024 contest needed a second row, so
nothing shows how such a sheet would print one; there a second row for a precinct and
office cannot be told from a repeated row, nor a row with all ten places taken from one
whose later candidates were left out, and both are refused.

The checks are structural, since there is no printed total to meet. A ballot position
always names the same candidate and party; no position is counted twice in a precinct, and
every precinct of a contest lists every position from 1 to the last, so no candidate row
is missing. A contest's ``CANDGROUP`` numbers are ``0`` alone, or ``1`` and on without a
gap to a second row at least. Every precinct in the sheet has a U.S. House row, and a U.S.
Senate row when that office is in the sheet, and all of the state's counties are there. A
precinct is its county and number, not its name, which for two precincts of 2024 differs
from office to office. Every tally is a whole number, and an office title that names a
federal seat in any other words is refused. What the workbook cannot show is a wrong
tally, the last candidate of a contest left out of every row, a precinct left out
altogether (the numbers within a county have gaps in both years) or one of the two House
rows of a precinct that two districts share. The state's "Results by Office" and "Results
by County" PDFs give the totals to compare with.
"""

from __future__ import annotations

import datetime
import re
from collections.abc import Sequence
from pathlib import Path
from typing import TypedDict

import pandas as pd

from ..state_extraction import from_candidates, register, register_printed_facts

_HOUSE = re.compile(r"^United States House of Representatives District (\d{1,2})$")
_SENATE = "United States Senate"
_PRESIDENT = "President and Vice President of the United States"
#: Any wording of a federal seat; the state's own chambers begin with ``Tennessee``.
_FEDERAL = re.compile(
    r"\bUnited States\b|\bU\. ?S\b|\bUS\b|\bCongress|^(?!Tennessee ).*\b(?:Senat|Representative)",
    re.IGNORECASE,
)
_KEYS = ("COUNTY", "PRCTSEQ", "PRECINCT", "OFFICENAME", "ELECTTYPE")
_GROUP = "CANDGROUP"
_FIELDS = ("COL{}HDG", "RNAME{}", "PARTY{}", "PVTALLY{}")
#: The rest of the 2024 sheet's columns, which has no ``CANDGROUP``.
_OTHER_COLUMNS = frozenset({"BALSEQID", "JURISID", "SECJURISID", "ELECTDATE"})
COUNTIES = 95
_ISO_DATE = re.compile(r"^(\d{4})-\d{2}-\d{2}$")


class _Candidate(TypedDict):
    name: str
    party: str
    votes: int


def _columns(header: Sequence[str], *, source: str) -> tuple[dict[str, int], list[int]]:
    """Where each column stands, and the numbers of the candidate places side by side."""
    places = [n for n in range(1, 100) if any(field.format(n) in header for field in _FIELDS)]
    named = [name for name in header if name]
    missing = [c for c in (*_KEYS, *(f.format(n) for n in places for f in _FIELDS)) if c not in named]
    if not places or missing:
        raise ValueError(
            f"{source}: not a Results by Precinct sheet (missing {missing or 'candidate columns'})"
        )
    if len(named) != len(set(named)):
        raise ValueError(f"{source}: a column heading appears twice")
    if _GROUP not in named:
        known = {*_KEYS, *_OTHER_COLUMNS, *(f.format(n) for n in places for f in _FIELDS)}
        if set(named) != known:
            raise ValueError(
                f"{source}: the sheet has no {_GROUP} column and is not the 2024 one either "
                f"(differs in {sorted(set(named) ^ known)})"
            )
    return {name: header.index(name) for name in named}, places


def _contest(office_name: str, *, where: str) -> tuple[str, int | None] | None:
    """The federal contest a title names, None for another office."""
    if house := _HOUSE.match(office_name):
        return ("us_house", int(house.group(1)))
    if office_name == _SENATE:
        return ("us_senate", None)
    if office_name != _PRESIDENT and _FEDERAL.search(office_name):
        raise ValueError(f"{where}: not a federal office title the workbook is known to use")
    return None


def tennessee_rows(rows: Sequence[Sequence[object]], *, source: str = "") -> list[dict[str, object]]:
    """The sheet's rows (header first), one race row per U.S. House / Senate contest."""
    if not rows:
        raise ValueError(f"{source}: empty sheet")
    header = [str(cell).strip() if cell is not None else "" for cell in rows[0]]
    at, places = _columns(header, source=source)
    contests: dict[tuple[str, int | None], dict[str, _Candidate]] = {}
    seen: set[tuple[object, ...]] = set()
    precincts: set[tuple[str, str]] = set()  # every precinct of the sheet, whatever the office
    listed: dict[tuple[str, int | None], dict[tuple[str, str], set[str]]] = {}
    groups: dict[tuple[str, int | None], set[str]] = {}
    for row in rows[1:]:
        if all(cell is None or not str(cell).strip() for cell in row):
            continue
        office_name = " ".join(str(row[at["OFFICENAME"]] or "").split())
        where = f"{source} {office_name}".strip()
        county, number = (str(row[at[c]] or "").strip() for c in ("COUNTY", "PRCTSEQ"))
        if not (office_name and county and number):
            raise ValueError(f"{where}: a row without an office, a county or a precinct number")
        if any(cell is not None for i, cell in enumerate(row) if i >= len(header) or not header[i]):
            raise ValueError(f"{where}: a cell under no column heading")
        precinct = (county, number)
        precincts.add(precinct)
        key = _contest(office_name, where=where)
        if key is None:
            continue
        if str(row[at["ELECTTYPE"]]).strip() != "State General":
            raise ValueError(f"{where}: election type {row[at['ELECTTYPE']]!r} is not the state general")
        group = str(row[at[_GROUP]]).strip() if _GROUP in at else None
        if (key, precinct, group) in seen:
            raise ValueError(
                f"{where}: a precinct appears twice for the same candidate group"
                if group is not None
                else f"{where}: a precinct appears twice, and without {_GROUP} a second row of "
                "candidates cannot be told from a repeated row"
            )
        seen.add((key, precinct, group))
        if group is not None:
            groups.setdefault(key, set()).add(group)
        candidates = contests.setdefault(key, {})
        positions = listed.setdefault(key, {}).setdefault(precinct, set())
        taken = 0
        for n in places:
            name, tally = row[at[f"RNAME{n}"]], row[at[f"PVTALLY{n}"]]
            if name is None or not str(name).strip():
                if tally not in (None, "", 0):
                    raise ValueError(f"{where}: votes without a candidate name")
                continue
            taken += 1
            position = str(row[at[f"COL{n}HDG"]]).strip()
            party = str(row[at[f"PARTY{n}"]] or "").strip()
            if isinstance(tally, bool) or not isinstance(tally, int) or tally < 0:
                raise ValueError(f"{where}: tally {tally!r} is not a whole number")
            if position in positions:
                raise ValueError(f"{where}: ballot position {position} is listed twice in a precinct")
            positions.add(position)
            known = candidates.setdefault(position, {"name": str(name).strip(), "party": party, "votes": 0})
            if (known["name"], known["party"]) != (str(name).strip(), party):
                raise ValueError(f"{where}: ballot position {position} names two candidates or parties")
            known["votes"] += tally
        if group is None and taken == len(places):
            raise ValueError(
                f"{where}: all {taken} candidate places are taken, and without {_GROUP} it cannot be "
                "told whether the contest has more candidates"
            )
    if not contests:
        raise ValueError(f"{source}: no U.S. House or Senate rows")
    for key, candidates in contests.items():
        where = f"{source} {key[0]} {key[1] or ''}".strip()
        if set(candidates) != {str(n) for n in range(1, len(candidates) + 1)}:
            raise ValueError(f"{where}: the ballot positions are not 1 to {len(candidates)}")
        if any(positions != set(candidates) for positions in listed[key].values()):
            raise ValueError(f"{where}: a precinct does not list every candidate of the contest")
        numbered = groups.get(key, {"0"})
        if numbered != {"0"} and (
            len(numbered) < 2 or numbered != {str(n) for n in range(1, len(numbered) + 1)}
        ):
            raise ValueError(
                f"{where}: the {_GROUP} numbers are {sorted(numbered)}, neither 0 alone nor 1 to the last "
                "of a contest in several rows, so a row of candidates is missing"
            )
    for office in sorted({office for office, _district in contests} | {"us_house"}):
        covered = {p for key, places_of in listed.items() if key[0] == office for p in places_of}
        if covered != precincts:
            raise ValueError(f"{source}: {len(precincts - covered)} precincts have no {office} row")
    if len({county for county, _number in precincts}) != COUNTIES:
        raise ValueError(
            f"{source}: {len({county for county, _number in precincts})} counties, not {COUNTIES}"
        )
    return [
        from_candidates(
            pd.DataFrame(list(candidates.values()))[["party", "votes"]],
            state_po="TN",
            office=office,
            district_num=district,
        )
        for (office, district), candidates in contests.items()
    ]


def _sheet_rows(path: Path) -> list[tuple[object, ...]]:
    from openpyxl import load_workbook

    book = load_workbook(path, read_only=True, data_only=True)
    try:
        if len(book.worksheets) != 1:
            raise ValueError(f"{path.name}: {len(book.worksheets)} sheets, not one")
        return list(book.worksheets[0].iter_rows(values_only=True))
    finally:
        book.close()


@register("TN")
def tennessee(paths: Sequence[Path]) -> pd.DataFrame:
    """The Results by Precinct workbook."""
    rows: list[dict[str, object]] = []
    for path in paths:
        rows.extend(tennessee_rows(_sheet_rows(path), source=path.name))
    return pd.DataFrame(rows)


def election_years(rows: Sequence[Sequence[object]], *, source: str = "") -> set[int]:
    """The years in the sheet's ``ELECTDATE`` column (header first), over every row of every office.

    The column holds the election date as ``yyyy-mm-dd`` text (a date cell is read too) and
    blank cells are passed over. A sheet without the column gives no year; a sheet without
    ``OFFICENAME``, or with anything else in ``ELECTDATE``, is not this workbook.
    """
    header = [str(cell).strip() if cell is not None else "" for cell in rows[0]] if rows else []
    if "OFFICENAME" not in header:
        raise ValueError(f"{source}: not a Results by Precinct sheet (missing OFFICENAME)")
    if "ELECTDATE" not in header:
        return set()
    at = header.index("ELECTDATE")
    years: set[int] = set()
    for value in {row[at] for row in rows[1:] if at < len(row)}:
        if value is None or not str(value).strip():
            continue
        if isinstance(value, datetime.date):
            years.add(value.year)
        elif iso := _ISO_DATE.match(str(value).strip()):
            years.add(int(iso.group(1)))
        else:
            raise ValueError(f"{source}: ELECTDATE {value!r} is not a date")
    return years


@register_printed_facts("TN")
def tennessee_printed_facts(paths: Sequence[Path]) -> dict[str, object]:
    """The election year(s) of the ``ELECTDATE`` column. The workbook prints no status word."""
    years: set[int] = set()
    for path in paths:
        years |= election_years(_sheet_rows(path), source=path.name)
    return {"election_years": years} if years else {}
