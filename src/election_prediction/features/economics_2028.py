"""Economic inputs of the 2028 plan, one row per election, with the date each value was known.

The formulas are fixed in docs/economics-2028-plan.md, sections 3 and 4. All numbers are in
percent or in percentage points. Nothing here looks at an election result, except the target
functions at the end, which are kept apart on purpose.
"""

from __future__ import annotations

import math

import pandas as pd

from ..data.economics_2028 import (
    CPI_NEW_BASE,
    CPI_OLD_BASE,
    STATES,
    EconomicInputError,
    check_cycle,
    cpi_label,
    information_date,
    need,
)
from ..models.baseline.senate import _white_house_party
from .national_fundamentals import target

FIRST_CYCLE = 1970
CYCLES = tuple(range(FIRST_CYCLE, 2026, 2))

# Winners before the project's own returns start (1976). They held the office until the next one.
EARLIER_WINNERS = {1968: "REPUBLICAN", 1972: "REPUBLICAN"}

Vintage = tuple[str, dict[str, float]]


def is_midterm(cycle: int) -> bool:
    return cycle % 4 == 2


def term_start(cycle: int) -> int:
    """First year of the running presidential term."""
    return cycle - 1 if is_midterm(cycle) else cycle - 3


def presidents_party(races: pd.DataFrame, cycle: int) -> str:
    """Party of the president on election day, from the last presidential election before it."""
    winners = {**EARLIER_WINNERS, **{int(k): str(v) for k, v in _white_house_party(races).items()}}
    earlier = [year for year in winners if year < cycle]
    if not earlier:
        raise EconomicInputError(f"no presidential election before {cycle}")
    return winners[max(earlier)]


def national_row(
    cycle: int, *, income: Vintage, prices: Vintage, jobless: Vintage, cpi: dict[tuple[str, int, int], float]
) -> dict:
    """E1 to E5 for one election. ``income`` and ``prices`` are the mid-August files."""
    check_cycle(cycle)
    first = term_start(cycle)
    months, quarters = (17, 5) if is_midterm(cycle) else (41, 13)

    def real(period: str) -> float:
        return need(income[1], period, f"income {cycle}") / need(prices[1], period, f"price index {cycle}")

    base = CPI_OLD_BASE if cycle < 1988 else CPI_NEW_BASE
    june = need(cpi, (base, cycle, 6), "consumer prices")
    june_before = need(cpi, (base, cycle - 1, 6), "consumer prices")
    january = need(cpi, (base, first, 1), "consumer prices")
    income_now, income_before = real(f"{cycle}:Q2"), real(f"{cycle - 1}:Q2")
    income_start = real(f"{first}:Q1")
    rate, rate_before = (need(jobless[1], f"{y}:06", f"unemployment {cycle}") for y in (cycle, cycle - 1))
    return {
        "cycle": cycle,
        "midterm": int(is_midterm(cycle)),
        "term_start": first,
        "E1": 100 * math.log(income_now / income_before),
        "E2": 100 * math.log(june / june_before),
        "E3": rate - rate_before,
        "E4": 100 * (12 / months) * math.log(june / january),
        "E5": 100 * (4 / quarters) * math.log(income_now / income_start),
        "real_income_q2": income_now,
        "real_income_q2_before": income_before,
        "real_income_q1_term_start": income_start,
        "cpi_series": base,
        "cpi_june": june,
        "cpi_june_before": june_before,
        "cpi_january_term_start": january,
        "unemployment_june": rate,
        "unemployment_june_before": rate_before,
        "income_vintage": income[0],
        "price_index_vintage": prices[0],
        "unemployment_vintage": jobless[0],
        "cpi_vintage": cpi_label(cycle),
        "data_vintage": information_date(cycle).isoformat(),
    }


STATE_COLUMNS = ["cycle", "state_po", "w", "S1", "S2", "data_vintage", "known_by_date"]


def state_inputs(releases: pd.DataFrame, party: dict[int, str]) -> pd.DataFrame:
    """S1 and S2 for every state and election, before the election average is taken out.

    ``w`` is +1 under a Democratic president and -1 under a Republican one, because the
    present models predict the Democratic share.
    """
    out = releases.copy()
    for cycle, rows in out.groupby("cycle"):
        if sorted(rows["state_po"]) != sorted(STATES.values()):
            raise EconomicInputError(f"{cycle}: not exactly one row for each state and DC")
    late = pd.to_datetime(out["data_vintage"]) > pd.to_datetime(out["known_by_date"])
    if late.any():
        raise EconomicInputError("a release is later than the information date")
    out["w"] = out["cycle"].map(lambda c: 1.0 if party[int(c)] == "DEMOCRAT" else -1.0)
    out["S1"] = out["w"] * (out["unemployment_june"] - out["unemployment_june_before"])
    growth = [100 * math.log(a / b) for a, b in zip(out["jobs_june"], out["jobs_june_before"], strict=True)]
    out["S2"] = out["w"] * pd.Series(growth, index=out.index)
    return out[STATE_COLUMNS].reset_index(drop=True)


# --------------------------------------------------------------------------- targets
def president_share(races: pd.DataFrame, cycle: int) -> float:
    """Democratic share of the national two-party vote for president, DC included."""
    rows = races[races["cycle"].eq(cycle) & races["office"].eq("president")]
    votes = float(rows["dem_votes"].sum()), float(rows["rep_votes"].sum())
    return votes[0] / sum(votes) if sum(votes) > 0 else float("nan")


def dem_share(races: pd.DataFrame, clerk: pd.DataFrame, cycle: int, office: str) -> tuple[float, str]:
    """National Democratic share and where it comes from: the Clerk before 1976, else our returns."""
    if cycle < 1976:
        row = clerk[clerk["cycle"].eq(cycle) & clerk["office"].eq(office)]
        if len(row) != 1:
            raise EconomicInputError(f"{len(row)} rows of the Clerk for {office} {cycle}")
        dem, rep = float(row["dem_votes"].iloc[0]), float(row["rep_votes"].iloc[0])
        return dem / (dem + rep), "clerk"
    if office == "us_house":
        return target(races, cycle=cycle, white_house_party="DEMOCRAT"), "race_results"
    return president_share(races, cycle), "race_results"


def clerk_gap_points(races: pd.DataFrame, clerk: pd.DataFrame) -> pd.DataFrame:
    """Difference between our share and the Clerk's for 1976 to 1984, in points."""
    rows = []
    for item in clerk[clerk["cycle"] >= 1976].itertuples():
        ours, _ = dem_share(races, clerk, int(item.cycle), str(item.office))
        theirs = item.dem_votes / (item.dem_votes + item.rep_votes)
        rows.append({"cycle": item.cycle, "office": item.office, "gap_points": 100 * (ours - theirs)})
    return pd.DataFrame(rows)


def national_target(
    races: pd.DataFrame, clerk: pd.DataFrame, cycles: tuple[int, ...] = CYCLES
) -> pd.DataFrame:
    """National shares by election. ``y_*`` is the share of the president's party."""
    if int(races["cycle"].max()) > 2024 or max(cycles) > 2024:
        raise EconomicInputError("the plan does not use an election after 2024")
    rows = []
    for cycle in cycles:
        party = presidents_party(races, cycle)
        house, source = dem_share(races, clerk, cycle, "us_house")
        row = {"cycle": cycle, "president_party": party, "source": source, "dem_us_house": house}
        if not is_midterm(cycle):
            row["dem_president"] = dem_share(races, clerk, cycle, "president")[0]
        rows.append(row)
    return pd.DataFrame(rows)
