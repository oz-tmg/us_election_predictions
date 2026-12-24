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

**The exception.** ``OTHER_PERSON`` names the contests in which the rule fits and is wrong. All
changes the rule makes in the history of 1976 to 2024 were checked against the service
terms of the members of Congress; one was wrong. It is listed there with its source.

First names must be equal, so ``BOB`` and ``ROBERT`` stay two people. So do a full middle
name and a missing one, and a married name and the name before.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Collection
from typing import NamedTuple

from .candidate_crosswalk import _APOSTROPHE, _NICKNAME, _repair_mojibake

SUFFIXES = frozenset({"JR", "SR", "II", "III", "IV"})

SAME = "same person"
OTHER_NAME = "another name"
INITIALS_DIFFER = "different middle initials"
SUFFIXES_DIFFER = "different suffixes"
SUFFIX_IS_NEW = "a suffix that was not there before"
KNOWN_OTHER = "known to be another person"

# (contest, name) -> why the candidate is not the last winner, although the rule says so.
OTHER_PERSON = {
    ("2008_us_house_ca_52_gen", "DUNCAN D HUNTER"): (
        "The son of the member. FEC, Federal Elections 2006, p. 56: '(I) Hunter, Duncan'; Federal "
        "Elections 2008, p. 97: 'Hunter, Duncan D.' without the mark of a sitting member."
    ),
}


class NameParts(NamedTuple):
    """A name cut into what must be equal and what may be left out."""

    letters: str
    words: int
    initials: tuple[str, ...]
    suffix: str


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
