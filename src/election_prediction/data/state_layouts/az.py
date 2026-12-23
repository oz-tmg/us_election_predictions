"""Arizona: Secretary of State results-site "All Results" workbook (``All_Results_<id>.xlsx``).

Four sheets. ``Summary Results`` has one row per contest and choice (``Office Name``,
``Contest ID``, ``Ballot Name``, ``Choice ID``, ``Party``, ``Total``); ``Precinct Results``
has the same rows once per county (its ``Precinct`` column holds county names); the two
``... by Group`` sheets split both by how the ballot was cast. A contest block starts with
a ``Ballots Cast`` row and ends with ``Over Votes`` and ``Under Votes``. Between them come
the candidates, registered write-in candidates (named, with a party) and two write-in
tally lines, ``Unassigned Write-in`` and ``Unofficial Write-in``.

Only named candidates are counted. The two write-in tally lines are write-ins credited to
no registered candidate: counties use one line or the other for the same thing, and a
contest with no registered write-in candidate still carries them. They are left out, as
over and under votes are.

The summary row is what is read; the county sheet has to add up to it, row for row, for
every U.S. House and Senate contest. Within a county, the candidates, write-in lines, over
votes and under votes have to equal ``Ballots Cast`` wherever the county reports that
figure (some counties leave it at zero). The workbook prints no election name, date or
status word.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from pathlib import Path

import pandas as pd

from ..state_extraction import from_candidates, register

SUMMARY_SHEET, COUNTY_SHEET = "Summary Results", "Precinct Results"
_SUMMARY_HEADER = ("Office Name", "Contest ID", "Ballot Name", "Choice ID", "Party", "Total")
_COUNTY_HEADER = ("Precinct", *_SUMMARY_HEADER)
_HOUSE = re.compile(r"^U\.S\. Representative in Congress - District No\. (\d{1,2})$")
_SENATE = re.compile(r"^(U\.S\.|United States) Senator$")
_FEDERAL = re.compile(r"\b(U\.S\.|United States|Congress)", re.IGNORECASE)
_BALLOTS, _OVER, _UNDER = "Ballots Cast", "Over Votes", "Under Votes"
_WRITE_IN_LINES = ("Unassigned Write-in", "Unofficial Write-in")
_NOT_CANDIDATES = {_BALLOTS, _OVER, _UNDER, *_WRITE_IN_LINES}

Seat = tuple[str, int | None]
Choice = tuple[str, str]


def _text(cell: object) -> str:
    return " ".join(str(cell if cell is not None else "").split())


def _table(rows: Sequence[Sequence[object]], header: tuple[str, ...], where: str) -> list[list[object]]:
    if not rows or tuple(_text(c) for c in rows[0][: len(header)]) != header:
        raise ValueError(f"{where}: header is not {list(header)}")
    return [list(row[: len(header)]) for row in rows[1:] if any(c not in (None, "") for c in row)]


def _seat(office_name: str, where: str) -> Seat | None:
    if house := _HOUSE.match(office_name):
        return ("us_house", int(house.group(1)))
    if _SENATE.match(office_name):
        return ("us_senate", None)
    if _FEDERAL.search(office_name):
        raise ValueError(f"{where}: unrecognised federal office name {office_name!r}")
    return None


def _votes(cell: object, where: str) -> int:
    if isinstance(cell, bool) or not isinstance(cell, int) or cell < 0:
        raise ValueError(f"{where}: total {cell!r} is not a whole number")
    return cell


def arizona_rows(
    summary: Sequence[Sequence[object]], counties: Sequence[Sequence[object]], *, source: str = ""
) -> list[dict[str, object]]:
    """The two sheets' rows (header first), one race row per U.S. House / Senate contest."""
    contests: dict[Seat, dict[Choice, dict[str, object]]] = {}
    contest_ids: dict[Seat, str] = {}
    for office_name, contest_id, name, choice_id, party, total in _table(
        summary, _SUMMARY_HEADER, f"{source} {SUMMARY_SHEET}".strip()
    ):
        where = f"{source} {_text(office_name)}".strip()
        seat = _seat(_text(office_name), where)
        if seat is None:
            continue
        if contest_ids.setdefault(seat, _text(contest_id)) != _text(contest_id):
            raise ValueError(f"{where}: the seat appears under two contest ids")
        choice = (_text(name), _text(choice_id))
        choices = contests.setdefault(seat, {})
        if not choice[0] or choice in choices:
            raise ValueError(f"{where}: missing or repeated ballot name {choice[0]!r}")
        choices[choice] = {"party": _text(party), "votes": _votes(total, where)}
    if not contests:
        raise ValueError(f"{source}: no U.S. House or Senate contests")
    if len(set(contest_ids.values())) != len(contest_ids):
        raise ValueError(f"{source}: two seats share a contest id")

    by_county: dict[tuple[Seat, str], dict[Choice, int]] = {}
    for county, office_name, contest_id, name, choice_id, _party, total in _table(
        counties, _COUNTY_HEADER, f"{source} {COUNTY_SHEET}".strip()
    ):
        where = f"{source} {_text(office_name)} / {_text(county)}".strip()
        seat = _seat(_text(office_name), where)
        if seat is None:
            continue
        if contest_ids.get(seat) != _text(contest_id):
            raise ValueError(f"{where}: contest is not in the summary sheet under the same id")
        choice = (_text(name), _text(choice_id))
        rows = by_county.setdefault((seat, _text(county)), {})
        if not _text(county) or choice in rows:
            raise ValueError(f"{where}: missing county or repeated ballot name {choice[0]!r}")
        rows[choice] = _votes(total, where)

    races = []
    for seat, choices in contests.items():
        where = f"{source} {contest_ids[seat]}".strip()
        names = [name for name, _ in choices]
        if any(names.count(line) != 1 for line in (_BALLOTS, _OVER, _UNDER)):
            raise ValueError(f"{where}: needs one Ballots Cast, Over Votes and Under Votes row")
        county_rows = [rows for (s, _), rows in by_county.items() if s == seat]
        if not county_rows:
            raise ValueError(f"{where}: no county rows")
        for choice, row in choices.items():
            added = sum(rows.get(choice, 0) for rows in county_rows)
            if added != row["votes"]:
                raise ValueError(
                    f"{where}: counties add up to {added} for {choice[0]!r}, summary says {row['votes']}"
                )
        for (s, county), rows in by_county.items():
            if s != seat:
                continue
            if unknown := [c[0] for c in rows if c not in choices]:
                raise ValueError(f"{where} / {county}: rows not in the summary sheet: {unknown}")
            ballots = sum(v for (name, _), v in rows.items() if name == _BALLOTS)
            accounted = sum(v for (name, _), v in rows.items() if name != _BALLOTS)
            if ballots and accounted != ballots:
                raise ValueError(
                    f"{where} / {county}: votes, over votes and under votes add up to {accounted}, "
                    f"ballots cast is {ballots}"
                )
        candidates = [row for (name, _), row in choices.items() if name not in _NOT_CANDIDATES]
        if not candidates:
            raise ValueError(f"{where}: no candidates")
        if any(not row["party"] for row in candidates):
            raise ValueError(f"{where}: a candidate has no party")
        races.append(
            from_candidates(
                pd.DataFrame(candidates)[["party", "votes"]],
                state_po="AZ",
                office=seat[0],
                district_num=seat[1],
            )
        )
    return races


@register("AZ")
def arizona(paths: Sequence[Path]) -> pd.DataFrame:
    """The All Results workbook."""
    from openpyxl import load_workbook

    rows: list[dict[str, object]] = []
    for path in paths:
        book = load_workbook(path, read_only=True, data_only=True)
        try:
            if missing := [s for s in (SUMMARY_SHEET, COUNTY_SHEET) if s not in book.sheetnames]:
                raise ValueError(f"{path.name}: not an All Results workbook (no sheet {missing})")
            summary = list(book[SUMMARY_SHEET].iter_rows(values_only=True))
            counties = list(book[COUNTY_SHEET].iter_rows(values_only=True))
            rows.extend(arizona_rows(summary, counties, source=path.name))
        finally:
            book.close()
    return pd.DataFrame(rows)
