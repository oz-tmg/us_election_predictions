"""Calculate the economic test for 2028 a second time, with other software and without the project's code.

    python scripts/check_economics_2028.py --data data --gold data/gold

It reads the stored source files, the tables of past results and the report of the current run
(reports/economics_2028_backtest.json). Regressions come from statsmodels, t values from scipy, the
economic files are read with pandas. Nothing from ``election_prediction`` is imported. It writes what it
compared, and the largest difference, into the folder of the run. Exit code 1 if anything differs.
"""

from __future__ import annotations

import argparse
import itertools
import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

E = ["E1", "E2", "E3", "E4", "E5"]
SIGN = {"E1": 1, "E2": -1, "E3": -1, "E4": -1, "E5": 1, "S1": -1, "S2": 1}
# Party of the president on election day. A fact of history, not read from the project's tables.
DEMOCRATS = {1978, 1980, 1994, 1996, 1998, 2000, 2010, 2012, 2014, 2016, 2022, 2024}
SENATE = [
    "state_pres_lean",
    "incumbent_dem",
    "incumbent_rep",
    "midterm_penalty",
    "open_dem_held",
    "open_rep_held",
]
HOUSE = ["district_lean", "national_dem_share", "incumbent_dem", "incumbent_rep"]
PRESIDENT = ["lag_dem_share", "national_dem_share"]
found: dict[str, float] = {}


def compare(topic: str, ours: float, theirs: float) -> None:
    gap = 0.0 if pd.isna(ours) and pd.isna(theirs) else abs(float(ours) - float(theirs))
    found[topic] = max(found.get(topic, 0.0), gap if gap == gap else float("inf"))


def economic_inputs(raw: Path) -> pd.DataFrame:
    def sheet(name: str) -> pd.DataFrame:
        table = pd.read_excel(next(raw.rglob(name)), na_values=["#N/A"])
        return table.set_index(table.columns[0]).astype(float)

    income, prices, jobless = (sheet(n) for n in ("ndpiQvQd.xlsx", "pconQvQd.xlsx", "rucQvMd.xlsx"))
    cpi = {}
    for path in raw.glob("source=bls_cpi_u_unadjusted/*/*.json"):
        for series in json.loads(path.read_text())["Results"]["series"]:
            cpi.update(
                {(series["seriesID"], i["year"] + "-" + i["period"][1:]): i["value"] for i in series["data"]}
            )
    known = pd.read_csv("data/reference/cpi_known_on_august_15.csv", dtype={"value_used": float})
    for item in known.itertuples():
        compare("prices in the BLS file", float(cpi[item.series, item.month]), item.value_in_bls_file)
    rows = []
    for t in range(1970, 2026, 2):
        mid, column = t % 4 == 2, f"{t % 100:02d}Q3"
        start, months, quarters = (t - 1, 17, 5) if mid else (t - 3, 41, 13)
        real = income["NDPI" + column] / prices["PCON" + column]
        rate = jobless["RUC" + column]
        january, before, june = known[known["cycle"].eq(t)]["value_used"]
        rows.append(
            {
                "cycle": t,
                "midterm": int(mid),
                "E1": 100 * np.log(real[f"{t}:Q2"] / real[f"{t - 1}:Q2"]),
                "E2": 100 * np.log(june / before),
                "E3": rate[f"{t}:06"] - rate[f"{t - 1}:06"],
                "E4": 1200 / months * np.log(june / january),
                "E5": 400 / quarters * np.log(real[f"{t}:Q2"] / real[f"{start}:Q1"]),
            }
        )
    return pd.DataFrame(rows)


def national_share(races: pd.DataFrame, clerk: pd.DataFrame, t: int, office: str) -> float:
    table = clerk if t < 1976 else races
    rows = table[table["cycle"].eq(t) & table["office"].eq(office)]
    if office == "us_house" and t >= 1976:
        rows = rows[rows["state_po"].ne("DC")]
    return rows["dem_votes"].sum() / (rows["dem_votes"].sum() + rows["rep_votes"].sum())


def national(x: pd.DataFrame, dem: dict[int, float], office: str, skip: int | None = None) -> pd.DataFrame:
    """Every prediction and half width, one election after the other."""
    cycles = sorted(dem)
    y = {t: dem[t] if t in DEMOCRATS else 1 - dem[t] for t in cycles}
    x = x.set_index("cycle")
    out, own = [], {"last_time": [], "present_rule": []}
    for i, t in enumerate(cycles):
        guess: dict[str, tuple[float, float]] = {}
        if i:
            last = dem[cycles[i - 1]]
            swings = [
                dem[b] - dem[a]
                for a, b in itertools.pairwise(cycles[:i])
                if b % 4 == 2 and (b in DEMOCRATS) == (t in DEMOCRATS)
            ]
            rule = last + (np.mean(swings) if office == "us_house" and t % 4 == 2 and swings else 0)
            for name, value in (("last_time", last), ("present_rule", rule)):
                mine, errors = value if t in DEMOCRATS else 1 - value, own[name]
                half = (
                    stats.t.ppf(0.95, len(errors)) * np.sqrt(np.mean(np.square(errors))) if errors else np.nan
                )
                guess[name] = (mine, half)
                errors.append(mine - y[t])
        if i < (8 if office == "us_house" else 6) or t == skip:
            continue
        train = [c for c in cycles[:i] if c != skip]
        base = ["midterm"] if office == "us_house" else []
        for name in ["midterm_rule", *E]:
            columns = base + ([] if name == "midterm_rule" else [name])
            design = (
                sm.add_constant(x.loc[train, columns], has_constant="add") if columns else np.ones(len(train))
            )
            fit = sm.OLS([y[c] for c in train], design).fit()
            new = np.array([[1.0, *x.loc[t, columns]]])
            row = fit.get_prediction(new).summary_frame(alpha=0.10).iloc[0]
            guess[name] = (row["mean"], (row["obs_ci_upper"] - row["obs_ci_lower"]) / 2)
            if name in E:
                guess[name] += (np.asarray(fit.params)[-1],)
        guess["E6"] = tuple(np.mean([guess[n][k] for n in ("E1", "E2", "E3")]) for k in (0, 1))
        for name, value in guess.items():
            c = value[2] if len(value) > 2 else np.nan
            out.append(
                {"cycle": t, "method": name, "error": 100 * (value[0] - y[t]), "half": 100 * value[1], "c": c}
            )
    return pd.DataFrame(out)


def measures(rows: pd.DataFrame) -> dict[str, float]:
    error, half = rows["error"].abs(), rows["half"]
    return {
        "average_error": error.mean(),
        "root_mean_square_error": np.sqrt((error**2).mean()),
        "average_miss": rows["error"].mean(),
        "coverage_90": (error <= half).mean(),
        "average_width_90": 2 * half.mean(),
        "interval_score_90": (2 * half + 20 * (error - half).clip(lower=0)).mean(),
    }


def best_of_all(gains: pd.DataFrame, family: int) -> dict[str, float]:
    """Adjusted p with every pattern of signs. Written with sums over halves, so it differs from the code."""
    values = gains.to_numpy(float)
    n = (~np.isnan(values)).sum(0)

    def t_value(means: np.ndarray, squares: np.ndarray) -> np.ndarray:
        return means / np.sqrt((squares / n - means**2) / (n - 1))

    filled, squares = np.nan_to_num(values), np.nansum(values**2, 0)
    observed = t_value(filled.sum(0) / n, squares)
    half = len(filled) // 2
    parts = [
        np.array(list(itertools.product((1, -1), repeat=len(p)))) @ p for p in (filled[:half], filled[half:])
    ]
    count = np.zeros(filled.shape[1])
    for one in parts[0]:
        largest = t_value((one + parts[1]) / n, squares).max(1)
        count += (largest[:, None] >= observed - 1e-12).sum(0)
    p = count / 2 ** len(filled) * family / len(n)
    return dict(zip(gains.columns, np.minimum(1, p), strict=True))


def present_model(panel: pd.DataFrame, features: list[str], needs: str) -> pd.DataFrame:
    """The model of one office, fitted on earlier elections only, with the stand-in for the national vote."""
    rows = panel.dropna(subset=[*features, "two_party_dem_share", needs])
    if "uncontested_flag" in rows:
        rows = rows[~rows["uncontested_flag"].fillna(False).astype(bool)]
    rows = rows[(rows["two_party_dem_share"] > 0) & (rows["two_party_dem_share"] < 1)]
    national_by_cycle = (
        panel.groupby("cycle")["national_dem_share"].first() if "national_dem_share" in features else None
    )
    out, misses = [], []
    for t in sorted(rows["cycle"].unique()):
        train, test = rows[rows["cycle"] < t], rows[rows["cycle"].eq(t)].copy()
        if train["cycle"].nunique() < 4:
            continue
        fit = sm.OLS(train["two_party_dem_share"], sm.add_constant(train[features].astype(float))).fit()
        doubt = 0.0
        if national_by_cycle is not None:
            earlier = national_by_cycle[national_by_cycle.index < t]
            guess = earlier.iloc[-1]
            penalty = test["midterm_penalty"].iloc[0] if "midterm_penalty" in test else 0
            if penalty:
                same = panel.groupby("cycle")["midterm_penalty"].first()
                swing = earlier.diff()[same.reindex(earlier.index).eq(penalty)].dropna()
                guess += swing.mean() if len(swing) else 0
            doubt = fit.params["national_dem_share"] * (np.std(misses, ddof=1) if len(misses) >= 3 else 0)
            misses.append(guess - test["national_dem_share"].iloc[0])
            test["national_dem_share"] = guess
        design = sm.add_constant(test[features].astype(float), has_constant="add")
        test["mine"] = fit.predict(design).clip(0, 1)
        test["sigma"] = np.hypot(np.sqrt(fit.scale), doubt)
        out.append(test)
    return pd.concat(out)


def state_measures(guess: pd.Series, rows: pd.DataFrame) -> dict[str, float]:
    error = 100 * (guess - rows["two_party_dem_share"])
    chance = pd.Series(stats.norm.cdf((guess - 0.5) / rows["sigma"]), index=rows.index)
    won = rows["two_party_dem_share"] > 0.5
    base = measures(pd.DataFrame({"error": error, "half": 100 * 1.6449 * rows["sigma"]}))
    return {
        **base,
        "average_error_within": (error - error.mean()).abs().mean(),
        "brier": ((chance - won) ** 2).mean(),
        "log_score": -np.log(chance.where(won, 1 - chance).clip(1e-12, 1)).mean(),
    }


def check_national(document: dict, data: Path, races: pd.DataFrame, folder: Path) -> None:
    x = economic_inputs(data / "raw")
    stored = pd.read_csv(folder / "inputs_national.csv")
    for name in E:
        for a, b in zip(x[name], stored[name], strict=True):
            compare("economic inputs, percentage points", a, b)
    clerk = pd.read_csv("data/reference/house_clerk_national_totals.csv")
    targets = pd.read_csv(folder / "targets_national.csv").set_index("cycle")
    predicted = pd.read_csv(folder / "predictions_national.csv").set_index(["office", "cycle", "method"])
    result, tables = document["national"], {}
    for office, cycles in (("us_house", range(1970, 2026, 2)), ("president", range(1972, 2026, 4))):
        dem = {t: national_share(races, clerk, t, office) for t in cycles}
        for t in cycles:
            compare("national shares, points", 100 * dem[t], 100 * targets[f"dem_{office}"][t])
        for skip, block in ((None, result["scores"]), (2020, result["without_2020_information_only"])):
            table = national(x, dem, office, skip)
            tables[office, skip] = table
            for row in table.itertuples() if skip is None else ():
                theirs = predicted.loc[(office, row.cycle, row.method)]
                compare("national predictions, points", row.error, 100 * theirs["error"])
                compare("national estimates, points", 100 * row.c, 100 * theirs["c"])
                compare("ranges, points", row.half, 100 * theirs["half_width"])
            for name, rows in table.groupby("method"):
                cuts = {"all": rows, "midterms": rows[rows["cycle"] % 4 == 2]}
                cuts["presidential_years"] = rows[rows["cycle"] % 4 == 0]
                for cut, theirs in block[office][name].items():
                    for key, value in measures(cuts[cut]).items():
                        wide = key in ("average_width_90", "interval_score_90")
                        compare(
                            "ranges, points" if wide else "errors, misses and shares inside",
                            value,
                            theirs[key],
                        )
        y = [dem[t] if t in DEMOCRATS else 1 - dem[t] for t in cycles]
        rows = x.set_index("cycle").loc[list(cycles)]
        for name in E:
            columns = ["midterm", name] if office == "us_house" else [name]
            fit = sm.OLS(100 * np.array(y), sm.add_constant(rows[columns])).fit()
            theirs, (low, high) = (
                result["all_elections_information_only"][office][name],
                fit.conf_int(0.1).loc[name],
            )
            for a, b in ((fit.params[name], "estimate"), (low, "low_90"), (high, "high_90")):
                compare("estimates over all elections", a, theirs[b])
    size = (
        tables["us_house", None]
        .assign(size=lambda t: t["error"].abs())
        .pivot(index="cycle", columns="method", values="size")
    )
    gains = pd.DataFrame({n: size["midterm_rule"] - size[n] for n in [*E, "E6"]})
    adjusted = best_of_all(gains, 6)
    average = {
        o: tables[o, None].groupby("method")["error"].apply(lambda e: e.abs().mean())
        for o in ("us_house", "president")
    }
    rules = ["last_time", "midterm_rule", "present_rule"]
    for name, row in result["decision"]["formulas"].items():
        parts = ["E1", "E2", "E3"] if name == "E6" else [name]
        shares = {}
        for part in parts:
            for office, key in (
                ("us_house", "expected_sign_share"),
                ("president", "expected_sign_share_president"),
            ):
                c = tables[office, None].query("method == @part")["c"]
                compare("shares of the expected sign", (c * SIGN[part] > 0).mean(), row[key][part])
                shares[office, part] = (c * SIGN[part] > 0).mean()
        lead = {o: min(average[o][r] - average[o][name] for r in rules) for o in average}
        out_one = min(gains[name].drop(t).mean() for t in gains.index)
        compare("adjusted p", adjusted[name], row["adjusted_p"])
        compare("gain without any one election", out_one, row["smallest_gain_with_one_election_left_out"])
        inside = measures(tables["us_house", None].query("method == @name"))["coverage_90"]
        mine = [
            lead["us_house"] >= 0.2,
            adjusted[name] <= 0.10,
            inside >= 0.85,
            min(shares["us_house", p] for p in parts) >= 0.9,
            out_one > 0,
            lead["president"] > 0,
        ]
        compare("yes or no of each condition", mine != list(row["conditions"].values()), 0)


def check_states(document: dict, gold: Path, folder: Path) -> None:
    states = pd.read_csv(folder / "inputs_states.csv")
    w = np.where(states["cycle"].isin(DEMOCRATS), 1, -1)
    states["S1"] = w * (states["unemployment_june"] - states["unemployment_june_before"])
    states["S2"] = w * 100 * np.log(states["jobs_june"] / states["jobs_june_before"])
    panels = {n: pd.read_parquet(gold / f"{n}_panel.parquet") for n in ("house", "senate", "presidential")}
    pres = panels["presidential"].set_index(["state_po", "cycle"])
    senate = panels["senate"].copy()
    before = [
        (s, max((c for c in range(1976, t, 4)), default=0))
        for s, t in zip(senate["state_po"], senate["cycle"], strict=True)
    ]
    for column in ("two_party_dem_share", "national_dem_share"):
        senate[f"pres_{column}"] = [pres[column].get(key, np.nan) for key in before]
    senate["state_pres_lean"] = senate["pres_two_party_dem_share"] - senate["pres_national_dem_share"]
    models = {
        "us_senate": present_model(senate, SENATE, "pres_two_party_dem_share"),
        "us_house": present_model(panels["house"], HOUSE, "lag_dem_share"),
        "president": present_model(panels["presidential"], PRESIDENT, "lag_dem_share"),
    }
    stored = pd.read_csv(folder / "predictions_states.csv")
    gains, decision = {}, document["states"]["decision"]
    for office, needed in (("us_senate", 6), ("us_house", 6), ("president", 4)):
        rows = models[office].query("cycle >= 1994 and cycle % 2 == 0")
        rows = rows.merge(states[["cycle", "state_po", "S1", "S2"]], on=["cycle", "state_po"])
        cycles = sorted(rows["cycle"].unique())
        for name in ("S1", "S2"):
            z = rows[name] - rows.groupby("cycle")[name].transform("mean")
            left = rows["two_party_dem_share"] - rows["mine"]
            left = left - left.groupby(rows["cycle"]).transform("mean")
            scores, cs = {"present": [], "corrected": []}, []
            theirs = stored[stored["formula"].eq(name) & stored["office"].eq(office)].set_index(
                ["cycle", "race_id"]
            )
            for t in cycles[needed:]:
                old, now = rows["cycle"] < t, rows["cycle"].eq(t)
                c = sm.OLS(left[old], z[old]).fit().params.iloc[0]
                cs.append(c)
                test = rows[now]
                better = (test["mine"] + c * z[now]).clip(0, 1)
                scores["present"].append(state_measures(test["mine"], test))
                scores["corrected"].append(state_measures(better, test))
                other = theirs.loc[t].loc[test["race_id"]]
                for topic, a, b in (
                    (
                        "predictions of the present models, points",
                        100 * test["mine"],
                        100 * other["pred_dem_share"],
                    ),
                    ("predictions with S1 and S2, points", 100 * better, 100 * other["corrected"]),
                    ("spread of the present models, points", 100 * test["sigma"], 100 * other["resid_sigma"]),
                ):
                    compare(topic, np.abs(a.to_numpy() - b.to_numpy()).max(), 0)
                compare("races in each election", len(test), len(theirs.loc[t]))
            entry = decision[f"{name}_{office}"]
            tables = {k: pd.DataFrame(v) for k, v in scores.items()}
            for version, table in tables.items():
                for key, value in table.mean().items():
                    compare("scores of the state formulas", value, entry[version][key])
            compare(
                "shares of the expected sign",
                np.mean(np.array(cs) * SIGN[name] > 0),
                entry["expected_sign_share"],
            )
            gain = tables["present"]["average_error_within"] - tables["corrected"]["average_error_within"]
            gains[f"{name}_{office}"] = pd.Series(gain.to_numpy(), index=cycles[needed:])
    adjusted = best_of_all(
        pd.DataFrame({k: v for k, v in gains.items() if "president" not in k}).sort_index(), 4
    )
    for key, p in adjusted.items():
        row, gain = decision[key], gains[key]
        compare("adjusted p", p, row["adjusted_p"])
        out_one = min(gain.drop(t).mean() for t in gain.index)
        compare("gain without any one election", out_one, row["smallest_gain_with_one_election_left_out"])
        old, new = row["present"], row["corrected"]
        mine = [
            new["average_error_within"] <= 0.98 * old["average_error_within"],
            new["average_error"] <= old["average_error"],
            p <= 0.10,
            row["expected_sign_share"] >= 0.9,
            old["coverage_90"] - new["coverage_90"] <= 0.02 + 1e-12,
            out_one > 0,
        ]
        compare("yes or no of each condition", mine != list(row["conditions"].values()), 0)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--gold", type=Path, default=Path("data/gold"))
    parser.add_argument("--reports", type=Path, default=Path("reports"))
    args = parser.parse_args()
    document = json.loads((args.reports / "economics_2028_backtest.json").read_text())
    folder = args.reports / document["folder"]
    check_national(document, args.data, pd.read_parquet(args.gold / "race_results.parquet"), folder)
    check_states(document, args.gold, folder)
    # The code has t values with four decimals. That moves the widths of the ranges a little.
    limits = {"ranges, points": 1e-3, "estimates over all elections": 1e-3}
    for topic, gap in found.items():
        print(f"{'ok ' if gap <= limits.get(topic, 1e-6) else 'BAD'} {gap:.1e} {topic}")
    bad = [topic for topic, gap in found.items() if gap > limits.get(topic, 1e-6)]
    report = {
        "tools": "statsmodels, scipy and pandas, without the code of the test",
        "script": "scripts/check_economics_2028.py",
        "largest_difference": max(float(f"{v:.1e}") for k, v in found.items() if k not in limits),
        "largest_difference_of_a_range": max(float(f"{found[k]:.1e}") for k in limits),
        "differences": {k: float(f"{v:.1e}") for k, v in found.items()},
        "all_within_limits": not bad,
        "covered": [
            "the five national numbers, read again from the stored files, and the national shares",
            "every prediction, estimate, range and score of the nine national methods, "
            "and the scores without 2020",
            "the present models of the three offices, fitted again from the tables of past results",
            "every estimate, prediction and score of S1 and S2",
            "the adjusted p with all patterns of signs, and each yes or no of the rule",
            "the shares of the expected sign and the estimates over all elections",
        ],
        "not_covered": [
            "the reading of the 16 state releases "
            "(25 of their 816 rows were compared by eye after the first run)",
            "the numbers read by hand from the scans of the Clerk",
            "the way the tables of past results are built from the source files",
        ],
    }
    (folder / "second_calculation.json").write_text(json.dumps(report, indent=1) + "\n")
    print("differences beyond the limit:", bad or "none")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
