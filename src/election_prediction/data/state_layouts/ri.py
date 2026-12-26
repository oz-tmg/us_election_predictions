"""Rhode Island: Board of Elections "Summary Results Report" PDF, or its results application's files.

**The PDF** (``Gen24SummaryReport.pdf`` in 2024). Every page is headed ``Summary Results
Report ... OFFICIAL RESULTS``, ``General Election <year>`` and ``<date> ... State of Rhode
Island``, and ends with ``Election Summary - <when printed> Page <i> of <n>``. A city or
town publishes the same report for itself with its name after ``General Election <year>``;
that one is refused. After a page of statistics each contest is its name, ``Vote For <n>``, a
heading (``TOTAL``, ``VOTE %`` and the three ways of voting, in an order that differs
between 2024 and 2026), one line per candidate, ``Write-In Totals``, ``Total Votes Cast``,
``Overvotes``, ``Undervotes``, ``Contest Totals`` and ``Precincts Reporting <n> of <m>``.
The party is a code in front of the name in 2024 (``DEM Name``) and in brackets behind it
in 2026 (``Name (DEM)``); a contest uses one form for all its candidates. ``VOTE %`` is a
share of ``Contest Totals``, over- and undervotes included, and is not used. The precinct
line stays below the full number in reports headed official, so it is not checked.

The plain text layer scrambles the columns, so the pages are read in pypdf's layout mode.
Every figure of a federal contest is checked: the three ways of voting add up to the line's
total, the candidates and write-ins to ``Total Votes Cast``, that and the over- and
undervotes to ``Contest Totals``, and the two House districts' ``Contest Totals`` to the
Senate's, since a ballot with the Senate contest has one of the two House contests too.

**The results application** (``electionresults.ri.gov``; the November 2024 election is not in
it) answers in the form Idaho's does, so its contest list is read by the Idaho reader's
function, with the federal offices put under the names that function knows.
Two files are needed: the contest list (``.../ballot-items``) holds the votes and prints no
date; the election record holds the date, the official or unofficial status and no votes.
They are tied together by the record's ``Federal`` contest group and by the time of
publication (``asOf``) both carry. The answers for a single contest
(``.../ballot-items/<id>``), which list the votes by city and town, may be given as well:
their rows, one of which is called ``Federal`` and is no city or town, must then add up to
the statewide votes candidate by candidate.

In both layouts the contests must be a whole state's: all 38 districts of the state senate
and all 75 of the state house are listed once, the House contests are districts 1 and 2, and
the Senate contest is there in every even year but those (2022, 2028, ...) in which neither
Senate seat is up. A federal contest under any other name, such as one for an unexpired
term, is refused.
"""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from datetime import date, datetime
from itertools import permutations
from pathlib import Path
from typing import Any

import pandas as pd

from ..state_extraction import from_candidates, party_bucket, register, register_printed_facts
from .id import _english, ballot_item_races

Seat = tuple[str, int | None]
Json = dict[str, Any]

_SENATE = "Senator in Congress"
_HOUSE = re.compile(r"Representative in Congress District ([12])")
_ASSEMBLY = re.compile(r"(Senator|Representative) in General Assembly District ([1-9][0-9]?)")
_ASSEMBLY_SEATS = sorted(
    [("Senator", n) for n in range(1, 39)] + [("Representative", n) for n in range(1, 76)]
)
#: Any other contest name with one of these words could be a federal contest and is refused.
_FEDERAL = re.compile(
    r"\bCongress|\b(Senat|Representative\b)|\b(United States|U\.? ?S\.?) House", re.IGNORECASE
)
#: The party codes the state's files print, compared without regard to capitals (the lists of
#: 2026 print both ``DEM`` and ``Dem``). A code that is not here is refused, not counted as other.
_CODES = frozenset({"DEM", "REP", "IND", "LIB", "SOC", "FAN"})
_SUFFIX = re.compile(r".+ \(([^()]+)\)")


def _seat(name: str) -> Seat | None:
    if name == _SENATE:
        return "us_senate", None
    if house := _HOUSE.fullmatch(name):
        return "us_house", int(house.group(1))
    return None


def _federal_contests(names: Sequence[str], year: int, where: str) -> dict[str, Seat]:
    """The federal contests among all the contest names of a file, which must be a whole state's."""
    federal: dict[str, Seat] = {}
    assembly = []
    for name in names:
        if seat := _seat(name):
            if name in federal:
                raise ValueError(f"{where}: {name!r} is listed twice")
            federal[name] = seat
        elif state_seat := _ASSEMBLY.fullmatch(name):
            assembly.append((state_seat.group(1), int(state_seat.group(2))))
        elif _FEDERAL.search(name):
            raise ValueError(f"{where}: unrecognised federal contest {name!r}")
    if sorted(assembly) != _ASSEMBLY_SEATS:
        raise ValueError(
            f"{where}: lists {len(set(assembly))} of the {len(_ASSEMBLY_SEATS)} General Assembly districts, "
            "or one of them twice; a statewide file lists each once"
        )
    expected: set[Seat] = {("us_house", 1), ("us_house", 2)}
    if year % 6:  # Senate classes 1 and 2: 2024, 2026, 2030, 2032, ... and neither in 2022, 2028, ...
        expected.add(("us_senate", None))
    if set(federal.values()) != expected:
        raise ValueError(f"{where}: federal contests {sorted(federal)} are not those of a {year} election")
    return federal


def _election_day(when: date, where: str) -> date:
    # The Tuesday after the first Monday of November in an even year.
    if when.year % 2 or when.month != 11 or not 2 <= when.day <= 8 or when.weekday() != 1:
        raise ValueError(f"{where}: {when.isoformat()} is not a November general election day")
    return when


# --------------------------------------------------------------------------- the report PDF

_TITLE = re.compile(r"Summary Results Report (OFFICIAL|UNOFFICIAL) RESULTS")
_ELECTION = re.compile(r"General Election (\d{4})(?: (.+))?")
_DAY = re.compile(r"([A-Z][a-z]+ \d{1,2}, \d{4}) State of Rhode Island")
_FOOTER = re.compile(r"Election Summary - (\S+ \S+) Page (\d+) of (\d+)")
_STATISTICS, _LAST_STATISTIC = "STATISTICS", "Voter Turnout - Total "
_VOTE_FOR = re.compile(r"Vote For \d+")
_PRECINCTS = re.compile(r"Precincts Reporting \d+ of \d+")
#: ``Election Day`` is printed over two lines, so its second word is a line of its own.
_WAYS = ("Election", "Early Voting", "Mail Ballots")
_HEADINGS = {" ".join(("TOTAL VOTE %", *order)): ("TOTAL", *order) for order in permutations(_WAYS)}
_COUNT = r"(\d{1,3}(?:,\d{3})*)"
_ROW = re.compile(rf"(.+?) {_COUNT} \d{{1,3}}\.\d\d% {_COUNT} {_COUNT} {_COUNT}")
_SUMMARY = ["Write-In Totals", "Total Votes Cast", "Overvotes", "Undervotes", "Contest Totals"]


def _printed(lines: Sequence[str]) -> list[str]:
    return [text for text in (" ".join(line.split()) for line in lines) if text]


def _heading(page: Sequence[str], where: str) -> tuple[date, str]:
    """The election date and the status word of a page's three heading lines."""
    title, election, day = (
        pattern.fullmatch(page[i]) if len(page) > i else None
        for i, pattern in enumerate((_TITLE, _ELECTION, _DAY))
    )
    if title is None or election is None or day is None:
        raise ValueError(f"{where}: not headed as Rhode Island's Summary Results Report")
    if election.group(2):
        raise ValueError(
            f"{where}: the heading names {election.group(2)!r}; this is the report of one city or town, "
            "not the statewide one"
        )
    try:
        when = datetime.strptime(day.group(1), "%B %d, %Y").date()
    except ValueError:
        raise ValueError(f"{where}: election date {day.group(1)!r} is not a date") from None
    if when.year != int(election.group(1)):
        raise ValueError(f"{where}: headed General Election {election.group(1)} and {day.group(1)}")
    return _election_day(when, where), title.group(1).lower()


def _blocks(pages: Sequence[Sequence[str]], source: str) -> tuple[date, list[tuple[str, str, list[str]]]]:
    """The election date and every contest as its name, its ``Vote For`` line and the lines below
    it. A contest may run on to the next page; headings and footers are taken out."""
    headings, printings = set(), set()
    blocks: list[tuple[str, str, list[str]]] = []
    name: list[str] = []
    rows: list[str] | None = None
    for number, lines in enumerate(pages, start=1):
        where = f"{source} page {number}"
        page = _printed(lines)
        headings.add(_heading(page, where))
        footer = _FOOTER.fullmatch(page[-1])
        if footer is None or (int(footer.group(2)), int(footer.group(3))) != (number, len(pages)):
            raise ValueError(f"{where}: the last line does not say Page {number} of {len(pages)}")
        printings.add(footer.group(1))
        for text in page[3:-1]:
            if _VOTE_FOR.fullmatch(text):
                if rows is not None or not name:
                    raise ValueError(f"{where}: {text!r} does not follow the name of a contest")
                rows = []
                blocks.append((" ".join(name), text, rows))
                name = []
            elif rows is None:
                name.append(text)
                if name[0] == _STATISTICS and text.startswith(_LAST_STATISTIC):
                    name = []
            elif _PRECINCTS.fullmatch(text):
                rows = None
            else:
                rows.append(text)
    if len(headings) != 1 or len(printings) != 1:
        raise ValueError(f"{source}: no pages, or pages of more than one report")
    if rows is not None or name:
        raise ValueError(f"{source}: the last contest has no 'Precincts Reporting' line")
    return headings.pop()[0], blocks


def _parties(labels: Sequence[str], where: str) -> list[str]:
    """Each candidate's party code: in brackets behind every name, or in front of every name."""
    behind = [m.group(1).upper() if (m := _SUFFIX.fullmatch(label)) else "" for label in labels]
    in_front = [label.split(" ", 1)[0].upper() if " " in label else "" for label in labels]
    for codes in (behind, in_front):
        if all(code in _CODES for code in codes):
            return codes
    raise ValueError(f"{where}: candidates without a known party code in the same place: {list(labels)}")


def _report_contest(vote_for: str, lines: Sequence[str], where: str) -> tuple[pd.DataFrame, dict[str, int]]:
    """One federal contest's candidates (``party``, ``votes``) and its ``Contest Totals`` by column."""
    if vote_for != "Vote For 1":
        raise ValueError(f"{where}: {vote_for!r}, expected 'Vote For 1'")
    if len(lines) < 2 or lines[0] not in _HEADINGS or lines[1] != "Day":
        raise ValueError(f"{where}: the columns are not TOTAL, VOTE % and the three ways of voting")
    columns = _HEADINGS[lines[0]]
    labels, figures = [], []
    for line in lines[2:]:
        row = _ROW.fullmatch(line)
        if row is None:
            raise ValueError(f"{where}: cannot read the line {line!r}")
        labels.append(row.group(1))
        figures.append([int(count.replace(",", "")) for count in row.groups()[1:]])
        if sum(figures[-1][1:]) != figures[-1][0]:
            raise ValueError(f"{where}: the ways of voting do not add up to the total for {row.group(1)!r}")
    candidates = labels[: -len(_SUMMARY)]
    if labels[-len(_SUMMARY) :] != _SUMMARY or not candidates or len(set(labels)) != len(labels):
        raise ValueError(f"{where}: expected candidates, each once, and then {', '.join(_SUMMARY)}")
    *votes, cast, over, under, contest = figures
    if [sum(column) for column in zip(*votes, strict=True)] != cast:
        raise ValueError(f"{where}: candidates and write-ins do not add up to Total Votes Cast")
    if [sum(column) for column in zip(cast, over, under, strict=True)] != contest:
        raise ValueError(f"{where}: votes cast, overvotes and undervotes do not add up to Contest Totals")
    if not cast[0]:
        raise ValueError(f"{where}: no votes")
    parties = [*_parties(candidates, where), "WRITE-IN"]
    table = pd.DataFrame({"party": parties, "votes": [row[0] for row in votes]})
    return table, dict(zip(columns, contest, strict=True))


def report_races(pages: Sequence[Sequence[str]], *, source: str = "") -> pd.DataFrame:
    """The report's pages (lines of text in layout mode), one race row per federal contest."""
    when, blocks = _blocks(pages, source)
    federal = _federal_contests([name for name, _, _ in blocks], when.year, source)
    races = []
    totals: dict[Seat, dict[str, int]] = {}
    for name, vote_for, lines in blocks:
        if name not in federal:
            continue
        office, district = federal[name]
        candidates, totals[office, district] = _report_contest(vote_for, lines, f"{source} {name!r}")
        races.append(from_candidates(candidates, state_po="RI", office=office, district_num=district))
    if senate := totals.get(("us_senate", None)):
        first, second = totals["us_house", 1], totals["us_house", 2]
        if senate != {column: first[column] + second[column] for column in first}:
            raise ValueError(f"{source}: the House districts' Contest Totals do not add up to the Senate's")
    return pd.DataFrame(races)


def _report_pages(path: Path, *, only_first: bool = False) -> list[list[str]]:
    from pypdf import PdfReader
    from pypdf.errors import PyPdfError

    try:
        pages = PdfReader(path).pages
        wanted = pages[:1] if only_first else pages
        return [(page.extract_text(extraction_mode="layout") or "").splitlines() for page in wanted]
    except PyPdfError as error:
        raise ValueError(f"{path.name}: not a readable PDF ({error})") from error


# --------------------------------------------------------------------------- the results application

_RECORD = "RI election record"
_RECORD_NAME = "Statewide General Election"
_FEDERAL_GROUP = "Federal"
_PRESIDENT = "Presidential Electors For:"
_VOTE_GROUPS = {"Election Day", "Early Voting", "Mail Ballots"}
#: The names under which the Idaho reader's function knows the federal offices.
_IDAHO = {"us_senate": "United States Senator", "us_house": "United States Representative District {}"}


def _application_files(paths: Sequence[Path]) -> tuple[Json | None, list[Json], list[Json]]:
    """The election record, the contest lists and the single contests among the files."""
    records: list[Json] = []
    lists: list[Json] = []
    details: list[Json] = []
    for path in paths:
        payload = json.loads(path.read_text(encoding="utf-8-sig"))
        if isinstance(payload, dict) and {"isOfficialResults", "electionDate"} <= set(payload):
            records.append(payload)
        elif isinstance(payload, dict) and isinstance(payload.get("data"), list):
            lists.append(payload)
        elif isinstance(payload, dict) and isinstance(payload.get("breakdownResults"), list):
            details.append(payload)
        else:
            raise ValueError(f"{path.name}: not a file of the results application that is read here")
    if len(records) > 1:
        raise ValueError(f"RI: {len(records)} election records, expected one")
    return records[0] if records else None, lists, details


def _record_day(record: Json) -> date:
    name = _english(record.get("name"), where=_RECORD)
    if name != _RECORD_NAME or record.get("isPrimary") is not False:
        raise ValueError(f"{_RECORD}: {name!r} is not the {_RECORD_NAME}")
    if record.get("isProduction") is not True:
        raise ValueError(f"{_RECORD}: not marked as production results")
    return _election_day(date.fromisoformat(str(record["electionDate"])), _RECORD)


def _options(options: object, total: object, where: str) -> dict[tuple[str, str], int]:
    """Votes by option (its id and name): the ways of voting add up to each option's votes and the
    options to ``total``, and the party in brackets behind a name is the one recorded for it."""
    if not isinstance(options, list) or not options:
        raise ValueError(f"{where}: no candidates")
    read: dict[tuple[str, str], int] = {}
    for option in options:
        name, votes = _english(option.get("name"), where=where), option.get("voteCount")
        groups = [
            (_english(g.get("groupName"), where=where), g.get("voteCount")) for g in option["groupResults"]
        ]
        if len(groups) != len(_VOTE_GROUPS) or {group for group, _ in groups} != _VOTE_GROUPS:
            raise ValueError(f"{where}: {name!r} does not have the three ways of voting")
        counts = [count for _, count in groups]
        if any(type(count) is not int or count < 0 for count in (votes, *counts)):
            raise ValueError(f"{where}: a vote count of {name!r} is not a whole number")
        if sum(counts) != votes:
            raise ValueError(f"{where}: the ways of voting do not add up to the total for {name!r}")
        party = option.get("party") or {}
        if option.get("isWriteIn"):
            # The write-in line has a party record with nothing in it but a colour.
            if name != "Write-in" or party.get("abbreviation") or party.get("name"):
                raise ValueError(f"{where}: {name!r} is not the write-in line it is marked as")
        else:
            code, printed = str(party.get("abbreviation")).upper(), _SUFFIX.fullmatch(name)
            if printed is None or printed.group(1).upper() != code or code not in _CODES:
                raise ValueError(f"{where}: {name!r} is recorded under party {code!r}")
            if party_bucket(_english(party.get("name"), where=where)) != party_bucket(code):
                raise ValueError(f"{where}: party {code!r} of {name!r} has another party's name")
        read[option["id"], name] = votes
    if len({key for key, _ in read}) != len(options) or len({name for _, name in read}) != len(options):
        raise ValueError(f"{where}: a candidate is listed twice")
    if sum(read.values()) != total:
        raise ValueError(f"{where}: the candidates do not add up to the contest's {total} votes")
    return read


def _check_contest(item: Json, record: Json, where: str) -> dict[tuple[str, str], int]:
    """A federal contest's votes by option, once it is complete and of the record's publication."""
    status = item.get("reportingStatus") or {}
    reported, units = status.get("reportingUnits"), status.get("totalUnits")
    if not units or reported != units:
        raise ValueError(f"{where}: {reported} of {units} units reporting")
    if not record.get("asOf") or status.get("asOf") != record["asOf"]:
        raise ValueError(f"{where}: published at another time than the election record; fetch both again")
    if _english(item.get("voteFor"), where=where) != "Vote for 1":
        raise ValueError(f"{where}: not a contest for one seat")
    votes = _options((item.get("summaryResults") or {}).get("ballotOptions"), item.get("voteTotal"), where)
    if not any(votes.values()):
        raise ValueError(f"{where}: no votes")
    return votes


def _check_towns(detail: Json, statewide: dict[tuple[str, str], int], units: int, where: str) -> None:
    """The contest's votes by city and town add up to the contest list's, candidate by candidate."""
    own = _options((detail.get("summaryResults") or {}).get("ballotOptions"), detail.get("voteTotal"), where)
    if own != statewide:
        raise ValueError(f"{where}: the file by city and town has other statewide votes")
    towns = detail["breakdownResults"]
    if not len(towns) == detail.get("breakdownResultCount") == units:
        raise ValueError(f"{where}: {len(towns)} rows by city and town, expected {units}")
    if len({_english(town["locality"].get("name"), where=where) for town in towns}) != units:
        raise ValueError(f"{where}: a city or town is listed twice")
    added = dict.fromkeys(statewide, 0)
    for town in towns:
        votes = _options(town.get("ballotOptions"), town.get("voteTotal"), f"{where} by city and town")
        if set(votes) != set(statewide):
            raise ValueError(f"{where}: a city or town lists other candidates than the state")
        for option, count in votes.items():
            added[option] += count
    if added != statewide:
        raise ValueError(f"{where}: the cities and towns do not add up to the statewide votes")


def application_races(
    contests: Json, record: Json, details: Sequence[Json] = (), *, source: str = ""
) -> pd.DataFrame:
    """The contest list with its election record, one race row per federal contest."""
    when = _record_day(record)
    names = [_english(item.get("name"), where=source) for item in contests["data"]]
    federal = _federal_contests(names, when.year, source)
    headings = {
        group.get("id"): _english(group.get("groupHeading"), where=_RECORD)
        for group in record.get("contestGroups") or []
    }
    renamed = []
    checked: dict[object, tuple[str, str, int, dict[tuple[str, str], int]]] = {}
    for name, item in zip(names, contests["data"], strict=True):
        in_group = headings.get(item.get("contestGroupId")) == _FEDERAL_GROUP
        if in_group != (name in federal or name == _PRESIDENT):
            raise ValueError(f"{source}: {name!r} and the election record's {_FEDERAL_GROUP} group disagree")
        if name in federal:
            where = f"{source} {name!r}"
            votes = _check_contest(item, record, where)
            checked[item["id"]] = (where, name, item["reportingStatus"]["totalUnits"], votes)
            office, district = federal[name]
            item = {**item, "name": [{"languageId": "en", "text": _IDAHO[office].format(district)}]}
        renamed.append(item)
    given = [detail.get("id") for detail in details]
    if len(set(given)) != len(given) or not set(given) <= set(checked):
        raise ValueError(f"{source}: a file by city and town is given twice or is not for a federal contest")
    for detail in details:
        where, name, units, votes = checked[detail["id"]]
        if (own := _english(detail.get("name"), where=where)) != name:
            raise ValueError(f"{where}: the file by city and town calls the contest {own!r}")
        _check_towns(detail, votes, units, where)
    return ballot_item_races({**contests, "data": renamed}, source=source).assign(state_po="RI")


# --------------------------------------------------------------------------- registration


def _is_report(paths: Sequence[Path]) -> bool:
    """Whether the files are the report; the other layout is the application's JSON files."""
    kinds = {path.suffix.lower() for path in paths}
    if kinds == {".pdf"} and len(paths) == 1:
        return True
    if kinds == {".json"}:
        return False
    raise ValueError(
        "RI: expected the one Summary Results Report PDF, or the results application's JSON files alone; got "
        + (", ".join(path.name for path in paths) or "no file")
    )


@register("RI")
def rhode_island(paths: Sequence[Path]) -> pd.DataFrame:
    """The statewide Summary Results Report PDF; or the results application's contest list with
    its election record beside it and, if at hand, the federal contests by city and town."""
    if _is_report(paths):
        return report_races(_report_pages(paths[0]), source=paths[0].name)
    record, lists, details = _application_files(paths)
    if record is None or len(lists) != 1:
        raise ValueError(
            f"RI: expected one contest list and the election record beside it, got {len(lists)} "
            f"contest lists and {'no' if record is None else 'one'} election record"
        )
    return application_races(lists[0], record, details, source="RI contest list")


@register_printed_facts("RI")
def rhode_island_printed_facts(paths: Sequence[Path]) -> dict[str, object]:
    """The report's heading, or the election record, prints the election date and whether the results
    are official. Only the report's first page is read: ``report_races`` refuses a file whose
    pages are not all headed alike. A contest list without its record prints neither."""
    if _is_report(paths):
        (first,) = _report_pages(paths[0], only_first=True)
        when, label = _heading(_printed(first), f"{paths[0].name} page 1")
        return {"election_years": {when.year}, "label": label}
    record, _, _ = _application_files(paths)
    if record is None:
        return {}
    official = record["isOfficialResults"]
    if not isinstance(official, bool):
        raise ValueError(f"{_RECORD}: does not say whether the results are official ({official!r})")
    return {
        "election_years": {_record_day(record).year},
        "label": "official" if official else "unofficial",
    }
