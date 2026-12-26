"""Michigan: the Department of State's statewide results by county (tab-separated text).

The election results pages of the Michigan Voter Information Center offer the file as
``<year>STATE_GENERAL_MI_CENR_BY_COUNTY.txt``; 2024 and 2026 have one layout. Line 1 is headed
``TOTAL VOTER TURNOUT`` but holds the sum of every vote in the file, line 2 the column
headings, then one row per candidate and county, and the last line the number of rows and the
status, ``RESULTS: OFFICIAL``. No contest has a total of its own.

A results row is given only if all of this holds:

* the votes of all rows, in every contest of the file, add up to the figure of line 1, and the
  rows are as many as the last line says;
* every row is of one November general election;
* a federal contest is known by its office code, district code and title together; any other
  title that names Congress or the United States is refused, save that of the electors of
  President, a contest that is passed over;
* the U.S. House contests are the 13 districts, each with as many counties as in both files, a
  U.S. Senate contest has all 83 counties, and no county of a federal contest is without votes;
* each candidate of a federal contest has exactly one row in each county of the contest, always
  under one name and party;
* each contest has one Democratic and one Republican candidate, whose place in the party order
  agrees with the party's name.

The last one holds in both files. A seat one party leaves open is refused until such a file has
been read. A file without a U.S. Senate contest is read, because some years have none: only the
list of the year's seats shows that one is missing. The file cannot show a changed vote or an
absent minor candidate if line 1 and the last line were made to match, votes moved from one row
to another, or two candidates, or two districts of as many counties, exchanged throughout. The
columns for a recount and for the elected candidate are blank in both files and are not read.

The page also offers a file of voters by county (``..._TURNOUT.txt``). It is not read: for 2026
it lists far more voters than votes in Clare and St. Joseph, while the votes there changed from
2024 as in the counties around them.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Sequence
from datetime import date
from pathlib import Path

import pandas as pd

from ..state_extraction import from_candidates, party_bucket, register, register_printed_facts

COUNTIES = 83
#: How many counties each U.S. House district, 1 to 13, lies in: the same in the files of 2024
#: and 2026. New district lines need new numbers.
_HOUSE_COUNTIES = (36, 20, 3, 6, 10, 4, 7, 5, 7, 2, 1, 2, 1)
_HEADINGS = (
    "ElectionDate",
    "OfficeCode(text)",
    "DistrictCode(Text)",
    "StatusCode",
    "CountyCode",
    "CountyName",
    "OfficeDescription",
    "PartyOrder",
    "PartyDescription",
    "CandidateID",
    "CandidateLastName",
    "CandidateFirstName",
    "CandidateMiddleName",
    "CandidateFormerName",
    "CandidateVotes",
    "WriteIn(W)/Uncommitted(Z)",
    "Recount(*)",
    "Nomindated(N)/Elected(E)",
)
_TOTAL = re.compile(r"^TOTAL VOTER TURNOUT: (\d{1,3}(?:,\d{3})*)$")
_END = re.compile(r"^RECORDS: (\d+)\tRESULTS: (OFFICIAL|UNOFFICIAL)$")
_SENATE = re.compile(r"^UNITED STATES SENATOR 6 YEAR TERM \(1\) POSITION$")
_HOUSE = re.compile(
    r"^(\d{1,2})(?:ST|ND|RD|TH) DISTRICT REPRESENTATIVE IN CONGRESS 2 YEAR TERM \(1\) POSITION$"
)
_PRESIDENT = re.compile(r"^ELECTORS OF PRESIDENT AND VICE-PRESIDENT OF THE UNITED STATES\b")
_FEDERAL = re.compile(r"CONGRESS|UNITED STATES|\bU\.?\s*S\.?\b", re.IGNORECASE)
_SENATE_CODE, _HOUSE_CODE = "7", "8"
#: The party order of the two parties, which the file prints beside the party's name.
_ORDER = {"1": "DEMOCRATIC", "2": "REPUBLICAN"}

Row = dict[str, str]
Seat = tuple[str, int | None]


def _is_general_election_day(day: date) -> bool:
    """The Tuesday after the first Monday of November."""
    return day.month == 11 and day.weekday() == 1 and 2 <= day.day <= 8


def _whole(text: str, where: str) -> int:
    if not re.fullmatch(r"[0-9]+", text):
        raise ValueError(f"{where}: {text!r} is not a whole number of votes")
    return int(text)


def michigan_file(text: str, *, source: str) -> tuple[list[Row], date, str]:
    """All rows of a file, its election date and its printed status, after the file's own checks."""
    lines = text.replace("\r\n", "\n").removesuffix("\n").split("\n")
    first = _TOTAL.match(lines[0])
    last = _END.match(lines[-1])
    if not first or not last or len(lines) < 3:
        raise ValueError(
            f"{source}: not a complete statewide file, which starts with the sum of all votes and ends "
            f"with the number of rows and the status: line 1 {lines[0][:60]!r}, last line {lines[-1][:60]!r}"
        )
    if tuple(lines[1].split("\t")) != _HEADINGS:
        raise ValueError(f"{source}: line 2 is not headed {list(_HEADINGS)}")
    rows = []
    for number, line in enumerate(lines[2:-1], start=3):
        cells = line.split("\t")
        if len(cells) != len(_HEADINGS):
            raise ValueError(f"{source} line {number}: {len(cells)} columns, expected {len(_HEADINGS)}")
        rows.append(dict(zip(_HEADINGS, (" ".join(c.split()) for c in cells), strict=True)))
    if len(rows) != int(last.group(1)):
        raise ValueError(f"{source}: {len(rows)} rows, the last line says {last.group(1)}")
    votes = sum(_whole(r["CandidateVotes"], f"{source} line {n}") for n, r in enumerate(rows, start=3))
    if votes != (printed := int(first.group(1).replace(",", ""))):
        raise ValueError(f"{source}: the votes add up to {votes}, line 1 says {printed}")
    if not votes:
        raise ValueError(f"{source}: no votes")
    dates = {r["ElectionDate"] for r in rows}
    if len(dates) != 1:
        raise ValueError(f"{source}: rows of several elections {sorted(dates)}")
    day = date.fromisoformat(dates.pop())
    if not _is_general_election_day(day):
        raise ValueError(f"{source}: {day} is not a November general election day")
    return rows, day, last.group(2).lower()


def _seat(row: Row, source: str) -> Seat | None:
    """The federal contest of a row; ``None`` for a contest this project does not track."""
    title, code, district = row["OfficeDescription"], row["OfficeCode(text)"], row["DistrictCode(Text)"]
    senate, house = _SENATE.match(title), _HOUSE.match(title)
    if senate and (code, district, row["StatusCode"]) == (_SENATE_CODE, "0", "0"):
        return ("us_senate", None)
    if house and (code, row["StatusCode"]) == (_HOUSE_CODE, "0") and district == f"{int(house[1]):02d}":
        return ("us_house", int(house[1]))
    if code in (_SENATE_CODE, _HOUSE_CODE) or (_FEDERAL.search(title) and not _PRESIDENT.match(title)):
        raise ValueError(
            f"{source}: unrecognised federal contest {title!r} (office {code}, district {district}, "
            f"status {row['StatusCode']})"
        )
    return None


def _race(seat: Seat, rows: Sequence[Row], *, where: str) -> dict[str, object]:
    """One race row, after the checks on the contest's candidates and counties."""
    counties = {r["CountyCode"] for r in rows}
    expected = COUNTIES if seat[1] is None else _HOUSE_COUNTIES[seat[1] - 1]
    if len(counties) != expected:
        raise ValueError(f"{where}: {len(counties)} counties, expected {expected}")
    if empty := counties - {r["CountyCode"] for r in rows if int(r["CandidateVotes"])}:
        raise ValueError(f"{where}: no votes in county {', '.join(sorted(empty, key=int))}")
    people: dict[str, tuple[str, ...]] = {}
    votes: Counter[str] = Counter()
    seen: dict[str, list[str]] = {}
    for r in rows:
        key = r["CandidateID"]
        person = tuple(r[c] for c in ("CandidateLastName", "CandidateFirstName", "PartyOrder"))
        person = (*person, r["PartyDescription"])
        if people.setdefault(key, person) != person:
            raise ValueError(f"{where}: candidate {key} is both {people[key]} and {person}")
        votes[key] += int(r["CandidateVotes"])
        seen.setdefault(key, []).append(r["CountyCode"])
    for key, codes in seen.items():
        if len(codes) != len(counties) or set(codes) != counties:
            raise ValueError(
                f"{where}: {people[key][0]} has {len(codes)} rows, expected one for each of "
                f"{len(counties)} counties"
            )
    if len({person[:2] for person in people.values()}) != len(people):
        raise ValueError(f"{where}: one candidate under two numbers")
    for *_, order, party in people.values():
        if _ORDER.get(order, party) != party or (party in _ORDER.values() and order not in _ORDER):
            raise ValueError(f"{where}: party {party!r} has place {order} in the party order")
    parties = [person[-1] for person in people.values()]
    if sorted(p for p in parties if party_bucket(p) != "OTHER") != sorted(_ORDER.values()):
        raise ValueError(f"{where}: expected one Democratic and one Republican candidate, found {parties}")
    candidates = pd.DataFrame({"party": parties, "votes": [votes[key] for key in people]})
    return from_candidates(candidates, state_po="MI", office=seat[0], district_num=seat[1])


def michigan_rows(text: str, *, source: str = "MI") -> list[dict[str, object]]:
    """One race row per U.S. House and Senate contest of a statewide by-county file."""
    rows, _, _ = michigan_file(text, source=source)
    names: dict[str, str] = {}
    for r in rows:
        if names.setdefault(r["CountyCode"], r["CountyName"]) != r["CountyName"]:
            raise ValueError(f"{source}: county {r['CountyCode']} has two names")
    if set(names) != {str(n) for n in range(1, COUNTIES + 1)} or len(set(names.values())) != COUNTIES:
        raise ValueError(f"{source}: {len(set(names.values()))} counties, expected {COUNTIES}")
    contests: dict[Seat, list[Row]] = {}
    for r in rows:
        if seat := _seat(r, source):
            contests.setdefault(seat, []).append(r)
    districts = sorted(number for office, number in contests if number is not None)
    if districts != list(range(1, len(_HOUSE_COUNTIES) + 1)):
        raise ValueError(f"{source}: U.S. House districts {districts}, expected 1 to {len(_HOUSE_COUNTIES)}")
    return [
        _race(seat, part, where=f"{source} {seat[0]} {seat[1] or ''}".rstrip())
        for seat, part in contests.items()
    ]


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


@register("MI")
def michigan(paths: Sequence[Path]) -> pd.DataFrame:
    """The statewide by-county text file."""
    return pd.DataFrame([row for path in paths for row in michigan_rows(_text(path), source=path.name)])


@register_printed_facts("MI")
def michigan_printed_facts(paths: Sequence[Path]) -> dict[str, object]:
    """Every row prints the election date, and the last line the status."""
    found = [michigan_file(_text(path), source=path.name) for path in paths]
    labels = {label for _, _, label in found}
    if len(labels) != 1:
        raise ValueError(f"MI: files of different status {sorted(labels)}")
    return {"election_years": {day.year for _, day, _ in found}, "label": labels.pop()}
