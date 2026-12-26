"""Nevada: the official abstract of votes, or a print of the state's results page (both PDF).

Both come from the Secretary of State and have one table per contest and one row per candidate: the
percentage, the total and a figure for each of the 17 counties.

* **The abstract** ("Official General Election Returns") is the certified document. Its cover names
  the day on which the Justices of the Supreme Court canvassed the votes. Two scans without text,
  after the cover and at the end, hold the signed certificates; the sheets between are numbered. The
  reader cannot see what is on the scans, so a person has to look at them.
* **The print** is what a browser makes of the page
  ``nvsos.gov/SOSelectionPages/results/<year>StateWideGeneral/ElectionSummary.aspx``. The pages of
  2024 and 2026 differ in their title lines, the words of the contest titles and the first column
  heading. The browser adds its header and footer to each sheet, and a table that goes over the end
  of a sheet starts again with its headings.

A result is given only if all of this holds:

* every sheet of the print is there, or every sheet of the abstract up to the end of the federal
  contests, all of one election, a November general;
* every contest under ``Federal Races`` is known, and nothing there is left unread;
* the U.S. House contests are the four districts, each with figures in its own counties only;
* each candidate appears once, and the county figures add up to the printed total (a
  contest of 2024 may have a few votes that no county shows, see ``_IN_NO_COUNTY``);
* the printed percentages follow from the totals;
* one candidate has the most votes, and it is not the line ``NONE OF THESE CANDIDATES``. Statewide
  contests have that line; the certified returns count it with the other candidates, as here;
* the document was not prepared or canvassed before the election day, if it gives that day.

**Parties.** The abstract prints them behind the names. The results page prints none: there they come
from a table for the year of the page, which must name exactly the candidates that the page prints.
``NV_<year>_house_candidates.csv`` in ``data/reference`` gives a source for each, and a candidate
without an entry stops the reader. An abstract of a year with a table must agree with the table, so
make the table for a new year as well.

**Hidden votes.** Both can hide the votes of a county with very few voters (``Data Hidden *``).
Totals and percentages then leave those votes out, and so do the figures given here, with a
warning. That is accepted only for the two small parts of a county: Lincoln in District 2 and
Churchill in District 4, which show no votes at all on the official page of 2024.

What the reader cannot find: votes moved from one county of a candidate to another, all figures of
two candidates exchanged, or a change so small that the printed percentages stay the same, made in
a total and a county alike. In an abstract of a year without a table of parties it also cannot find
a wrong party behind a name, or the numbers of Districts 1 and 3 exchanged: both lie in Clark County
alone.

The page does not say how much was left to count: that of 2026 was prepared on the day after the
election, and in Elko County it has less than half of the votes of the county's canvass. The printed
facts give the status word of the title lines: ``Official`` in the abstract of 2026 and on the page
of 2024, ``Unofficial`` on the page of 2026.
"""

from __future__ import annotations

import re
import warnings
from collections.abc import Mapping, Sequence
from datetime import date, datetime
from pathlib import Path
from typing import NamedTuple

import pandas as pd

from ..state_extraction import from_candidates, register, register_printed_facts

COUNTIES = (
    "CARSON CITY",
    "CHURCHILL",
    "CLARK",
    "DOUGLAS",
    "ELKO",
    "ESMERALDA",
    "EUREKA",
    "HUMBOLDT",
    "LANDER",
    "LINCOLN",
    "LYON",
    "MINERAL",
    "NYE",
    "PERSHING",
    "STOREY",
    "WASHOE",
    "WHITE PINE",
)
#: The counties of each U.S. House district, the same on the pages of 2024 and 2026.
HOUSE_COUNTIES = {
    1: {"CLARK"},
    2: set(COUNTIES) - {"CLARK", "ESMERALDA", "MINERAL", "NYE"},
    3: {"CLARK"},
    4: {"CHURCHILL", "CLARK", "ESMERALDA", "LINCOLN", "LYON", "MINERAL", "NYE"},
}
#: The parts of a county with so few voters that they can be empty or hidden.
_SMALL_PART = {2: "LINCOLN", 4: "CHURCHILL"}
#: How many votes the totals of a contest may count that no county shows. In 2024 the state hid the
#: votes of Lincoln County's one precinct in District 2: the page prints 0 there, but the totals count
#: them. The state hides a contest in a precinct with fewer than ten votes, so nine is the limit.
#: How many there are, and whose they are, must not be written down here.
_IN_NO_COUNTY: dict[tuple[int, int | None], int] = {(2024, 2): 9}
NONE_OF_THESE = "NONE OF THESE CANDIDATES"

Seat = tuple[str, int | None]
Parties = Mapping[Seat, Mapping[str, str]]
_D, _R, _OTHER = "DEMOCRAT", "REPUBLICAN", "OTHER"

#: Parties of the 2024 candidates as the certified returns give them (MEDSL, U.S. House and Senate
#: 1976-2024). Needed only for the test against those returns. District 2 had no Democrat.
PARTIES_2024: Parties = {
    ("us_senate", None): {
        "BROWN, SAM": _R,
        "CUNNINGHAM, CHRIS": _OTHER,
        "HANSEN, JANINE": _OTHER,
        "ROSEN, JACKY S.": _D,
        NONE_OF_THESE: _OTHER,
    },
    ("us_house", 1): {
        "GOOSSEN, DAVID": _OTHER,
        "HAVLICEK, DAVID": _OTHER,
        "HOGE, WILLIAM": _OTHER,
        'QUINCE, RON "RON Q."': _OTHER,
        "ROBERTSON, MARK": _R,
        "TITUS, DINA": _D,
    },
    ("us_house", 2): {
        "AMODEI, MARK E.": _R,
        "CHAPMAN, LYNN": _OTHER,
        "KIDD, GREG": _OTHER,
        'TACHIQUIN, JAVI "TRUJILLO"': _OTHER,
    },
    ("us_house", 3): {"JOHNSON, DREW": _R, "LEE, SUSIE": _D},
    ("us_house", 4): {
        "BEST, RUSSELL": _OTHER,
        'FERREIRA, TIM "TJ"': _OTHER,
        "HORSFORD, STEVEN": _D,
        "LEE, JOHN": _R,
    },
}
REFERENCE = Path("data/reference")

_DAY = r"(?P<day>[A-Z][a-z]+ \d{1,2}, \d{4})"
_TITLES = (
    re.compile(
        rf"(?P<year>\d{{4}}) (?P<label>Official|Unofficial) Statewide General Election Results\n{_DAY}"
    ),
    re.compile(
        rf"(?P<year>\d{{4}}) General Election\nElection Summary\n{_DAY} · "
        r"(?P<label>Official|Unofficial) results\n"
        r"Prepared (?P<prepared>[A-Z][a-z]{2} \d{1,2}, \d{4}) \d{1,2}:\d\d [AP]M Pacific · Release \S+"
    ),
)
#: The cover of the abstract, with all spaces and line ends made one space.
_COVER = re.compile(
    r"State of Nevada (?P<year>\d{4}) Official General Election Returns This is the official abstract of "
    rf"the votes cast at the {_DAY}, General Election, as canvassed by the Justices of the Supreme Court on "
    r"[A-Z][a-z]+day, (?P<canvassed>[A-Z][a-z]+ \d{1,2}, \d{4}), Carson City, Nevada\. "
    r"Compiled by [^\d:]+ Secretary of State"
)
_ADDRESS = re.compile(
    r"^.* https://www\.nvsos\.gov/SOSelectionPages/results/(\d{4})StateWideGeneral/ElectionSummary\.aspx$"
)
_SHEET = re.compile(r"^(\d+) of (\d+) \d{4}-\d\d-\d\d, .*$")
#: Menu lines of the site, which the text layer puts at the end of the first sheet.
_MENU = {
    "Search nvsos.gov... Go",
    "Home | Forms | Announcements | FAQ | Contact Us",
    "ONLINE SERVICESINVESTOR INFORMATIONLICENSINGBUSINESSESELECTIONSSOS INFORMATION",
}
#: The column headings, whose words the page breaks at any letter, and the sign they are replaced by.
_HEADINGS = re.compile(
    r"(?:CHOICE\s+)?" + r"\s*".join("PERCENTTOTALVOTES" + "".join(COUNTIES).replace(" ", "")),
    re.IGNORECASE,
)
_MARK = "\x00"
_NOTICE = "Totals and percentages exclude hidden county votes."
_NUMBER = r"\d{1,3}(?:,\d{3})*"
_CELL = rf"N/A|Data\s+Hidden\s+\*|{_NUMBER}"
_PART = re.compile(
    rf"(?:(?P<title>[^\n{_MARK}]+)\n(?P<notice>{re.escape(_NOTICE)}\n)?)?{_MARK}\n"
    rf"|(?P<name>[^{_MARK}%]+?)\s+(?P<percent>\d{{1,3}}\.\d\d)\s*%\s+(?P<total>{_NUMBER})"
    rf"(?P<cells>(?:\s+(?:{_CELL})){{{len(COUNTIES)}}})\n"
)
#: A name in the abstract with its party, as in ``Lee, Susie (DEM)``; one of 2026 has a full stop after it.
_NAME = re.compile(r"(?P<name>[^()]+) \((?P<party>[A-Z]+)\)\.?")
#: The parties of the abstract: Independent American, Libertarian and no political party are the others.
_CODES = {"DEM": _D, "REP": _R, "IAP": _OTHER, "LPN": _OTHER, "NPP": _OTHER}
_PRESIDENT = "President and Vice President of the United States"
_SENATE = "United States Senator"
_HOUSE = re.compile(r"^(?:U\.S\. Representative in|Representative In) Congress, District (\d{1,2})$")
_FEDERAL = re.compile(
    r"^(?:(?:U\. ?S\.|United States) (?:Senat|Rep)|Representative in Congress|President and)", re.IGNORECASE
)


class Row(NamedTuple):
    name: str
    percent: float
    total: int
    #: The figure of each county; ``None`` where the page hides it. Other counties are left out.
    counties: dict[str, int | None]


class Contest(NamedTuple):
    #: The page says that hidden county votes are left out of the totals.
    notice: bool
    rows: list[Row]


def _whole(text: str) -> int:
    return int(text.replace(",", ""))


def _is_general_election_day(day: date) -> bool:
    """The Tuesday after the first Monday of November."""
    return day.month == 11 and day.weekday() == 1 and 2 <= day.day <= 8


def _page_text(sheets: Sequence[str], source: str) -> tuple[str, set[int]]:
    """The page without the browser's header and footer, and the election years of its address."""
    kept: list[str] = []
    years: set[int] = set()
    for number, sheet in enumerate(sheets, start=1):
        lines = [" ".join(line.split()) for line in sheet.splitlines()]
        addresses = [m for line in lines if (m := _ADDRESS.match(line))]
        numbers = [m for line in lines if (m := _SHEET.match(line))]
        if len(addresses) != 1 or [m.groups() for m in numbers] != [(str(number), str(len(sheets)))]:
            raise ValueError(
                f"{source}: sheet {number} is not sheet {number} of {len(sheets)} of the results page"
            )
        years.add(int(addresses[0][1]))
        kept += [x for x in lines if x and x not in _MENU and not _ADDRESS.match(x) and not _SHEET.match(x)]
    return "\n".join(kept) + "\n", years


def _abstract_text(sheets: Sequence[str], source: str) -> str:
    """The numbered sheets of the abstract, without the cover, the two scans and the sheet numbers."""
    lines = [[" ".join(line.split()) for line in sheet.splitlines() if line.strip()] for sheet in sheets]
    if len(lines) < 4 or lines[1] or lines[-1]:
        raise ValueError(f"{source}: the signed sheets after the cover and at the end are not both there")
    numbered = lines[2:-1]
    for number, sheet in enumerate(numbered, start=1):
        if sheet[:1] != [str(number)]:
            raise ValueError(f"{source}: expected the sheet with the number {number}, found {sheet[:2]}")
    return "\n".join(line for sheet in numbered for line in sheet[1:]) + "\n"


def _federal_part(text: str, *, second: str, source: str) -> tuple[str, str]:
    """What stands before ``Federal Races``, and that part, which ends where the part ``second`` starts."""
    head, *parts = re.split(rf"^(Federal|{second}) Races\n", text, flags=re.MULTILINE)
    if parts[::2] != ["Federal", second]:
        raise ValueError(f"{source}: expected one part 'Federal Races', then one part '{second} Races'")
    federal, rest = parts[1::2]
    if strays := [line for line in rest.splitlines() if _FEDERAL.match(line)]:
        raise ValueError(f"{source}: a federal contest outside 'Federal Races': {strays[0]!r}")
    return head.strip(), federal


def _election_day(text: str, years: set[int], *, prepared: date | None, source: str) -> date:
    """The printed day: a general election of ``years`` that is not after the day of the document."""
    day = datetime.strptime(text, "%B %d, %Y").date()
    if not _is_general_election_day(day):
        raise ValueError(f"{source}: {day} is not a November general election day")
    if years != {day.year}:
        raise ValueError(f"{source}: the title, the date and the address are not of one year")
    if prepared and prepared < day:
        raise ValueError(f"{source}: prepared or canvassed on {prepared:%b %d, %Y}, before the election day")
    return day


def nevada_page(sheets: Sequence[str], *, source: str) -> tuple[date, str, str]:
    """The election day, the printed status word and the text of the federal contests of a print."""
    text, years = _page_text(sheets, source)
    head, federal = _federal_part(text, second="State", source=source)
    title = next((m for pattern in _TITLES if (m := pattern.fullmatch(head))), None)
    if not title:
        raise ValueError(f"{source}: unknown title lines {head[:120]!r}")
    stamp = title.groupdict().get("prepared")
    prepared = datetime.strptime(stamp, "%b %d, %Y").date() if stamp else None
    day = _election_day(title["day"], years | {int(title["year"])}, prepared=prepared, source=source)
    return day, title["label"].lower(), federal


def nevada_abstract(sheets: Sequence[str], *, source: str) -> tuple[date, str, str]:
    """The election day, the word ``official`` and the text of the federal contests of the abstract."""
    cover = _COVER.fullmatch(" ".join(sheets[0].split()))
    if not cover:
        raise ValueError(f"{source}: unknown words on the cover of the abstract")
    head, federal = _federal_part(_abstract_text(sheets, source), second="Statewide", source=source)
    title = _TITLES[0].fullmatch(head.partition("\nVoter Turnout\n")[0])
    if not title or (title["label"], title["day"]) != ("Official", cover["day"]):
        raise ValueError(f"{source}: the title lines are not those of the cover: {head[:120]!r}")
    canvassed = datetime.strptime(cover["canvassed"], "%B %d, %Y").date()
    years = {int(cover["year"]), int(title["year"])}
    return _election_day(cover["day"], years, prepared=canvassed, source=source), "official", federal


def _is_abstract(sheets: Sequence[str]) -> bool:
    return bool(sheets) and "General Election Returns" in " ".join(sheets[0].split())


def _document(sheets: Sequence[str], source: str) -> tuple[date, str, str]:
    return (nevada_abstract if _is_abstract(sheets) else nevada_page)(sheets, source=source)


def _seat(title: str, source: str) -> Seat | None:
    """The seat of a contest title; ``None`` for the contest of President."""
    if title == _PRESIDENT:
        return None
    if title == _SENATE:
        return ("us_senate", None)
    if house := _HOUSE.match(title):
        return ("us_house", int(house[1]))
    raise ValueError(f"{source}: unrecognised federal contest {title!r}")


def nevada_contests(federal: str, *, source: str) -> dict[Seat, Contest]:
    """Every U.S. Senate and House contest of the part ``Federal Races``."""
    text = _HEADINGS.sub(_MARK, federal)
    contests: dict[Seat, Contest] = {}
    rows: list[Row] | None = None
    place = 0
    while place < len(text):
        part = _PART.match(text, place)
        if not part or (rows is None and not part["title"]):
            raise ValueError(f"{source}: cannot read {text[place : place + 80]!r}")
        place = part.end()
        if part["title"]:
            rows = []
            if seat := _seat(part["title"], source):
                if seat in contests:
                    raise ValueError(f"{source}: {part['title']!r} appears twice")
                contests[seat] = Contest(part["notice"] is not None, rows)
        elif part["name"] and rows is not None:
            cells = re.findall(_CELL, part["cells"])
            counties = {
                county: _whole(cell) if cell[0].isdigit() else None
                for county, cell in zip(COUNTIES, cells, strict=True)
                if cell != "N/A"
            }
            name = " ".join(part["name"].split())
            rows.append(Row(name, float(part["percent"]), _whole(part["total"]), counties))
    return contests


def _race(
    seat: Seat, contest: Contest, parties: Mapping[str, str], *, year: int, where: str
) -> dict[str, object]:
    """One race row, after the checks on the contest's candidates, counties and percentages."""
    names = [row.name for row in contest.rows]
    if len(set(names)) != len(names):
        raise ValueError(f"{where}: a candidate appears twice in {names}")
    if differ := set(names) ^ set(parties):
        raise ValueError(f"{where}: the page and the table of parties do not both name {sorted(differ)}")
    own = HOUSE_COUNTIES[seat[1]] if seat[1] else set(COUNTIES)
    small = {_SMALL_PART[seat[1]]} if seat[1] in _SMALL_PART else set()
    hidden = {county for county, votes in contest.rows[0].counties.items() if votes is None}
    allowed, unseen = _IN_NO_COUNTY.get((year, seat[1]), 0), 0
    for row in contest.rows:
        if set(row.counties) != own:
            raise ValueError(f"{where}: {row.name} has figures in counties {sorted(row.counties)}")
        if {county for county, votes in row.counties.items() if votes is None} != hidden:
            raise ValueError(f"{where}: a county is hidden for some candidates only")
        votes = sum(v or 0 for v in row.counties.values())
        if not 0 <= row.total - votes <= allowed:
            raise ValueError(f"{where}: the counties of {row.name} add up to {votes}, not to {row.total}")
        unseen += row.total - votes
    if unseen > allowed:
        raise ValueError(f"{where}: the totals have more than {allowed} votes that no county shows")
    if bool(hidden) != contest.notice or not hidden <= small:
        raise ValueError(f"{where}: hidden counties {sorted(hidden)}, page says so: {contest.notice}")
    if empty := {c for c in own - small if not any(row.counties[c] for row in contest.rows)}:
        raise ValueError(f"{where}: no votes in {sorted(empty)}")
    cast = sum(row.total for row in contest.rows)
    for row in contest.rows:
        if abs(100 * row.total / cast - row.percent) > 0.00501:
            raise ValueError(f"{where}: {row.name} has {row.total} of {cast} votes, not {row.percent}%")
    most = max(row.total for row in contest.rows)
    if (first := [row.name for row in contest.rows if row.total == most]) == [NONE_OF_THESE] or first[1:]:
        raise ValueError(f"{where}: no single candidate has the most votes: {first}")
    if hidden:
        warnings.warn(f"{where}: the page hides {sorted(hidden)}; its totals leave them out", stacklevel=2)
    candidates = pd.DataFrame([{"party": parties[row.name], "votes": row.total} for row in contest.rows])
    return from_candidates(candidates, state_po="NV", office=seat[0], district_num=seat[1])


def house_parties(path: Path) -> Parties:
    """The table of a year: every House candidate with a party and the source for it."""
    data = pd.read_csv(path, dtype=str, keep_default_na=False)
    if list(data.columns) != ["district", "candidate", "party", "source"]:
        raise ValueError(f"{path.name}: unexpected columns {list(data.columns)}")
    if not data["party"].isin([_D, _R, _OTHER]).all() or data["source"].str.strip().eq("").any():
        raise ValueError(f"{path.name}: every candidate needs one of {[_D, _R, _OTHER]} and a source")
    if data.duplicated(["district", "candidate"]).any():
        raise ValueError(f"{path.name}: a candidate appears twice")
    parties: dict[Seat, dict[str, str]] = {}
    for number in map(str, HOUSE_COUNTIES):
        rows = data[data["district"].eq(number)]
        if sorted(rows["party"][rows["party"].ne(_OTHER)]) != [_D, _R]:
            raise ValueError(f"{path.name}: district {number} needs one Democrat and one Republican")
        parties["us_house", int(number)] = dict(zip(rows["candidate"], rows["party"], strict=True))
    if sum(map(len, parties.values())) != len(data):
        raise ValueError(f"{path.name}: a district that is not one of the {len(HOUSE_COUNTIES)}")
    return parties


def _parties(year: int) -> Parties | None:
    """The table of parties of a year, if there is one."""
    if year == 2024:
        return PARTIES_2024
    path = REFERENCE / f"NV_{year}_house_candidates.csv"
    return house_parties(path) if path.is_file() else None


def _printed_parties(contests: Mapping[Seat, Contest], source: str) -> tuple[dict[Seat, Contest], Parties]:
    """The contests of the abstract with plain names, and the party printed behind each name."""
    named: dict[Seat, Contest] = {}
    parties: dict[Seat, dict[str, str]] = {}
    for seat, contest in contests.items():
        rows, parties[seat] = [], {}
        for row in contest.rows:
            name, party = row.name.upper(), _OTHER
            if name != NONE_OF_THESE:
                person = _NAME.fullmatch(row.name)
                if not person or person["party"] not in _CODES:
                    raise ValueError(f"{source}: no known party behind the name {row.name!r}")
                name, party = person["name"].upper(), _CODES[person["party"]]
            parties[seat][name] = party
            rows.append(row._replace(name=name))
        named[seat] = contest._replace(rows=rows)
    if differ := {number for office, number in contests if office == "us_house"} ^ set(HOUSE_COUNTIES):
        raise ValueError(f"{source}: not the four House districts, see {sorted(map(str, differ))}")
    return named, parties


def _people(table: Parties) -> set[tuple[Seat, str, str]]:
    """Every name of a table with its seat and party. Full stops in the names do not count."""
    return {(s, name.replace(".", ""), party) for s, names in table.items() for name, party in names.items()}


def nevada_rows(sheets: Sequence[str], *, source: str = "NV") -> list[dict[str, object]]:
    """One race row per U.S. House and Senate contest, from the text of each sheet of a document."""
    day, _, federal = _document(sheets, source)
    contests = nevada_contests(federal, source=source)
    parties = _parties(day.year)
    if _is_abstract(sheets):
        contests, printed = _printed_parties(contests, source)
        if parties and (differ := sorted(_people(printed) ^ _people(parties), key=str)):
            raise ValueError(
                f"{source}: the abstract and the table of parties of {day.year} differ: {differ}"
            )
        parties = printed
    if not parties:
        raise ValueError(f"NV: the page prints no parties, and there is no table of them for {day.year}")
    if set(contests) != set(parties):
        found = [f"{office} {number or ''}".strip() for office, number in contests]
        raise ValueError(f"{source}: contests {found}, expected those of the {day.year} table of parties")
    return [
        _race(
            seat,
            contest,
            parties[seat],
            year=day.year,
            where=f"{source} {seat[0]} {seat[1] or ''}".rstrip(),
        )
        for seat, contest in contests.items()
    ]


def _sheets(paths: Sequence[Path]) -> list[str]:
    from pypdf import PdfReader
    from pypdf.errors import PyPdfError

    if len(paths) != 1:
        raise ValueError(
            f"NV: expected one abstract or one print of the results page, got {len(paths)} files"
        )
    try:
        return [page.extract_text() or "" for page in PdfReader(paths[0]).pages]
    except PyPdfError as error:
        raise ValueError(f"{paths[0].name}: not a readable PDF ({error})") from error


@register("NV")
def nevada(paths: Sequence[Path]) -> pd.DataFrame:
    """The official abstract or the print of the results page of one general election."""
    return pd.DataFrame(nevada_rows(_sheets(paths), source=paths[0].name))


@register_printed_facts("NV")
def nevada_printed_facts(paths: Sequence[Path]) -> dict[str, object]:
    """The year of the election day and the word Official or Unofficial, both in the title lines."""
    day, label, _ = _document(_sheets(paths), paths[0].name)
    return {"election_years": {day.year}, "label": label}
