"""Maine: Secretary of State tabulation workbooks, one ``.xlsx`` per contest.

A workbook holds one sheet for one contest. The election and the contest are printed only
in the sheet's page header, the text at the top of every printed page: ``11/3/2026 General
Election`` and under it ``United States Senator`` or ``Representative to Congress District
1``. No cell holds either, and nothing in the workbook says official or unofficial.

The 2024 workbooks hold the same table under other wording, and both are read: ``11/5/24``
(a year of two digits), ``U.S. Senator`` and ``Rep to Congress - District 1``,
``MUNICIPALITY`` in capitals (the label headings are on row 1 in both workbooks), a colon
after a county total (``CUM Total:``) and ``CD1 TOTALS`` as a district's last row. The
checks are the same for both years.

Row 1 holds, from the left, the headings of the label columns (``CTY`` and
``Municipality``, with ``DIST`` before them in a district workbook), one candidate name
per column, then ``Others`` (not in every workbook), ``BLANK`` and ``TBC``, the total
ballots cast. Row 2 gives each candidate's place of residence and is not used: it is only
checked not to hold a party word, which would mean the two rows are the other way round.
Row 3 gives each candidate's party as a word. The U.S. Senate workbook leaves the label
headings out of row 1 and prints them (``COUNTY``, ``Municipality``) on row 4. Then comes
one row per municipality under its three-letter county code, a ``<code> Total`` row
closing each county, one ``STATE UOCAVA`` row, and last ``Statewide Total`` or
``DISTRICT <n> Total``.

The last row is what is read: each candidate's votes by the party on row 3, and ``Others``
as other votes. ``BLANK`` is not a vote and ``TBC`` is a count of ballots. Everything above
the last row has to lead to it: in every row the candidates, ``Others`` and ``BLANK`` add
up to ``TBC``; the municipalities of a county add up to its total row; the county totals
and ``STATE UOCAVA`` add up to the last row. A workbook cut down to some counties would add up
as well, so the counties are checked too: all sixteen, or every one of the district. Read
together, a municipality has to show the same ballots cast in the Senate workbook and in its
district's workbook. The two are matched by county and name whatever the capitals (the 2024
District 1 workbook prints ``BALDWIN``, the Senate one ``Baldwin``); a name the two spell
differently is not compared, and two workbooks without a single name in common are refused.

Maine elects its members of Congress by ranked-choice voting, and these workbooks count
first choices only. Read alone, a workbook gives the result only when one candidate has more
than half of all ballots cast, blank ones included. Otherwise it is refused: the state
settles the contest by a ranked-choice tabulation, and the first-choice leader is not
necessarily elected. Blank ballots are in the measure because a ballot with no first choice
can carry a later choice that the tabulation counts: in 2024 the District 2 leader had less
than half of the ballots cast.

When the contest's ranked-choice Summary Report (a PDF or a csv, read by ``me_rcv``) is
supplied as well, the row is recorded as Alaska's are: the votes are the workbook's first
choices and the winner is the candidate the report's last round elects, under the party the
workbook prints (``rcv_first_choice``, resolved). No count of the report goes into the row.
A report without its workbook is refused, and so is one that elects a candidate who is
neither a Democrat nor a Republican (how a two-party first-choice share is scored beside
such a winner is not decided).

The two have to be of one count: the same election day, the same candidates, the same number
of ballots, and nobody with fewer votes in the report's first round than first choices. The
report's first round is not the workbook's first choices. In 2026 both count 341,526 ballots,
but the workbook has 6,093 of them blank and the report only 4,395 without a counted choice
(no ranking, an overvote or skipped rankings). The 1,698 between them are 1,118 more
write-in votes (the workbook has a column for the declared write-in candidate only, the
report one row for every write-in vote) and 291 and 289 more votes for the two others. The
files do not say why; it is what a tabulation does that takes a ballot whose first ranking
is empty for its next one. So the report may hold more votes for anyone, never fewer.

The District 2 workbook of 2026 is a corrected count: it has 8 ballots more than the Senate
workbook in Lewiston, 6 more in Belfast (it notes a correction in both) and 2 more in
Ellsworth. So the ballots cast per municipality have to be equal between the Senate
workbook and that of a contest decided on first choices. Where a ranked-choice report is
supplied they may differ by the project's reconciliation margin (0.1% or 10), in each
municipality and in all together.

The certified history holds District 2's last-round votes for 2022 and 2024, not its first
choices, so a row read here is not comparable with those two rows vote by vote.

**District 2 in 2026.** The workbook of the contest that went to the ranked-choice tabulation
has three sheets, ``County``, ``Town`` and ``Final``. Only ``Final`` has the page header, and only
it has headings over its label columns; it is the one that is read. It lists every voting
place, not every municipality, and the place stands in a column without a heading to the right
of ``Municipality``. It has a column for the declared write-in candidate and no ``Others``, and
it ends with ``Total``, which does not name the district, and a ``%`` row, the shares of ``TBC``.
The other two sheets list the same rows in another order, without county totals and with a
column of notes. All three have to name the same candidates and parties and hold the same
rows and totals, to the vote. A sheet by voting place in any other workbook, ``Final`` on its
own among them, is refused: there would be nothing to compare it with.

Workbooks of other offices (Governor, the Legislature, a referendum) are passed over.
"""

from __future__ import annotations

import re
import zipfile
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from ..state_extraction import from_candidates, party_bucket, register, register_printed_facts
from .me_rcv import WRITE_IN, RankedChoiceSummary, is_pdf, read_csv_summary, read_summary

_ELECTION = re.compile(r"^(?:(\d{1,2}/\d{1,2}/)(\d{4}|\d{2})|([A-Z][a-z]+ \d{1,2}, )(\d{4})) (.+ Election)$")
_HOUSE = re.compile(
    r"^(?:Rep(?:resentative|\.)? to Congress,? District|Rep\.? to Congress - District) ([12])$",
    re.IGNORECASE,
)
_SENATE = re.compile(r"^(?:United States|U\.S\.|US) Senator$", re.IGNORECASE)
#: Wording that marks a contest line as federal even when it is not one of the two above: such
#: a line is refused, never passed over as another office.
_FEDERAL = re.compile(r"\bU\.? ?S\b|\bCD ?\d|(?i:United States|\bCong|(?<!State )\bSenator\b)")
_COUNTY_TOTAL = re.compile(r"^([A-Z]{3}) Totals?:?$", re.IGNORECASE)
_DISTRICT_TOTAL = re.compile(r"^(?:District |CD)(\d) Totals?$", re.IGNORECASE)
_STATE_TOTAL = re.compile(r"^Statewide Totals?$", re.IGNORECASE)
_COUNTY_CODE = re.compile(r"^[A-Z]{3}$")
_UOCAVA = "STATE UOCAVA"
_MAJOR_PARTY_WORD = re.compile(r"^(dem|rep)", re.IGNORECASE)
#: The counties a contest's workbook has to hold: all of them statewide, and those of each House
#: district (Kennebec is in both). No row says that one is left out.
_DISTRICT_1 = frozenset({"CUM", "KEN", "KNO", "LIN", "SAG", "YOR"})
_DISTRICT_2 = frozenset({"AND", "ARO", "FRA", "HAN", "KEN", "OXF", "PEN", "PIS", "SOM", "WAL", "WAS"})
_COUNTIES = {None: _DISTRICT_1 | _DISTRICT_2, 1: _DISTRICT_1, 2: _DISTRICT_2}
#: The sheets of a workbook that lists the voting places; the last one is read.
_THREE_SHEETS = ["County", "Town", "Final"]
#: How such a workbook marks a write-in candidate's name.
_DECLARED_WRITE_IN = re.compile(r"^.+ \(Declared Write-In\)$")
_MUNICIPALITY = ("Municipality", "MUNICIPALITY")
_LABEL_HEADINGS = (["CTY"], ["COUNTY"], ["DIST", "CTY"], ["DIST", "COUNTY"])
#: Most a workbook may unpack to. The state's workbooks unpack to about 0.2 MB.
MAX_BYTES = 20_000_000

Seat = tuple[str, int | None]
#: One sheet as the reader takes it: the page header's text and the rows of cell values.
Sheet = tuple[str, Sequence[Sequence[object]]]


@dataclass(frozen=True)
class Tally:
    """A contest's last row, after everything above it was found to add up to it."""

    #: Name, party and votes; ``Others``, without a name, last where the sheet has it.
    candidates: list[dict[str, object]]
    leader_votes: int  # the top named candidate's first choices
    ballots: int  # the last row's TBC: every ballot cast, blank ones included
    municipal_ballots: dict[tuple[str, str], int]  # (county code, municipality) -> TBC


def _text(cell: object) -> str:
    return " ".join(str(cell if cell is not None else "").split())


def page_header(text: str, *, source: str = "") -> tuple[str, int, str]:
    """A sheet's page header: (election date, its year, contest name).

    The date is as printed, with a year of two digits (``11/5/24``) written out. The header
    has to be the election line and the contest line and nothing else, and the election a
    general election: a primary's or a special election's workbook is refused.
    """
    lines = [line for line in (_text(raw) for raw in text.splitlines()) if line]
    if len(lines) != 2 or not (election := _ELECTION.match(lines[0])):
        raise ValueError(
            f"{source}: the page header is not an election line (11/3/2026 General Election) "
            "over a contest line; not a Maine tabulation workbook"
        )
    if election.group(5) != "General Election":
        raise ValueError(f"{source}: the page header says {election.group(5)!r}, not General Election")
    day, year = election.group(1) or election.group(3), election.group(2) or election.group(4)
    if len(year) == 2:
        year = f"20{year}"
    return f"{day}{year}", int(year), lines[1]


def _seat(contest: str, where: str) -> Seat | None:
    if house := _HOUSE.match(contest):
        return ("us_house", int(house.group(1)))
    if _SENATE.match(contest):
        return ("us_senate", None)
    if _FEDERAL.search(contest):
        raise ValueError(f"{where}: unrecognised federal contest {contest!r}")
    return None


def _count(cell: object, where: str) -> int:
    if isinstance(cell, bool) or not isinstance(cell, int) or cell < 0:
        raise ValueError(f"{where}: count {cell!r} is not a whole number")
    return cell


def _columns(rows: Sequence[Sequence[object]], where: str) -> tuple[int, int, int, int, int]:
    """Where the table is: the columns of ``Municipality``, of the first and the last candidate and
    of ``TBC``, and the first data row.

    Candidates run from the column after ``Municipality`` to the one before ``Others`` (or
    before ``BLANK``). The label headings sit on row 1 or, in the Senate workbook, on row 4. A
    column without a heading right after ``Municipality`` on row 1 holds the voting places.
    """
    if len(rows) < 4:
        raise ValueError(f"{where}: fewer than four rows")
    first = [_text(c) for c in rows[0]]
    while first and not first[-1]:
        first.pop()
    if first.count("TBC") != 1 or first[-1] != "TBC" or first[-2:-1] != ["BLANK"]:
        raise ValueError(f"{where}: row 1 does not end with BLANK and TBC")
    tbc = len(first) - 1
    last_candidate = tbc - (3 if first[-3:-2] == ["Others"] else 2)
    found = [(r, k) for r in (0, 3) for k, c in enumerate(rows[r]) if _text(c) in _MUNICIPALITY]
    if len(found) != 1:
        raise ValueError(f"{where}: no single Municipality heading on row 1 or row 4")
    heading_row, muni = found[0]
    headings = [_text(c) for c in rows[heading_row]]
    if headings[:muni] not in _LABEL_HEADINGS:
        raise ValueError(f"{where}: the columns before Municipality are {headings[:muni]}, not (DIST,) CTY")
    if heading_row and (any(first[: muni + 1]) or any(headings[muni + 1 :])):
        raise ValueError(f"{where}: rows 1 and 4 do not split into candidate headings and label headings")
    first_candidate = muni + (2 if not heading_row and not first[muni + 1] else 1)
    if first_candidate > last_candidate:
        raise ValueError(f"{where}: no candidate column between Municipality and BLANK")
    return muni, first_candidate, last_candidate, tbc, max(3, heading_row + 1)


def _candidates(
    rows: Sequence[Sequence[object]], first_candidate: int, last_candidate: int, where: str
) -> list[tuple[str, str]]:
    """Every candidate column's name (row 1) and party (row 3).

    Row 2 is looked at only to refuse a sheet that prints the parties there: row 3 would
    then hold something else, and every candidate would be counted as other.
    """
    names = [_text(c) for c in rows[0][first_candidate : last_candidate + 1]]
    if not all(names) or len(set(names)) != len(names):
        raise ValueError(f"{where}: a candidate column has no name, or two share one")
    if any(party_bucket(c) != "OTHER" for c in rows[1]):
        raise ValueError(f"{where}: row 2 holds a party word; the parties are expected on row 3")
    cells = list(rows[2])
    held = cells[first_candidate : last_candidate + 1]
    if len(held) != len(names) or not all(isinstance(c, str) and c.strip() for c in held):
        raise ValueError(f"{where}: row 3 does not give every candidate a party")
    if any(_text(c) for k, c in enumerate(cells) if not first_candidate <= k <= last_candidate):
        raise ValueError(f"{where}: row 3 has text outside the candidate columns")
    parties = [_text(c) for c in held]
    for party in parties:
        if party_bucket(party) == "OTHER" and _MAJOR_PARTY_WORD.match(party):
            raise ValueError(f"{where}: party {party!r} looks like a major party but is not read as one")
    return list(zip(names, parties, strict=True))


def _check_counties(counties: set[str], district: int | None, where: str) -> None:
    wanted = _COUNTIES[district]
    if counties != wanted:
        raise ValueError(
            f"{where}: the workbook holds {len(counties & wanted)} of the contest's {len(wanted)} counties "
            f"(missing {sorted(wanted - counties)}, not the contest's {sorted(counties - wanted)})"
        )


def _check_shares(shares: Sequence[object], final: Sequence[int], where: str) -> None:
    """The ``%`` row under the last row: every column's share of all ballots cast."""
    printed = list(shares)
    if printed[0] is not None or any(c is not None for c in printed[len(final) :]):
        raise ValueError(f"{where}: something stands outside the shares")
    for share, votes in zip(printed[1 : len(final)], final[:-1], strict=True):
        if not isinstance(share, float | int) or abs(share * final[-1] - votes) > 0.01:
            raise ValueError(f"{where}: {share!r} is not the share of {votes} in {final[-1]} ballots")


def tabulation(rows: Sequence[Sequence[object]], *, district: int | None, source: str = "") -> Tally:
    """One contest's sheet rows, checked from the municipalities up to the last row.

    ``district`` is the House district the page header names, ``None`` for a statewide
    contest: the last row has to be that district's total, or the statewide one.
    """
    muni, first_candidate, last_candidate, tbc, start = _columns(rows, source)
    by_place = first_candidate == muni + 2  # one row per voting place, not per municipality
    named = _candidates(rows, first_candidate, last_candidate, source)
    block: list[tuple[str, str, str, list[int]]] = []  # rows since the last county total
    counties: dict[str, list[int]] = {}
    municipal_ballots: dict[tuple[str, str], int] = {}
    uocava: list[int] | None = None
    final: list[int] | None = None
    shares: list[object] = []  # the row under the last one, in a sheet by voting place
    for number, raw in enumerate(rows[start:], start + 1):
        if not any(_text(c) for c in raw):
            continue
        row = list(raw) + [None] * (tbc + 1 - len(raw))
        label, code = _text(row[muni]), _text(row[muni - 1])
        where = f"{source} row {number} ({label})".strip()
        if final is not None:
            if by_place and label == "%" and not shares and not any(_text(c) for c in row[:muni]):
                shares = row[muni + 1 :]
                _check_shares(shares, final, where)
                continue
            raise ValueError(f"{where}: a row follows the final total")
        if any(_text(c) for c in row[tbc + 1 :]):
            raise ValueError(f"{where}: there is something to the right of TBC")
        if not label:
            raise ValueError(f"{where}: figures without a municipality")
        in_district = _text(row[0]) if muni == 2 else ""
        if district is not None and in_district and in_district != str(district):
            raise ValueError(f"{where}: DIST is {in_district}, the page header says district {district}")
        place = row[muni + 1] if by_place else None
        counts = [_count(c, where) for c in row[first_candidate : tbc + 1]]
        if sum(counts[:-1]) != counts[-1]:
            raise ValueError(
                f"{where}: candidates, Others and BLANK add up to {sum(counts[:-1])}, TBC is {counts[-1]}"
            )
        county = _COUNTY_TOTAL.match(label)
        printed = _DISTRICT_TOTAL.match(label)
        last = label == "Total" if by_place else bool(printed or _STATE_TOTAL.match(label))
        if place is not None and (county or last or label.upper() == _UOCAVA):
            raise ValueError(f"{where}: a total names the voting place {place!r}")
        if county:
            name = county.group(1).upper()
            codes = {c for c, _, _, _ in block}
            if code not in ("", name) or name in counties or not {name} <= codes <= {name, ""}:
                raise ValueError(
                    f"{where}: the rows above it are not one county's municipalities under that code"
                )
            added = [sum(column) for column in zip(*(c for _, _, _, c in block), strict=True)]
            if added != counts:
                raise ValueError(f"{where}: its municipalities add up to {added}, the row says {counts}")
            # Whatever the capitals, as the workbooks are compared. Two rows of one voting place are
            # real (a township that votes in two towns) unless they are the same to the vote.
            printed_rows: set[tuple[object, ...]] = set()
            for _, municipality, voting_place, municipal_counts in block:
                key = (municipality.casefold(), voting_place, *(municipal_counts if by_place else ()))
                if key in printed_rows:
                    raise ValueError(f"{where}: {municipality!r} is printed twice")
                printed_rows.add(key)
                ballots = municipal_ballots.get((name, municipality), 0) + municipal_counts[-1]
                municipal_ballots[(name, municipality)] = ballots
            counties[name] = counts
            block = []
        elif label.upper() == _UOCAVA:
            if block or uocava is not None or code:
                raise ValueError(f"{where}: STATE UOCAVA is repeated or inside a county's rows")
            uocava = counts
        elif last:
            if not by_place and (int(printed.group(1)) if printed else None) != district:
                raise ValueError(f"{where}: the final total is not the one of the page header's contest")
            if block or not counties or code:
                raise ValueError(f"{where}: municipalities above the final total have no county total")
            parts = [*counties.values(), uocava or [0] * len(counts)]
            added = [sum(column) for column in zip(*parts, strict=True)]
            if added != counts:
                raise ValueError(
                    f"{where}: county totals and STATE UOCAVA add up to {added}, the row says {counts}"
                )
            _check_counties(set(counties), district, where)
            if uocava is None:
                raise ValueError(f"{where}: no STATE UOCAVA row; a part of the contest is not read")
            final = counts
        elif "total" in label.lower():
            raise ValueError(f"{where}: unrecognised total row")
        else:
            if code and not _COUNTY_CODE.match(code):
                raise ValueError(f"{where}: county code {code!r} is not three capital letters")
            if uocava is not None:
                raise ValueError(f"{where}: a municipality follows STATE UOCAVA")
            if by_place and not (isinstance(place, str) and place.strip()):
                raise ValueError(f"{where}: no voting place in the column without a heading, but {place!r}")
            block.append((code, label, _text(place), counts))
    if final is None:
        raise ValueError(f"{source}: no Statewide Total or DISTRICT Total row")
    candidates: list[dict[str, object]] = [
        {"name": name, "party": party, "votes": votes}
        for (name, party), votes in zip(named, final[: len(named)], strict=True)
    ]
    if len(final) == len(named) + 3:
        candidates.append({"name": "", "party": "Others", "votes": final[-3]})
    return Tally(candidates, max(final[: len(named)]), final[-1], municipal_ballots)


def _margin(count: int) -> float:
    """How far two counts of the same ballots may lie apart: the project's reconciliation rule."""
    return max(10.0, count * 0.001)


def _compare_ballots(house: Tally, senate: Tally, where: str, *, tabulated: bool) -> None:
    """The same ballots cast in every municipality a House and the Senate workbook both name.

    ``tabulated``: the House contest went to the ranked-choice tabulation, whose workbook holds
    corrections the Senate workbook does not, so the two may lie ``_margin`` apart.
    """
    statewide = {
        (county, name.casefold()): ballots for (county, name), ballots in senate.municipal_ballots.items()
    }
    compared = apart = in_both = 0
    for (county, name), ballots in sorted(house.municipal_ballots.items()):
        in_senate = statewide.get((county, name.casefold()))
        if in_senate is None:
            continue
        compared += 1
        apart += abs(ballots - in_senate)
        in_both += in_senate
        if abs(ballots - in_senate) > (_margin(in_senate) if tabulated else 0):
            raise ValueError(
                f"{where}: {name} ({county}) has {ballots} ballots cast here and {in_senate} in the "
                "Senate workbook"
            )
    if not compared:
        raise ValueError(
            f"{where}: none of its municipalities is named in the Senate workbook, so the ballots cast "
            "cannot be compared"
        )
    if apart > _margin(in_both):
        raise ValueError(
            f"{where}: its municipalities differ from the Senate workbook by {apart} ballots cast together"
        )


def final_round_winner(tally: Tally, report: RankedChoiceSummary, where: str) -> str:
    """The party, DEMOCRAT or REPUBLICAN, of the candidate the ranked-choice report elects.

    The report prints no party, so the elected candidate takes the one the workbook prints
    under the same name (whatever the capitals), after the two are found to be of one count.
    """
    named = [c for c in tally.candidates if c["name"]]
    # The report has one row for every write-in vote, the workbook a column for a declared candidate.
    first = {
        (WRITE_IN if _DECLARED_WRITE_IN.match(str(c["name"])) else str(c["name"])).casefold(): c
        for c in named
    }
    first_round = {name.casefold(): votes for name, votes in report.rounds[0].votes.items()}
    if not len(first) == len(named) == len(report.rounds[0].votes) or first.keys() != first_round.keys():
        raise ValueError(f"{where}: the ranked-choice report's candidates are not the workbook's")
    if report.ballots != tally.ballots:
        raise ValueError(
            f"{where}: the ranked-choice report counts {report.ballots} ballots, the workbook "
            f"{tally.ballots}; the two are not of the same count"
        )
    for name, candidate in first.items():
        choices = int(str(candidate["votes"]))
        if choices > first_round[name]:
            raise ValueError(
                f"{where}: {candidate['name']} has {first_round[name]} votes in the ranked-choice report's "
                f"first round and {choices} first choices in the workbook; the two are not of the same count"
            )
        if choices * 2 > tally.ballots and name != report.elected.casefold():
            raise ValueError(
                f"{where}: {candidate['name']} has more than half of the ballots cast as first choices, "
                f"but the ranked-choice report elects {report.elected}"
            )
    printed = str(first[report.elected.casefold()]["party"])
    winner = party_bucket(printed)
    if winner == "OTHER":
        raise ValueError(
            f"{where}: the candidate the ranked-choice report elects is listed by the workbook as "
            f"{printed}, neither a Democrat nor a Republican; a two-party first-choice share beside "
            "such a winner needs the operator's decision, so no row is written"
        )
    return winner


def maine_rows(
    sheets: Sequence[Sheet], *, reports: Sequence[RankedChoiceSummary] = (), source: str = ""
) -> list[dict[str, object]]:
    """Every sheet's (page header text, rows): one race row per U.S. Senate / House contest.

    The votes are first choices in every row. ``reports`` are the ranked-choice Summary
    Reports of contests among the sheets; each supplies its contest's winner and nothing else.
    """
    elections: set[str] = set()
    tabulated: dict[Seat, RankedChoiceSummary] = {}
    for report in reports:
        elections.add(report.election_date)
        where = f"{source} {report.contest}".strip()
        seat = _seat(report.contest, where)
        if seat is None:
            raise ValueError(f"{where}: the ranked-choice report is not of a U.S. Senate or House contest")
        if seat in tabulated:
            raise ValueError(f"{where}: the contest's ranked-choice report is supplied twice")
        tabulated[seat] = report
    tallies: dict[Seat, tuple[str, Tally]] = {}
    for header, rows in sheets:
        election, _, contest = page_header(header, source=source)
        elections.add(election)
        where = f"{source} {contest}".strip()
        seat = _seat(contest, where)
        if seat is None:
            continue
        if seat in tallies:
            raise ValueError(f"{where}: the contest is supplied twice")
        tallies[seat] = (where, tabulation(rows, district=seat[1], source=where))
    if len(elections) > 1:
        raise ValueError(f"{source}: workbooks of more than one election ({sorted(elections)})")
    if alone := [report.contest for seat, report in tabulated.items() if seat not in tallies]:
        raise ValueError(
            f"{source}: the ranked-choice report of {', '.join(alone)} is supplied without the contest's "
            "first-choice workbook, which holds the votes that are recorded and the parties"
        )
    if not tallies:
        raise ValueError(f"{source}: no U.S. Senate or House tabulation")

    senate = tallies.get(("us_senate", None))
    races = []
    for seat, (where, tally) in tallies.items():
        if senate is not None and seat[0] == "us_house":
            _compare_ballots(tally, senate[1], where, tabulated=seat in tabulated)
        frame = pd.DataFrame(tally.candidates)[["party", "votes"]]
        race = from_candidates(frame, state_po="ME", office=seat[0], district_num=seat[1])
        if seat in tabulated:
            winner = final_round_winner(tally, tabulated[seat], where)
            race.update(winner_party=winner, election_round="rcv_first_choice", outcome_resolved=True)
        elif tally.leader_votes * 2 > tally.ballots:
            race.update(election_round="general", outcome_resolved=True)
        else:
            raise ValueError(
                f"{where}: the first-choice leader has {tally.leader_votes} of {tally.ballots} ballots "
                "cast, not more than half; the contest is decided by the ranked-choice tabulation, whose "
                "Summary Report has to be supplied with this workbook"
            )
        races.append(race)
    return races


def _names_places(rows: Sequence[Sequence[object]]) -> bool:
    """Whether row 1 has the column without a heading that ``_columns`` takes for the voting places."""
    first = [_text(c) for c in rows[0]] if rows else []
    return any(name in _MUNICIPALITY and first[k + 1 : k + 2] == [""] for k, name in enumerate(first))


def _one_listing(sheets: Sequence[Sheet], source: str) -> Sheet:
    """The sheet ``Final`` of a workbook by voting place, once ``County`` and ``Town`` agree with it.

    ``County`` and ``Town`` have headings over the candidate columns only (names on row 1, parties on
    row 3, ``VOTES1`` and so on, on row 4). In front of these stand the contest and the label columns of
    ``Final``; the ballots cast and a column of notes come after ``BLANK``. A row without
    labels holds the totals, and the one under it their shares, as at the end of ``Final``.
    """
    header, final = sheets[-1]
    _, _, contest = page_header(header, source=source)
    muni, first, _, tbc, start = _columns(final, f"{source} Final")
    if first != 4:
        raise ValueError(f"{source}: the sheet Final has no column of voting places")
    heads = [[_text(c) for c in row[first:tbc]] for row in (final[0], final[2])]
    heads.append([f"VOTES{n + 1}" for n in range(tbc - first)])
    listed = Counter(tuple(row[: tbc + 1]) for row in final[start:] if row[0] is not None)
    totals = [tuple(row[first : tbc + 1]) for row in final[start:] if _text(row[muni]) in ("Total", "%")]
    for title, (own_header, rows) in zip(_THREE_SHEETS, sheets[:-1], strict=False):
        where = f"{source} {title}"
        cells = [[_text(c) for c in rows[n]] for n in (0, 2, 3) if n < len(rows)]
        lead, after = [""] * (first + 1), len(rows[0]) - tbc - 1 if rows else 0
        if own_header or cells != [[*lead, *head, *[""] * after] for head in heads]:
            raise ValueError(f"{where}: the candidates and parties are not laid out as those of Final")
        rest: Counter[tuple[object, ...]] = Counter()
        bottom = []
        for number, row in enumerate(rows[4:], 5):
            label, dist = _text(row[0]), row[1]
            if any(_text(c) if n else isinstance(c, int | float) for n, c in enumerate(row[tbc + 2 :])):
                raise ValueError(f"{where} row {number}: figures to the right of the ballots cast")
            if not any(_text(c) for c in row[: first + 1]):
                bottom += [tuple(row[first + 1 : tbc + 2])] if any(_text(c) for c in row) else []
            elif contest.casefold() in (f"{label} District {dist}".casefold(), label.casefold()):
                rest[tuple(row[1 : tbc + 2])] += 1
            else:
                raise ValueError(f"{where} row {number}: {label!r} is not the contest of the page header")
        if rest != listed or bottom != totals:
            raise ValueError(
                f"{where}: {(rest - listed).total()} of its rows are not in Final, "
                f"{(listed - rest).total()} of Final's not here, or the totals differ"
            )
    return header, final


def _sheets(path: Path) -> list[Sheet]:
    """Every worksheet of a workbook: its page header (left, centre and right parts) and rows. Of a
    workbook by voting place, the sheet ``Final``.

    The workbook is loaded whole, so one that would unpack to more than ``MAX_BYTES`` is
    refused before it is opened. A file that is not a workbook, or a damaged one, is refused
    by name whatever the library makes of it; a path that cannot be opened is left to raise.
    """
    from openpyxl import load_workbook

    try:
        with zipfile.ZipFile(path) as archive:
            unpacked = sum(member.file_size for member in archive.infolist())
    except zipfile.BadZipFile as exc:
        raise ValueError(f"{path.name}: not a readable .xlsx workbook ({exc})") from exc
    if unpacked > MAX_BYTES:
        raise ValueError(f"{path.name}: unpacks to {unpacked} bytes, more than {MAX_BYTES}")
    try:
        book = load_workbook(path, data_only=True)  # not read-only: that mode leaves the page header out
    except OSError:
        raise
    except Exception as exc:
        raise ValueError(f"{path.name}: not a readable .xlsx workbook ({type(exc).__name__}: {exc})") from exc
    try:
        sheets: list[Sheet] = []
        for sheet in book.worksheets:
            header = sheet.oddHeader
            parts = [part.text for part in (header.left, header.center, header.right) if part.text]
            sheets.append(("\n".join(parts), list(sheet.iter_rows(values_only=True))))
        titles = [sheet.title for sheet in book.worksheets]
        if titles == _THREE_SHEETS:
            return [_one_listing(sheets, path.name)]
        if any(_names_places(rows) for _, rows in sheets):
            raise ValueError(
                f"{path.name}: a sheet by voting place is read only from a workbook of the sheets "
                f"{', '.join(_THREE_SHEETS)}, which are compared; this one has {', '.join(titles)}"
            )
        return sheets
    finally:
        book.close()


def _supplied(paths: Sequence[Path]) -> tuple[list[tuple[str, Sheet]], list[RankedChoiceSummary]]:
    """The files told apart by their content: workbook sheets, each with its file name, and reports."""
    sheets: list[tuple[str, Sheet]] = []
    reports: list[RankedChoiceSummary] = []
    for path in paths:
        if path.suffix.lower() == ".csv":
            reports.append(read_csv_summary(path))
        elif is_pdf(path):
            reports.append(read_summary(path))
        else:
            sheets.extend((path.name, sheet) for sheet in _sheets(path))
    return sheets, reports


@register("ME")
def maine(paths: Sequence[Path]) -> pd.DataFrame:
    """The contest workbooks of one general election and, for a contest decided by the
    ranked-choice tabulation, its Summary Report; other offices' workbooks are passed over."""
    named_sheets, reports = _supplied(paths)
    for name, (header, _) in named_sheets:
        page_header(header, source=name)  # a workbook outside the layout is refused by name
    sheets = [sheet for _, sheet in named_sheets]
    return pd.DataFrame(maine_rows(sheets, reports=reports, source=" + ".join(path.name for path in paths)))


@register_printed_facts("ME")
def maine_printed_facts(paths: Sequence[Path]) -> dict[str, object]:
    """The election year in every sheet's page header and every ranked-choice report's heading.

    Neither prints a status word, so there is no label.
    """
    sheets, reports = _supplied(paths)
    years = {page_header(header, source=name)[1] for name, (header, _) in sheets}
    years |= {report.election_year for report in reports}
    return {"election_years": years} if years else {}
