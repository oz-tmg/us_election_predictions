"""Missouri: the Secretary of State's "Results by County" PDF (``ActualResults-<date>.pdf``).

Missouri posts this PDF with the official results, months before the "Grand Totals" PDF
that ``state_parsers.missouri`` reads; that parser hands a file in this layout to
``missouri_county_pages``. This module registers no parser; it registers the reader of
what a Missouri file prints about itself (election date and status word), for both layouts.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from pathlib import Path

import pandas as pd

from ..state_extraction import from_candidates, register_printed_facts

_MO_PARTIES = (
    "Republican",
    "Democratic",
    "Libertarian",
    "Green",
    "Constitution",
    "Independent",
    "Better Party",
    "Better",
    "Write-In",
)
_MO_FURNITURE = re.compile(
    r"^(Missouri Office of Secretary of State|(UN)?OFFICIAL RESULTS"
    r"|[A-Za-z ]*Election - [A-Za-z]+ \d{1,2}, \d{4})$"
)
_MO_NAMES = re.compile(r"^(?P<names>.+) Total(?P<label>.*)$")
_MO_COUNTY = re.compile(r"^(?P<name>.+?)(?P<votes>(?: \d+)+)$")
_MO_DISTRICT = re.compile(r"^District (\d{1,3})$")
_MO_FEDERAL = {"U.S. Representative": "us_house", "U.S. Senator": "us_senate"}
#: The county row that tells two U.S. House tables on one page apart: see ``_mo_confirm_order``.
_MO_ANCHOR = ("St. Louis City", 1)
_MO_COUNTY_DATE = re.compile(r"^[A-Za-z ]*Election - [A-Za-z]+ \d{1,2}, (\d{4})$")
_MO_COUNTY_STATUS = re.compile(r"^(UN)?OFFICIAL RESULTS$")
_MO_TOTALS_HEAD = re.compile(r"^State of Missouri - [A-Za-z ]*Election, (.+)$")
_MO_TOTALS_STATUS = re.compile(r"^(Unofficial|Official) Election Returns$")
_MO_TOTALS_CONTEST = re.compile(r"\(\d+ of \d+ Precincts Reported\)$")
_MO_DATE_YEAR = re.compile(r"\b[A-Z][a-z]+ \d{1,2}, (\d{4})\b")


def _mo_parties(header: str, *, where: str) -> list[str]:
    """The party of each vote column, from the header row (party names can be two words)."""
    parties, rest = [], header.strip()
    while rest:
        low = rest.lower()
        party = next((p for p in _MO_PARTIES if low == p.lower() or low.startswith(p.lower() + " ")), None)
        if party is None:
            raise ValueError(f"{where}: unknown party in header {header!r}")
        parties.append(party)
        rest = rest[len(party) :].strip()
    return parties


def _mo_confirm_order(tables: Sequence[dict], labels: Sequence[Sequence], *, where: str) -> None:
    """Refuse a page of several tables unless a county row confirms which contest is which.

    Contest names are printed apart from the tables and not always in table order (the
    2026 file prints ``District 12`` then ``District 10`` under two state senate tables that
    come the other way round), so on a page with more than one table the order alone is not
    relied on. In the 2024 and the 2026 file the only such page with a federal contest
    holds the U.S. House District 1 and District 2 tables, and in both files the ``St. Louis
    City`` row is in the District 1 table and in no other U.S. House table (the city is not
    split between districts). So the one accepted case is: two tables, both named U.S.
    Representative, exactly one with a ``St. Louis City`` row, and that one named District 1.
    Statewide tables print the row as well, so it confirms nothing beside another office;
    any other page of several tables that names a federal contest is refused.
    """
    county, district = _MO_ANCHOR
    anchored = [k for k, table in enumerate(tables) if any(name == county for name, _ in table["rows"])]
    if (
        len(tables) != 2
        or any(office != "U.S. Representative" for office, _ in labels)
        or len(anchored) != 1
        or labels[anchored[0]][1] != district
    ):
        raise ValueError(
            f"{where}: {len(tables)} tables share the page and no {county} row confirms which contest "
            f"name belongs to which (only U.S. Representative District {district} beside one other "
            "district can be told apart)"
        )


def missouri_county_pages(pages: Sequence[Sequence[str]], *, source: str = "") -> list[dict[str, object]]:
    """The Missouri "results by county" PDF text layer, one row per U.S. House / Senate contest.

    Every page repeats a party header row and a candidate-name row ending ``Total`` for each
    table on it, then county rows and, where the table ends, a ``Total`` row. The contest
    name (``U.S. Representative`` then ``District N``) is printed apart from its table, so
    on each page the tables and the names are paired in the order they appear, and a page
    whose counts differ is refused. A page with one table has one name, so its pairing is
    not in doubt; a page with several tables is read only when ``_mo_confirm_order`` can
    confirm the order from a county row. A table may continue over several pages. For a
    federal contest every column must add up over the counties to the printed ``Total`` row.
    """
    contests: dict[tuple[str, int | None], dict] = {}
    for number, lines in enumerate(pages, start=1):
        where = f"{source} page {number}"
        body = [ln.strip() for ln in lines if ln.strip() and not _MO_FURNITURE.match(ln.strip())]
        tables: list[dict] = []
        labels: list[list] = []
        i = 0
        while i < len(body):
            line = body[i]
            names = _MO_NAMES.match(body[i + 1]) if i + 1 < len(body) else None
            if names and not _MO_COUNTY.match(line) and not _MO_NAMES.match(line):
                tables.append({"header": line, "names": names["names"], "rows": [], "total": None})
                if names["label"].strip():
                    labels.append([names["label"].strip(), None])
                i += 2
                continue
            county = _MO_COUNTY.match(line)
            if (numbered := _MO_DISTRICT.match(line)) and labels and labels[-1][1] is None:
                labels[-1][1] = int(numbered.group(1))
            elif county and tables:
                votes = [int(v) for v in county["votes"].split()]
                if county["name"] == "Total":
                    tables[-1]["total"] = votes
                else:
                    tables[-1]["rows"].append((county["name"], votes))
            else:
                labels.append([line, None])
            i += 1
        if not any(office in _MO_FEDERAL for office, _ in labels):
            continue
        if len(tables) != len(labels):
            raise ValueError(f"{where}: {len(tables)} tables but {len(labels)} contest names")
        for office, district in labels:
            if office in _MO_FEDERAL and (_MO_FEDERAL[office] == "us_house") != (district is not None):
                raise ValueError(f"{where}: {office} with district {district!r}")
        if len(tables) > 1:
            _mo_confirm_order(tables, labels, where=where)
        for table, (office, district) in zip(tables, labels, strict=True):
            if office not in _MO_FEDERAL:
                continue
            key = (_MO_FEDERAL[office], district)
            contest = contests.setdefault(
                key, {"header": table["header"], "names": table["names"], "rows": [], "total": None}
            )
            if (contest["header"], contest["names"]) != (table["header"], table["names"]):
                raise ValueError(f"{where}: {office} {district or ''} continues under different candidates")
            if contest["total"] is not None:
                raise ValueError(f"{where}: {office} {district or ''} continues after its Total row")
            contest["rows"].extend(table["rows"])
            contest["total"] = table["total"]
    rows = []
    for (office, district), contest in contests.items():
        where = f"{source} {office} {district or ''}".strip()
        parties = _mo_parties(contest["header"], where=where)
        total = contest["total"]
        if total is None or len(total) != len(parties) + 1 or not contest["rows"]:
            raise ValueError(f"{where}: needs county rows and a Total row with {len(parties) + 1} columns")
        counties = [name for name, _ in contest["rows"]]
        if len(set(counties)) != len(counties) or any(len(v) != len(total) for _, v in contest["rows"]):
            raise ValueError(f"{where}: repeated county or a row of the wrong width")
        sums = [sum(v[k] for _, v in contest["rows"]) for k in range(len(total))]
        if sums != total or sum(total[:-1]) != total[-1]:
            raise ValueError(f"{where}: counties do not add up to the printed Total row")
        frame = pd.DataFrame({"party": parties, "votes": total[:-1]})
        rows.append(from_candidates(frame, state_po="MO", office=office, district_num=district))
    return rows


def missouri_printed(lines: Sequence[str], *, source: str = "") -> tuple[set[int], set[str]]:
    """The election years and status words a Missouri results PDF prints about itself.

    The "Results by County" layout heads every page ``Missouri Office of Secretary of State /
    OFFICIAL RESULTS / General Election - November 3, 2026``. The "Grand Totals" layout opens
    ``Official Election Returns / State of Missouri - General Election, November 05, 2024,
    Tuesday, November 5, 2024``; the line after it (``As announced by the Board of State
    Canvassers on ...``) dates the announcement, not the election, and is not read. A file
    with the marks of a layout but without a readable date or status word gives empty sets.
    """
    body = [text for text in (" ".join(ln.split()) for ln in lines) if text]
    years: set[int] = set()
    labels: set[str] = set()
    if "Missouri Office of Secretary of State" in body:
        for text in body:
            if date := _MO_COUNTY_DATE.match(text):
                years.add(int(date.group(1)))
            elif status := _MO_COUNTY_STATUS.match(text):
                labels.add("unofficial" if status.group(1) else "official")
    elif any(_MO_TOTALS_HEAD.match(text) or _MO_TOTALS_CONTEST.search(text) for text in body):
        for text in body:
            if head := _MO_TOTALS_HEAD.match(text):
                years.update(int(year) for year in _MO_DATE_YEAR.findall(head.group(1)))
            elif status := _MO_TOTALS_STATUS.match(text):
                labels.add(status.group(1).lower())
    else:
        raise ValueError(f"{source}: neither Missouri results layout")
    return years, labels


@register_printed_facts("MO")
def missouri_printed_facts(paths: Sequence[Path]) -> dict[str, object]:
    """Election year(s) and status word of the Missouri PDFs, whichever layout each is in.

    The years of every file and page are pooled, and one ``unofficial`` among the status
    words makes the label ``unofficial``: the files are only as final as the least final.
    """
    from pypdf import PdfReader

    years: set[int] = set()
    labels: set[str] = set()
    for path in paths:
        lines = [ln for page in PdfReader(path).pages for ln in (page.extract_text() or "").splitlines()]
        file_years, file_labels = missouri_printed(lines, source=path.name)
        years |= file_years
        labels |= file_labels
    facts: dict[str, object] = {}
    if years:
        facts["election_years"] = years
    if labels:
        facts["label"] = "unofficial" if "unofficial" in labels else "official"
    return facts
