"""The statewide results page (``resultsSW.aspx``) that New Mexico and South Dakota publish.

Both Secretaries of State run the same vendor site. A saved results page lists each
contest as a heading (``display-results-box-a``), one block per candidate (name and party
in ``display-results-box-d``, votes in ``display-results-box-f``) and a ``total votes``
line (``display-results-box-total``). The page header says ``Official Results`` or
``Unofficial Results``. Candidates must add up to the printed total.

The header also names the election with its date (``GENERAL 2026 November 3, 2026``,
``General Election November 3, 2026``), and a hidden form field ``hidElectionDate`` holds
the same date (``11/3/2026``); ``page_printed_facts`` reads both and the status heading.

This module registers no state; ``nm`` and ``sd`` do.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from pathlib import Path
from typing import NamedTuple

_STATUS = re.compile(r"^(Official|Unofficial) Results$")
_HEADER_DATE = re.compile(r"\b[A-Z][a-z]+ \d{1,2}, (\d{4})\b")
_FIELD_DATE = re.compile(r"^\d{1,2}/\d{1,2}/(\d{4})$")


class Contest(NamedTuple):
    name: str
    candidates: tuple[tuple[str, str, int], ...]  # (name, party, votes)


def _text(node: object) -> str:
    return " ".join(node.get_text(" ").split())  # type: ignore[attr-defined]


def _count(text: str, *, where: str) -> int:
    digits = text.replace(",", "").strip()
    if not digits.isdigit():
        raise ValueError(f"{where}: vote count {text!r} is not a whole number")
    return int(digits)


def _statuses(soup: object) -> set[str]:
    headings = soup.find_all("h1")  # type: ignore[attr-defined]
    return {match.group(1).lower() for h1 in headings if (match := _STATUS.match(_text(h1)))}


def page_label(html: str) -> str:
    """``official`` or ``unofficial``, as the page header states it."""
    from bs4 import BeautifulSoup

    for h1 in BeautifulSoup(html, "html.parser").find_all("h1"):
        if match := _STATUS.match(_text(h1)):
            return match.group(1).lower()
    raise ValueError("results page does not say Official Results or Unofficial Results")


def page_printed_facts(html: str) -> dict[str, object]:
    """The election year(s) and the status word a results page prints about itself.

    The year comes from the dates in the election heading (the ``h2`` beside the status
    heading, in the ``lnkDateHeader`` link) and from the hidden field ``hidElectionDate``;
    every year found is returned, so two dates that disagree are not read as one election.
    The label is given only when the page states one status. A page that prints neither
    gives ``{}``.
    """
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    years: set[int] = set()
    header = soup.find(id="lnkDateHeader")
    for h2 in header.find_all("h2") if header is not None else []:
        years.update(int(year) for year in _HEADER_DATE.findall(_text(h2)))
    field = soup.find("input", id="hidElectionDate")
    if field is not None and (match := _FIELD_DATE.match(str(field.get("value") or "").strip())):
        years.add(int(match.group(1)))
    facts: dict[str, object] = {}
    if years:
        facts["election_years"] = years
    statuses = _statuses(soup)
    if len(statuses) == 1:
        facts["label"] = statuses.pop()
    return facts


def pages_printed_facts(paths: Sequence[Path]) -> dict[str, object]:
    """``page_printed_facts`` over saved pages handed over together: every year found, and
    the status word when the pages that state one agree; pages of two statuses are refused."""
    years: set[int] = set()
    labels: set[object] = set()
    for path in paths:
        facts = page_printed_facts(path.read_text(encoding="utf-8", errors="replace"))
        years |= facts.get("election_years", set())  # type: ignore[arg-type]
        labels |= {facts["label"]} if "label" in facts else set()
    if len(labels) > 1:
        raise ValueError(f"{', '.join(p.name for p in paths)}: pages state both Official and Unofficial")
    merged: dict[str, object] = {"election_years": years} if years else {}
    if labels:
        merged["label"] = labels.pop()
    return merged


def require_votes(contest: Contest, *, source: str) -> None:
    """Refuse a contest whose printed total is 0.

    A page saved before its results load lists every candidate at 0 under a total of 0,
    which adds up; read as it stands it would give a race without votes and a winner.
    """
    if not sum(votes for _name, _party, votes in contest.candidates):
        raise ValueError(f"{source} {contest.name}: the printed total votes is 0")


def page_contests(html: str, *, source: str) -> list[Contest]:
    """Every contest on a results page, in page order."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    contests: list[Contest] = []
    name: str | None = None
    candidates: list[tuple[str, str, int]] = []
    for div in soup.find_all("div"):
        classes: Sequence[str] = div.get("class") or ()
        if "display-results-box-a" in classes:
            if name is not None:
                raise ValueError(f"{source}: {name!r} has no 'total votes' line")
            heading = div.find("h1")
            name, candidates = (_text(heading) if heading is not None else ""), []
            if not name:
                raise ValueError(f"{source}: contest heading without a name")
        elif "display-results-box-d" in classes:
            where = f"{source} {name or ''}".strip()
            row = div.find_parent("div", class_="group")
            votes = row.find("div", class_="display-results-box-f") if row is not None else None
            who, party = div.find("h1"), div.find("h2")
            if name is None or who is None or votes is None or votes.find("h1") is None:
                raise ValueError(f"{where}: candidate block without a contest, a name or a vote count")
            candidates.append(
                (
                    _text(who),
                    _text(party) if party is not None else "",
                    _count(_text(votes.find("h1")), where=where),
                )
            )
        elif "display-results-box-total" in classes:
            where = f"{source} {name or ''}".strip()
            if name is None or not candidates:
                raise ValueError(f"{where}: 'total votes' line without a contest and candidates")
            if sum(v for _n, _p, v in candidates) != _count(_text(div), where=where):
                raise ValueError(f"{where}: candidates do not add up to the printed total votes")
            contests.append(Contest(name, tuple(candidates)))
            name, candidates = None, []
    if name is not None:
        raise ValueError(f"{source}: {name!r} has no 'total votes' line")
    if not contests:
        raise ValueError(f"{source}: no contest found on the results page")
    return contests
