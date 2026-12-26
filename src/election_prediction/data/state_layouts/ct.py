"""Connecticut: the Secretary of the State's election-night reporting site, statewide data files.

The public results site loads two JSON files for an election: ``Lookupdata.json`` (office,
party and candidate names) and ``stateVotes_Electiondata.json`` (for each office id, one
``{candidate id: {"V": votes, "TO": percent}}`` entry per ballot line). Both files are
needed. Federal offices are named ``United States Senator`` and ``Representative in
Congress N``.

Connecticut allows cross-endorsement: a candidate nominated by two parties has one ballot
line, and one candidate id, per party. The lines are added per candidate, who counts for
the major party among their lines. The files print no contest total, so the check is that
every line's printed percentage agrees with its share of the lines added up.

A line's party is the ``CD`` code of the candidate's party id in ``partyIds``: ``D`` and
``R`` are the major parties, as both years' files spell them. A party id that is not
listed, a blank code, a major party spelled any other way, or a federal office with
neither a ``D`` nor an ``R`` line is refused, because each would be counted as other votes.

The lookup file prints the election date (``election.DT``, ``MM/DD/YYYY``); neither file
prints a status word.

``Lookupdata.json`` also holds candidate addresses (key ``AD``). They are never read here,
and only a copy with that key removed belongs in the evidence store.
"""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from pathlib import Path

import pandas as pd

from ..state_extraction import from_candidates, party_bucket, register, register_printed_facts

_HOUSE = re.compile(r"^Representative in Congress (\d{1,2})$")
_SENATE = "United States Senator"
_MAJOR = {"D": "DEMOCRAT", "R": "REPUBLICAN"}
_DATE = re.compile(r"(?<!\d)\d{1,2}/\d{1,2}/(\d{4})(?!\d)")


def connecticut_rows(lookup: dict, votes: dict, *, source: str = "") -> list[dict[str, object]]:
    """One race row per U.S. House / Senate office in the two parsed files."""
    offices = {oid: office for entry in lookup["officeList"] for oid, office in entry.items()}
    candidates, parties = lookup["candidateIds"], lookup["partyIds"]
    rows = []
    for oid, office in offices.items():
        name = " ".join(str(office.get("NM", "")).split())
        if house := _HOUSE.match(name):
            kind, district = "us_house", int(house.group(1))
        elif name == _SENATE:
            kind, district = "us_senate", None
        else:
            continue
        where = f"{source} {name}".strip()
        lines = [(cid, line) for entry in votes.get(oid, []) for cid, line in entry.items()]
        if not lines:
            raise ValueError(f"{where}: no votes rows")
        by_candidate: dict[str, dict] = {}
        counted = []
        for cid, line in lines:
            if cid not in candidates:
                raise ValueError(f"{where}: candidate id {cid} is not in the lookup file")
            who = candidates[cid]
            party_id = str(who.get("P"))
            if party_id not in parties:
                raise ValueError(f"{where}: party id {party_id} of candidate id {cid} is not in partyIds")
            code = str(parties[party_id].get("CD") or "").strip()
            if not code:
                raise ValueError(f"{where}: party id {party_id} has no party code")
            if code not in _MAJOR and party_bucket(code) != "OTHER":
                raise ValueError(f"{where}: major party spelled {code!r}, expected D or R")
            count = int(str(line["V"]).replace(",", ""))
            counted.append((count, str(line.get("TO", ""))))
            entry = by_candidate.setdefault(" ".join(str(who["NM"]).split()), {"votes": 0, "codes": set()})
            entry["votes"] += count
            entry["codes"].add(code)
        total = sum(count for count, _ in counted)
        for count, printed in counted:
            if not printed.endswith("%") or abs(100 * count / max(total, 1) - float(printed[:-1])) > 0.0051:
                raise ValueError(
                    f"{where}: a line's printed share {printed!r} does not match the lines added up"
                )
        if not any(code in _MAJOR for entry in by_candidate.values() for code in entry["codes"]):
            raise ValueError(f"{where}: neither a D nor an R line among the candidates")
        people = []
        for entry in by_candidate.values():
            major = sorted(_MAJOR[c] for c in entry["codes"] if c in _MAJOR)
            if len(major) > 1:
                raise ValueError(f"{where}: a candidate is on both major-party lines")
            people.append({"party": major[0] if major else "OTHER", "votes": entry["votes"]})
        rows.append(from_candidates(pd.DataFrame(people), state_po="CT", office=kind, district_num=district))
    if not rows:
        raise ValueError(f"{source}: no U.S. House or Senate office in the lookup file")
    return rows


def _two_files(paths: Sequence[Path]) -> tuple[dict | None, dict | None]:
    """The lookup file and the statewide votes file among ``paths`` (``None`` when absent)."""
    lookup = votes = None
    for path in paths:
        data = json.loads(path.read_bytes().decode("utf-8-sig"))
        if isinstance(data, dict) and "candidateIds" in data and "officeList" in data:
            lookup = data
        elif isinstance(data, dict) and data and all(isinstance(v, list) for v in data.values()):
            votes = data
        else:
            raise ValueError(f"CT: {path.name} is neither the lookup file nor the statewide votes file")
    return lookup, votes


@register("CT")
def connecticut(paths: Sequence[Path]) -> pd.DataFrame:
    """``stateVotes_Electiondata.json`` and ``Lookupdata.json`` of one election, in any order."""
    lookup, votes = _two_files(paths)
    if lookup is None or votes is None:
        raise ValueError("CT: needs both Lookupdata.json and stateVotes_Electiondata.json")
    return pd.DataFrame(connecticut_rows(lookup, votes, source=" + ".join(p.name for p in paths)))


@register_printed_facts("CT")
def connecticut_printed_facts(paths: Sequence[Path]) -> dict[str, object]:
    """The election year in the lookup file: ``election.DT`` and any date in ``election.NM``.

    Both are ``MM/DD/YYYY`` (``NM`` reads ``11/03/2026 -- November 2026 State Election``).
    Every year found is returned, so two dates that disagree are not read as one election.
    """
    lookup, _votes = _two_files(paths)
    election = lookup.get("election") if lookup is not None else None
    if not isinstance(election, dict):
        return {}
    printed = f"{election.get('DT') or ''} | {election.get('NM') or ''}"
    years = {int(year) for year in _DATE.findall(printed)}
    return {"election_years": years} if years else {}
