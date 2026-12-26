"""Ohio: Secretary of State "Official Canvass" workbook (statewide races, summary level).

The file is published on the Secretary of State's data portal under Past Election Results
(``statewide-races-summary.xlsx`` for 2026, ``statewide-race-summary.xlsx`` for 2024; both
years have one layout). The ``U.S. Congress`` sheet has one column per candidate and one
row per county. Row 1 holds the election and, over the first candidate of each contest, the
contest's title; row 2 the column headings; row 3 ``Total``; row 4 ``Percentage``; then the
88 counties. The ``Master`` sheet repeats every contest beside all others.

A candidate's heading ends in a party letter in brackets, in ``(WI)*`` for a write-in, or in
nothing for a candidate printed without a party. The last two are counted as other votes.

A results row is given only if all of this holds, so that a lost column, county or contest
cannot pass without an error:

* both sheets name the same November general election and call it the official canvass;
* the 88 counties are there once each and add up to the ``Total`` row, column by column;
* each contest's percentages are the candidates' shares of that contest, to the last vote;
* no county has more votes in a contest than ballots counted;
* the Master sheet has the same contests, candidates and county figures;
* the contests are one for the U.S. Senate, then the 15 U.S. House districts in order;
* each contest has one ``(D)`` and one ``(R)`` candidate.

The last two hold in both files. A year without a Senate contest (2032 is the next) or a seat
one party leaves open is refused too, until such a file has been read. Two candidates of one
contest whose headings are exchanged in both sheets alike cannot be found from the file.

A Senate contest for an unexpired term is accepted, because the 2026 seat on file is one; two
Senate contests in one workbook are refused. A House contest for an unexpired term is refused.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from datetime import date, datetime
from pathlib import Path

import pandas as pd

from ..state_extraction import from_candidates, register, register_printed_facts

CONGRESS_SHEET, MASTER_SHEET = "U.S. Congress", "Master"
COUNTIES, HOUSE_DISTRICTS = 88, 15
_HEADINGS = (
    "County Name",
    "Region Name",
    "Media Market",
    "Registered Voters",
    "Ballots Counted",
    "Official Voter Turnout",
)
_BALLOTS, _FIRST = _HEADINGS.index("Ballots Counted"), len(_HEADINGS)
_ELECTION = re.compile(r"^([A-Z][a-z]+ \d{1,2}, \d{4}) General(?: Election)? Official Canvass(?!\w)")
_HOUSE = re.compile(r"^Representative to Congress - District (\d{2})$")
_SENATE = re.compile(r"^U\.S\. Senator(?: Unexpired Term Ending \d{2}/\d{2}/\d{4})?$")
#: Ohio's own senate, whose title also says "Senator" and may name an unexpired term.
_STATE_SENATE = re.compile(r"^State Senator - District \d{2}(?: Unexpired Term Ending \d{2}/\d{2}/\d{4})?$")
_FEDERAL = re.compile(r"Congress|U\.\s*S\.|United States|Senator", re.IGNORECASE)
_CANDIDATE = re.compile(r"^(?P<name>[^()]+?)(?: \((?P<party>D|R|L|G)\)| \((?P<write_in>WI)\)\*)?$")

Row = Sequence[object]
Seat = tuple[str, int | None]
#: The contests of a workbook, in the order both files print them.
_SEATS: list[Seat] = [("us_senate", None), *(("us_house", n) for n in range(1, HOUSE_DISTRICTS + 1))]
#: heading of a candidate -> (votes of the Total row, printed percentage, votes by county)
Contest = dict[str, tuple[int, float, dict[str, int]]]


def _text(cell: object) -> str:
    return " ".join(str(cell if cell is not None else "").split())


def _count(cell: object, where: str) -> int:
    if isinstance(cell, bool) or not isinstance(cell, int) or cell < 0:
        raise ValueError(f"{where}: {cell!r} is not a whole number of votes")
    return cell


def _is_general_election_day(day: date) -> bool:
    """The Tuesday after the first Monday of November."""
    return day.month == 11 and day.weekday() == 1 and 2 <= day.day <= 8


def ohio_election(rows: Sequence[Row], *, where: str) -> date:
    """The election date a sheet prints; refuses anything but an official November canvass."""
    heading = _text(rows[0][0]) if rows and rows[0] else ""
    match = _ELECTION.match(heading)
    if not match:
        raise ValueError(
            f"{where}: heading {heading[:80]!r} is not an official canvass of a general election"
        )
    day = datetime.strptime(match.group(1), "%B %d, %Y").date()
    if not _is_general_election_day(day):
        raise ValueError(f"{where}: {match.group(1)} is not a November general election day")
    return day


def _seat(title: str, where: str) -> Seat | None:
    if house := _HOUSE.match(title):
        return ("us_house", int(house.group(1)))
    if _SENATE.match(title):
        return ("us_senate", None)
    if _FEDERAL.search(title) and not _STATE_SENATE.match(title):
        raise ValueError(f"{where}: unrecognised federal contest {title!r}")
    return None


def _contests(rows: Sequence[Row], *, where: str) -> dict[Seat, Contest]:
    """The U.S. House and Senate contests of one sheet, checked against what it prints."""
    if len(rows) < 5 or tuple(_text(c) for c in rows[1][:_FIRST]) != _HEADINGS:
        raise ValueError(f"{where}: row 2 is not headed {list(_HEADINGS)}")
    if [_text(row[0]) for row in rows[2:4]] != ["Total", "Percentage"]:
        raise ValueError(f"{where}: rows 3 and 4 are not Total and Percentage")
    counties = [row for row in rows[4:] if any(c not in (None, "") for c in row)]
    names = [_text(row[0]) for row in counties]
    if len(names) != COUNTIES or len(set(names)) != COUNTIES or "" in names:
        raise ValueError(f"{where}: {len(set(names) - {''})} counties, expected {COUNTIES}")
    ballots = {n: _count(row[_BALLOTS], f"{where} / {n}") for n, row in zip(names, counties, strict=True)}
    if sum(ballots.values()) != rows[2][_BALLOTS]:
        raise ValueError(f"{where}: ballots counted do not add up to the Total row")

    width = max(len(row) for row in rows)
    if any(len(row) != width for row in rows):
        raise ValueError(f"{where}: rows of different length")
    found: dict[Seat, Contest] = {}
    seat: Seat | None = None
    for column in range(_FIRST, width):
        title, heading = _text(rows[0][column]), _text(rows[1][column])
        if title:
            seat = _seat(title, where)
            if seat in found:
                raise ValueError(f"{where}: two contests for {title!r}")
            if seat is not None:
                found[seat] = {}
        elif column == _FIRST:
            raise ValueError(f"{where}: the first candidate column has no contest title")
        if not heading:
            raise ValueError(f"{where}: column {column + 1} has no heading")
        if seat is None:
            continue
        at = f"{where} / {seat[0]} {seat[1] or ''} / {heading}".replace("  ", " ")
        if heading in found[seat]:
            raise ValueError(f"{at}: candidate printed twice")
        votes = {n: _count(row[column], f"{at} / {n}") for n, row in zip(names, counties, strict=True)}
        total, share = _count(rows[2][column], at), rows[3][column]
        if sum(votes.values()) != total:
            raise ValueError(f"{at}: counties add up to {sum(votes.values())}, Total row says {total}")
        if isinstance(share, bool) or not isinstance(share, int | float):
            raise ValueError(f"{at}: no percentage")
        found[seat][heading] = (total, float(share), votes)

    for seat, contest in found.items():
        at = f"{where} / {seat[0]} {seat[1] or ''}".rstrip()
        cast = sum(total for total, _, _ in contest.values())
        if not cast:
            raise ValueError(f"{at}: no votes")
        # The file prints shares in full, so one vote more or less in a statewide contest shows.
        if any(not abs(total / cast - share) < 1e-9 for total, share, _ in contest.values()):
            raise ValueError(
                f"{at}: percentages are not the candidates' shares; "
                "a column may be missing or a count changed"
            )
        for name in names:
            if sum(votes[name] for _, _, votes in contest.values()) > ballots[name]:
                raise ValueError(f"{at} / {name}: more votes than ballots counted")
    return found


def ohio_rows(congress: Sequence[Row], master: Sequence[Row], *, source: str = "") -> list[dict[str, object]]:
    """One race row per U.S. House and Senate contest from the rows of the two sheets."""
    where = {s: f"{source} {s}".strip() for s in (CONGRESS_SHEET, MASTER_SHEET)}
    if ohio_election(congress, where=where[CONGRESS_SHEET]) != ohio_election(
        master, where=where[MASTER_SHEET]
    ):
        raise ValueError(f"{source}: the two sheets name different elections")
    contests = _contests(congress, where=where[CONGRESS_SHEET])
    if _contests(master, where=where[MASTER_SHEET]) != contests:
        raise ValueError(f"{source}: the {MASTER_SHEET} sheet does not repeat the {CONGRESS_SHEET} sheet")
    if list(contests) != _SEATS:
        found = [number or office for office, number in contests]
        raise ValueError(
            f"{source}: contests {found}, expected a U.S. Senate contest and then "
            f"House districts 1 to {HOUSE_DISTRICTS} in order"
        )

    races = []
    for (office, number), contest in contests.items():
        candidates = []
        for heading, (total, _, _) in contest.items():
            if not (match := _CANDIDATE.match(heading)):
                raise ValueError(f"{source}: {heading!r} is not a candidate heading this reader knows")
            candidates.append({"party": match["party"] or match["write_in"] or "", "votes": total})
        parties = [candidate["party"] for candidate in candidates]
        if parties.count("D") != 1 or parties.count("R") != 1:
            raise ValueError(
                f"{source} {office} {number or ''}: {parties.count('D')} (D) and {parties.count('R')} (R) "
                "candidates, expected one of each"
            )
        races.append(
            from_candidates(pd.DataFrame(candidates), state_po="OH", office=office, district_num=number)
        )
    return races


def _sheets(path: Path) -> tuple[list[Row], list[Row]]:
    from openpyxl import load_workbook

    book = load_workbook(path, read_only=True, data_only=True)
    try:
        if missing := [s for s in (CONGRESS_SHEET, MASTER_SHEET) if s not in book.sheetnames]:
            raise ValueError(f"{path.name}: not a statewide canvass workbook (no sheet {missing})")
        congress = list(book[CONGRESS_SHEET].iter_rows(values_only=True))
        return congress, list(book[MASTER_SHEET].iter_rows(values_only=True))
    finally:
        book.close()


@register("OH")
def ohio(paths: Sequence[Path]) -> pd.DataFrame:
    """The statewide summary-level canvass workbook."""
    rows: list[dict[str, object]] = []
    for path in paths:
        congress, master = _sheets(path)
        rows.extend(ohio_rows(congress, master, source=path.name))
    return pd.DataFrame(rows)


@register_printed_facts("OH")
def ohio_printed_facts(paths: Sequence[Path]) -> dict[str, object]:
    """Every sheet heading names the election and says "Official Canvass"."""
    years = {
        ohio_election(sheet, where=f"{path.name} {name}").year
        for path in paths
        for name, sheet in zip((CONGRESS_SHEET, MASTER_SHEET), _sheets(path), strict=True)
    }
    return {"election_years": years, "label": "official"}
