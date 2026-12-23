"""Alaska: Division of Elections "Election Summary Report" PDF and "RCV Detailed Report" PDFs.

The summary report prints each contest as a ``Candidate / Party / Total`` block (one
value per text line: name, party when there is one, votes, percentage), then ``Total
Votes`` and, after the turnout lines, the contest name. These are first-choice counts.

Alaska decides its general elections by ranked-choice voting. A first-choice majority
settles a contest in the first round, so the summary alone gives the result
(``election_round`` ``general``). Without a majority the summary is only the first round:
the row is marked ``first_round`` and unresolved, with no winner. When the contest's "RCV
Detailed Report" is supplied as well, its last round replaces the first-choice row
(``rcv_final``): votes of the candidates still continuing, by the party the summary
gives each of them, and the candidate the report says ``is elected``. Blank, exhausted
and overvoted ballots are not candidate votes and are left out. The RCV report prints
no party, so it is read only beside the summary.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from pathlib import Path

import pandas as pd

from ..state_extraction import from_candidates, register, register_printed_facts

_OFFICES = {"U.S. Senator": ("us_senate", None), "U.S. Representative": ("us_house", 0)}
_COUNT = re.compile(r"^\d{1,3}(,\d{3})*$")
_PERCENT = re.compile(r"^\d{1,3}\.\d\d%$")
_REPORTED = re.compile(r"^\(\d{1,3}\.\d\d%\)$")
_STATUS = re.compile(r"^(un)?official( recount)? results$", re.IGNORECASE)
_YEAR = re.compile(r"^\d{4}$")
_DATE = re.compile(r"^[A-Z][a-z]+ \d{1,2} ?, (\d{4})$")


def _number(text: str) -> int:
    return int(text.replace(",", ""))


def _clean(lines: Sequence[str]) -> list[str]:
    return [text for text in (" ".join(ln.split()) for ln in lines) if text]


def summary_contests(lines: Sequence[str], *, source: str = "") -> dict[str, list[dict[str, object]]]:
    """Every federal contest of a summary report: name -> candidates (``name``, ``party``, ``votes``).

    A contest's name is printed after its block, behind the ``(nn.nn%)`` precincts-reported
    marker, so a block is known to be federal only once it has been read to its name. The
    reader therefore relies on a federal name appearing nowhere else in the report: every
    line that is exactly a federal contest's name has to be the name of a block that was
    read, and one that is not (its block lacks the ``Total Votes`` line or the reported
    marker) is refused. Blocks of other contests are skipped, readable or not.
    """
    body = _clean(lines)
    contests: dict[str, list[dict[str, object]]] = {}
    named: set[int] = set()  # where the name lines of the federal blocks that were read are
    i = 0
    while i + 2 < len(body):
        if body[i : i + 3] != ["Candidate", "Party", "Total"]:
            i += 1
            continue
        i += 3
        # Blocks of other contests (a ballot measure, a judge's retention) may be laid out
        # differently; only a federal contest's block has to be readable.
        candidates: list[dict[str, object]] = []
        counts: list[tuple[int, str]] = []  # votes and printed percentage of each candidate
        readable = True
        while i < len(body) and body[i] not in ("Total Votes", "Candidate"):
            name, i = body[i], i + 1
            party = ""
            if i < len(body) and not _COUNT.match(body[i]):
                party, i = body[i], i + 1
            if i + 1 >= len(body) or not _COUNT.match(body[i]) or not _PERCENT.match(body[i + 1]):
                readable = False
                while i < len(body) and body[i] not in ("Total Votes", "Candidate"):
                    i += 1
                break
            counts.append((_number(body[i]), body[i + 1]))
            candidates.append({"name": name, "party": party, "votes": counts[-1][0], "pct": counts[-1][1]})
            i += 2
        if i + 1 >= len(body) or body[i] != "Total Votes" or not _COUNT.match(body[i + 1]):
            continue
        total, i = _number(body[i + 1]), i + 2
        # The contest name follows the block's "Precincts Reported: n of n (100.00%)" lines.
        while i < len(body) and not _REPORTED.match(body[i]) and body[i] != "Candidate":
            i += 1
        name = body[i + 1] if i + 1 < len(body) and _REPORTED.match(body[i]) else ""
        if name not in _OFFICES:
            continue
        named.add(i + 1)
        if name in contests or not readable:
            raise ValueError(f"{source}: {name} is printed twice or its block is unreadable")
        if sum(votes for votes, _ in counts) != total:
            raise ValueError(f"{source} {name}: candidates do not add up to Total Votes")
        for votes, pct in counts:
            if abs(100 * votes / max(total, 1) - float(pct[:-1])) > 0.0051:
                raise ValueError(f"{source} {name}: a printed percentage does not match its votes")
        contests[name] = candidates
    for k, text in enumerate(body):
        if text in _OFFICES and k not in named:
            raise ValueError(
                f"{source}: {text} is printed, but its block has no Total Votes line or no reported marker"
            )
    return contests


def rcv_final(lines: Sequence[str], *, source: str = "") -> tuple[str, dict[str, int], str]:
    """An RCV Detailed Report: (contest name, last-round votes of continuing candidates, elected).

    Each round is a ``Round`` line, its number, the ``Candidate / Votes / Percentage``
    headings and one entry per candidate up to ``Continuing Ballots Total``. The last round
    read is only the result if no round was missed, so a ``Round`` line that does not start
    a readable table (its number or headings pushed away by a page top, say) is refused,
    the numbers must run from 1 without a gap, and the elected candidate must hold more
    than half of the last round's continuing votes. An exact tie in the last round, which
    the state would settle by lot, is refused as well.
    """
    body = _clean(lines)
    if "RCV Detailed Report" not in body or "General Election" not in body:
        raise ValueError(f"{source}: not an RCV Detailed Report")
    contest = body[body.index("General Election") + 1]
    rounds: list[dict[str, int]] = []
    i = 0
    while i < len(body):
        if body[i] == "Round":
            if body[i + 2 : i + 5] != ["Candidate", "Votes", "Percentage"] or not body[i + 1].isdigit():
                raise ValueError(
                    f"{source}: a Round heading after round {len(rounds)} has no readable table under it"
                )
            if int(body[i + 1]) != len(rounds) + 1:
                raise ValueError(f"{source}: rounds out of order")
            i += 5
            votes: dict[str, int] = {}
            while i < len(body) and body[i] != "Continuing Ballots Total":
                if i + 2 >= len(body) or not _COUNT.match(body[i + 1]) or not _PERCENT.match(body[i + 2]):
                    raise ValueError(f"{source}: unreadable candidate entry in round {len(rounds) + 1}")
                votes[body[i]] = _number(body[i + 1])
                i += 3
            if i + 1 >= len(body) or sum(votes.values()) != _number(body[i + 1]):
                raise ValueError(
                    f"{source}: round {len(rounds) + 1} does not add up to Continuing Ballots Total"
                )
            rounds.append(votes)
        i += 1
    elected = [body[k - 2] for k in range(2, len(body)) if body[k] == "elected" and body[k - 1] == "is"]
    if not rounds or len(elected) != 1:
        raise ValueError(f"{source}: needs at least one round and exactly one elected candidate")
    final = {name: votes for name, votes in rounds[-1].items() if votes > 0}
    if (
        elected[0] not in final
        or final[elected[0]] != max(final.values())
        or set(rounds[0]) != set(rounds[-1])
    ):
        raise ValueError(f"{source}: the elected candidate does not lead the last round")
    if final[elected[0]] * 2 <= sum(final.values()):
        raise ValueError(f"{source}: the elected candidate does not hold a majority of the last round")
    return contest, final, elected[0]


def alaska_rows(
    summary: dict[str, list[dict[str, object]]],
    finals: Sequence[tuple[str, dict[str, int], str]],
    *,
    source: str = "",
) -> list[dict[str, object]]:
    """One race row per federal contest of the summary, with any RCV last round applied."""
    by_contest = {contest: (final, elected) for contest, final, elected in finals}
    if len(by_contest) != len(finals) or set(by_contest) - set(summary):
        raise ValueError(f"{source}: an RCV report has no matching contest in the summary, or two share one")
    rows = []
    for name, candidates in summary.items():
        office, district = _OFFICES[name]
        frame = pd.DataFrame(candidates)
        if name in by_contest:
            final, elected = by_contest[name]
            parties = {str(c["name"]): str(c["party"]) for c in candidates}
            if len(parties) != len(candidates) or set(final) - set(parties):
                raise ValueError(f"{source} {name}: RCV candidates do not match the summary's")
            people = pd.DataFrame([{"name": n, "party": parties[n], "votes": v} for n, v in final.items()])
            row = from_candidates(
                people[["party", "votes"]], state_po="AK", office=office, district_num=district
            )
            lead = from_candidates(
                people[people["name"] == elected][["party", "votes"]],
                state_po="AK",
                office=office,
                district_num=district,
            )
            row.update(winner_party=lead["winner_party"], election_round="rcv_final", outcome_resolved=True)
        else:
            row = from_candidates(
                frame[["party", "votes"]], state_po="AK", office=office, district_num=district
            )
            majority = int(frame["votes"].max()) * 2 > int(frame["votes"].sum())
            row.update(election_round="general" if majority else "first_round", outcome_resolved=majority)
            if not majority:
                row["winner_party"] = None  # a first-choice leader is not a winner
        rows.append(row)
    if not rows:
        raise ValueError(f"{source}: no U.S. Senate or House contest in the summary")
    return rows


@register("AK")
def alaska(paths: Sequence[Path]) -> pd.DataFrame:
    """The Election Summary Report and, for a contest without a first-choice majority, its RCV report."""
    from pypdf import PdfReader

    summary: dict[str, list[dict[str, object]]] | None = None
    finals = []
    for path in paths:
        lines = [ln for page in PdfReader(path).pages for ln in (page.extract_text() or "").splitlines()]
        if any(ln.strip() == "RCV Detailed Report" for ln in lines[:40]):
            finals.append(rcv_final(lines, source=path.name))
        elif summary is None:
            summary = summary_contests(lines, source=path.name)
        else:
            raise ValueError("AK: more than one summary report")
    if summary is None:
        raise ValueError("AK: the Election Summary Report is needed (the RCV report prints no party)")
    return pd.DataFrame(alaska_rows(summary, finals, source=" + ".join(p.name for p in paths)))


def printed_facts_of(lines: Sequence[str], *, source: str = "") -> tuple[set[int], set[str]]:
    """The election years and status words one Alaska report prints about itself.

    The summary's first page ends ``State of Alaska / <year> / GENERAL ELECTION / Election
    Summary Report / <month> / <day> / , / <year> / OFFICIAL RESULTS`` (one value per text
    line); the RCV report's cover prints ``<month> <day>, <year>`` on the line before
    ``General Election`` and ``Official results`` after the contest. The page stamps
    (``11/23/2026 10:54:32 AM``) are print times, not the election's date, and are not read.
    """
    body = _clean(lines)
    years: set[int] = set()
    if "RCV Detailed Report" in body[:40]:
        for k in range(1, len(body)):
            if body[k] == "General Election" and (date := _DATE.match(body[k - 1])):
                years.add(int(date.group(1)))
    elif "Election Summary Report" in body:
        for k in range(1, len(body)):
            if _YEAR.match(body[k - 1]) and body[k].endswith(" ELECTION"):
                years.add(int(body[k - 1]))
            if body[k - 1] == "Election Summary Report" and (date := _DATE.match(" ".join(body[k : k + 4]))):
                years.add(int(date.group(1)))
    else:
        raise ValueError(f"{source}: neither an Election Summary Report nor an RCV Detailed Report")
    return years, {"unofficial" if m.group(1) else "official" for ln in body if (m := _STATUS.match(ln))}


@register_printed_facts("AK")
def alaska_printed_facts(paths: Sequence[Path]) -> dict[str, object]:
    """Election year(s) and status word of the summary and any RCV report read beside it.

    The years of every file are pooled, so a summary of one year beside an RCV report of
    another shows both. The row built from the files is only as final as the least final
    of them: one file printing ``unofficial`` makes the label ``unofficial``.
    """
    from pypdf import PdfReader

    years: set[int] = set()
    labels: set[str] = set()
    for path in paths:
        lines = [ln for page in PdfReader(path).pages for ln in (page.extract_text() or "").splitlines()]
        file_years, file_labels = printed_facts_of(lines, source=path.name)
        years |= file_years
        labels |= file_labels
    facts: dict[str, object] = {}
    if years:
        facts["election_years"] = years
    if labels:
        facts["label"] = "unofficial" if "unofficial" in labels else "official"
    return facts
