"""Do two spellings of a name mean one person?

The returns spell the same member in several ways: ``FORTNEY H STARK JR`` in one year,
``FORTNEY H \\"PETE\\" STARK`` in the next. An exact match then finds a new person, and the
seat reads as open. This module holds the written rule for the spellings that count as one
person. It is strict on purpose: what it does not cover stays two people.

**The rule.** Two names mean one person when their letters are the same after these steps,
and nothing speaks against it:

1. Broken characters are repaired, accents are dropped, and nicknames in quotes or in
   parentheses are left out.
2. Hyphens, dots, apostrophes and spaces do not count. ``MURKOWSKI, LISA`` is read as
   ``LISA MURKOWSKI``.
3. A single letter between the first and the last word is a middle initial. One name may
   leave it out. If both have initials, they must be the same.
4. ``JR``, ``SR``, ``II``, ``III`` and ``IV`` at the end are suffixes. The later name may
   leave the suffix out, and it may add ``SR``. It may add another suffix only if a person
   with exactly that name and suffix has stood in the same state for the same office
   before. Otherwise the new name may be the son: Harold Ford was followed by Harold Ford
   Jr., John Duncan by John Duncan Jr. If both have a suffix, it must be the same.

**What was looked up.** ``data/reference/sitting_member_decisions.csv`` lists the contests in which
the names give a wrong answer or none, each with its proof, mostly the candidate number of the
Federal Election Commission. Its verdict "other" goes before the names, also before equal
ones: in California 41 in 1980 a Democrat named Bob Wilson stood for the seat of the
Republican Bob Wilson, who did not run again. So does its verdict "not_running": the name is
that of the last winner, but the person was no candidate on election day. Senator Paul
Wellstone died before the election of 2002, and the returns still hold votes for his name.
Its verdict "same" comes last and adds the members that the names miss.

First names must be equal, so for the rule ``BOB`` and ``ROBERT`` are two people. So are a full
middle name and a missing one, and a married name and the name before.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Collection
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple

import pandas as pd

from .candidate_crosswalk import _APOSTROPHE, _NICKNAME, _repair_mojibake

SUFFIXES = frozenset({"JR", "SR", "II", "III", "IV"})

SAME = "same person"
OTHER_NAME = "another name"
INITIALS_DIFFER = "different middle initials"
SUFFIXES_DIFFER = "different suffixes"
SUFFIX_IS_NEW = "a suffix that was not there before"
KNOWN_OTHER = "known to be another person"
KNOWN_NOT_RUNNING = "known not to be a candidate on election day"

SITTING_MEMBER_DECISIONS = Path(__file__).resolve().parents[3] / "data/reference/sitting_member_decisions.csv"
DECIDED_SAME, DECIDED_OTHER, DECIDED_NOT_RUNNING = "same", "other", "not_running"
# The verdicts that go before the names, with the reason they give in the list of open seats.
RULED_OUT = {DECIDED_OTHER: KNOWN_OTHER, DECIDED_NOT_RUNNING: KNOWN_NOT_RUNNING}
DECISION_COLUMNS = [
    "race_id",
    "last_winner",
    "candidate",
    "verdict",
    "fec_id_last_winner",
    "fec_id_candidate",
    "basis",
    "evidence",
    "evidence_page",
    "evidence_sha256",
    "second_evidence",
    "second_evidence_page",
    "second_evidence_sha256",
    "added_on",
]
_MAY_BE_BLANK = {
    "fec_id_last_winner",
    "fec_id_candidate",
    "second_evidence",
    "second_evidence_page",
    "second_evidence_sha256",
}


class NameParts(NamedTuple):
    """A name cut into what must be equal and what may be left out."""

    letters: str
    words: int
    initials: tuple[str, ...]
    suffix: str


class DecisionError(ValueError):
    """An entry of the table of decisions is incomplete or does not fit the returns."""


def name_letters(name: object) -> str:
    """The letters of a name in capitals; everything else is left out."""
    return re.sub(r"[^A-Z]", "", str(name).upper())


def load_decisions(path: str | Path = SITTING_MEMBER_DECISIONS) -> pd.DataFrame:
    """Read and check the table of the contests that were looked up one by one."""
    df = pd.read_csv(path, dtype=str, comment="#", keep_default_na=False)
    if list(df.columns) != DECISION_COLUMNS:
        raise DecisionError(f"{Path(path).name} must have the columns {DECISION_COLUMNS}")
    for n, row in enumerate(df.to_dict("records"), start=1):
        where = f"{Path(path).name}, entry {n}"
        if blank := [c for c in DECISION_COLUMNS if c not in _MAY_BE_BLANK and not row[c].strip()]:
            raise DecisionError(f"{where}: {blank} must be filled in")
        if row["verdict"] not in {DECIDED_SAME, *RULED_OUT}:
            raise DecisionError(f"{where}: unknown verdict {row['verdict']!r}")
        checksums = [row["evidence_sha256"]] + [row["second_evidence_sha256"]] * bool(row["second_evidence"])
        if not all(re.fullmatch("[0-9a-f]{64}", c) for c in checksums):
            raise DecisionError(f"{where}: every document needs its sha256")
    if df.duplicated(["race_id", "candidate"]).any():
        raise DecisionError(f"{Path(path).name} lists the same candidate twice")
    return df


@lru_cache(maxsize=1)
def _decisions() -> dict[tuple[str, str, str], str]:
    return {
        (r.race_id, name_letters(r.last_winner), name_letters(r.candidate)): str(r.verdict)
        for r in load_decisions().itertuples(index=False)
    }


def decided(race_id: str, last_winner: object, candidate: object) -> str | None:
    """What the table of decisions says about these two names in this contest, if anything."""
    return _decisions().get((race_id, name_letters(last_winner), name_letters(candidate)))


def ruled_out(race_id: str, last_winner: object, candidate: object) -> str | None:
    """Why this candidate is known not to be the sitting member, whatever the names say."""
    return RULED_OUT.get(decided(race_id, last_winner, candidate) or "")


def _words(text: str) -> list[str]:
    return re.sub(r"[^A-Z]", " ", text).split()


def name_parts(name: object) -> NameParts:
    """Cut a name of the returns into its parts; see the rule above."""
    text = _repair_mojibake(str(name)).replace("\\", "")
    text = _APOSTROPHE.sub("", _NICKNAME.sub(" ", text))
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().upper()
    head, _, tail = text.partition(",")
    after = _words(tail)
    given = [w for w in after if w not in SUFFIXES]
    # ``KING, JR.`` has only a suffix after the comma; ``MURKOWSKI, LISA`` has a first name.
    words = given + _words(head) + [w for w in after if w in SUFFIXES]
    suffix = ""
    while len(words) > 1 and words[-1] in SUFFIXES:
        suffix = words.pop()
    middle = words[1:-1]
    initials = tuple(w for w in middle if len(w) == 1)
    core = [*words[:1], *(w for w in middle if len(w) > 1), *(words[1:][-1:])]
    return NameParts("".join(core), len(core), initials, suffix)


def compare(earlier: object, later: object, *, seen_before: Collection[NameParts] = ()) -> str:
    """Say whether ``later`` is the person of ``earlier``, and if not, what speaks against it.

    ``seen_before`` holds the names that stood in the same state for the same office in
    earlier elections. It is only needed for a suffix that the earlier name does not have.
    """
    old, new = name_parts(earlier), name_parts(later)
    if old.letters != new.letters or min(old.words, new.words) < 2:
        return OTHER_NAME
    if old.initials and new.initials and old.initials != new.initials:
        return INITIALS_DIFFER
    if old.suffix and new.suffix and old.suffix != new.suffix:
        return SUFFIXES_DIFFER
    if new.suffix not in ("", "SR", old.suffix) and not any(
        s.letters == new.letters
        and s.suffix == new.suffix
        and (not s.initials or not new.initials or s.initials == new.initials)
        for s in seen_before
    ):
        return SUFFIX_IS_NEW
    return SAME
