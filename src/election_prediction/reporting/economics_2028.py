"""Write the report of the 2028 economics test: one JSON file, one page of text, one figure.

Every number in the text comes from the result document. The sentences that state an outcome
are chosen by the same document, so the text cannot say more than the test.
"""

from __future__ import annotations

import json
from pathlib import Path

NAMES = {
    "last_time": "Same as last time",
    "midterm_rule": "Midterm rule only",
    "present_rule": "Present rule",
    "E1": "E1 real income, one year",
    "E2": "E2 inflation, one year (not new)",
    "E3": "E3 unemployment, one year (not new)",
    "E4": "E4 inflation since the term began",
    "E5": "E5 real income since the term began",
    "E6": "E6 average of E1, E2, E3 (two parts not new)",
    "S1": "S1 state unemployment",
    "S2": "S2 state jobs",
}
OFFICES = {"us_senate": "Senate", "us_house": "House", "president": "President"}
BENCHMARKS = ("last_time", "midterm_rule", "present_rule")
FORMULAS = ("E1", "E2", "E3", "E4", "E5", "E6")
STEM = "economics_2028_backtest"


def _points(value: float) -> str:
    return f"{value:.2f}"


def _signed(value: float) -> str:
    return f"{value:+.2f}"


def _percent(value: float) -> str:
    return f"{100 * value:.0f}%"


def _yes(value: bool) -> str:
    return "yes" if value else "**no**"


def _table(head: list[str], rows: list[list[str]]) -> list[str]:
    line = "|" + "|".join(["---", *["---:"] * (len(head) - 1)]) + "|"
    return ["| " + " | ".join(head) + " |", line, *["| " + " | ".join(row) + " |" for row in rows], ""]


def _score_rows(scores: dict, cut: str) -> list[list[str]]:
    rows = []
    for name in (*BENCHMARKS, *FORMULAS):
        if name not in scores or cut not in scores[name]:
            continue
        m = scores[name][cut]
        rows.append(
            [
                NAMES[name],
                str(m["n"]),
                _points(m["average_error"]),
                _points(m["root_mean_square_error"]),
                _signed(m["average_miss"]),
                _percent(m["coverage_90"]),
                _points(m["average_width_90"]),
                _points(m["interval_score_90"]),
            ]
        )
    return rows


SCORE_HEAD = [
    "Method",
    "Elections",
    "Average error",
    "Root mean square error",
    "Average miss",
    "Inside 90% range",
    "Width of range",
    "Interval score",
]


def _failed_national(name: str, row: dict) -> str:
    """In words: which conditions one formula did not meet."""
    if not row["ran"]:
        return f"- **{NAMES[name]}** could not be run and counts as failed."
    values, out = list(row["conditions"].values()), []
    lead, lead_president = row["house_lead_over"], row["president_lead_over"]
    if not values[0]:
        best = min(lead, key=lambda k: lead[k])
        side = "smaller" if lead[best] > 0 else "larger"
        out.append(
            f"error on the House vote {_points(row['house_average_error'])}, that is {_points(abs(lead[best]))} {side} "
            f"than '{NAMES[best].lower()}' (needed: 0.20 smaller)"
        )
    if not values[1]:
        out.append(f"adjusted p {row['adjusted_p']:.2f} (needed: 0.10 or less)")
    if not values[2]:
        out.append(f"{_percent(row['coverage_90'])} inside the 90 percent range (needed: 85%)")
    if not values[3]:
        weak = min(row["expected_sign_share"], key=lambda k: row["expected_sign_share"][k])
        part = f" of {weak}" if len(row["expected_sign_share"]) > 1 else ""
        out.append(
            f"expected sign{part} in {_percent(row['expected_sign_share'][weak])} of the estimates (needed: 90%)"
        )
    if not values[4] and lead["midterm_rule"] > 0:
        out.append("its gain over the midterm rule depends on one election")
    if not values[5]:
        best = min(lead_president, key=lambda k: lead_president[k])
        out.append(
            f"error on the presidential vote {_points(row['president_average_error'])}, that is "
            f"{_points(abs(lead_president[best]))} larger than the best simple rule"
        )
    return f"- **{NAMES[name]}**: " + "; ".join(out) + "."


def _failed_state(key: str, row: dict) -> str:
    name, office = key.split("_", 1)
    values, out = list(row["conditions"].values()), []
    size = 100 * row["relative_gain_within"]
    if not values[0]:
        out.append(
            f"error {abs(size):.1f} percent {'smaller' if size > 0 else 'larger'} than the present model "
            "(needed: 2 percent smaller)"
        )
    if not values[1]:
        out.append("also larger before the average miss of each election is taken out")
    if not values[2]:
        out.append(f"adjusted p {row['adjusted_p']:.2f} (needed: 0.10 or less)")
    if not values[3]:
        out.append(f"expected sign in {_percent(row['expected_sign_share'])} of the estimates (needed: 90%)")
    if not values[4]:
        out.append("the 90 percent range loses more than two points of coverage")
    if not values[5] and size > 0:
        out.append("its gain depends on one election")
    return f"- **{NAMES[name]}, {OFFICES[office]}**: " + "; ".join(out) + "."


def _stands_out(document: dict) -> list[str]:
    """A few plain observations. Each one is read off the results."""
    national, states = document["national"], document["states"]["decision"]
    table = {n: r for n, r in national["decision"]["formulas"].items() if r["ran"]}
    house, president = national["scores"]["us_house"], national["scores"]["president"]
    out = []
    near = min(table, key=lambda n: table[n]["house_average_error"])
    lead = table[near]["house_lead_over"]["midterm_rule"]
    out.append(
        f"- The smallest error of a formula on the House vote is {_points(table[near]['house_average_error'])} ({near}). "
        f"The midterm rule, which knows no economic number, has {_points(house['midterm_rule']['all']['average_error'])}. "
        f"The formula is {_points(abs(lead))} points {'better' if lead > 0 else 'worse'}."
    )
    better = [n for n, r in table.items() if min(r["president_lead_over"].values()) > 0]
    count = president["midterm_rule"]["all"]["n"]
    if better:
        best = min(president[m]["all"]["average_error"] for m in BENCHMARKS)
        named = " and ".join(f"{n} ({_points(table[n]['president_average_error'])})" for n in better)
        out.append(
            f"- On the presidential vote {named} did better than the best simple rule ({_points(best)}). These are only "
            f"{count} elections, and the House vote is the main test."
        )
    else:
        out.append(
            f"- On the presidential vote no formula did better than the simple rules ({count} elections)."
        )
    signs = {n: table[n]["expected_sign_share"][n] for n in ("E1", "E2", "E3", "E4", "E5") if n in table}
    unsteady = [n for n, share in signs.items() if share < 0.9]
    steady = [n for n, share in signs.items() if share >= 0.9]
    if unsteady:
        listed = ", ".join(f"{n} in {_percent(signs[n])}" for n in unsteady)
        out.append(
            f"- Unsteady direction: the expected sign appeared for {listed} of the estimates. Whether the number counted "
            "for or against the president's party depended on the elections used."
        )
    if steady:
        out.append(
            f"- Steady direction: {', '.join(steady)}. A steady direction alone did not make the predictions better."
            if not any(table[n].get("passed") for n in steady)
            else f"- Steady direction: {', '.join(steady)}."
        )
    if all(house[n]["all"]["coverage_90"] > 0.94 for n in table):
        out.append(
            "- The 90 percent ranges of the formulas held nearly every result. They may be too wide; so few elections "
            "cannot settle that."
        )
    rule, simple = (house[m]["all"]["average_error"] for m in ("present_rule", "midterm_rule"))
    if rule > simple:
        out.append(
            f"- The present rule of the project ({_points(rule)}) was farther off than the midterm rule ({_points(simple)}). "
            "It was only a benchmark here. This test does not decide about it."
        )
    changes = [100 * abs(r["relative_gain_within"]) for r in states.values() if not r.get("description_only")]
    out.append(
        f"- The state formulas changed the error of the present models by at most {max(changes):.1f} percent."
    )
    return out


def _short(document: dict) -> list[str]:
    """The first lines of the page."""
    national = document["national"]["decision"]
    states = {k: v for k, v in document["states"]["decision"].items() if not v.get("description_only")}
    won = [k for k, v in states.items() if v["promoted"]]
    lines = []
    if national["promoted"]:
        lines.append(
            f"**{NAMES[national['promoted']]}** passed all six conditions and is used as the plan says. "
            f"{len(FORMULAS) - len(national['passed'])} of the six national formulas failed."
        )
    else:
        lines.append(
            "**No national formula passed.** All six were tested as planned, and each one missed at least one "
            "condition."
        )
    if won:
        names = ", ".join(f"{NAMES[k.split('_', 1)[0]]} ({OFFICES[k.split('_', 1)[1]]})" for k in won)
        lines.append(f"**State formulas that passed: {names}.** The others failed.")
    else:
        lines.append("**No state formula passed,** neither for the Senate nor for the House.")
    if not national["promoted"] and not won:
        lines.append(
            "So nothing is promoted. In the 2028 forecast the economy stays a side figure. That is a full result, "
            "not a missing one."
        )
    return [" ".join(lines), ""]


def text(document: dict, folder_name: str) -> str:
    national, states = document["national"], document["states"]
    scores, decision = national["scores"], national["decision"]
    n_house = scores["us_house"]["midterm_rule"]["all"]["n"]
    n_president = scores["president"]["midterm_rule"]["all"]["n"]
    first, last = document["plan_first_commit"][:7], document["plan_commit"][:7]
    out = [
        "# Economic Data in the 2028 Forecast: Result of the Test",
        "",
        f"_Run once on {document['run_date']}. The formulas, the data and the rule were fixed before in the "
        f"[plan](../docs/economics-2028-plan.md) (first commit `{first}`, last commit before the run `{last}`). No result of 2026 was used._",
        "",
        "## In Short",
        "",
        *_short(document),
        "## What Failed",
        "",
        "National formulas. The error is the average distance from the result, in points of vote share. A formula that "
        "does not beat the midterm rule at all also fails point 5 of the rule; this is not repeated here.",
        "",
        *[_failed_national(n, r) for n, r in decision["formulas"].items() if not r.get("passed")],
        "",
        "State formulas, compared with the present model of the same office:",
        "",
        *[
            _failed_state(k, r)
            for k, r in states["decision"].items()
            if not r.get("description_only") and not r["passed"]
        ],
        "",
        f"![Average error of each method](./{STEM}.png)",
        "",
        "## What Stands Out",
        "",
        *_stands_out(document),
        "",
        "## National Formulas",
        "",
        f"What is predicted: the share of the president's party in the two-party vote. House vote: {n_house} elections, "
        f"1986 to 2024, each from earlier elections only (from 1970). Presidential vote: {n_president} elections, 1996 to "
        "2024 (from 1972). Smaller is better in every column except 'inside'. An average miss above zero means the "
        "method gave the president's party too much.",
        "",
        "Formulas marked 'not new' are close to formulas whose scores were seen in October 2026.",
        "",
        "**House vote, all years**",
        "",
        *_table(SCORE_HEAD, _score_rows(scores["us_house"], "all")),
        "**House vote, presidential years**",
        "",
        *_table(SCORE_HEAD, _score_rows(scores["us_house"], "presidential_years")),
        "**House vote, midterms**",
        "",
        *_table(SCORE_HEAD, _score_rows(scores["us_house"], "midterms")),
        "**Presidential vote**",
        "",
        *_table(SCORE_HEAD, _score_rows(scores["president"], "all")),
        "For the presidential vote 'midterm rule only' means the average of earlier elections, and the present rule "
        "gives the same numbers as 'same as last time'. In all tables the ranges of 'same as last time' and of the "
        "present rule come from their own earlier errors and are shown as information.",
        "",
        "### The Rule, Point by Point",
        "",
        "All six must be 'yes'.",
        "",
    ]
    head = [
        "Formula",
        "1. House error 0.2 smaller than each benchmark",
        "2. Adjusted p at most 0.10",
        "3. 85% inside",
        "4. Expected sign in 90%",
        "5. Holds without any one election",
        "6. Presidential error smaller",
    ]
    rows = []
    for name, row in decision["formulas"].items():
        if not row["ran"]:
            rows.append([NAMES[name], *["not run"] * 6])
            continue
        shown = [
            f"{_signed(min(row['house_lead_over'].values()))}",
            f"{row['adjusted_p']:.2f}",
            _percent(row["coverage_90"]),
            _percent(min(row["expected_sign_share"].values())),
            _signed(row["smallest_gain_with_one_election_left_out"]),
            _signed(min(row["president_lead_over"].values())),
        ]
        rows.append(
            [
                NAMES[name],
                *[f"{_yes(c)} ({v})" for c, v in zip(row["conditions"].values(), shown, strict=True)],
            ]
        )
    out += _table(head, rows)
    out += [
        "Columns 1 and 6 show the lead over the best benchmark in points; below zero the benchmark was better. "
        "Adjusted p: how often the best of six useless formulas would look at least this good against the midterm "
        "rule. It is corrected for having tried six.",
        "",
        "**Elections in which the formula was closer than the midterm rule**",
        "",
        *_table(
            ["Formula", "Closer", "Of"],
            [
                [NAMES[n], str(r["elections_better_than_midterm_rule"]), str(n_house)]
                for n, r in decision["formulas"].items()
                if r["ran"]
            ],
        ),
        "## State Formulas",
        "",
        "Each formula corrects the present model of the office. Every election counts the same. 'Within' means that "
        "the average miss of each election was taken out first, because the state formulas cannot change it.",
        "",
    ]
    for office in ("us_senate", "us_house", "president"):
        base = states["decision"][f"S1_{office}"]["present"]
        versions = [("Present model", base, None)]
        versions += [
            (NAMES[n], states["decision"][f"{n}_{office}"]["corrected"], states["decision"][f"{n}_{office}"])
            for n in ("S1", "S2")
        ]
        note = " (description only, nothing can be promoted)" if office == "president" else ""
        out += [
            f"**{OFFICES[office]}**{note}: {base['n']} elections, {base['races']} races",
            "",
            *_table(
                [
                    "Version",
                    "Average error within",
                    "Average error",
                    "Root mean square error",
                    "Average miss",
                    "Inside 90% range",
                    "Width",
                    "Interval score",
                    "Brier score",
                    "Log score",
                    "Expected sign",
                    "Adjusted p",
                ],
                [
                    [
                        label,
                        f"{m['average_error_within']:.3f}",
                        f"{m['average_error']:.3f}",
                        f"{m['root_mean_square_error']:.3f}",
                        _signed(m["average_miss"]),
                        f"{100 * m['coverage_90']:.1f}%",
                        _points(m["average_width_90"]),
                        _points(m["interval_score_90"]),
                        f"{m['brier']:.4f}",
                        f"{m['log_score']:.4f}",
                        "-" if row is None else _percent(row["expected_sign_share"]),
                        "-" if row is None or "adjusted_p" not in row else f"{row['adjusted_p']:.2f}",
                    ]
                    for label, m, row in versions
                ],
            ),
        ]
    out += [
        "Here the average miss is in points of the Democratic share: above zero means too much for the Democrats.",
        "",
        "## Without 2020 (Information Only)",
        "",
        "In 2020 income jumped because of the relief payments, and unemployment jumped because of the pandemic. The "
        "plan does not allow a version without 2020 to be promoted. House vote, average error with 2020 taken out of "
        "the estimates and of the average:",
        "",
        *_table(
            ["Method", "Elections", "Average error", "Inside 90% range"],
            [
                [
                    NAMES[n],
                    str(m["all"]["n"]),
                    _points(m["all"]["average_error"]),
                    _percent(m["all"]["coverage_90"]),
                ]
                for n in (*BENCHMARKS, *FORMULAS)
                if (m := national["without_2020_information_only"]["us_house"].get(n))
            ],
        ),
        "## What This Does Not Say",
        "",
        f"- A formula that failed is 'not shown to help'. It is not 'shown to have no effect'. {n_house} elections are few.",
        "- Prediction is not cause. The test does not show what moved voters.",
        "- The test does not answer whether inflation decided the election of 2026. One election cannot show that, and "
        "2026 was not used.",
        "- The person who wrote the plan knew the results of all these elections and the scores of October 2026. The "
        "formulas marked 'not new' are the clearest case.",
        "- Many House seats had only one candidate, mostly in older years. The national House vote is therefore an "
        "imperfect measure.",
        "- The state release of June 1994 warns that the unemployment rates of 1994 and 1993 are not directly "
        "comparable, because the household survey was new.",
        "",
        "## Data and Checks",
        "",
        "- Every economic value is the one known on August 15 of its election year. The file or release is named in "
        "each row of the input tables.",
        f"- Gaps in the national inputs: {len(document['gaps'])}. State releases: 16, each with 51 rows.",
        "- National votes of 1970, 1972 and 1974 come from the Clerk of the House, read by hand. For 1976 to 1984 the "
        f"Clerk and the project's returns differ by at most "
        f"{max(abs(r['gap_points']) for r in document['clerk_comparison_1976_1984']):.2f} points (limit 0.5).",
        "- Points where the plan could not be followed word for word stand in its section 'Deviations', written before the run.",
        f"- All predictions and inputs: [{folder_name}](./{folder_name}/). All numbers: [{STEM}.json](./{STEM}.json).",
        "",
        "Sources: Bureau of Economic Analysis and Bureau of Labor Statistics, through the Real-Time Data Set of the "
        "Philadelphia Fed (Croushore and Stark, 2001); Bureau of Labor Statistics, consumer price index and state "
        "releases, the latter through FRASER; Clerk of the House; MIT Election Data and Science Lab. The Philadelphia "
        "Fed does not endorse this work. BLS cannot vouch for data after they were taken from its site.",
        "",
    ]
    return "\n".join(out)


def figure(scores: dict, path: Path, *, day: str) -> None:
    """Average error of every method, House vote on the left, presidential vote on the right."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    surface, ink, ink2, muted, grid = "#fcfcfb", "#0b0b0b", "#52514e", "#898781", "#e1e0d9"
    blue = "#2a78d6"
    names = [*BENCHMARKS, *FORMULAS]
    label = {n: NAMES[n].replace(" (not new)", "*").replace(" (two parts not new)", "*") for n in names}
    with plt.rc_context({"font.family": "sans-serif", "font.size": 10, "text.color": ink}):
        fig, axes = plt.subplots(1, 2, figsize=(10, 5.4), sharey=True, sharex=True, facecolor=surface)
        fig.subplots_adjust(left=0.285, right=0.975, top=0.77, bottom=0.185, wspace=0.09)
        largest = max(scores[o][n]["all"]["average_error"] for o in scores for n in names if n in scores[o])
        for ax, office in zip(axes, ("us_house", "president"), strict=True):
            ax.set_facecolor(surface)
            best = min(scores[office][n]["all"]["average_error"] for n in BENCHMARKS)
            count = scores[office]["midterm_rule"]["all"]["n"]
            line = best - 0.2 if office == "us_house" else best
            ax.axvline(line, color=ink2, linewidth=1.2, linestyle=(0, (4, 3)), zorder=2)
            for i, name in enumerate(names):
                if name not in scores[office]:
                    continue
                value = scores[office][name]["all"]["average_error"]
                color = muted if name in BENCHMARKS else blue
                y = -i - (0.5 if name in FORMULAS else 0)
                ax.plot([0, value], [y, y], color=color, linewidth=2, solid_capstyle="round", zorder=3)
                ax.plot(value, y, "o", color=color, markersize=9, markeredgecolor=surface, zorder=4)
                near = line if value < line < value + 0.16 * largest else value  # keep off the dashed line
                ax.text(near + 0.035 * largest, y, f"{value:.2f}", va="center", fontsize=9.5, color=ink, zorder=5,
                        bbox={"facecolor": surface, "edgecolor": "none", "pad": 0.8})  # fmt: skip
            title = "House vote" if office == "us_house" else "Presidential vote"
            ax.set_title(f"{title}, {count} elections", loc="left", fontsize=11, color=ink)
            ax.set_xlim(0, largest * 1.17)
            ax.set_ylim(-len(names) - 0.1, 0.6)
            ax.set_yticks([-i - (0.5 if n in FORMULAS else 0) for i, n in enumerate(names)])
            ax.set_yticklabels([label[n] for n in names], color=ink)
            ax.tick_params(length=0, colors=ink2)
            ax.tick_params(axis="y", colors=ink)
            ax.grid(axis="x", color=grid, linewidth=0.7)
            ax.set_axisbelow(True)
            for side in ax.spines.values():
                side.set_visible(False)
        fig.supxlabel("Average error in points of vote share (smaller is better)", fontsize=9.5, color=ink2, y=0.1,
                      x=0.63)  # fmt: skip
        fig.text(0.012, 0.965, "How far off was each method?", fontsize=14, fontweight="bold", va="top")
        fig.text(
            0.012, 0.905, "Gray: simple rules. Blue: economic formulas. Each election predicted from earlier ones only.\n"
            "Dashed line: a formula must be left of it (House vote: 0.2 points better than the best simple rule).",
            fontsize=9.5, color=ink2, va="top", linespacing=1.4,
        )  # fmt: skip
        fig.text(
            0.012, 0.012, "* Close to formulas whose scores were seen before. House vote 1986-2024, presidential vote "
            "1996-2024, national. Values as known on August 15 of each year.\n"
            f"Sources: BEA, BLS, Philadelphia Fed, Clerk of the House, MIT Election Lab. Historical test, not a forecast. "
            f"Run {day}.",
            fontsize=7.8, color=muted, va="bottom", linespacing=1.4,
        )  # fmt: skip
        fig.savefig(path, dpi=160, facecolor=surface)
        plt.close(fig)


def write_page(reports: Path) -> None:
    """The page and the figure from the stored results. No number is calculated again."""
    document = json.loads((reports / f"{STEM}.json").read_text())
    (reports / f"{STEM}.md").write_text(text(document, f"economics_2028_{document['run_date']}"))
    figure(document["national"]["scores"], reports / f"{STEM}.png", day=document["run_date"])


def write(document: dict, reports: Path) -> None:
    (reports / f"{STEM}.json").write_text(json.dumps(document, indent=1, allow_nan=False) + "\n")
    write_page(reports)
