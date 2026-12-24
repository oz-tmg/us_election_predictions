"""Which rows of the returns are votes, decided by the row's label.

The MIT files list blank, void, over- and undervoted ballots between the candidates, as if
"BLANK" had run for office. Those ballots chose nobody, so they are not votes: they are kept
in a column of their own and left out of totals, shares, the runner-up and the contested flag.

Three kinds of row (the silver column ``ballot_kind``):

``vote``
    A vote for somebody, named or not. Write-ins and Nevada's "none of these candidates"
    are votes.
``no_vote``
    A ballot without a valid vote in this contest. Decided by the label alone.
``doubtful``
    Partly or probably blank ballots, but the label does not say how many. These rows stay
    in the totals, as before, and are marked so a reader can see them. They name nobody, so
    they make no race contested (``medsl._uncontested``).

Nothing is decided by the size of a row. A label that reads like a ballot count and is not
listed here stops the build.
"""

from __future__ import annotations

import re

import pandas as pd

VOTE = "vote"
NO_VOTE = "no_vote"
DOUBTFUL = "doubtful"

#: Every label treated as "no valid vote". All but "EXHAUSTED" occur in the 1976-2024 files.
NO_VOTE_LABELS = frozenset(
    {
        "BLANK",
        "BLANKS",
        "BLANK VOTE",
        "BLANK VOTES",
        "EXHAUSTED",
        "EXHAUSTED BALLOT",
        "EXHAUSTED BALLOTS",
        "OVER VOTE",
        "OVER VOTES",
        "OVERVOTES",
        "SPOILED",
        "UNDER VOTES",
        "UNDERVOTES",
        "VOID",
        "VOID VOTE",
    }
)

#: One row for blank ballots and write-in votes together: New York and Massachusetts for the
#: most part, with Iowa, Maine, New Hampshire, Pennsylvania and Wisconsin, 1992-2014. The two
#: parts cannot be told apart from the file.
MIXED_LABELS = frozenset({"BLANK VOTE/SCATTERING", "BLANK VOTE/VOID VOTE/SCATTERING"})

#: (office, state, cycle, label) whose row is far too large to be what it says. Where the
#: Federal Election Commission's "Federal Elections 90" and "94" were compared, almost all of
#: it is blank ballots: in Massachusetts' 1st district of 1990 they list 145 write-in votes
#: and the row holds 10,533. The New York rows of 1976 and 1986 are marked by size and by the
#: likeness to 1994 only; no official document has been opened for them.
DOUBTFUL_ROWS = frozenset(
    {
        ("us_house", "MA", 1986, "OTHER"),
        ("us_house", "MA", 1990, "OTHER"),
        ("us_house", "NY", 1990, "WRITEIN"),
        ("us_house", "NY", 1994, "WRITEIN"),
        ("us_senate", "MA", 1990, "OTHER"),
        ("us_senate", "NY", 1976, "OTHER"),
        ("us_senate", "NY", 1986, "OTHER"),
        ("us_senate", "NY", 1994, "SCATTER"),
    }
)

# A label made only of these words, with at least one from the second set, counts ballots
# and not votes. "JOHN BLANK" is a person because JOHN is not among them.
_COUNT_WORDS = frozenset(
    "ALL AND BALLOT BALLOTS BLANK BLANKS CANDIDATE CANDIDATES CAST EXHAUSTED FOR IN INS INVALID NO NOT "
    "OF OR OTHER OTHERS OVER OVERVOTE OVERVOTED OVERVOTES REGISTERED REJECTED SCATTER SCATTERED "
    "SCATTERING SPOILED THE THIS TOTAL TOTALS UNCOUNTED UNDER UNDERVOTE UNDERVOTED UNDERVOTES VOID "
    "VOIDED VOTE VOTED VOTER VOTERS VOTES WRITE WRITEIN WRITEINS".split()
)
_ALARM_WORDS = frozenset(
    "BALLOT BALLOTS BLANK BLANKS CAST EXHAUSTED INVALID OVER OVERVOTE OVERVOTED OVERVOTES REGISTERED "
    "REJECTED SPOILED TOTAL TOTALS UNCOUNTED UNDER UNDERVOTE UNDERVOTED UNDERVOTES VOID VOIDED "
    "VOTERS".split()
)


class BallotLabelError(ValueError):
    """A label reads like a count of ballots, and nobody has decided what it means."""


def plain_label(candidate: pd.Series) -> pd.Series:
    """The candidate column in capitals, with single spaces."""
    return candidate.fillna("").astype(str).str.upper().str.split().str.join(" ")


def is_no_vote(candidate: pd.Series) -> pd.Series:
    """True for a row of ballots that hold no valid vote in this contest."""
    return plain_label(candidate).isin(NO_VOTE_LABELS)


def ballot_kind(returns: pd.DataFrame) -> pd.Series:
    """``vote``, ``no_vote`` or ``doubtful`` for every row of the silver returns."""
    label = plain_label(returns["candidate"])
    rows = zip(returns["office"], returns["state_po"], returns["cycle"], label, strict=True)
    doubtful = label.isin(MIXED_LABELS) | pd.Series(
        [(o, s, int(c), name) in DOUBTFUL_ROWS for o, s, c, name in rows], index=returns.index, dtype=bool
    )
    kind = pd.Series(VOTE, index=returns.index, dtype=object)
    return kind.mask(doubtful, DOUBTFUL).mask(label.isin(NO_VOTE_LABELS), NO_VOTE)


def refuse_unknown_labels(returns: pd.DataFrame) -> None:
    """Stop when a label reads like a count of ballots but is not in the lists above."""
    label = plain_label(returns["candidate"])
    open_labels = [name for name in label.unique() if name not in NO_VOTE_LABELS | MIXED_LABELS]
    unknown = {
        name
        for name in open_labels
        if (words := set(re.findall(r"[A-Z]+", name))) <= _COUNT_WORDS and words & _ALARM_WORDS
    }
    if unknown:
        counts = label[label.isin(unknown)].value_counts()
        found = "\n  ".join(f"{name!r}: {n} row{'s' if n > 1 else ''}" for name, n in counts.items())
        raise BallotLabelError(
            "the returns hold labels that read like a count of ballots, not like a vote:\n  "
            f"{found}\nDecide what each one is and add it to data/ballot_labels.py."
        )
