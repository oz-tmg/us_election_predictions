"""Tennessee: Secretary of State "Results by Precinct" workbook (``<date>ResultsbyPrecinct.xlsx``).

One sheet, one row per county, precinct, office and candidate group. A row names its
office (``United States Senate``, ``United States House of Representatives District N``)
and carries up to ten candidates side by side: ``COLnHDG`` (the candidate's ballot
position), ``RNAMEn``, ``PARTYn`` and ``PVTALLYn`` (votes in that precinct). A contest with
more than ten candidates continues in a second row for the same precinct with the next
``CANDGROUP``. The workbook prints no totals: a candidate's votes are the precinct rows
added up.

The checks are structural, since there is no printed total to meet: within a contest a
ballot position always names the same candidate and party, no precinct appears twice for
the same contest and group, and every tally is a whole number. The state's "Results by
Office" PDF gives the statewide totals to compare with.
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
_KEYS = ("COUNTY", "PRCTSEQ", "PRECINCT", "CANDGROUP", "OFFICENAME", "ELECTTYPE")
_ISO_DATE = re.compile(r"^(\d{4})-\d{2}-\d{2}$")


class _Candidate(TypedDict):
    name: str
    party: str
    votes: int


def tennessee_rows(rows: Sequence[Sequence[object]], *, source: str = "") -> list[dict[str, object]]:
    """The sheet's rows (header first), one race row per U.S. House / Senate contest."""
    if not rows:
        raise ValueError(f"{source}: empty sheet")
    header = [str(cell).strip() if cell is not None else "" for cell in rows[0]]
    slots = [n for n in range(1, 100) if f"PVTALLY{n}" in header]
    missing = [
        c
        for c in (*_KEYS, *(f"{f}{n}" for n in slots for f in ("RNAME", "PARTY", "PVTALLY")))
        if c not in header
    ]
    if not slots or missing or any(f"COL{n}HDG" not in header for n in slots):
        raise ValueError(
            f"{source}: not a Results by Precinct sheet (missing {missing or 'candidate columns'})"
        )
    at = {name: header.index(name) for name in header if name}
    contests: dict[tuple[str, int | None], dict[str, _Candidate]] = {}
    seen: set[tuple[object, ...]] = set()
    for row in rows[1:]:
        office_name = " ".join(str(row[at["OFFICENAME"]] or "").split())
        if house := _HOUSE.match(office_name):
            key: tuple[str, int | None] = ("us_house", int(house.group(1)))
        elif office_name == _SENATE:
            key = ("us_senate", None)
        else:
            continue
        where = f"{source} {office_name}".strip()
        if str(row[at["ELECTTYPE"]]).strip() != "State General":
            raise ValueError(f"{where}: election type {row[at['ELECTTYPE']]!r} is not the state general")
        precinct = (key, *(str(row[at[c]]).strip() for c in ("COUNTY", "PRCTSEQ", "PRECINCT", "CANDGROUP")))
        if precinct in seen:
            raise ValueError(f"{where}: a precinct appears twice for the same candidate group")
        seen.add(precinct)
        candidates = contests.setdefault(key, {})
        for n in slots:
            name, tally = row[at[f"RNAME{n}"]], row[at[f"PVTALLY{n}"]]
            if name is None or not str(name).strip():
                if tally not in (None, "", 0):
                    raise ValueError(f"{where}: votes without a candidate name")
                continue
            position = str(row[at[f"COL{n}HDG"]]).strip()
            party = str(row[at[f"PARTY{n}"]] or "").strip()
            if isinstance(tally, bool) or not isinstance(tally, int) or tally < 0:
                raise ValueError(f"{where}: tally {tally!r} is not a whole number")
            known = candidates.setdefault(position, {"name": str(name).strip(), "party": party, "votes": 0})
            if (known["name"], known["party"]) != (str(name).strip(), party):
                raise ValueError(f"{where}: ballot position {position} names two candidates or parties")
            known["votes"] += tally
    if not contests:
        raise ValueError(f"{source}: no U.S. House or Senate rows")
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
