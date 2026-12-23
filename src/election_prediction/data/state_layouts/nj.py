"""New Jersey: Division of Elections "Official List" results PDFs (U.S. House, U.S. Senate).

One PDF per office (``<year>-official-general-results-us-house.pdf`` and ``...-us-senate.pdf``).
Each candidate is a block: a name line carrying the candidate's address (which may wrap),
a party line, one ``COUNTY SLOGAN tally`` row per county and a ``Total N`` line. A House
district opens with ``<Ordinal> Congressional District: ... Counties`` and closes with the
district total printed as ``N`` glued to ``Total``; the Senate PDF prints no contest total.
The last page gives ``Total Candidates N``.

Only the party line, the county tallies and the totals are read: a candidate's address is
never extracted. Every candidate's counties must add up to the candidate's total, every
district to its printed total, and the number of candidates to the count the PDF prints.
The party line is whatever line sits directly above a candidate's first county row, so it
is checked against the list's own ``Candidate Totals for Party`` table: the candidates read
under each party must be as many as the table prints for it.

Because the PDFs print addresses, they do not belong in the aggregate-only evidence store.
``without_addresses`` gives the same text layer with every name-and-address line replaced
by a fixed marker; the parser reads that ``.txt`` rendition exactly as it reads the PDF.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Sequence
from pathlib import Path

import pandas as pd

from ..state_extraction import from_candidates, party_bucket, register, register_printed_facts

_COUNTIES = sorted(
    (
        "ATLANTIC BERGEN BURLINGTON CAMDEN CUMBERLAND ESSEX GLOUCESTER HUDSON HUNTERDON MERCER MIDDLESEX "
        "MONMOUTH MORRIS OCEAN PASSAIC SALEM SOMERSET SUSSEX UNION WARREN"
    ).split()
    + ["CAPE MAY"],
    key=len,
    reverse=True,
)
_ORDINALS = {
    word: number
    for number, word in enumerate(
        "First Second Third Fourth Fifth Sixth Seventh Eighth Ninth Tenth Eleventh Twelfth Thirteenth "
        "Fourteenth Fifteenth".split(),
        start=1,
    )
}
_OFFICES = {"Candidates for House of Representatives": "us_house", "Candidates for US Senate": "us_senate"}
_DISTRICT = re.compile(r"^(\w+) Congressional District:")
_DISTRICT_END = re.compile(r"\bCount(y|ies)$")
_TALLY = re.compile(r"(?:^|\s)(\d{1,3}(?:,\d{3})*)$")
_CANDIDATE_TOTAL = re.compile(r"^Total (\d{1,3}(?:,\d{3})*)$")
_CONTEST_TOTAL = re.compile(r"^(\d{1,3}(?:,\d{3})*)Total$")
_CANDIDATE_COUNT = re.compile(r"^Total Candidates (\d+)$")
_PARTY_COUNT = re.compile(r"^(.+) (\d+)$")
_ELECTION = re.compile(r"^For [A-Z ]*ELECTION \d{2}/\d{2}/(\d{4}) Election, ")
_STATUS = re.compile(r"(?:^|[\d ])(Official|Unofficial) List$")
_FURNITURE = re.compile(
    r"^((\d{2}/\d{2}/\d{4} )?Page \d+ of \d+(Official List)?|(\d{2}/\d{2}/\d{4} )?Official List"
    r"|\d{2}/\d{2}/\d{4}|TallySloganCountyPartyName Address"
    r"|For [A-Z ]*ELECTION \d{2}/\d{2}/\d{4} Election, .*)$"
)


def _number(text: str) -> int:
    return int(text.replace(",", ""))


def _county(text: str) -> str | None:
    return next((c for c in _COUNTIES if text.startswith(c + " ")), None)


def _candidate(block: list[str], total: int, *, where: str) -> dict[str, object]:
    """Party, votes and heading lines of one candidate block.

    The heading is every line above the first county row: the name and address lines, which
    are not looked at, and last the party line. A county row starts with a county name and
    ends with a tally (a long slogan wraps over up to three more lines). When a block runs onto the
    next page the heading is printed again; those repeated lines are skipped.
    """
    heading: list[str] = []
    tally_sum, counties, i = 0, 0, 0
    while i < len(block):
        line = block[i]
        i += 1
        if counties and line in heading:
            continue
        if _county(line) and len(heading) >= 2:
            # A long slogan wraps, and can push the tally onto a line of its own.
            text, k = line, i
            while (
                _TALLY.search(text) is None
                and k < len(block)
                and k - i < 3
                and not _county(block[k])
                and block[k] not in heading
            ):
                text, k = f"{text} {block[k]}", k + 1
            if tally := _TALLY.search(text):
                tally_sum += _number(tally.group(1))
                counties += 1
                i = k
                continue
        if counties:
            raise ValueError(f"{where}: unexpected text among the county rows")
        heading.append(line)
    if not counties or tally_sum != total:
        raise ValueError(f"{where}: county rows add up to {tally_sum}, printed candidate total {total}")
    return {"party": heading[-1], "votes": total, "heading": heading}


REMOVED = "(candidate name and address line removed)"


def _contests(lines: Sequence[str], *, source: str) -> tuple[str, dict[int | None, dict]]:
    """The office and every contest (candidates with party, votes and heading lines) of one list."""
    office: str | None = None
    contests: dict[int | None, dict] = {}
    current: dict | None = None
    block: list[str] = []
    printed_candidates: int | None = None
    printed_parties: dict[str, int] | None = None  # the "Candidate Totals for Party" table
    in_party_table = False
    body = [" ".join(ln.split()) for ln in lines]
    i = 0
    while i < len(body):
        line = body[i]
        i += 1
        if not line or _FURNITURE.match(line):
            continue
        if line.startswith("Candidates for") and line not in _OFFICES:
            # A second list in the file (an unexpired term, say) is not added to the regular contest.
            raise ValueError(f"{source}: unknown list heading {line!r}")
        if line in _OFFICES:
            if office not in (None, _OFFICES[line]):
                raise ValueError(f"{source}: both House and Senate lists in one file")
            office = _OFFICES[line]
            if office == "us_senate" and current is None:
                current = contests.setdefault(None, {"candidates": [], "total": None})
            continue
        if count := _CANDIDATE_COUNT.match(line):
            printed_candidates = int(count.group(1))
            in_party_table = False
            continue
        if line == "Candidate Totals for Party":
            if printed_parties is not None:
                raise ValueError(f"{source}: 'Candidate Totals for Party' appears twice")
            # The per-party candidate counts that follow are not results; they are kept to check the parties.
            current, printed_parties, in_party_table = None, {}, True
            continue
        if in_party_table and printed_parties is not None:
            entry = _PARTY_COUNT.match(line)
            if entry is None or entry.group(1) in printed_parties:
                raise ValueError(f"{source}: unreadable line in 'Candidate Totals for Party'")
            printed_parties[entry.group(1)] = int(entry.group(2))
            continue
        if district := _DISTRICT.match(line):
            if district.group(1) not in _ORDINALS:
                raise ValueError(f"{source}: unknown district {line!r}")
            while not _DISTRICT_END.search(line):  # the list of counties may wrap
                if i >= len(body):
                    raise ValueError(f"{source}: the {district.group(1)} district heading is cut off")
                line, i = body[i], i + 1
            number = _ORDINALS[district.group(1)]
            previous = contests.get(number)
            if previous is not None and previous["total"] is not None:
                raise ValueError(f"{source}: district {number} appears again after its total")
            # A district that runs onto the next page repeats its heading; a candidate
            # block cut by the page break keeps the rows already read.
            if previous is None:
                block = []
            current = contests.setdefault(number, {"candidates": [], "total": None})
            continue
        if current is None:
            continue
        where = f"{source} {office} {next(k for k, v in contests.items() if v is current) or ''}".strip()
        if total := _CONTEST_TOTAL.match(line):
            # Only the last candidate's heading, repeated on a new page, may come before it.
            last = current["candidates"][-1]["heading"] if current["candidates"] else []
            if any(leftover not in last for leftover in block):
                raise ValueError(f"{where}: text between the last candidate and the district total")
            current["total"], block = _number(total.group(1)), []
        elif total := _CANDIDATE_TOTAL.match(line):
            current["candidates"].append(_candidate(block, _number(total.group(1)), where=where))
            block = []
        else:
            block.append(line)
    if office is None or not contests:
        raise ValueError(f"{source}: not a New Jersey 'Candidates for ...' results list")
    parsed = sum(len(c["candidates"]) for c in contests.values())
    if printed_candidates is None or parsed != printed_candidates:
        raise ValueError(f"{source}: read {parsed} candidates, the list says {printed_candidates}")
    _check_parties(contests, printed_parties or {}, source=source)
    return office, contests


def _check_parties(contests: dict[int | None, dict], printed: dict[str, int], *, source: str) -> None:
    """Raise unless the candidates read under each party are as many as the list's own table says.

    A party line that is not in the table is counted, not quoted: when the line above the
    county rows is not the party line, it may be a line of the candidate's address.
    """
    read = Counter(str(c["party"]) for contest in contests.values() for c in contest["candidates"])
    unlisted = sum(n for party, n in read.items() if party not in printed)
    differing = {party: (read[party], n) for party, n in printed.items() if read[party] != n}
    if unlisted or differing:
        raise ValueError(
            f"{source}: candidates per party differ from 'Candidate Totals for Party' "
            f"(read, printed): {differing}; {unlisted} under a line the table does not list"
        )


def new_jersey_lines(lines: Sequence[str], *, source: str = "") -> list[dict[str, object]]:
    """One "Official List" text layer, one race row per contest in it."""
    office, contests = _contests(lines, source=source)
    rows = []
    for district, contest in contests.items():
        where = f"{source} {office} {district or ''}".strip()
        votes = sum(int(c["votes"]) for c in contest["candidates"])
        if not contest["candidates"]:
            raise ValueError(f"{where}: no candidates")
        if office == "us_house" and contest["total"] != votes:
            raise ValueError(f"{where}: candidates add up to {votes}, printed total {contest['total']}")
        # A general election has one nominee per major party. Two on one line means a second
        # list (an unexpired term, say) was read into this contest; a Senate list prints no
        # contest total that would show it.
        majors = Counter(party_bucket(c["party"]) for c in contest["candidates"])
        if majors["DEMOCRAT"] > 1 or majors["REPUBLICAN"] > 1:
            raise ValueError(f"{where}: more than one candidate on a major-party line")
        frame = pd.DataFrame(contest["candidates"])[["party", "votes"]]
        rows.append(from_candidates(frame, state_po="NJ", office=office, district_num=district))
    return rows


def without_addresses(lines: Sequence[str], *, source: str = "") -> list[str]:
    """The text layer with every candidate name-and-address line replaced by ``REMOVED``.

    Those are a candidate block's heading lines other than the party line. The result
    parses to the same rows, which is checked before it is returned.
    """
    body = [" ".join(ln.split()) for ln in lines]
    _office, contests = _contests(body, source=source)
    private = {
        line for contest in contests.values() for c in contest["candidates"] for line in c["heading"][:-1]
    }
    kept = [REMOVED if line in private else line for line in body]
    if new_jersey_lines(kept, source=source) != new_jersey_lines(body, source=source):
        raise ValueError(f"{source}: the rendition without addresses does not parse to the same rows")
    return kept


def _text_layer(path: Path) -> list[str]:
    if path.suffix.lower() == ".txt":  # a rendition written by ``without_addresses``
        return path.read_text(encoding="utf-8").splitlines()
    from pypdf import PdfReader

    return [ln for page in PdfReader(path).pages for ln in (page.extract_text() or "").splitlines()]


@register("NJ")
def new_jersey(paths: Sequence[Path]) -> pd.DataFrame:
    """The U.S. House list and, in a Senate year, the U.S. Senate list (PDF or address-free text)."""
    rows: list[dict[str, object]] = []
    for path in paths:
        rows.extend(new_jersey_lines(_text_layer(path), source=path.name))
    return pd.DataFrame(rows)


@register_printed_facts("NJ")
def new_jersey_printed_facts(paths: Sequence[Path]) -> dict[str, object]:
    """The election year and status word the lists print in their page footers.

    The year is read only from the ``For GENERAL ELECTION mm/dd/yyyy Election, ...`` line,
    never from the print date beside it; the status from ``Official List``. A list that
    carries neither line contributes nothing. The address-free rendition of the 2024
    Senate list is one that gives no year: it has the removal marker where its election
    line would be.
    """
    years: set[int] = set()
    labels: set[str] = set()
    for path in paths:
        body = [" ".join(ln.split()) for ln in _text_layer(path)]
        if not any(line in _OFFICES for line in body):
            raise ValueError(f"{path.name}: not a New Jersey 'Candidates for ...' results list")
        years.update(int(m.group(1)) for line in body if (m := _ELECTION.match(line)))
        labels.update(m.group(1).lower() for line in body if (m := _STATUS.search(line)))
    facts: dict[str, object] = {}
    if years:
        facts["election_years"] = years
    if len(labels) == 1:
        facts["label"] = labels.pop()
    return facts
