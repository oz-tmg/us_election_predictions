"""Write the report of the 2028 economics test: one JSON file, one page of text, one figure.

Every number in the text comes from the result document. The sentences that state an outcome
are chosen by the same document, so the text cannot say more than the test.
"""

from __future__ import annotations

import itertools
import json
import math
from pathlib import Path

NAMES = {
    "last_time": "Same as last time",
    "midterm_rule": "Midterm rule only",
    "present_rule": "Stand-in of the backtests",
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
# Written by scripts/check_economics_2028.py into the folder of the run.
SECOND_WAY = "second_calculation.json"
RUN_NAMES = {1: "First run", 2: "Second run", 3: "Third run"}


def _points(value: float) -> str:
    return f"{value:.2f}"


def _bound(value: float, digits: int) -> str:
    """The number after 'at most'. Rounded up, because rounding down would make the sentence false."""
    step = 10**digits
    return f"{math.ceil(round(value * step, 6)) / step:.{digits}f}"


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
            f"- Unsteady direction on the House vote: the expected sign appeared for {listed} of the estimates. When it "
            "appeared, and what the presidential vote shows, stands below under 'In Which Direction'."
        )
    if steady:
        out.append(
            f"- Steady direction on the House vote: {', '.join(steady)}. A steady direction alone did not make the "
            "predictions better."
            if not any(table[n].get("passed") for n in steady)
            else f"- Steady direction on the House vote: {', '.join(steady)}."
        )
    if all(house[n]["all"]["coverage_90"] > 0.94 for n in table):
        out.append(
            "- The 90 percent ranges of the formulas held nearly every result. They may be too wide; so few elections "
            "cannot settle that."
        )
    rule, simple = (house[m]["all"]["average_error"] for m in ("present_rule", "midterm_rule"))
    if rule > simple:
        out.append(
            f"- On the House vote the stand-in of the backtests ({_points(rule)}) was farther off than the midterm rule "
            f"({_points(simple)}). It was only a benchmark here. This test does not decide about it, and it says nothing "
            "about the national number of the live forecast."
        )
    changes = [100 * abs(r["relative_gain_within"]) for r in states.values() if not r.get("description_only")]
    president_changes = [
        f"{abs(size):.1f} percent {'larger' if size > 0 else 'smaller'} with {name}"
        for name in ("S1", "S2")
        for size in [-100 * states[f"{name}_president"]["relative_gain_within"]]
    ]
    out.append(
        f"- The state formulas changed the error of the Senate and House models by at most {_bound(max(changes), 2)} "
        f"percent. For President, where nothing can be promoted, the error became {' and '.join(president_changes)}."
    )
    return out


def _range(row: dict) -> str:
    return f"{row['estimate']:+.2f} ({row['low_90']:+.2f} to {row['high_90']:+.2f})"


def _direction(document: dict) -> list[str]:
    """In which direction each number counted. Information; only the first share enters the rule."""
    signs = document["national"]["direction_information_only"]
    whole = document["national"]["all_elections_information_only"]
    house, president = signs["us_house"], signs["president"]
    names = [n for n in FORMULAS if n in house]
    expected = {"E1": "plus", "E2": "minus", "E3": "minus", "E4": "minus", "E5": "plus"}

    def since(row: dict) -> str:
        if not row["elections_with_the_other_sign"]:
            return "always"
        return f"since {row['steady_since']}" if row["steady_since"] else "not steady"

    out = [
        "### In Which Direction Did the Numbers Count?",
        "",
        "The rule counts the expected sign on the House vote only. The plan promised the share for the presidential vote "
        "too. The estimates over all elections are information; no rule uses them. They are in points of vote share for "
        "one percentage point more, with the 90 percent range in brackets.",
        "",
        *_table(
            [
                "Formula",
                "Expected sign",
                "House: seen in",
                "House: steady",
                f"House: all {whole['us_house'][names[0]]['n']} elections",
                "President: seen in",
                f"President: all {whole['president'][names[0]]['n']} elections",
            ],
            [
                [
                    NAMES[n],
                    expected[n],
                    f"{house[n]['expected']} of {house[n]['n']}",
                    since(house[n]),
                    _range(whole["us_house"][n]),
                    f"{president[n]['expected']} of {president[n]['n']}",
                    _range(whole["president"][n]),
                ]
                for n in names
            ],
        ),
    ]
    ranges = [(n, office) for office in ("us_house", "president") for n in names]
    clear = [(n, office) for n, office in ranges if not whole[office][n]["zero_inside"]]
    listed = ", ".join(
        f"{n} on the {'House' if office == 'us_house' else 'presidential'} vote "
        f"({whole[office][n]['low_90']:+.2f} to {whole[office][n]['high_90']:+.2f})"
        for n, office in clear
    )
    out += [
        f"Ranges that do not include zero: {len(clear)} of {len(ranges)}{': ' + listed if clear else ''}. If no number had "
        f"any effect, about {len(ranges) / 10:.0f} of {len(ranges)} such ranges would still miss zero by chance.",
        "",
    ]
    if "E2" in house and "E4" in house:
        inside = [
            f"{n} on the {label}"
            for office, label in (("us_house", "House vote"), ("president", "presidential vote"))
            for n in ("E2", "E4")
            if whole[office][n]["zero_inside"]
        ]
        outside = [
            f"{n} on the {label}"
            for office, label in (("us_house", "House vote"), ("president", "presidential vote"))
            for n in ("E2", "E4")
            if not whole[office][n]["zero_inside"]
        ]
        turned = [
            f"{house[n]['steady_since']} ({n})"
            for n in ("E2", "E4")
            if house[n]["elections_with_the_other_sign"] and house[n]["steady_since"]
        ]
        out += [
            "**Inflation.** 'Expected sign' means here: more inflation, fewer votes for the president's party.",
            "",
            f"- House vote: seen in {_percent(house['E2']['expected'] / house['E2']['n'])} of the estimates for E2 and "
            f"{_percent(house['E4']['expected'] / house['E4']['n'])} for E4."
            + (
                " The sign was the expected one in every estimate since "
                f"{' and since '.join(turned)}. The other sign came in earlier elections."
                if turned
                else ""
            ),
            f"- Presidential vote: seen in {president['E2']['expected']} of {president['E2']['n']} estimates for E2 and "
            f"{president['E4']['expected']} of {president['E4']['n']} for E4.",
            "- These estimates overlap. Each one uses all elections before it, so neighbours share nearly all their data. "
            "Many equal signs in a row are not as many separate proofs.",
        ]
        if inside:
            out.append(
                f"- Over all elections the effect cannot be told from zero for {', '.join(inside)}: the range reaches from "
                "a loss of votes to a gain."
            )
        if outside:
            out.append(
                f"- The range does not include zero for {', '.join(outside)}. This describes elections that are already "
                f"known, and it is not corrected for looking at {2 * len(names)} ranges."
            )
        out += [
            "- So the test does not show that inflation cost the president's party votes, and it does not show that it cost "
            "none. As a forecast, neither inflation formula beat the simple rules.",
            "",
        ]
    return out


def _all_runs(document: dict) -> list[dict]:
    """The stored runs before this one, the first one first."""
    return document.get("runs_before") or [r for r in [document.get("earlier_run")] if r]


def _changes(changed: list[dict]) -> str:
    """The national inputs that differ between two runs, in words."""
    names = {
        "dem_us_house": "Democratic share of the House vote",
        "dem_president": "Democratic share for President",
    }
    shown = []
    for item in changed:
        if item["input"] in ("E1", "E2", "E3", "E4", "E5"):
            shown.append(f"{item['input']} in {item['cycle']} from {item['before']:.3f} to {item['now']:.3f}")
        elif item["input"] in names:
            shown.append(
                f"{names[item['input']]} in {item['cycle']} from {100 * item['before']:.2f} to {100 * item['now']:.2f} percent"
            )
    return "; ".join(shown)


def _runs(document: dict) -> list[str]:
    """The runs before this one beside this one, and what changed between them."""
    earlier, stored = document.get("earlier_run"), _all_runs(document)
    if not earlier:
        return []
    national, states = document["national"], document["states"]["decision"]
    scores = national["scores"]
    met = {n: sum(r.get("conditions", {}).values()) for n, r in national["decision"]["formulas"].items()}
    # What the second run changed. The document of a third run keeps it with the second run.
    second = (
        stored[1]["changed_since_the_run_before"] if len(stored) > 1 else earlier["changed_national_inputs"]
    )
    judgement = ""
    if any((i["cycle"], i["input"]) == (2006, "dem_us_house") for i in second):
        judgement = (
            "The change of 2006 is one race, Texas 22, and it is a judgement: Shelley Sekula Gibbs was a write-in "
            "there, and the official book prints no party for a write-in. She counts as a Republican, because on the same "
            "day she won the special election for the same seat as a Republican. The first run did not count her. "
        )
    words = [RUN_NAMES[i].split()[0].lower() for i in range(1, len(stored) + 2)]
    title = "First Run and Second Run" if len(stored) == 1 else "The Three Runs Side by Side"
    out = [
        f"## {title}",
        "",
        f"The [first run](./{stored[0]['folder']}/{STEM}.md) used two prices that BLS had corrected later (June 1974 and "
        "June 2016) and past results with errors that were found afterwards. The rules, the formulas and the benchmarks are "
        f"the same. What changed in the national inputs: {_changes(second)}. {judgement}The figures from the state releases "
        "did not change. The past results behind the state formulas changed in many races, and with them the national House "
        "share that the present House model uses (section 12 of the [plan](../docs/economics-2028-plan.md)).",
        "",
    ]
    if len(stored) > 1:
        out += [*_since_the_last_run(document, words), ""]
    out += [
        *_table(
            [
                "Average error in points",
                *[f"House vote, {w}" for w in words],
                *[f"President, {w}" for w in words],
                *[f"Conditions met, {w}" for w in words],
            ],
            [
                [
                    NAMES[n],
                    *[f"{r['average_error']['us_house'][n]:.3f}" for r in stored],
                    f"{scores['us_house'][n]['all']['average_error']:.3f}",
                    *[f"{r['average_error']['president'][n]:.3f}" for r in stored],
                    f"{scores['president'][n]['all']['average_error']:.3f}",
                    *[
                        f"{m[n]} of 6" if n in FORMULAS else "-"
                        for m in (*(r["conditions_met"] for r in stored), met)
                    ],
                ]
                for n in (*BENCHMARKS, *FORMULAS)
                if n in scores["us_house"] and all(n in r["average_error"]["us_house"] for r in stored)
            ],
        ),
        *_table(
            [
                "State formulas: error within each election",
                *[f"Present model, {w}" for w in words],
                *[f"With the formula, {w}" for w in words],
                *[f"Change, {w}" for w in words],
            ],
            [
                [
                    f"{NAMES[key.split('_', 1)[0]]}, {OFFICES[key.split('_', 1)[1]]}",
                    *[f"{r['states'][key]['present']:.3f}" for r in stored],
                    f"{states[key]['present']['average_error_within']:.3f}",
                    *[f"{r['states'][key]['corrected']:.3f}" for r in stored],
                    f"{states[key]['corrected']['average_error_within']:.3f}",
                    *[f"{-100 * r['states'][key]['relative_gain_within']:+.1f}%" for r in stored],
                    f"{-100 * states[key]['relative_gain_within']:+.1f}%",
                ]
                for key in earlier["states"]
            ],
        ),
        f"A plus in the last {'two' if len(words) == 2 else 'three'} columns means: the formula made the error larger.",
        "",
        *_present_models(stored, states),
    ]
    return out


def _since_the_last_run(document: dict, words: list[str]) -> list[str]:
    """Which inputs differ from the run just before. Read off the checksums and the input tables."""
    earlier, now = document["earlier_run"], document["result_tables"]
    tables = [name.split(".")[0] for name, sha in earlier["result_tables"].items() if now[name] != sha]
    changed = _changes(earlier["changed_national_inputs"])
    text = (
        f"The [{words[-2]} run](./{earlier['folder']}/{STEM}.md) still had a wrong input. Why the test ran again: "
        f"{document['reason_for_this_run']} National inputs that differ from the {words[-2]} run: {changed or 'none'}. "
    )
    if tables:
        text += f"Of the four tables of past results, {len(tables)} differ: {', '.join(f'`{t}`' for t in tables)}."
    else:
        text += "The tables of past results are the same."
    return [text]


def _present_models(runs: list[dict], states: dict) -> list[str]:
    """What the corrected past results did to the present models, also when they made them look worse."""
    moved = []
    for office in ("us_senate", "us_house"):
        values = [run["states"][f"S1_{office}"]["present"] for run in runs]
        values.append(states[f"S1_{office}"]["present"]["average_error_within"])
        text = f"from {values[0]:.3f}"
        for old, now in itertools.pairwise(values):
            if f"{old:.3f}" != f"{now:.3f}":
                text += f"{' and then' if ' to ' in text else ''} to {now:.3f} ({'larger' if now > old else 'smaller'})"
        if " to " in text:
            moved.append(f"for the {OFFICES[office]} {text}")
    if not moved:
        return []
    return [
        f"The corrected past results changed the error of the present models in this test: {', '.join(moved)}. The "
        "corrections stay as they are. They follow documents, written rules and in one case a judgement (Texas 22 in "
        "2006), not their effect on a score.",
        "",
    ]


def _prices(document: dict) -> list[str]:
    """What is proven about the consumer prices, from data/reference/cpi_known_on_august_15.csv."""
    proof = document.get("proof_of_the_prices")
    if not proof:
        return []
    late, unknown = proof.get("later print", 0), proof.get("open", 0)
    words = {0: "None", 1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five"}
    rest = (
        f"{words.get(late, late)} of the others were read in a print half a year later. {words.get(unknown, unknown)} are "
        "open (June 1971, June 1972, January 1973). "
        if unknown
        else f"The other {words.get(late, str(late)).lower()}, all for the election of 1970, were read in a print half a year "
        "later. "
    )
    return [
        f"- Consumer prices: {sum(proof.values())} values, three for each election, from today's file of BLS. Three of "
        "them were corrected by BLS after August 15 of their election year (June 1974, June 2000, June 2016); the test "
        f"uses the value printed first. For {sum(proof.values()) - late - unknown} values a print of the time or a "
        f"statement of BLS shows that they were known then. {rest}"
        "[List with document, page and checksum](../data/reference/cpi_known_on_august_15.csv).",
    ]


def _second_way(found: dict | None) -> list[str]:
    """What the calculation with other software covered. Its results stand in the folder of the run."""
    if not found:
        return ["- A second calculation with other software has not been stored for this run."]
    size = found["largest_difference"]
    return [
        f"- **Second calculation** with other software ({found['tools']}): the inputs, predictions, errors and adjusted p "
        + ("are the same to at least nine decimals. " if size < 5e-10 else f"differ by up to {size:.1g}. ")
        + f"The 90 percent ranges differ by at most {_bound(found['largest_difference_of_a_range'], 4)} points, because the "
        "code uses t values with four decimals.",
        f"  - It covered: {'; '.join(found['covered'])}.",
        f"  - It did not cover: {'; '.join(found['not_covered'])}.",
    ]


def _short(document: dict) -> list[str]:
    """The first lines of the page."""
    national = document["national"]["decision"]
    states = {k: v for k, v in document["states"]["decision"].items() if not v.get("description_only")}
    won = [k for k, v in states.items() if v["promoted"]]
    lines = []
    if national["promoted"]:
        lines.append(
            f"**{NAMES[national['promoted']]}** passed all six conditions. Nothing uses it before the owner has decided. "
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
    stored = _all_runs(document)
    if stored:
        same = all(r["promoted"] == national["promoted"] and r["states_promoted"] == won for r in stored)
        before = "the first" if len(stored) == 1 else "the two runs before it"
        lines.append(
            f"This is the {RUN_NAMES[len(stored) + 1].lower()}, with corrected inputs. "
            + (f"It leads to the same decision as {before}." if same else "**It changes the decision.**")
        )
    return [" ".join(lines), ""]


def _head(document: dict) -> str:
    """The line under the title: which run, and where the rules were fixed."""
    first, last = document["plan_first_commit"][:7], document["plan_commit"][:7]
    plan, stored = "[plan](../docs/economics-2028-plan.md)", _all_runs(document)
    if not stored:
        return (
            f"_Run once on {document['run_date']}. The formulas, the data and the rule were fixed before in the {plan} (first "
            f"commit `{first}`, last commit before the run `{last}`). No result of 2026 was used._"
        )
    run = RUN_NAMES[document["run_number"]]
    pages = [f"[{RUN_NAMES[i].lower()}](./{r['folder']}/{STEM}.md)" for i, r in enumerate(stored, start=1)]
    kept = f"The {' and the '.join(pages)} {'is' if len(pages) == 1 else 'are'} kept."
    return (
        f"_{run}, {document['run_date']}, with corrected inputs. {kept} The formulas and the rule were fixed in the {plan} "
        f"before the first run (commit `{first}`) and did not change; its section 12 lists the corrections (commit `{last}`, "
        "before this run). This order can be seen only in the git history of the project, not by an outsider. No result of "
        "2026 was used._"
    )


def text(document: dict, folder_name: str, second_way: dict | None = None) -> str:
    national, states = document["national"], document["states"]
    scores, decision = national["scores"], national["decision"]
    n_house = scores["us_house"]["midterm_rule"]["all"]["n"]
    n_president = scores["president"]["midterm_rule"]["all"]["n"]
    out = [
        "# Economic Data in the 2028 Forecast: Result of the Test",
        "",
        _head(document),
        "",
        "## In Short",
        "",
        *_short(document),
        "## What Failed",
        "",
        "National formulas. The error is the average distance from the result, in points of vote share. They had to beat "
        "three simple rules: 'same as last time'; 'midterm rule only', which knows just whether it is a midterm; and the "
        "'stand-in of the backtests'. That last one is the number that the project's tests on past elections use for the "
        "national vote: the last result, plus, in a midterm, the average change in earlier midterms under a president of "
        "the same party. The plan calls it 'the present rule'. It is **not** the national number of the live forecast; in "
        "2026 that was a band made from special elections.",
        "",
        "A formula that does not beat the midterm rule at all also fails point 5 of the rule; this is not repeated here.",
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
        *_runs(document),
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
        "For the presidential vote 'midterm rule only' means the average of earlier elections, and the stand-in of the "
        "backtests gives the same numbers as 'same as last time'. In all tables the ranges of these two come from their "
        "own earlier errors and are shown as information.",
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
        *_direction(document),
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
        "- Income, the price index of consumer spending, unemployment and the state figures were read in the files or "
        "releases of the summer of each election year. Each row of the input tables names them.",
        *_prices(document),
        f"- Gaps in the national inputs: {len(document['gaps'])}. State releases: 16, each with 51 rows.",
        "- National votes of 1970, 1972 and 1974 come from the Clerk of the House, read by hand. For 1976 to 1984 the "
        f"Clerk and the project's returns differ by at most "
        f"{_bound(max(abs(r['gap_points']) for r in document['clerk_comparison_1976_1984']), 2)} points (limit 0.5).",
        "- Points where the plan could not be followed word for word stand in its sections 11 and 12, written before the "
        + (
            f"run. The part 'Added After the {RUN_NAMES[document['run_number']].title()}' of section 12 was added after it."
            if document["run_number"] > 1
            else "run."
        ),
        *_second_way(second_way),
        f"- All predictions and inputs: [{folder_name}](./{folder_name}/). All numbers: [{STEM}.json](./{STEM}.json).",
        "",
        "Sources: Bureau of Economic Analysis and Bureau of Labor Statistics, through the Real-Time Data Set of the "
        "Philadelphia Fed (Croushore and Stark, 2001); Bureau of Labor Statistics, consumer price index and state "
        "releases, the latter through FRASER; Clerk of the House; MIT Election Data and Science Lab. The Philadelphia "
        "Fed does not endorse this work. BLS cannot vouch for data after they were taken from its site.",
        "",
    ]
    return "\n".join(out)


def _footnote(day: str, run: str, open_prices: int) -> str:
    """The two lines under the figure. A figure is often shown alone, so it names the open prices itself."""
    words = {0: "", 1: "; one old price is", 2: "; two old prices are", 3: "; three old prices are"}
    known = "Values as known on August 15 of each year"
    if open_prices:
        known += words.get(open_prices, f"; {open_prices} old prices are") + " not yet proven"
    return (
        "* Close to formulas whose scores were seen before. National House vote 1986-2024, presidential vote 1996-2024. "
        f"Historical test, not a forecast. {run}, {day}.\n"
        f"{known}. Sources: BEA, BLS, Philadelphia Fed, Clerk of the House, MIT Election Lab."
    )


def figure(scores: dict, path: Path, *, day: str, run: str = "First run", open_prices: int = 0) -> None:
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
            0.012, 0.012, _footnote(day, run, open_prices),
            fontsize=7.8, color=muted, va="bottom", linespacing=1.4,
        )  # fmt: skip
        fig.savefig(path, dpi=160, facecolor=surface)
        plt.close(fig)


def write_page(reports: Path) -> None:
    """The page and the figure from the stored results. No number is calculated again."""
    document = json.loads((reports / f"{STEM}.json").read_text())
    stored = reports / document["folder"] / SECOND_WAY
    second_way = json.loads(stored.read_text()) if stored.exists() else None
    (reports / f"{STEM}.md").write_text(text(document, document["folder"], second_way))
    figure(
        document["national"]["scores"],
        reports / f"{STEM}.png",
        day=document["run_date"],
        run=RUN_NAMES[document["run_number"]],
        open_prices=(document.get("proof_of_the_prices") or {}).get("open", 0),
    )


def write(document: dict, reports: Path) -> None:
    (reports / f"{STEM}.json").write_text(json.dumps(document, indent=1, allow_nan=False) + "\n")
    write_page(reports)
