"""Alaska: Division of Elections "Election Summary Report" PDF and "RCV Detailed Report" PDFs.

The summary report prints each contest as a ``Candidate / Party / Total`` block (one
value per text line: name, party when there is one, votes, percentage), then ``Total
Votes`` and, after the turnout lines, the contest name. These are first-choice counts.

Alaska decides its general elections by ranked-choice voting, and a ranked-choice contest
is recorded in two parts. The votes of a race row are always the summary's first-choice
votes, candidates of one party added together: that is how the certified history holds
Alaska (2022 and 2024 U.S. House), so it is the basis the two-party share is compared on.
The winner is a separate fact. A first-choice majority settles a contest in the first
round, so the summary alone gives the result (``election_round`` ``general``). Without a
majority the summary alone is only the first round: the row is marked ``first_round`` and
unresolved, with no winner, because the first-choice leader is not necessarily elected.
When the contest's "RCV Detailed Report" is supplied as well, the row keeps the
first-choice votes and takes its winner from the report's last round: the party the
summary prints for the candidate the report says ``is elected`` (``rcv_first_choice``,
resolved). The RCV report prints no party, so it is read only beside the summary.

None of the report's vote counts goes into the row. Its round 1 is not the summary's
first-choice count: the tabulation leaves out rankings for write-in candidates and passes
over a single skipped ranking, so a ballot whose first ranking is a write-in or is left
empty counts in round 1 for the next candidate it ranks. Every candidate therefore has at
least the summary's votes in round 1. The last round holds only the candidates still
continuing, so a party eliminated earlier has no votes there at all.

The reader refuses instead of guessing: a report whose candidates are not the summary's
(its write-in line aside), a report whose round 1 gives a candidate fewer votes than the
summary's first choices or holds more ballots than the summary says were cast (the two
files are then not of the same count, and a summary saved before the count was finished
would give partial votes beside the final winner), and a report that elects a candidate
who is neither a Democrat nor a Republican (how a two-party first-choice share is scored
beside such a winner is the operator's decision).
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from pathlib import Path
from typing import NamedTuple

import pandas as pd

from ..state_extraction import from_candidates, party_bucket, register, register_printed_facts

_OFFICES = {"U.S. Senator": ("us_senate", None), "U.S. Representative": ("us_house", 0)}
_COUNT = re.compile(r"^\d{1,3}(,\d{3})*$")
_PERCENT = re.compile(r"^\d{1,3}\.\d\d%$")
_REPORTED = re.compile(r"^\(\d{1,3}\.\d\d%\)$")
_STATUS = re.compile(r"^(un)?official( recount)? results$", re.IGNORECASE)
_YEAR = re.compile(r"^\d{4}$")
_DATE = re.compile(r"^[A-Z][a-z]+ \d{1,2} ?, (\d{4})$")
#: The summary's line for all write-in votes together, which the RCV report does not list.
_WRITE_IN = "Write-in"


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


def times_cast(lines: Sequence[str]) -> dict[str, int]:
    """The ballots cast (``Times Cast``) printed in each federal contest's block of a summary."""
    cast: dict[str, int] = {}
    body = _clean(lines)
    in_block: int | None = None
    for text, following in zip(body, [*body[1:], ""], strict=True):
        if text == "Total Votes":
            in_block = None  # a block without the line does not take the one before it
        elif text == "Times Cast" and _COUNT.match(following):
            in_block = _number(following)
        elif text in _OFFICES and in_block is not None:
            cast[text] = in_block
    return cast


class RankedChoiceReport(NamedTuple):
    """What is read from one RCV Detailed Report."""

    contest: str
    #: Round 1 votes of every candidate the report lists.
    first_round: dict[str, int]
    #: Last-round votes of the candidates still continuing.
    final_round: dict[str, int]
    #: The candidate the report says ``is elected``.
    elected: str
    #: Every ballot of round 1: the continuing ones and the blank, exhausted and overvoted ones.
    ballots: int


def rcv_report(lines: Sequence[str], *, source: str = "") -> RankedChoiceReport:
    """An RCV Detailed Report: its contest, round 1, last round and elected candidate.

    Each round is a ``Round`` line, its number, the ``Candidate / Votes / Percentage``
    headings and one entry per candidate up to ``Continuing Ballots Total``. The last round
    read is only the result if no round was missed, so a ``Round`` line that does not start
    a readable table (its number or headings pushed away by a page top, say) is refused,
    the numbers must run from 1 without a gap, and the elected candidate must hold more
    than half of the last round's continuing votes. An exact tie in the last round, which
    the state would settle by lot, is refused as well. Blank, exhausted and overvoted
    ballots are not candidate votes and are left out.
    """
    body = _clean(lines)
    if "RCV Detailed Report" not in body or "General Election" not in body:
        raise ValueError(f"{source}: not an RCV Detailed Report")
    contest = body[body.index("General Election") + 1]
    rounds: list[dict[str, int]] = []
    ballots = 0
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
            if len(rounds) == 1:
                end = next((k for k in range(i, len(body)) if body[k] == "Round"), len(body))
                at = next((k for k in range(i, end - 1) if body[k] == "Non Transferable Total"), None)
                if at is None or not _COUNT.match(body[at + 1]):
                    raise ValueError(f"{source}: round 1 has no readable Non Transferable Total")
                ballots = sum(votes.values()) + _number(body[at + 1])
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
    return RankedChoiceReport(contest, rounds[0], final, elected[0], ballots)


def final_round_winner(
    candidates: Sequence[dict[str, object]], report: RankedChoiceReport, *, source: str = ""
) -> str:
    """The party, DEMOCRAT or REPUBLICAN, of the candidate a contest's RCV report elects.

    The report prints no party, so the elected candidate takes the party the summary
    prints beside the same name. The report has to be of the same count as the summary:
    its candidates are the summary's, every one but the write-in line, and none has fewer
    votes in round 1 than the summary's first choices (round 1 adds ballots whose first
    ranking was a write-in or left empty; it takes none away). The reverse, a summary
    behind the report, is ``check_ballots``. A winner who is neither a Democrat nor a Republican
    is refused, not recorded: the row holds a two-party first-choice share, and how that
    is scored beside such a winner has not been decided.
    """
    frame = pd.DataFrame(list(candidates))
    names = frame["name"].astype(str)
    parties = dict(zip(names, frame["party"].astype(str), strict=True))
    first_choice = dict(zip(names, frame["votes"].astype(int), strict=True))
    listed = set(report.first_round)
    if len(parties) != len(frame) or listed - set(parties) or set(parties) - listed - {_WRITE_IN}:
        raise ValueError(f"{source}: RCV candidates do not match the summary's")
    short = [name for name, votes in report.first_round.items() if votes < first_choice[name]]
    if short:
        raise ValueError(
            f"{source}: round 1 of the RCV report gives {len(short)} candidate(s) fewer votes than "
            "the summary's first choices; the two reports are not of the same count"
        )
    printed = parties[report.elected]
    winner = party_bucket(printed)
    if winner == "OTHER":
        raise ValueError(
            f"{source}: the candidate the RCV report elects is listed by the summary as "
            f"{printed or 'no party'}, neither a Democrat nor a Republican; a two-party "
            "first-choice share beside such a winner needs the operator's decision, so no row is written"
        )
    return winner


def check_ballots(cast: dict[str, int], reports: Sequence[RankedChoiceReport], *, source: str = "") -> None:
    """Refuse a summary that counts fewer ballots than an RCV report beside it.

    A summary saved while the count was still running would otherwise give its partial
    first choices together with the final winner. Round 1 cannot hold more ballots than
    were cast. It may hold fewer (2024: 335,853 of 340,981; 2026: all 290,483), so a
    summary that is behind by less than that difference is not noticed here.
    """
    for report in reports:
        printed = cast.get(report.contest)
        if printed is None or report.ballots > printed:
            says = "no Times Cast" if printed is None else f"{printed:,} times cast"
            raise ValueError(
                f"{source} {report.contest}: round 1 of the RCV report holds {report.ballots:,} ballots "
                f"and the summary prints {says}; the two reports are not of the same count"
            )


def alaska_rows(
    summary: dict[str, list[dict[str, object]]],
    reports: Sequence[RankedChoiceReport],
    *,
    source: str = "",
) -> list[dict[str, object]]:
    """One race row per federal contest of the summary.

    The votes are the summary's first choices in every case. The winner is the first-choice
    majority holder or, when the contest's RCV report is supplied, the winner of that
    report's last round; without either the row has no winner.
    """
    by_contest = {report.contest: report for report in reports}
    if len(by_contest) != len(reports) or set(by_contest) - set(summary):
        raise ValueError(f"{source}: an RCV report has no matching contest in the summary, or two share one")
    rows = []
    for name, candidates in summary.items():
        office, district = _OFFICES[name]
        frame = pd.DataFrame(candidates)
        row = from_candidates(frame[["party", "votes"]], state_po="AK", office=office, district_num=district)
        if name in by_contest:
            winner = final_round_winner(candidates, by_contest[name], source=f"{source} {name}".strip())
            row.update(winner_party=winner, election_round="rcv_first_choice", outcome_resolved=True)
        else:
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
    """The Election Summary Report and, for a contest without a first-choice majority, its RCV report.

    The summary supplies every row's votes; an RCV report supplies only its contest's winner.
    """
    from pypdf import PdfReader

    summary: dict[str, list[dict[str, object]]] | None = None
    cast: dict[str, int] = {}
    reports = []
    for path in paths:
        lines = [ln for page in PdfReader(path).pages for ln in (page.extract_text() or "").splitlines()]
        if any(ln.strip() == "RCV Detailed Report" for ln in lines[:40]):
            reports.append(rcv_report(lines, source=path.name))
        elif summary is None:
            summary = summary_contests(lines, source=path.name)
            cast = times_cast(lines)
        else:
            raise ValueError("AK: more than one summary report")
    if summary is None:
        raise ValueError("AK: the Election Summary Report is needed (the RCV report prints no party)")
    source = " + ".join(p.name for p in paths)
    rows = alaska_rows(summary, reports, source=source)
    check_ballots(cast, reports, source=source)
    return pd.DataFrame(rows)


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
