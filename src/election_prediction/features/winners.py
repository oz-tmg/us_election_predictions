"""Who won a contest, and which contest decided a seat.

One definition for the race table, for the sitting members of the history and for the list
of seats of the coming election:

* **Only a person can win.** The winner is the named candidate with the most votes. Rows of
  ballots (``EXHAUSTED BALLOT``) and rows of votes for unnamed people (``SCATTERING``) are
  not people. If such a row of votes is larger than every named candidate, the file cannot
  say who won, and the build stops.
* **The last round decides.** A runoff outranks the first round it follows, and a runoff
  held in January belongs to the election of the November before.
"""

from __future__ import annotations

import pandas as pd

from ..data import ballot_labels
from .candidate_crosswalk import is_person

_RUNOFF_STAGES = frozenset({"runoff", "gen runoff"})


class NoWinnerError(ValueError):
    """The rows of a contest do not name the person who won it."""


def winner_rows(returns: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    """The winner's row of every contest; ``by`` names the columns that tell contests apart."""
    votes = returns[~ballot_labels.is_no_vote(returns["candidate"])]
    person = votes["candidate"].map(is_person).astype(bool)
    ranked = votes.sort_values("candidatevotes", ascending=False, na_position="last", kind="stable")
    # ``head(1)`` keeps one whole row; ``first()`` would pick the first value of each column.
    winners = ranked[person.loc[ranked.index]].groupby(by, sort=False).head(1)

    best = winners.set_index(by)["candidatevotes"]
    unnamed = votes[~person].groupby(by)["candidatevotes"].max()
    ahead = unnamed.dropna()[lambda s: s > best.reindex(s.index).fillna(0)]
    everyone = returns.groupby(by, sort=False).size().index
    nobody = everyone.difference(best.index)
    if len(ahead) or len(nobody):
        contests = [str(c) for c in [*ahead.index, *nobody]]
        raise NoWinnerError(
            "no named candidate has the most votes, so the returns do not say who won: "
            + ", ".join(sorted(set(contests)))
        )
    return winners


def with_deciding_round(rows: pd.DataFrame) -> pd.DataFrame:
    """Add ``election_cycle``, the election a contest belongs to, and ``decisive_rank``."""
    out = rows.copy()
    runoff = pd.Series(False, index=out.index)
    if "stage" in out.columns:
        runoff |= out["stage"].astype(str).str.strip().str.lower().isin(_RUNOFF_STAGES)
    if "runoff" in out.columns:
        runoff |= out["runoff"].fillna(False).astype(bool)
    out["decisive_rank"] = runoff.astype(int)
    # A contest in an odd year is a runoff that decides the election of the year before.
    out["election_cycle"] = out["cycle"].where(out["cycle"] % 2 == 0, out["cycle"] - 1)
    return out
