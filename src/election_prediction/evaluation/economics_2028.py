"""The held-out test of the 2028 plan and its rule for promotion (docs/economics-2028-plan.md).

Every number follows from sections 4 and 5 of the plan. An election is predicted only from
earlier elections. Shares stand between 0 and 1; every reported error is in points of vote share.
"""

from __future__ import annotations

import math
from itertools import product

import numpy as np
import pandas as pd

from . import forecast_eval
from .chronological import national_history_forecast

LEVEL = 0.90
Z = 1.6449  # the same normal value as forecast_eval.interval_coverage

# Upper 5 percent points of the t distribution, by degrees of freedom (1 to 30).
_T95 = (
    6.3138, 2.9200, 2.3534, 2.1318, 2.0150, 1.9432, 1.8946, 1.8595, 1.8331, 1.8125,
    1.7959, 1.7823, 1.7709, 1.7613, 1.7531, 1.7459, 1.7396, 1.7341, 1.7291, 1.7247,
    1.7207, 1.7171, 1.7139, 1.7109, 1.7081, 1.7056, 1.7033, 1.7011, 1.6991, 1.6973,
)  # fmt: skip

NATIONAL = {"E1": 1, "E2": -1, "E3": -1, "E4": -1, "E5": 1}  # expected sign of c
AVERAGE = "E6"
AVERAGE_PARTS = ("E1", "E2", "E3")
NATIONAL_FAMILY = (*NATIONAL, AVERAGE)
BENCHMARKS = ("last_time", "midterm_rule", "present_rule")
NOT_NEW = ("E2", "E3")  # close to formulas whose scores were seen in October 2026
FIRST_NEEDED = {"us_house": 8, "president": 6}

STATE = {"S1": -1, "S2": 1}
STATE_NEEDED = {"us_senate": 6, "us_house": 6, "president": 4}
STATE_FIRST_CYCLE = 1994
STATE_FAMILY = tuple(f"{name}_{office}" for name in STATE for office in ("us_senate", "us_house"))


def t95(freedom: int) -> float:
    if freedom < 1:
        raise ValueError("no degrees of freedom left")
    return _T95[min(freedom, len(_T95)) - 1]


# ------------------------------------------------------------------- national formulas
def least_squares(x: np.ndarray, y: np.ndarray, new: np.ndarray) -> tuple[float, float, np.ndarray]:
    """Prediction for ``new``, half width of its 90 percent range, and the coefficients.

    ``x`` holds the constant in its first column. The range is the usual prediction range of a
    regression: it counts the scatter and the doubt about the coefficients.
    """
    n, k = x.shape
    if n <= k or np.linalg.matrix_rank(x) < k:
        raise ValueError("too few different elections for this formula")
    coef, *_ = np.linalg.lstsq(x, y, rcond=None)
    left = y - x @ coef
    variance = float(left @ left) / (n - k)
    spread = math.sqrt(variance * (1 + float(new @ np.linalg.inv(x.T @ x) @ new)))
    return float(new @ coef), t95(n - k) * spread, coef


def _design(rows: pd.DataFrame, office: str, column: str | None) -> np.ndarray:
    """a, then b*midterm for the House vote only, then c*x."""
    parts = [np.ones(len(rows))]
    if office == "us_house":
        parts.append(rows["midterm"].to_numpy(float))
    if column is not None:
        parts.append(rows[column].to_numpy(float))
    return np.column_stack(parts)


def _to_president(dem: float, party: str) -> float:
    return dem if party == "DEMOCRAT" else 1 - dem


def benchmark_history(panel: pd.DataFrame, office: str) -> pd.DataFrame:
    """The columns that ``national_history_forecast`` reads. The sign follows the existing panels."""
    sign = panel["president_party"].map({"DEMOCRAT": -1.0, "REPUBLICAN": 1.0})
    midterm = panel["midterm"] if office == "us_house" else 0.0
    return pd.DataFrame(
        {
            "cycle": panel["cycle"],
            "national_dem_share": panel[f"dem_{office}"],
            "midterm_penalty": sign * midterm,
        }
    )


def walk_national(panel: pd.DataFrame, office: str, *, leave_out: int | None = None) -> pd.DataFrame:
    """One row per election and method, in the order of time.

    ``leave_out`` drops one election from the estimates and from the list of predictions. It is
    used once, for the information about 2020. The two rules that only look back still see it.
    """
    rows = panel.dropna(subset=[f"dem_{office}"]).sort_values("cycle").reset_index(drop=True)
    if office == "president":
        rows = rows[rows["midterm"].eq(0)].reset_index(drop=True)
    y = np.array(
        [_to_president(d, p) for d, p in zip(rows[f"dem_{office}"], rows["president_party"], strict=True)]
    )
    history = benchmark_history(rows, office)
    keep = np.ones(len(rows), bool) if leave_out is None else rows["cycle"].ne(leave_out).to_numpy()
    looking_back: dict[str, list[float]] = {"last_time": [], "present_rule": []}
    out: list[dict] = []
    for i, row in rows.iterrows():
        i = int(str(i))
        cycle, party = int(row["cycle"]), str(row["president_party"])
        before = keep & (np.arange(len(rows)) < i)
        scored = int(np.arange(len(rows))[:i].size) >= FIRST_NEEDED[office] and bool(keep[i])
        base = {
            "office": office,
            "cycle": cycle,
            "midterm": int(row["midterm"]),
            "president_party": party,
            "actual": y[i],
            "n_train": int(before.sum()),
            "train_from": int(rows["cycle"][before].min()) if before.any() else None,
            "train_through": int(rows["cycle"][before].max()) if before.any() else None,
        }
        # Benchmarks that only look back. Their ranges come from their own earlier errors.
        for name, errors in looking_back.items():
            if i == 0:
                continue
            penalty = float(history["midterm_penalty"].iloc[i]) if name == "present_rule" else 0.0
            dem = national_history_forecast(history, cycle=cycle, penalty=penalty)
            guess = _to_president(dem, party)
            half = t95(len(errors)) * math.sqrt(sum(e * e for e in errors) / len(errors)) if errors else None
            if scored:
                out.append({**base, "method": name, "prediction": guess, "half_width": half, "c": None})
            errors.append(guess - y[i])
        if not scored:
            continue
        parts = {}
        for name in ("midterm_rule", *NATIONAL):
            column = None if name == "midterm_rule" else name
            usable = before if column is None else before & rows[column].notna().to_numpy()
            if column is not None and pd.isna(row[column]):
                continue
            here = rows.iloc[[i]]
            guess, half, coef = least_squares(
                _design(rows[usable], office, column), y[usable], _design(here, office, column)[0]
            )
            c = None if column is None else float(coef[-1])
            guess = float(np.clip(guess, 0, 1))
            parts[name] = (guess, half)
            out.append({**base, "method": name, "prediction": guess, "half_width": half, "c": c})
        if all(p in parts for p in AVERAGE_PARTS):
            guess, half = (float(np.mean([parts[p][k] for p in AVERAGE_PARTS])) for k in (0, 1))
            out.append({**base, "method": AVERAGE, "prediction": guess, "half_width": half, "c": None})
    result = pd.DataFrame(out)
    result["error"] = result["prediction"] - result["actual"]
    result["prediction_dem_share"] = np.where(
        result["president_party"].eq("DEMOCRAT"), result["prediction"], 1 - result["prediction"]
    )
    result["inside_90"] = result["error"].abs() <= result["half_width"].astype(float)
    return result


def interval_score(error: np.ndarray, half: np.ndarray, level: float = LEVEL) -> np.ndarray:
    """Width of the range plus a penalty for each result outside it. Smaller is better."""
    return 2 * half + (2 / (1 - level)) * np.clip(np.abs(error) - half, 0, None)


def measures(rows: pd.DataFrame) -> dict:
    """All measures of the plan for one method, in points of vote share."""
    error = 100 * rows["error"].to_numpy(float)
    half = 100 * rows["half_width"].to_numpy(float)
    return {
        "n": len(rows),
        "average_error": float(np.abs(error).mean()),
        "root_mean_square_error": float(np.sqrt((error**2).mean())),
        "average_miss": float(error.mean()),
        "coverage_90": float((np.abs(error) <= half).mean()),
        "average_width_90": float(2 * half.mean()),
        "interval_score_90": float(interval_score(error, half).mean()),
    }


def national_scores(predictions: pd.DataFrame) -> dict:
    """Measures by office, method and kind of election."""
    out: dict[str, dict] = {}
    for (office, method), rows in predictions.groupby(["office", "method"]):
        cuts = {"all": rows}
        if office == "us_house":
            cuts["presidential_years"] = rows[rows["midterm"].eq(0)]
            cuts["midterms"] = rows[rows["midterm"].eq(1)]
        out.setdefault(str(office), {})[str(method)] = {k: measures(v) for k, v in cuts.items() if len(v)}
    return out


# -------------------------------------------------------------- correction for several tries
def _t_statistics(gains: np.ndarray, signs: np.ndarray) -> np.ndarray:
    """Average gain divided by its standard error, for each pattern of signs (rows)."""
    known = ~np.isnan(gains)
    filled = np.where(known, gains, 0.0)
    n = known.sum(axis=0)
    mean = signs @ filled / n
    squares = (filled**2).sum(axis=0)
    variance = np.clip(squares - n * mean**2, 0, None) / (n - 1)
    with np.errstate(divide="ignore", invalid="ignore"):
        t = mean / np.sqrt(variance / n)
    return np.where(np.isnan(t), 0.0, t)


def adjusted_p(gains: pd.DataFrame, *, family: int) -> dict[str, float]:
    """Chance of a gain this large in the best of all formulas, by switching signs.

    ``gains``: one row per election, one column per formula; missing where a formula made no
    prediction. All patterns are used, and each pattern is the same for all formulas.
    """
    values = gains.to_numpy(float)
    elections = len(values)
    if elections > 22:
        raise ValueError("too many elections for all patterns")
    observed = _t_statistics(values, np.ones((1, elections)))[0]
    count = np.zeros(values.shape[1])
    block = min(elections, 14)
    low = np.array(list(product((1.0, -1.0), repeat=block)))
    for high in product((1.0, -1.0), repeat=elections - block):
        signs = np.hstack([low, np.tile(high, (len(low), 1))]) if high else low
        largest = _t_statistics(values, signs).max(axis=1)
        count += (largest[:, None] >= observed[None, :] - 1e-12).sum(axis=0)
    share = count / 2**elections * (family / values.shape[1])
    return {str(name): float(min(1.0, p)) for name, p in zip(gains.columns, share, strict=True)}


def one_left_out(gains: pd.Series) -> float:
    """Smallest average gain when any single election is left out."""
    values = gains.dropna().to_numpy(float)
    return float(min(np.delete(values, i).mean() for i in range(len(values))))


# ------------------------------------------------------------------------ national rule
def national_gains(predictions: pd.DataFrame) -> pd.DataFrame:
    """Gain over the midterm rule on the House vote, per election and formula, in points."""
    house = predictions[predictions["office"].eq("us_house")]
    size = house.assign(size=100 * house["error"].abs()).pivot(index="cycle", columns="method", values="size")
    ran = [name for name in NATIONAL_FAMILY if name in size]
    return pd.DataFrame({name: size["midterm_rule"] - size[name] for name in ran})


def sign_share(predictions: pd.DataFrame, office: str, name: str) -> float:
    c = predictions[predictions["office"].eq(office) & predictions["method"].eq(name)]["c"].astype(float)
    return float((c * NATIONAL[name] > 0).mean())


def national_decision(predictions: pd.DataFrame) -> dict:
    """The six conditions of the plan for each national formula."""
    scores = national_scores(predictions)
    gains = national_gains(predictions)
    p = adjusted_p(gains, family=len(NATIONAL_FAMILY))
    table: dict[str, dict] = {}
    for name in NATIONAL_FAMILY:
        if name not in gains:
            table[name] = {"ran": False, "promoted": False}
            continue
        house = {m: scores["us_house"][m]["all"]["average_error"] for m in (name, *BENCHMARKS)}
        pres = {m: scores["president"][m]["all"]["average_error"] for m in (name, *BENCHMARKS)}
        parts = AVERAGE_PARTS if name == AVERAGE else (name,)
        signs = {part: sign_share(predictions, "us_house", part) for part in parts}
        coverage = scores["us_house"][name]["all"]["coverage_90"]
        left_out = one_left_out(gains[name])
        lead = {m: house[m] - house[name] for m in BENCHMARKS}
        lead_president = {m: pres[m] - pres[name] for m in BENCHMARKS}
        conditions = {
            "1_house_error_0.2_smaller_than_each_benchmark": min(lead.values()) >= 0.2,
            "2_adjusted_p_at_most_0.10": p[name] <= 0.10,
            "3_at_least_85_percent_inside": coverage >= 0.85,
            "4_expected_sign_in_90_percent": min(signs.values()) >= 0.90,
            "5_beats_midterm_rule_without_any_one_election": left_out > 0,
            "6_presidential_error_smaller_than_benchmarks": min(lead_president.values()) > 0,
        }
        table[name] = {
            "ran": True,
            "not_new": name in NOT_NEW,
            "conditions": conditions,
            "house_average_error": house[name],
            "house_lead_over": lead,
            "president_average_error": pres[name],
            "president_lead_over": lead_president,
            "adjusted_p": p[name],
            "coverage_90": coverage,
            "expected_sign_share": signs,
            "expected_sign_share_president": {k: sign_share(predictions, "president", k) for k in parts},
            "smallest_gain_with_one_election_left_out": left_out,
            "elections_better_than_midterm_rule": int((gains[name] > 0).sum()),
            "passed": all(conditions.values()),
        }
    passed = [name for name, row in table.items() if row.get("passed")]
    chosen = min(passed, key=lambda name: table[name]["house_average_error"]) if passed else None
    for name, row in table.items():
        row["promoted"] = name == chosen
    return {"formulas": table, "passed": passed, "promoted": chosen}


# ------------------------------------------------------------------------- state formulas
def walk_state(present: pd.DataFrame, inputs: pd.DataFrame, name: str, office: str) -> pd.DataFrame:
    """The present model and the same model with the state correction, race by race.

    ``present``: cycle, state_po, race_id, pred_dem_share, resid_sigma, two_party_dem_share, from the
    chronological test. ``c`` comes from the errors of earlier elections only.
    """
    rows = present[present["cycle"].ge(STATE_FIRST_CYCLE) & present["cycle"].mod(2).eq(0)]
    rows = rows.merge(inputs[["cycle", "state_po", name]], on=["cycle", "state_po"], how="left")
    if rows[name].isna().any():
        raise ValueError(f"{name}: a race has no state value")
    rows = rows.sort_values(["cycle", "race_id"]).reset_index(drop=True)
    by = rows["cycle"]
    rows["z"] = rows[name] - rows[name].groupby(by).transform("mean")
    rows["short"] = rows["two_party_dem_share"] - rows["pred_dem_share"]  # what the present model lacks
    rows["short"] -= rows["short"].groupby(by).transform("mean")
    out = []
    cycles = sorted(int(c) for c in by.unique())
    for cycle in cycles[STATE_NEEDED[office] :]:
        train, test = rows[rows["cycle"] < cycle], rows[rows["cycle"].eq(cycle)].copy()
        c = float((train["z"] @ train["short"]) / (train["z"] @ train["z"]))
        test["c"] = c
        test["corrected"] = (test["pred_dem_share"] + c * test["z"]).clip(0, 1)
        test["n_train_elections"] = train["cycle"].nunique()
        test["n_train_races"] = len(train)
        test["train_through"] = int(train["cycle"].max())
        out.append(test)
    result = pd.concat(out, ignore_index=True)
    result["formula"], result["office"] = name, office
    keep = [
        "formula", "office", "cycle", "race_id", "state_po", "two_party_dem_share", "pred_dem_share",
        "corrected", "resid_sigma", "z", "c", "n_train_elections", "n_train_races", "train_through",
    ]  # fmt: skip
    return result[keep]


def _election_measures(rows: pd.DataFrame, column: str) -> dict:
    error = 100 * (rows[column] - rows["two_party_dem_share"]).to_numpy(float)
    sigma = rows["resid_sigma"].to_numpy(float)
    half = 100 * Z * sigma
    level = error - error.mean()  # the average error of this election is taken out
    chance = forecast_eval.win_prob_from_normal(rows[column].to_numpy(float), sigma)
    won = (rows["two_party_dem_share"].to_numpy(float) > 0.5).astype(float)
    return {
        "average_error_within": float(np.abs(level).mean()),
        "average_error": float(np.abs(error).mean()),
        "root_mean_square_error": float(np.sqrt((error**2).mean())),
        "average_miss": float(error.mean()),
        "coverage_90": float((np.abs(error) <= half).mean()),
        "average_width_90": float(2 * half.mean()),
        "interval_score_90": float(interval_score(error, half).mean()),
        "brier": forecast_eval.brier_score(chance, won),
        "log_score": forecast_eval.log_score(chance, won),
    }


def state_scores(predictions: pd.DataFrame) -> pd.DataFrame:
    """One row per election and version (present, corrected). Averages count elections equally."""
    rows = []
    for cycle, group in predictions.groupby("cycle"):
        for version, column in (("present", "pred_dem_share"), ("corrected", "corrected")):
            row = {"cycle": int(str(cycle)), "version": version, "races": len(group)}
            rows.append({**row, **_election_measures(group, column)})
    return pd.DataFrame(rows)


def state_summary(scores: pd.DataFrame, cycles: pd.Series | None = None) -> dict:
    chosen = scores if cycles is None else scores[scores["cycle"].isin(cycles)]
    names = [c for c in scores.columns if c not in ("cycle", "version", "races")]
    out = {}
    for version, rows in chosen.groupby("version"):
        out[str(version)] = {"n": len(rows), "races": int(rows["races"].sum())}
        out[str(version)].update({k: float(rows[k].mean()) for k in names})
    return out


def state_gain(scores: pd.DataFrame) -> pd.Series:
    """Gain per election: average error of the present model minus the corrected one, in points.

    The average error of the election is taken out of both first.
    """
    table = scores.pivot(index="cycle", columns="version", values="average_error_within")
    return table["present"] - table["corrected"]


def state_decision(predictions: dict[tuple[str, str], pd.DataFrame]) -> dict:
    """The conditions of the plan for S1 and S2 in each office. For president: description only."""
    scores = {key: state_scores(rows) for key, rows in predictions.items()}
    gains = pd.DataFrame({f"{n}_{o}": state_gain(s) for (n, o), s in scores.items() if o != "president"})
    p = adjusted_p(gains, family=len(STATE_FAMILY))
    out: dict[str, dict] = {}
    for (name, office), rows in predictions.items():
        summary = state_summary(scores[name, office])
        present, corrected = summary["present"], summary["corrected"]
        gain = state_gain(scores[name, office])
        c = rows.groupby("cycle")["c"].first()
        signs = float((c * STATE[name] > 0).mean())
        relative = 1 - corrected["average_error_within"] / present["average_error_within"]
        left_out = one_left_out(gain)
        entry: dict = {
            "present": present,
            "corrected": corrected,
            "relative_gain_within": relative,
            "c_by_election": {int(str(k)): float(v) for k, v in c.items()},
            "expected_sign_share": signs,
            "smallest_gain_with_one_election_left_out": left_out,
            "elections_better": int((gain > 0).sum()),
        }
        if office == "president":
            entry.update(description_only=True, promoted=False)
        else:
            adjusted = p[f"{name}_{office}"]
            conditions = {
                "1_error_2_percent_smaller_within_elections": relative >= 0.02,
                "2_error_not_larger_as_it_stands": corrected["average_error"] <= present["average_error"],
                "3_adjusted_p_at_most_0.10": adjusted <= 0.10,
                "4_expected_sign_in_90_percent": signs >= 0.90,
                "5_coverage_loses_at_most_2_points": present["coverage_90"] - corrected["coverage_90"]
                <= 0.02 + 1e-12,
                "6_better_without_any_one_election": left_out > 0,
            }
            entry.update(adjusted_p=adjusted, conditions=conditions, passed=all(conditions.values()))
            entry["promoted"] = entry["passed"]
        out[f"{name}_{office}"] = entry
    for office in ("us_senate", "us_house"):  # never both at once: the better one of the two
        both = [out[f"{name}_{office}"] for name in STATE if f"{name}_{office}" in out]
        if len(both) == 2 and all(entry["passed"] for entry in both):
            worse = max(both, key=lambda entry: entry["corrected"]["average_error_within"])
            worse["promoted"] = False
    return out
