"""Oklahoma: State Election Board results site, county results export for one election.

The site serves a ZIP holding one CSV, ``<yyyymmdd>_CountyResults.csv``, with one row per
county, race and candidate for every race on the ballot. Columns: ``elec_date``
(``11/3/2026``), ``county``, ``entity_description``, ``race_number``, ``race_description``,
``race_party``, ``tot_race_prec``, ``race_prec_reporting``, ``cand_number``, ``cand_name``,
``cand_party``, ``cand_absmail_votes``, ``cand_early_votes``, ``cand_elecday_votes``,
``cand_tot_votes``, ``race_county_owner``. A row whose last column is empty ends with one
comma more than the header has, so a row has sixteen fields, or seventeen with the last
one empty.

The federal races are ``FOR UNITED STATES SENATOR`` and ``FOR UNITED STATES REPRESENTATIVE
DISTRICT 01`` to ``05``. Any other wording of a federal race, such as the ``(UNEXPIRED
TERM)`` suffix the file puts on special contests or an abbreviated office, is refused; the
state's own legislators are ``FOR STATE SENATOR`` and ``FOR STATE REPRESENTATIVE``.

Rows are candidates only: the file has no write-in, blank, over-vote or under-vote rows and
prints no contest or statewide total, so a candidate's vote is the sum of the county rows.
What the file does allow is checked on every federal row: absentee, early and election day
votes add up to the row's total; all of the race's precincts in the county have reported;
the race lists the same candidates, under the same numbers and parties, in every county it
appears in.
The Senate race must have rows for all 77 counties and for every precinct of each (a
county's precinct count is the largest one any of its rows prints). The House races of a
county may not cover more precincts than the county has, and when the file holds all five
districts they must cover exactly that many.

An unopposed candidate is not on the Oklahoma ballot, so that seat has no rows at all and
is simply not returned; the file cannot tell such a seat from a missing race. The file
prints the election date on every row, which must be a November general election day, and
no word about official or unofficial status.
"""

from __future__ import annotations

import csv
import io
import re
import zipfile
import zlib
from collections.abc import Sequence
from datetime import date
from pathlib import Path

import pandas as pd

from ..state_extraction import from_candidates, register, register_printed_facts

HEADER = (
    "elec_date",
    "county",
    "entity_description",
    "race_number",
    "race_description",
    "race_party",
    "tot_race_prec",
    "race_prec_reporting",
    "cand_number",
    "cand_name",
    "cand_party",
    "cand_absmail_votes",
    "cand_early_votes",
    "cand_elecday_votes",
    "cand_tot_votes",
    "race_county_owner",
)
COUNTIES = 77
DISTRICTS = 5
#: Far above the export's size (about half a megabyte); nothing larger is read into memory.
MAX_BYTES = 32 * 1024 * 1024
_MEMBER = re.compile(r"([0-9]{8})_CountyResults\.csv")
_NAMED = re.compile(r"(?<![0-9])([0-9]{8})_CountyResults\.csv$")
_SENATE = "FOR UNITED STATES SENATOR"
_HOUSE = re.compile(r"FOR UNITED STATES REPRESENTATIVE DISTRICT ([0-9]{1,2})")
# Any other race description that could be a federal race is refused, not skipped: one that
# names the United States (or the federal government) together with a seat, one that names
# Congress, and a senator or representative not called a state one.
_NATIONAL = re.compile(r"UNITED.?STATES|\bU\.? ?S\b|\bFEDERAL\b", re.IGNORECASE)
_OFFICE = re.compile(r"\b(SEN|REP|HOUSE|DELEGATE)", re.IGNORECASE)
_FEDERAL = re.compile(r"\bCONG|(?<!\bSTATE )\b(SENAT|REPRESENTATIVE)", re.IGNORECASE)
_DATE = re.compile(r"([0-9]{1,2})/([0-9]{1,2})/([0-9]{4})")
_COUNT = re.compile(r"[0-9]+")
_PARTS = ("cand_absmail_votes", "cand_early_votes", "cand_elecday_votes")

Seat = tuple[str, int | None]
Row = dict[str, str]


def _table(rows: Sequence[Sequence[str]], source: str) -> list[tuple[int, Row]]:
    """Data rows keyed by column name, each with its row number in the file."""
    if not rows or tuple(str(cell).strip() for cell in rows[0]) != HEADER:
        raise ValueError(f"{source}: header is not the county results export's {len(HEADER)} columns")
    table = []
    for number, row in enumerate(rows[1:], start=2):
        if not row:
            continue
        cells = [str(cell) for cell in row]
        if len(cells) == len(HEADER) + 1 and not cells[-1].strip():
            cells.pop()
        if len(cells) != len(HEADER):
            raise ValueError(f"{source} row {number}: {len(cells)} fields, expected {len(HEADER)}")
        table.append(
            (number, {name: " ".join(cell.split()) for name, cell in zip(HEADER, cells, strict=True)})
        )
    if not table:
        raise ValueError(f"{source}: no rows")
    return table


def _election_day(table: Sequence[tuple[int, Row]], source: str) -> date:
    """The one date every row prints; it must be a November general election day."""
    printed = {row["elec_date"] for _, row in table}
    if len(printed) != 1:
        raise ValueError(f"{source}: rows print more than one election date: {sorted(printed)}")
    text = printed.pop()
    try:
        month, day, year = (int(part) for part in text.split("/")) if _DATE.fullmatch(text) else (0, 0, 0)
        when = date(year, month, day)
    except ValueError:
        raise ValueError(f"{source}: election date {text!r} is not month/day/year") from None
    # The Tuesday after the first Monday of November in an even year.
    if when.year % 2 or when.month != 11 or not 2 <= when.day <= 8 or when.weekday() != 1:
        raise ValueError(f"{source}: {text} is not a November general election day")
    return when


def _seat(description: str, where: str) -> Seat | None:
    if description == _SENATE:
        return ("us_senate", None)
    if (house := _HOUSE.fullmatch(description)) and 1 <= int(house.group(1)) <= DISTRICTS:
        return ("us_house", int(house.group(1)))
    if _FEDERAL.search(description) or (_NATIONAL.search(description) and _OFFICE.search(description)):
        raise ValueError(f"{where}: unrecognised federal race {description!r}")
    return None


def _count(text: str, column: str, where: str) -> int:
    if not _COUNT.fullmatch(text):
        raise ValueError(f"{where}: {column} {text!r} is not a whole number")
    return int(text)


def oklahoma_rows(rows: Sequence[Sequence[str]], *, source: str = "") -> list[dict[str, object]]:
    """The export's rows (header first), one race row per U.S. House / Senate race."""
    table = _table(rows, source)
    _election_day(table, source)

    numbers: dict[Seat, str] = {}
    other_numbers: set[str] = set()
    county_precincts: dict[str, int] = {}
    precincts: dict[Seat, dict[str, int]] = {}
    ballots: dict[Seat, dict[str, dict[str, tuple[str, str, int]]]] = {}
    for row_number, row in table:
        where = f"{source} row {row_number}".strip()
        county = row["county"]
        if not county:
            raise ValueError(f"{where}: no county")
        county_precincts.setdefault(county, 0)
        if _COUNT.fullmatch(row["tot_race_prec"]):
            county_precincts[county] = max(county_precincts[county], int(row["tot_race_prec"]))
        seat = _seat(row["race_description"], where)
        if seat is None:
            other_numbers.add(row["race_number"])
            continue
        where = f"{where} ({row['race_description']}, {county})"
        if row["race_party"]:
            raise ValueError(f"{where}: race is for party {row['race_party']!r}, not a general election race")
        if not row["race_number"] or numbers.setdefault(seat, row["race_number"]) != row["race_number"]:
            raise ValueError(f"{where}: the race appears under two race numbers")
        total_precincts = _count(row["tot_race_prec"], "tot_race_prec", where)
        reporting = _count(row["race_prec_reporting"], "race_prec_reporting", where)
        if reporting != total_precincts:
            raise ValueError(f"{where}: {reporting} of {total_precincts} precincts reporting")
        if precincts.setdefault(seat, {}).setdefault(county, total_precincts) != total_precincts:
            raise ValueError(f"{where}: precinct count differs between the race's rows")
        votes = _count(row["cand_tot_votes"], "cand_tot_votes", where)
        parts = sum(_count(row[column], column, where) for column in _PARTS)
        if parts != votes:
            raise ValueError(
                f"{where}: absentee, early and election day votes add up to {parts}, total says {votes}"
            )
        candidate = str(_count(row["cand_number"], "cand_number", where))
        if not row["cand_name"]:
            raise ValueError(f"{where}: candidate {candidate} has no name")
        if not row["cand_party"]:
            raise ValueError(f"{where}: candidate {row['cand_name']!r} has no party")
        listed = ballots.setdefault(seat, {}).setdefault(county, {})
        if candidate in listed:
            raise ValueError(f"{where}: candidate number {candidate} appears twice")
        listed[candidate] = (row["cand_name"], row["cand_party"], votes)

    if not ballots:
        raise ValueError(f"{source}: no U.S. House or Senate race found")
    if len(county_precincts) != COUNTIES:
        raise ValueError(f"{source}: rows for {len(county_precincts)} counties, Oklahoma has {COUNTIES}")
    if len(set(numbers.values())) != len(numbers) or other_numbers & set(numbers.values()):
        raise ValueError(f"{source}: a federal race shares its race number with another race")

    races = []
    for seat, by_county in ballots.items():
        where = f"{source} {seat[0]} {seat[1] or ''}".strip()
        lists = {county: {n: c[:2] for n, c in listed.items()} for county, listed in by_county.items()}
        first = next(iter(lists.values()))
        if differing := [county for county, listed in lists.items() if listed != first]:
            raise ValueError(f"{where}: candidates differ between counties ({', '.join(differing[:3])})")
        if seat[0] == "us_senate":
            if len(by_county) != COUNTIES:
                raise ValueError(f"{where}: rows for {len(by_county)} of {COUNTIES} counties")
            for county, known in county_precincts.items():
                if precincts[seat][county] != known:
                    raise ValueError(
                        f"{where}: {precincts[seat][county]} precincts in {county}, "
                        f"other races there have {known}"
                    )
        votes_by_party = [
            (party, sum(listed[number][2] for listed in by_county.values()))
            for number, (_name, party) in first.items()
        ]
        if not sum(votes for _party, votes in votes_by_party):
            raise ValueError(f"{where}: no votes")
        races.append(
            from_candidates(
                pd.DataFrame(votes_by_party, columns=["party", "votes"]),
                state_po="OK",
                office=seat[0],
                district_num=seat[1],
            )
        )

    house = [seat for seat in ballots if seat[0] == "us_house"]
    for county, known in county_precincts.items():
        covered = sum(precincts[seat].get(county, 0) for seat in house)
        if covered > known or (len(house) == DISTRICTS and covered != known):
            raise ValueError(f"{source}: U.S. House races cover {covered} of {known} precincts in {county}")
    return races


def _export_text(path: Path) -> tuple[str, str]:
    """The CSV's name and text, from the ZIP as served or from the CSV taken out of it.

    The ZIP is read in memory and never extracted: it must hold exactly one member, a plain
    ``<yyyymmdd>_CountyResults.csv`` name with no folder, unencrypted and no larger than
    ``MAX_BYTES`` both as declared and as actually read.
    """
    suffix = path.suffix.lower()
    if suffix == ".zip":
        try:
            with zipfile.ZipFile(path) as archive:
                members = archive.infolist()
                if len(members) != 1:
                    raise ValueError(f"{path.name}: expected one file inside, found {len(members)}")
                member = members[0]
                name = member.filename
                if not _MEMBER.fullmatch(name):
                    raise ValueError(f"{path.name}: member {name!r} is not <yyyymmdd>_CountyResults.csv")
                if member.flag_bits & 0x1:
                    raise ValueError(f"{path.name}: {name} is encrypted")
                if member.file_size > MAX_BYTES:
                    raise ValueError(f"{path.name}: {name} is larger than {MAX_BYTES} bytes")
                with archive.open(member) as handle:
                    raw = handle.read(MAX_BYTES + 1)
        except (zipfile.BadZipFile, zlib.error, EOFError, NotImplementedError, RuntimeError) as exc:
            raise ValueError(f"{path.name}: not a readable ZIP archive ({exc})") from exc
        if len(raw) != member.file_size:
            raise ValueError(f"{path.name}: {name} is not the size the archive declares")
    elif suffix == ".csv":
        name = path.name
        if path.stat().st_size > MAX_BYTES:
            raise ValueError(f"{name}: larger than {MAX_BYTES} bytes")
        raw = path.read_bytes()
    else:
        raise ValueError(f"{path.name}: expected the county results ZIP or the CSV inside it")
    try:
        return name, raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{name}: not UTF-8 text") from exc


def _csv_rows(path: Path) -> tuple[str, list[list[str]]]:
    name, text = _export_text(path)
    try:
        return name, list(csv.reader(io.StringIO(text, newline="")))
    except csv.Error as exc:
        raise ValueError(f"{name}: not readable as CSV ({exc})") from exc


@register("OK")
def oklahoma(paths: Sequence[Path]) -> pd.DataFrame:
    """``<yyyymmdd>_CountyResults.csv``, in the ZIP the results site serves or on its own."""
    if len(paths) != 1:
        raise ValueError(f"OK: expected one county results file, got {len(paths)}")
    name, rows = _csv_rows(paths[0])
    if named := _NAMED.search(name):
        when = _election_day(_table(rows, name), name)
        if named.group(1) != f"{when:%Y%m%d}":
            raise ValueError(
                f"{name}: rows are dated {when.isoformat()}, the file name says {named.group(1)}"
            )
    return pd.DataFrame(oklahoma_rows(rows, source=name))


@register_printed_facts("OK")
def oklahoma_printed_facts(paths: Sequence[Path]) -> dict[str, object]:
    """The year of the ``elec_date`` column. The file prints no status word, so no label."""
    years: set[int] = set()
    for path in paths:
        name, rows = _csv_rows(path)
        for _, row in _table(rows, name):
            if _DATE.fullmatch(row["elec_date"]):
                years.add(int(row["elec_date"].rsplit("/", 1)[1]))
    return {"election_years": years} if years else {}
