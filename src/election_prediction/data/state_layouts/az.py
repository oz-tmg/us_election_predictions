"""Arizona: the "All Results" workbook of 2026 and the State canvass PDF of 2024.

**2026**, ``All_Results_<id>.xlsx`` from the Secretary of State's results site, has four sheets.
``Summary Results`` has one row per contest and choice (``Office Name``, ``Contest ID``,
``Ballot Name``, ``Choice ID``, ``Party``, ``Total``); ``Precinct Results`` has the same rows
once per county (its ``Precinct`` column holds county names); the two ``... by Group`` sheets
split both by how the ballot was cast. A contest block starts with a ``Ballots Cast`` row and
ends with ``Over Votes`` and ``Under Votes``. Between them come the candidates, registered
write-in candidates (named, with a party) and two write-in tally lines, ``Unassigned Write-in``
and ``Unofficial Write-in``.

Only named candidates are counted. The two write-in tally lines are write-ins credited to no
registered candidate: counties use one line or the other for the same thing, and a contest with
no registered write-in candidate still carries them. They are left out, as over and under votes
are. The signed State canvass of 2026 does the same: it has the same candidates with the same
votes in every county, write-in candidates included, and no line for these other write-ins.

The summary row is what is read; the county sheet has to add up to it, row for row, for
every U.S. House and Senate contest. Within a county, the candidates, write-in lines, over
votes and under votes have to equal ``Ballots Cast`` wherever the county reports that
figure (some counties leave it at zero). The workbook prints no election name, date or
status word.

**2024**, the signed State canvass, is a scan with a text layer made by character recognition.
Each candidate has one line: the party in brackets, the name, ``•`` for the winner, the votes in
each county of the contest and the total. The text layer lost the dashes of the counties outside
the contest, some spaces, and every figure that is a lone ``1``. The total printed on the line is
what is read, and a line is accepted only if

* a space beside a comma is the only thing mended inside a figure;
* its county figures add up to the total, with 1 counted for each figure it has fewer than the
  fullest line of its contest: one lost figure of another size would make the sum wrong;
* its party code is one the document uses, and every line of a contest is understood.

Each contest needs one winner mark, on the candidate with the most votes, and the document has to
hold the Senate contest, with 15 counties, and all nine House districts. The text cannot show a
candidate whose whole line was lost, which counties the lost figures belong to, or a lost total
where the figure of the last county happens to fit the sum. This reader serves the test against
certified 2024 returns. The signed canvass of 2026 is a scan without a text layer and is not
read here.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from pathlib import Path

import pandas as pd

from ..state_extraction import from_candidates, register, register_historical

SUMMARY_SHEET, COUNTY_SHEET = "Summary Results", "Precinct Results"
_SUMMARY_HEADER = ("Office Name", "Contest ID", "Ballot Name", "Choice ID", "Party", "Total")
_COUNTY_HEADER = ("Precinct", *_SUMMARY_HEADER)
_HOUSE = re.compile(r"^U\.S\. Representative in Congress - District No\. (\d{1,2})$")
_SENATE = re.compile(r"^(U\.S\.|United States) Senator$")
_FEDERAL = re.compile(r"\b(U\.S\.|United States|Congress)", re.IGNORECASE)
_BALLOTS, _OVER, _UNDER = "Ballots Cast", "Over Votes", "Under Votes"
_WRITE_IN_LINES = ("Unassigned Write-in", "Unofficial Write-in")
_NOT_CANDIDATES = {_BALLOTS, _OVER, _UNDER, *_WRITE_IN_LINES}

COUNTIES, HOUSE_SEATS = 15, 9
_CANVASS_ELECTION = "2024 General Election - Nov 05, 2024"
_CANVASS_PARTIES = {"REP", "DEM", "GRN", "LBT", "IND", "NON", "UAT"}
#: A name on two lines leaves its second line, "(Write-In)", after the figures.
_CANVASS_LINE = re.compile(
    r"^\((?P<party>[^()]+)\) (?P<name>\D+?) ?(?P<winner>[•*]?) (?P<figures>\d[\d, ]*)(?: \(Write-In\))?$"
)
_CANVASS_END = re.compile(r"^[•*] ?Winner$")
_FIGURE = re.compile(r"^\d{1,3}(?:,\d{3})*$")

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


def _canvass_line(line: str, where: str) -> tuple[str, bool, list[int]]:
    """Party code, winner mark and figures (the last one is the total) of a candidate's line."""
    found = _CANVASS_LINE.match(line)
    if not found:
        raise ValueError(f"{where}: not a candidate's line: {line!r}")
    if found["party"] not in _CANVASS_PARTIES:
        raise ValueError(f"{where}: unknown party code {found['party']!r}")
    figures = re.sub(r" ?, ?", ",", found["figures"]).split()
    if bad := [f for f in figures if not _FIGURE.match(f)]:
        raise ValueError(f"{where}: {bad} in {line!r} are not vote figures")
    return found["party"], bool(found["winner"]), [int(f.replace(",", "")) for f in figures]


def _canvass_race(seat: Seat, lines: Sequence[str], where: str) -> dict[str, object]:
    read = [_canvass_line(line, where) for line in lines]
    counties = max((len(figures) for _, _, figures in read), default=0) - 1
    if counties < 1 or (seat[1] is None and counties != COUNTIES):
        raise ValueError(f"{where}: {counties} county figures on the fullest line")
    for line, (_, _, (*parts, total)) in zip(lines, read, strict=True):
        lost = counties - len(parts)
        if sum(parts) + lost != total:
            raise ValueError(
                f"{where}: {len(parts)} county figures add up to {sum(parts)}, the total is {total} "
                f"and {lost} figures are missing: {line!r}"
            )
    votes = [figures[-1] for _, _, figures in read]
    if [won for _, won, _ in read] != [v == max(votes) for v in votes] or votes.count(max(votes)) != 1:
        raise ValueError(f"{where}: the winner mark is not on the one candidate with the most votes")
    candidates = pd.DataFrame({"party": [party for party, _, _ in read], "votes": votes})
    return from_candidates(candidates, state_po="AZ", office=seat[0], district_num=seat[1])


def canvass_2024_rows(pages: Sequence[str], *, source: str = "AZ canvass") -> list[dict[str, object]]:
    """One race row per U.S. House and Senate contest, from the text of the canvass's pages."""
    contests: dict[Seat, list[str]] = {}
    for number, page in enumerate(pages, start=1):
        lines = [" ".join(line.split()) for line in page.splitlines()]
        seat: Seat | None = None
        for line in filter(None, lines):
            if _HOUSE.match(line) or _SENATE.match(line):
                seat = _seat(line, source)
                if seat is None or seat in contests:
                    raise ValueError(f"{source} page {number}: a second contest {line!r}")
                if _CANVASS_ELECTION not in lines:
                    raise ValueError(f"{source} page {number}: not headed {_CANVASS_ELECTION!r}")
                contests[seat] = []
            elif _CANVASS_END.match(line):
                seat = None
            elif seat is not None:
                contests[seat].append(line)
    expected: set[Seat] = {("us_senate", None), *(("us_house", d) for d in range(1, HOUSE_SEATS + 1))}
    if set(contests) != expected:
        found = sorted(f"{office} {district or ''}".strip() for office, district in contests)
        raise ValueError(
            f"{source}: expected the Senate and House districts 1 to {HOUSE_SEATS}, found {found}"
        )
    return [
        _canvass_race(seat, lines, f"{source} {seat[0]} {seat[1] or ''}".rstrip())
        for seat, lines in contests.items()
    ]


@register_historical("AZ")
def arizona_2024(paths: Sequence[Path]) -> pd.DataFrame:
    """The signed State canvass of the 2024 general election (PDF, text layer)."""
    from pypdf import PdfReader

    rows: list[dict[str, object]] = []
    for path in paths:
        pages = [page.extract_text() or "" for page in PdfReader(path).pages]
        rows.extend(canvass_2024_rows(pages, source=path.name))
    return pd.DataFrame(rows)
