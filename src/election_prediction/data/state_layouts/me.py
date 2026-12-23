"""Maine: Secretary of State tabulation workbooks, one ``.xlsx`` per contest.

A workbook holds one sheet for one contest. The election and the contest are printed only
in the sheet's page header, the text at the top of every printed page: ``11/3/2026 General
Election`` and under it ``United States Senator`` or ``Representative to Congress District
1``. No cell holds either, and nothing in the workbook says official or unofficial.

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
and ``STATE UOCAVA`` add up to the last row. Read together, a municipality has to show the
same ballots cast in the Senate workbook and in its district's workbook.

Maine elects its members of Congress by ranked-choice voting, and these workbooks count
first choices only. The reader takes the last row as the result only when one candidate
has more than half of all ballots cast, blank ones included. Otherwise the contest is
refused: the state may settle it by a ranked-choice tabulation, published as a separate
document that this reader does not read, and until then the first-choice leader is not a
winner and the final figures are not in the workbook. Blank ballots are in the measure
because a ballot with no first choice can carry a later choice that the tabulation counts:
in 2024 the District 2 leader had less than half of the ballots cast, and the certified
figures are those of the tabulation's last round, not the first choices.
Workbooks of other offices (Governor, the Legislature, a referendum) are passed over.
"""

from __future__ import annotations

import re
import zipfile
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from ..state_extraction import from_candidates, party_bucket, register, register_printed_facts

_ELECTION = re.compile(r"^((?:\d{1,2}/\d{1,2}/|[A-Z][a-z]+ \d{1,2}, )(\d{4})) (.+ Election)$")
_HOUSE = re.compile(r"^Rep(?:resentative|\.)? to Congress,? District ([12])$", re.IGNORECASE)
_SENATE = re.compile(r"^(?:United States|U\.S\.|US) Senator$", re.IGNORECASE)
#: Wording that marks a contest line as federal even when it is not one of the two above: such
#: a line is refused, never passed over as another office.
_FEDERAL = re.compile(r"\bU\.? ?S\b|\bCD ?\d|(?i:United States|\bCong|(?<!State )\bSenator\b)")
_COUNTY_TOTAL = re.compile(r"^([A-Z]{3}) Totals?$", re.IGNORECASE)
_DISTRICT_TOTAL = re.compile(r"^District (\d) Totals?$", re.IGNORECASE)
_STATE_TOTAL = re.compile(r"^Statewide Totals?$", re.IGNORECASE)
_COUNTY_CODE = re.compile(r"^[A-Z]{3}$")
_UOCAVA = "STATE UOCAVA"
_MAJOR_PARTY_WORD = re.compile(r"^(dem|rep)", re.IGNORECASE)
_LABEL_HEADINGS = (["CTY"], ["COUNTY"], ["DIST", "CTY"], ["DIST", "COUNTY"])
#: Most a workbook may unpack to. The state's workbooks unpack to about 0.2 MB.
MAX_BYTES = 20_000_000

Seat = tuple[str, int | None]
#: One sheet as the reader takes it: the page header's text and the rows of cell values.
Sheet = tuple[str, Sequence[Sequence[object]]]


@dataclass(frozen=True)
class Tally:
    """A contest's last row, after everything above it was found to add up to it."""

    candidates: list[dict[str, object]]  # party and votes; ``Others`` last where the sheet has it
    leader_votes: int  # the top named candidate's first choices
    ballots: int  # the last row's TBC: every ballot cast, blank ones included
    municipal_ballots: dict[tuple[str, str], int]  # (county code, municipality) -> TBC


def _text(cell: object) -> str:
    return " ".join(str(cell if cell is not None else "").split())


def page_header(text: str, *, source: str = "") -> tuple[str, int, str]:
    """A sheet's page header: (election date as printed, its year, contest name).

    The header has to be the election line and the contest line and nothing else, and the
    election a general election: a primary's or a special election's workbook is refused.
    """
    lines = [line for line in (_text(raw) for raw in text.splitlines()) if line]
    if len(lines) != 2 or not (election := _ELECTION.match(lines[0])):
        raise ValueError(
            f"{source}: the page header is not an election line (11/3/2026 General Election) "
            "over a contest line; not a Maine tabulation workbook"
        )
    if election.group(3) != "General Election":
        raise ValueError(f"{source}: the page header says {election.group(3)!r}, not General Election")
    return election.group(1), int(election.group(2)), lines[1]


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


def _columns(rows: Sequence[Sequence[object]], where: str) -> tuple[int, int, int, int]:
    """Where the table is: (Municipality column, last candidate column, TBC column, first data row).

    Candidates run from the column after ``Municipality`` to the one before ``Others`` (or
    before ``BLANK``). The label headings sit on row 1 or, in the Senate workbook, on row 4.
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
    found = [(r, k) for r in (0, 3) for k, c in enumerate(rows[r]) if _text(c) == "Municipality"]
    if len(found) != 1:
        raise ValueError(f"{where}: no single Municipality heading on row 1 or row 4")
    heading_row, muni = found[0]
    headings = [_text(c) for c in rows[heading_row]]
    if headings[:muni] not in _LABEL_HEADINGS:
        raise ValueError(f"{where}: the columns before Municipality are {headings[:muni]}, not (DIST,) CTY")
    if heading_row and (any(first[: muni + 1]) or any(headings[muni + 1 :])):
        raise ValueError(f"{where}: rows 1 and 4 do not split into candidate headings and label headings")
    if muni >= last_candidate:
        raise ValueError(f"{where}: no candidate column between Municipality and BLANK")
    return muni, last_candidate, tbc, max(3, heading_row + 1)


def _parties(rows: Sequence[Sequence[object]], muni: int, last_candidate: int, where: str) -> list[str]:
    """Row 3's party of every candidate column, after checking row 1 names each of them.

    Row 2 is looked at only to refuse a sheet that prints the parties there: row 3 would
    then hold something else, and every candidate would be counted as other.
    """
    names = [_text(c) for c in rows[0][muni + 1 : last_candidate + 1]]
    if not all(names) or len(set(names)) != len(names):
        raise ValueError(f"{where}: a candidate column has no name, or two share one")
    if any(party_bucket(c) != "OTHER" for c in rows[1]):
        raise ValueError(f"{where}: row 2 holds a party word; the parties are expected on row 3")
    cells = list(rows[2])
    held = cells[muni + 1 : last_candidate + 1]
    if len(held) != len(names) or not all(isinstance(c, str) and c.strip() for c in held):
        raise ValueError(f"{where}: row 3 does not give every candidate a party")
    if any(_text(c) for k, c in enumerate(cells) if not muni < k <= last_candidate):
        raise ValueError(f"{where}: row 3 has text outside the candidate columns")
    parties = [_text(c) for c in held]
    for party in parties:
        if party_bucket(party) == "OTHER" and _MAJOR_PARTY_WORD.match(party):
            raise ValueError(f"{where}: party {party!r} looks like a major party but is not read as one")
    return parties


def tabulation(rows: Sequence[Sequence[object]], *, district: int | None, source: str = "") -> Tally:
    """One contest's sheet rows, checked from the municipalities up to the last row.

    ``district`` is the House district the page header names, ``None`` for a statewide
    contest: the last row has to be that district's total, or the statewide one.
    """
    muni, last_candidate, tbc, start = _columns(rows, source)
    parties = _parties(rows, muni, last_candidate, source)
    block: list[tuple[str, str, list[int]]] = []  # municipalities since the last county total
    counties: dict[str, list[int]] = {}
    municipal_ballots: dict[tuple[str, str], int] = {}
    uocava: list[int] | None = None
    final: list[int] | None = None
    for number, raw in enumerate(rows[start:], start + 1):
        if not any(_text(c) for c in raw):
            continue
        row = list(raw) + [None] * (tbc + 1 - len(raw))
        label, code = _text(row[muni]), _text(row[muni - 1])
        where = f"{source} row {number} ({label})".strip()
        if final is not None:
            raise ValueError(f"{where}: a row follows the final total")
        if any(_text(c) for c in row[tbc + 1 :]):
            raise ValueError(f"{where}: there is something to the right of TBC")
        if not label:
            raise ValueError(f"{where}: figures without a municipality")
        in_district = _text(row[0]) if muni == 2 else ""
        if district is not None and in_district and in_district != str(district):
            raise ValueError(f"{where}: DIST is {in_district}, the page header says district {district}")
        counts = [_count(c, where) for c in row[muni + 1 : tbc + 1]]
        if sum(counts[:-1]) != counts[-1]:
            raise ValueError(
                f"{where}: candidates, Others and BLANK add up to {sum(counts[:-1])}, TBC is {counts[-1]}"
            )
        if county := _COUNTY_TOTAL.match(label):
            name = county.group(1).upper()
            codes = {c for c, _, _ in block}
            if code not in ("", name) or name in counties or not {name} <= codes <= {name, ""}:
                raise ValueError(
                    f"{where}: the rows above it are not one county's municipalities under that code"
                )
            added = [sum(column) for column in zip(*(c for _, _, c in block), strict=True)]
            if added != counts:
                raise ValueError(f"{where}: its municipalities add up to {added}, the row says {counts}")
            for _, municipality, municipal_counts in block:
                if (name, municipality) in municipal_ballots:
                    raise ValueError(f"{where}: {municipality!r} is printed twice")
                municipal_ballots[(name, municipality)] = municipal_counts[-1]
            counties[name] = counts
            block = []
        elif label.upper() == _UOCAVA:
            if block or uocava is not None or code:
                raise ValueError(f"{where}: STATE UOCAVA is repeated or inside a county's rows")
            uocava = counts
        elif _STATE_TOTAL.match(label) or _DISTRICT_TOTAL.match(label):
            printed = _DISTRICT_TOTAL.match(label)
            if (int(printed.group(1)) if printed else None) != district:
                raise ValueError(f"{where}: the final total is not the one of the page header's contest")
            if block or not counties or code:
                raise ValueError(f"{where}: municipalities above the final total have no county total")
            parts = [*counties.values(), uocava or [0] * len(counts)]
            added = [sum(column) for column in zip(*parts, strict=True)]
            if added != counts:
                raise ValueError(
                    f"{where}: county totals and STATE UOCAVA add up to {added}, the row says {counts}"
                )
            final = counts
        elif "total" in label.lower():
            raise ValueError(f"{where}: unrecognised total row")
        else:
            if code and not _COUNTY_CODE.match(code):
                raise ValueError(f"{where}: county code {code!r} is not three capital letters")
            if uocava is not None:
                raise ValueError(f"{where}: a municipality follows STATE UOCAVA")
            block.append((code, label, counts))
    if final is None:
        raise ValueError(f"{source}: no Statewide Total or DISTRICT Total row")
    candidates: list[dict[str, object]] = [
        {"party": party, "votes": votes} for party, votes in zip(parties, final[: len(parties)], strict=True)
    ]
    if len(final) == len(parties) + 3:
        candidates.append({"party": "Others", "votes": final[-3]})
    return Tally(candidates, max(final[: len(parties)]), final[-1], municipal_ballots)


def maine_rows(sheets: Sequence[Sheet], *, source: str = "") -> list[dict[str, object]]:
    """Every sheet's (page header text, rows): one race row per U.S. Senate / House contest."""
    elections: set[str] = set()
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
    if not tallies:
        raise ValueError(f"{source}: no U.S. Senate or House tabulation")

    senate = tallies.get(("us_senate", None))
    races = []
    for seat, (where, tally) in tallies.items():
        if senate is not None and seat[0] == "us_house":
            statewide = senate[1].municipal_ballots
            for place in sorted(set(tally.municipal_ballots) & set(statewide)):
                if tally.municipal_ballots[place] != statewide[place]:
                    raise ValueError(
                        f"{where}: {place[1]} ({place[0]}) has {tally.municipal_ballots[place]} ballots "
                        f"cast here and {statewide[place]} in the Senate workbook"
                    )
        if tally.leader_votes * 2 <= tally.ballots:
            raise ValueError(
                f"{where}: the first-choice leader has {tally.leader_votes} of {tally.ballots} ballots "
                "cast, not more than half; the contest is decided by the ranked-choice tabulation, a "
                "separate document this reader does not read"
            )
        race = from_candidates(
            pd.DataFrame(tally.candidates), state_po="ME", office=seat[0], district_num=seat[1]
        )
        race.update(election_round="general", outcome_resolved=True)
        races.append(race)
    return races


def _sheets(path: Path) -> list[Sheet]:
    """Every worksheet of a workbook: its page header (left, centre and right parts) and rows.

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
        return sheets
    finally:
        book.close()


@register("ME")
def maine(paths: Sequence[Path]) -> pd.DataFrame:
    """The contest workbooks of one general election; other offices' workbooks are passed over."""
    sheets: list[Sheet] = []
    for path in paths:
        for header, rows in _sheets(path):
            page_header(header, source=path.name)  # a workbook outside the layout is refused by name
            sheets.append((header, rows))
    return pd.DataFrame(maine_rows(sheets, source=" + ".join(path.name for path in paths)))


@register_printed_facts("ME")
def maine_printed_facts(paths: Sequence[Path]) -> dict[str, object]:
    """The election year in every sheet's page header. The workbooks print no status word."""
    years = {page_header(header, source=path.name)[1] for path in paths for header, _ in _sheets(path)}
    return {"election_years": years} if years else {}
