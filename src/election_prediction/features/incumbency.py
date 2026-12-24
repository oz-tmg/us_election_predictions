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

Name matching is deliberately shallow. Measured on the real 1976-2024 House file,
normalizing punctuation and spacing recovers only ~1.2 percentage points over exact
string matching, so a heavier alias crosswalk (P0-003) is not on the critical path here.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .plan_versions import PlanVersions

import re

import pandas as pd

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
    return re.sub(r"[^A-Z]", "", str(name).upper())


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

    df = returns[returns["office"] == office].copy()
    # Special elections are off-schedule; they neither establish nor inherit a regular term.
    regular = df[~df["special"].fillna(False)] if "special" in df.columns else df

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
    roster = (
        regular.assign(name_key=regular["candidate"].map(normalize_name))
        .groupby("race_id")["name_key"]
        .apply(set)
    )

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
    incumbent_key = merged["incumbent_name"].map(normalize_name).where(usable)
    running = [
        bool(key) and key in roster.get(rid, set())
        for key, rid in zip(incumbent_key.fillna(""), merged["race_id"], strict=True)
    ]
    merged["incumbent_running"] = pd.Series(running, index=merged.index) & usable
    merged["open_seat"] = usable & ~merged["incumbent_running"]
    merged["incumbent_won"] = merged["incumbent_running"] & (
        merged["winner"].map(normalize_name) == incumbent_key.fillna("")
    )
    merged.loc[~usable, ["incumbent_name", "incumbent_party", "prior_race_id"]] = pd.NA

    return merged[INCUMBENCY_COLUMNS].sort_values(["cycle", "state_po", "race_id"]).reset_index(drop=True)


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
