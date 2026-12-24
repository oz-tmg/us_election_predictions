"""Incumbency and open-seat features (F-001).

MEDSL returns carry no incumbency flag, so incumbency is *derived*: the winner of the
prior election for the same seat is looked up, and the current race is checked for a
candidate with the same name. That yields the three states that matter for a baseline
model — an incumbent is running, the seat is open, or the prior result is unusable.

Two office-specific rules make the derivation valid:

* **House — redistricting breaks the lookup.** A district number does not refer to the
  same territory across a redraw, so matching across one would silently mislabel open
  seats in exactly the cycles that matter. Races whose territory changed are marked
  ``redistricting_break`` and get no incumbency claim (CLAUDE.md §6, PROJECT_CONTEXT §16).
  Which cycles those are is **sourced, not assumed**: pass a ``features.plan_versions``
  register and the break is per-state, catching mid-decade redraws (AL, LA and NC all
  changed maps between 2022 and 2024). With no register the old decennial rule applies —
  every state breaks in 1972, 1982, ... 2022 — which is right most decades and wrong now.
* **Senate — terms are six years, not two.** The prior election for the same seat is six
  cycles' worth of years earlier, which also keeps the two classes within a state
  distinct. Special elections are off-schedule and are excluded from the lookup rather
  than being treated as the regular seat.

**Who is the same person.** A candidate whose letters equal those of the last winner is the
sitting member (``normalize_name``). If there is none, the written rule of
``features.same_person`` decides: the names may differ in a middle initial, a suffix, a
nickname in quotes or punctuation, and the candidate must carry the party of the last
winner. If two candidates fit, nobody is chosen. Last comes a tracked table of contests that were
looked up one by one (``same_person.decided``), mostly by the candidate number of the Federal
Election Commission. It adds members under another name, such as ``BOB`` for ``ROBERT``, and it
also names candidates who are somebody else although the names fit; those are never the sitting
member. ``incumbent_match`` says which way a member was found.

**Which party.** A sitting member counts for the large party he or she stands for in this
contest, not for the one of the last win: Jeff Van Drew won New Jersey 2 in 2018 as a Democrat
and stood in 2020 as a Republican. Whoever stands for neither large party, or for both, keeps
the party of the last win; Joseph Lieberman stays a Democrat in 2006. ``last_win_party`` always
holds the party of the last win, and so does ``incumbent_party`` where the seat is open.

``open_seats_to_check`` lists the seats that stay open although a candidate has
the last winner's surname. Those that were looked up say so; the others only a person can settle.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .plan_versions import PlanVersions

import pandas as pd

from . import same_person
from .candidate_crosswalk import MAJOR_PARTIES, is_person, split_name
from .winners import winner_rows, with_deciding_round

INCUMBENCY_COLUMNS = [
    "race_id",
    "cycle",
    "office",
    "state_po",
    "district_num",
    "geography_id",
    "prior_race_id",
    "incumbent_name",
    "incumbent_party",
    "incumbent_running",
    "open_seat",
    "incumbent_won",
    "redistricting_break",
    "prior_available",
    "incumbent_match",
    "last_win_party",
]

# How a sitting member was found among the candidates.
EXACT, BY_RULE, LOOKED_UP = "exact", "by_rule", "looked_up"

OPEN_SEAT_CHECK_COLUMNS = [
    "race_id",
    "cycle",
    "state_po",
    "incumbent_name",
    "incumbent_party",
    "candidate",
    "candidate_party",
    "candidatevotes",
    "reason",
]

# Term length in years, i.e. how far back the same seat was last contested.
TERM_YEARS = {"us_house": 2, "us_senate": 6, "president": 4}

# House maps are redrawn for the election two years after each decennial census.
FIRST_PLAN_CYCLE_OFFSET = 2


def plan_era(cycle: int) -> int:
    """First cycle of the redistricting plan era ``cycle`` belongs to (1972, 1982, ...)."""
    return ((cycle - FIRST_PLAN_CYCLE_OFFSET) // 10) * 10 + FIRST_PLAN_CYCLE_OFFSET


def normalize_name(name: object) -> str:
    """Collapse a candidate name to a comparable key.

    Uppercase, strip everything that is not a letter. MEDSL is internally consistent
    about name order within an office (``FORD, GERALD`` for president, ``JACK EDWARDS``
    for House), so cross-cycle matching within one office does not need to reorder parts.
    """
    return same_person.name_letters(name)


def _seat_key(row: pd.Series) -> str:
    """Identity of the seat being contested, independent of cycle."""
    if row["office"] == "us_house":
        district = row["district_num"]
        d = f"{int(district):02d}" if pd.notna(district) else "na"
        return f"us_house:{row['state_po']}:{d}"
    return f"{row['office']}:{row['state_po']}"


def _house_redistricting_break(merged: pd.DataFrame, *, term: int, plans: PlanVersions | None) -> pd.Series:
    """Did this district's territory change since the prior contest?

    Without a register this is the decennial function: every state breaks in 1972, 1982,
    ... 2022 and nowhere else. With one (RD-001) it is per-state, because mid-decade redraws
    are real -- AL, LA and NC each changed maps between 2022 and 2024, and nine states
    changed for 2026. The register is the default from 2026-09-30; the year function stays
    as the fallback for a caller that has no register.
    """
    if plans is None:
        return merged["cycle"].map(plan_era) != merged["cycle"].sub(term).map(plan_era)

    pairs = merged[["state_po", "cycle"]].drop_duplicates()
    lookup = {
        (st, int(cy)): plans.plan_id(st, int(cy)) != plans.plan_id(st, int(cy) - term)
        for st, cy in pairs.itertuples(index=False)
    }
    return pd.Series(
        [lookup[(st, int(cy))] for st, cy in zip(merged["state_po"], merged["cycle"], strict=True)],
        index=merged.index,
    )


def _regular(returns: pd.DataFrame, office: str) -> pd.DataFrame:
    """The rows of one office without special elections.

    Those are off-schedule; they neither establish nor inherit a regular term.
    """
    df = returns[returns["office"] == office].copy()
    return df[~df["special"].fillna(False)] if "special" in df.columns else df


class _Candidates:
    """The people on the ballot of every contest, for the search for the sitting member."""

    def __init__(self, regular: pd.DataFrame) -> None:
        people = regular[regular["candidate"].map(is_person).astype(bool)]
        self.keys = (
            regular.assign(key=regular["candidate"].map(normalize_name)).groupby("race_id")["key"].apply(set)
        )
        self._rows = {rid: rows for rid, rows in people.groupby("race_id")}
        names = people[["state_po", "cycle", "candidate"]].drop_duplicates()
        suffixed = [
            (state, int(cycle), parts)
            for state, cycle, name in names.itertuples(index=False)
            if (parts := same_person.name_parts(name)).suffix
        ]
        self._suffixed: dict[str, list[tuple[int, same_person.NameParts]]] = {}
        for state, cycle, parts in suffixed:
            self._suffixed.setdefault(state, []).append((cycle, parts))

    def rows(self, race_id: str) -> pd.DataFrame | None:
        return self._rows.get(race_id)

    def verdicts(self, seat: Any) -> dict[str, tuple[str, set]]:
        """For every candidate of a contest: the verdict of the written rule, and the parties."""
        rows = self.rows(seat.race_id)
        if rows is None:
            return {}
        seen = [parts for year, parts in self._suffixed.get(seat.state_po, []) if year < seat.cycle]

        def verdict(name: str) -> str:
            if same_person.decided(seat.race_id, seat.incumbent_name, name) == same_person.DECIDED_OTHER:
                return same_person.KNOWN_OTHER
            return same_person.compare(seat.incumbent_name, name, seen_before=seen)

        return {
            str(name): (verdict(str(name)), set(lines["party_simplified"]))
            for name, lines in rows.groupby("candidate")
        }

    def member(self, seat: Any) -> tuple[str | None, str | None]:
        """Name key of the last winner on this ballot, and how that person was found."""
        holder = normalize_name(seat.incumbent_name)
        if (
            holder in self.keys.get(seat.race_id, set())
            and same_person.decided(seat.race_id, seat.incumbent_name, seat.incumbent_name)
            != same_person.DECIDED_OTHER
        ):
            return holder, EXACT
        found = {
            normalize_name(name)
            for name, (verdict, parties) in self.verdicts(seat).items()
            if verdict == same_person.SAME and seat.incumbent_party in parties
        }
        if len(found) == 1:
            return found.pop(), BY_RULE
        rows = self.rows(seat.race_id)
        looked_up = {
            normalize_name(name)
            for name in (() if rows is None else rows["candidate"].unique())
            if same_person.decided(seat.race_id, seat.incumbent_name, name) == same_person.DECIDED_SAME
        }
        return (looked_up.pop(), LOOKED_UP) if len(looked_up) == 1 else (None, None)

    def party_now(self, race_id: str, member: str, last_win: str) -> str:
        """The large party the member stands for in this contest, else the party of the last win."""
        rows = self.rows(race_id)
        if rows is None:
            return last_win
        lines = rows.loc[rows["candidate"].map(normalize_name) == member, "party_simplified"]
        large = set(lines) & set(MAJOR_PARTIES)
        return str(large.pop()) if len(large) == 1 else last_win


def build_incumbency(
    returns: pd.DataFrame, office: str, *, plans: PlanVersions | None = None
) -> pd.DataFrame:
    """Derive incumbency flags for every race of ``office`` in the silver returns.

    ``returns`` must carry the silver schema — the full candidate list is required,
    since "is the incumbent running" cannot be answered from winners alone.
    """
    if office not in TERM_YEARS:
        raise ValueError(f"Unsupported office for incumbency: {office!r}")
    term = TERM_YEARS[office]

    regular = _regular(returns, office)

    # Winner and full candidate roster per race.
    winners = (
        with_deciding_round(winner_rows(regular, ["race_id"]))[
            [
                "race_id",
                "cycle",
                "office",
                "state_po",
                "district_num",
                "geography_id",
                "candidate",
                "party_simplified",
                "election_cycle",
                "decisive_rank",
            ]
        ]
        .rename(columns={"candidate": "winner", "party_simplified": "winner_party"})
        .sort_values("race_id")
        .reset_index(drop=True)
    )
    winners["seat"] = winners.apply(_seat_key, axis=1)
    candidates = _Candidates(regular)

    # The contest that decided the same seat, one full term earlier. Where a runoff followed
    # the first round, only the runoff counts, so every race finds one sitting member.
    decided = winners.sort_values("decisive_rank", ascending=False, kind="stable").drop_duplicates(
        ["seat", "election_cycle"]
    )
    prior = decided.assign(cycle=decided["election_cycle"] + term)[
        ["seat", "cycle", "race_id", "winner", "winner_party"]
    ].rename(
        columns={"race_id": "prior_race_id", "winner": "incumbent_name", "winner_party": "incumbent_party"}
    )
    merged = winners.merge(prior, on=["seat", "cycle"], how="left")

    merged["prior_available"] = merged["incumbent_name"].notna()
    if office == "us_house":
        merged["redistricting_break"] = _house_redistricting_break(merged, term=term, plans=plans)
    else:
        merged["redistricting_break"] = False

    # A district number does not survive a redraw, so no incumbency is claimed across one.
    usable = merged["prior_available"] & ~merged["redistricting_break"]
    members = [
        candidates.member(row) if ok else (None, None)
        for row, ok in zip(merged.itertuples(index=False), usable, strict=True)
    ]
    member_key = pd.Series([key for key, _ in members], index=merged.index, dtype=object)
    merged["incumbent_match"] = pd.Series([how for _, how in members], index=merged.index, dtype=object)
    merged["incumbent_running"] = member_key.notna()
    merged["open_seat"] = usable & ~merged["incumbent_running"]
    merged["incumbent_won"] = merged["incumbent_running"] & (
        merged["winner"].map(normalize_name) == member_key.fillna("")
    )
    merged["last_win_party"] = merged["incumbent_party"]
    for i in merged.index[merged["incumbent_running"]]:
        merged.loc[i, "incumbent_party"] = candidates.party_now(
            merged.loc[i, "race_id"], member_key[i], merged.loc[i, "last_win_party"]
        )
    merged.loc[~usable, ["incumbent_name", "incumbent_party", "last_win_party", "prior_race_id"]] = pd.NA

    return merged[INCUMBENCY_COLUMNS].sort_values(["cycle", "state_po", "race_id"]).reset_index(drop=True)


def check_decisions(returns: pd.DataFrame, inc: pd.DataFrame) -> int:
    """Stop if an entry of the table of decisions does not fit the returns; give the number of entries.

    Only for the published returns: ``inc`` must cover all contests of the House and the Senate.
    """
    table = same_person.load_decisions()
    winners = inc.set_index("race_id")["incumbent_name"]
    names = returns.groupby("race_id")["candidate"].apply(lambda s: {normalize_name(c) for c in s})
    wrong = [
        f"{row.race_id}: {row.last_winner} / {row.candidate}"
        for row in table.itertuples(index=False)
        if normalize_name(winners.get(row.race_id)) != normalize_name(row.last_winner)
        or normalize_name(row.candidate) not in names.get(row.race_id, set())
    ]
    if wrong:
        raise same_person.DecisionError(
            f"{same_person.SITTING_MEMBER_DECISIONS.name} has entries that do not fit the returns:\n  "
            + "\n  ".join(wrong)
        )
    return len(table)


def open_seats_to_check(returns: pd.DataFrame, inc: pd.DataFrame) -> pd.DataFrame:
    """Open seats in which a candidate has the last winner's surname, with the reason.

    Some are a son, a wife or a stranger, some the same person under another first name. The rule
    does not guess. The reason ``known to be another person`` marks the cases that were looked up;
    the list of the others is for a person to read.
    """
    out: list[dict] = []
    for office, open_seats in inc[inc["open_seat"].astype(bool)].groupby("office"):
        candidates = _Candidates(_regular(returns, str(office)))
        for seat in open_seats.itertuples(index=False):
            rows = candidates.rows(seat.race_id)
            if rows is None:
                continue
            surname = split_name(seat.incumbent_name)[0].split()[-1:]
            for name, (verdict, parties) in candidates.verdicts(seat).items():
                if verdict == same_person.OTHER_NAME and split_name(name)[0].split()[-1:] != surname:
                    continue
                if verdict == same_person.SAME:
                    same_party = seat.incumbent_party in parties
                    verdict = "more than one candidate fits" if same_party else "another party"
                out.append(
                    {
                        "race_id": seat.race_id,
                        "cycle": seat.cycle,
                        "state_po": seat.state_po,
                        "incumbent_name": seat.incumbent_name,
                        "incumbent_party": seat.incumbent_party,
                        "candidate": name,
                        "candidate_party": "/".join(sorted(map(str, parties))),
                        "candidatevotes": rows.loc[rows["candidate"] == name, "candidatevotes"].sum(),
                        "reason": verdict,
                    }
                )
    return pd.DataFrame(out, columns=OPEN_SEAT_CHECK_COLUMNS)


def incumbency_summary(inc: pd.DataFrame) -> dict:
    """Headline rates, for the data-quality report and for sanity-checking the join."""
    usable = inc[inc["prior_available"] & ~inc["redistricting_break"]]
    return {
        "races": int(len(inc)),
        "races_with_prior": int(len(usable)),
        "redistricting_breaks": int(inc["redistricting_break"].sum()),
        "incumbent_running_rate": (
            float(usable["incumbent_running"].mean()) if len(usable) else float("nan")
        ),
        "open_seat_rate": float(usable["open_seat"].mean()) if len(usable) else float("nan"),
        "incumbent_win_rate": (
            float(inc.loc[inc["incumbent_running"], "incumbent_won"].mean())
            if inc["incumbent_running"].any()
            else float("nan")
        ),
    }
