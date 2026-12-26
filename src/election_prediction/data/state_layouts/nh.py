"""New Hampshire: the Secretary of State's general election workbooks, one contest per sheet.

Two tables are read. The workbook of a U.S. House district (``Congressional District 1``) has
one row per town, city ward or unincorporated place. The U.S. Senate summary (``Summary By
Counties``) has one row per county. Both print the state and the election, the date and the
office, then one heading row: a candidate with a party letter after the comma (``Name, d``)
over each column of votes, and ``Write-Ins`` over the last. Under the rows stands ``TOTALS``.

The headings are found by what they say, not by their cell. A results row is given only if all
of this holds:

* the headings name the state's general election, one November election day, and a U.S. House
  district or the U.S. Senate; every text of the headings is known, and so is every party letter;
* the contest has one Democrat, one Republican and one write-in column;
* every place has a whole number under every heading, and nothing stands under no heading;
* no place is printed twice, and every column adds up to its ``TOTALS`` cell;
* District 1 has 109 places and District 2 has 211; the Senate summary has the ten counties;
* every county, town and ward has votes; only an unincorporated place may have none.

Other votes are the other candidates and the write-ins. Columns of undervotes and overvotes are
not votes for anyone and are left out. The 2026 workbooks have none; the MEDSL precinct data for
2024 have both counts, so the 2024 workbooks are expected to print them.

What the workbooks cannot show: ``TOTALS`` is a formula over the rows above it, so it does not
show a wrong or a missing row. A missing row is found by the number of places, which is the same
in the MEDSL precinct data for 2022 and 2024 (new district lines need new numbers). Not found:
a wrong count, two headings exchanged, or a minor candidate whose whole column is absent. The
workbooks do not explain the party letters and print no word about their status. New Hampshire had
no U.S. Senate contest in 2024, so the table by county was tested on 2022: the summary in that
year's Senate workbook, an old ``.xls`` file that is not read here, gives the certified result.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from datetime import date, datetime
from pathlib import Path
from typing import NamedTuple
from zipfile import BadZipFile

import pandas as pd

from ..state_extraction import from_candidates, register, register_printed_facts

#: Rows of a district's workbook: the same places in 2022, 2024 and 2026.
PLACES = {1: 109, 2: 211}
COUNTIES = frozenset(
    "belknap carroll cheshire coos grafton hillsborough merrimack rockingham strafford sullivan".split()
)
#: The letters read so far. Only d and r decide a column; the others are other votes.
_PARTIES = frozenset("drlic")
_ELECTION = re.compile(r"^State of New Hampshire\W+General Election$", re.IGNORECASE)
_HOUSE = re.compile(
    r"^(?:Representative in Congress\W+(?:Congressional )?|Congressional )District (?:No\. ?)?([12])$",
    re.IGNORECASE,
)
_SENATE = re.compile(r"^(?:United States|U\.? ?S\.?) Senator$", re.IGNORECASE)
_SUMMARY = re.compile(r"^Summary By Count(?:y|ies)$", re.IGNORECASE)
_WRITE_IN = re.compile(r"^(?:Write[- ]?Ins?|Scatter(?:ing)?)$", re.IGNORECASE)
_NO_VOTE = re.compile(r"^(?:Under|Over)[- ]?votes?$", re.IGNORECASE)
#: One party letter after the last comma, or several: ``Name, r & l``.
_CANDIDATE = re.compile(
    r"^(?P<name>.+?)\s*,\s*(?P<party>[a-z](?:\s*(?:[&/,-]|\band\b)\s*[a-z])*)$", re.IGNORECASE
)
_TOTALS = re.compile(r"^Totals?:?$", re.IGNORECASE)
#: The unincorporated places by name. Hart's Location is a town.
_UNINCORPORATED = re.compile(
    r"\b(?:Grant|Gt|Purchase|Pur|(?<!Hart's )Location|Meserve'?s)\b"
    r"|^(?:Cambridge|Dixville|Kilkenny|Livermore|Millsfield|Odell|Success)$",
    re.IGNORECASE,
)

Row = Sequence[object]
Seat = tuple[str, int | None]


class Contest(NamedTuple):
    day: date
    seat: Seat
    votes: list[tuple[str, int]]  # party letter (d, r, or "" for every other vote) and votes


def _text(cell: object) -> str:
    return " ".join(str(cell if cell is not None else "").replace("’", "'").split())


def _day(cell: object) -> date | None:
    """The date a cell holds, as a date or as text; ``None`` for anything else."""
    if isinstance(cell, datetime):
        return cell.date()
    text = re.sub(r"[.,]", " ", _text(cell))
    for form in ("%B %d %Y", "%b %d %Y", "%m/%d/%Y"):
        try:
            return datetime.strptime(text, form).date()
        except ValueError:
            pass
    return None


def _is_general_election_day(day: date) -> bool:
    """The Tuesday after the first Monday of November."""
    return day.month == 11 and day.weekday() == 1 and 2 <= day.day <= 8


def _party(printed: str, where: str) -> str:
    """``d``, ``r`` or, for a candidate of neither party, nothing."""
    letters = set(re.findall(r"\b[a-z]\b", printed.lower()))
    if unknown := letters - _PARTIES:
        raise ValueError(f"{where}: unknown party letter {', '.join(sorted(unknown))}")
    if major := letters & {"d", "r"}:
        if len(major) == 2:
            raise ValueError(f"{where}: a candidate of both parties")
        return major.pop()
    return ""


def _headings(rows: Sequence[Row], source: str) -> tuple[int, date, Seat, dict[int, str | None]]:
    """The number of the heading row, the election day, the contest and the columns of votes.

    A column's value is the party of its candidate, or ``None`` where it does not hold votes.
    """
    at = next((n for n, row in enumerate(rows) if any(_WRITE_IN.match(_text(c)) for c in row)), None)
    if at is None:
        raise ValueError(f"{source}: no heading row with a write-in column")
    elections, summary = 0, False
    days: list[date] = []
    seats: list[Seat] = []
    columns: dict[int, str | None] = {}
    names = []
    for number, row in enumerate(rows[: at + 1]):
        for column, cell in enumerate(row):
            text = _text(cell)
            if not text:
                continue
            if _ELECTION.match(text):
                elections += 1
            elif day := _day(cell):
                days.append(day)
            elif house := _HOUSE.match(text):
                seats.append(("us_house", int(house[1])))
            elif _SENATE.match(text):
                seats.append(("us_senate", None))
            elif _SUMMARY.match(text):
                summary = True
            elif number == at and _WRITE_IN.match(text):
                columns[column] = ""
                names.append("write-ins")
            elif number == at and _NO_VOTE.match(text):
                columns[column] = None
                names.append(re.sub(r"[- ]|s$", "", text.lower()))
            elif number == at and (candidate := _CANDIDATE.match(text)):
                columns[column] = _party(candidate["party"], f"{source} / {text}")
                names.append(candidate["name"].lower())
            else:
                raise ValueError(f"{source}: unknown heading {text!r} for a U.S. House or Senate workbook")
    if elections != 1 or len(days) != 1 or len(seats) != 1:
        raise ValueError(
            f"{source}: the headings name {elections} general elections of the state, {len(days)} dates and "
            f"{len(seats)} U.S. House or Senate contests, expected one of each"
        )
    if not _is_general_election_day(days[0]):
        raise ValueError(f"{source}: {days[0]} is not a November general election day")
    if summary != (seats[0][0] == "us_senate"):
        raise ValueError(f"{source}: expected House votes by town and Senate votes by county")
    if len(set(names)) != len(names):
        raise ValueError(f"{source}: two columns have one heading or candidate")
    parties = list(columns.values())
    if parties.count("d") != 1 or parties.count("r") != 1:
        raise ValueError(
            f"{source}: {parties.count('d')} Democratic and {parties.count('r')} Republican candidates, "
            "expected one of each"
        )
    return at, days[0], seats[0], columns


def _counts(row: Row, columns: dict[int, str | None], where: str) -> dict[int, int]:
    """The numbers of a row under the headings."""
    for column, cell in enumerate(row):
        if column not in columns and not isinstance(cell, str) and cell not in (None, 0):
            raise ValueError(f"{where}: {cell!r} stands under no heading")
    counts = {}
    for column in columns:
        cell = row[column]
        if isinstance(cell, bool) or not isinstance(cell, int) or cell < 0:
            raise ValueError(f"{where}: column {column + 1} holds {cell!r}, not a whole number of votes")
        counts[column] = cell
    return counts


def _table(
    rows: Sequence[Row], columns: dict[int, str | None], source: str
) -> tuple[dict[str, int], dict[int, int]]:
    """The votes of every place, all candidates together, and the votes of every column."""
    places: dict[str, int] = {}
    seen: set[str] = set()
    added = dict.fromkeys(columns, 0)
    totals: dict[int, int] | None = None
    name_columns: set[int] = set()
    for row in rows:
        texts = [(column, _text(c)) for column, c in enumerate(row) if isinstance(c, str) and _text(c)]
        if not texts and all(c is None or isinstance(c, str) for c in row):
            continue
        if totals is not None:
            raise ValueError(f"{source}: something stands below the TOTALS row: {texts or list(row)}")
        name_columns |= {column for column, _ in texts}
        if len(texts) != 1 or len(name_columns) != 1 or max(name_columns) >= min(columns):
            raise ValueError(f"{source}: expected one name and then numbers in a row, found {list(row)}")
        name = texts[0][1]
        where = f"{source} / {name}"
        counts = _counts(row, columns, where)
        if _TOTALS.match(name):
            totals = counts
            continue
        key = " ".join(re.sub(r"[^a-z0-9 ]", "", name.lower()).split())
        if key in seen:
            raise ValueError(f"{where}: printed twice")
        seen.add(key)
        places[name] = sum(counts[k] for k, party in columns.items() if party is not None)
        for column, count in counts.items():
            added[column] += count
    if totals is None:
        raise ValueError(f"{source}: no TOTALS row")
    if totals != added:
        raise ValueError(
            f"{source}: the rows add up to {list(added.values())}, TOTALS says {list(totals.values())}"
        )
    return places, totals


def contest(rows: Sequence[Row], *, source: str = "NH") -> Contest:
    """The contest of one sheet, after all checks."""
    at, day, seat, columns = _headings(rows, source)
    places, totals = _table(rows[at + 1 :], columns, source)
    if seat[1] is None:
        if {name.lower() for name in places} != COUNTIES:
            raise ValueError(f"{source}: the rows are not the ten counties: {', '.join(places)}")
    elif len(places) != PLACES[seat[1]]:
        raise ValueError(f"{source}: {len(places)} places in District {seat[1]}, expected {PLACES[seat[1]]}")
    if empty := [name for name, votes in places.items() if not votes and not _UNINCORPORATED.search(name)]:
        raise ValueError(f"{source}: no votes in {', '.join(empty)}")
    return Contest(day, seat, [(party, totals[k]) for k, party in columns.items() if party is not None])


def _contests(paths: Sequence[Path]) -> list[Contest]:
    """The contest of every sheet that holds anything. The names of the sheets are not read."""
    from openpyxl import load_workbook
    from openpyxl.utils.exceptions import InvalidFileException

    found = []
    for path in paths:
        try:
            book = load_workbook(path, data_only=True)
        except (BadZipFile, InvalidFileException, KeyError) as exc:
            raise ValueError(f"{path.name}: not an .xlsx workbook") from exc
        sheets = {sheet.title: list(sheet.iter_rows(values_only=True)) for sheet in book.worksheets}
        filled = {title: rows for title, rows in sheets.items() if any(_text(c) for r in rows for c in r)}
        if not filled:
            raise ValueError(f"{path.name}: an empty workbook")
        found += [contest(rows, source=f"{path.name} [{title}]") for title, rows in filled.items()]
    return found


@register("NH")
def new_hampshire(paths: Sequence[Path]) -> pd.DataFrame:
    """One race row per U.S. House and Senate workbook of one election."""
    found = _contests(paths)
    if len(days := {c.day for c in found}) > 1:
        raise ValueError(f"NH: workbooks of several elections: {', '.join(map(str, sorted(days)))}")
    return pd.DataFrame(
        from_candidates(
            pd.DataFrame(c.votes, columns=["party", "votes"]),
            state_po="NH",
            office=c.seat[0],
            district_num=c.seat[1],
        )
        for c in found
    )


@register_printed_facts("NH")
def new_hampshire_printed_facts(paths: Sequence[Path]) -> dict[str, object]:
    """The election year. A workbook prints no word about its status, so there is no label."""
    return {"election_years": {c.day.year for c in _contests(paths)}}
