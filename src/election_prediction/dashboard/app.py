"""The Plotly Dash app, built for one audience at a time.

``create_app(Tier.PUBLIC, ...)`` builds the public site: historical certified results and
the method note, from the public store only. It is never handed a vault store, so no code
path in that process can serve a vault number.

``create_app(Tier.VAULT, ...)`` builds the vault: projections, scenarios, the sealed
pre-registration and diagnostics, behind Cloudflare Access verification on every request
(``access.py``).

Every chart is wrapped in ``chart_card`` with the CLAUDE.md §6 footer — period, unit,
source, snapshot, uncertainty and a plain-language summary — and every projection page
carries its run's status line, so modelled numbers never appear unlabelled.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import flask
import pandas as pd
from dash import Dash, Input, Output, dash_table, dcc, html

from election_prediction.dashboard import figures
from election_prediction.dashboard.access import AccessDenied, AccessVerifier
from election_prediction.dashboard.bundle import RunKind, RunManifest, Tier
from election_prediction.dashboard.store import BundleStore

# dash_table ships without type information for its generated components.
DataTable: Any = dash_table.DataTable  # type: ignore[attr-defined]

ASSETS = Path(__file__).parent / "assets"
PROJECTION_KINDS = {RunKind.PREREGISTRATION, RunKind.REFRESH, RunKind.SCENARIO}
OPEN_PATHS = {"/healthz"}


@dataclass(frozen=True)
class Caption:
    period: str
    unit: str
    source: str
    snapshot: str
    uncertainty: str
    summary: str


def chart_card(title: str, graph: Any, caption: Caption) -> html.Section:
    return html.Section(
        className="card",
        children=[
            html.H3(title),
            html.P(caption.summary, className="summary"),
            graph,
            html.Dl(
                className="caption",
                children=[
                    item
                    for label, value in (
                        ("Period", caption.period),
                        ("Unit", caption.unit),
                        ("Source", caption.source),
                        ("Snapshot", caption.snapshot),
                        ("Uncertainty", caption.uncertainty),
                    )
                    for item in (html.Dt(label), html.Dd(value))
                ],
            ),
        ],
    )


def _graph(fig: Any, graph_id: str) -> dcc.Graph:
    return dcc.Graph(id=graph_id, figure=fig, config={"displaylogo": False, "responsive": True})


def _status_banner(m: RunManifest) -> html.Div:
    return html.Div(
        className=f"status status-{m.kind.value}",
        children=[
            html.Strong(m.status_label),
            html.Span(f" · {m.title} · run {m.run_id}"),
        ],
    )


def _sources_text(m: RunManifest) -> str:
    commit = (m.source_git_commit or "unknown")[:12]
    return f"{', '.join(sorted(m.sources)) or 'n/a'} (build commit {commit})"


def _caveats(m: RunManifest) -> html.Details:
    return html.Details(
        className="caveats",
        children=[
            html.Summary(f"Caveats and declared defects ({len(m.caveats)})"),
            html.Ul([html.Li(c) for c in m.caveats]),
        ],
    )


def _split_text(split: dict[str, float] | None) -> str:
    if not split:
        return "unreported"
    return "/".join(f"{100 * split[k]:.0f}" for k in ("national", "regional", "state") if k in split)


def _coverage_only(summary: str, conclusions: Sequence[str]) -> str:
    """The manifest summary opens with the conclusions; the overview already lists them."""
    for c in conclusions:
        summary = summary.replace(c, "")
    return summary.strip()


# --- pages ------------------------------------------------------------------------------


def _empty(text: str) -> html.Div:
    return html.Div(className="empty", children=text)


def page_history(store: BundleStore, office: str, cycle: int | None) -> list[Any]:
    runs = [m for m in store.runs() if m.kind is RunKind.HISTORICAL]
    if not runs:
        return [_empty("No historical results have been exported yet.")]
    m = runs[0]
    results = store.table(m.run_id, "results")
    cycles = sorted(results.loc[results["office"] == office, "cycle"].unique())
    # Senate cycles are biennial, presidential quadrennial: snap to the latest held cycle.
    held = [int(c) for c in cycles if cycle is None or c <= cycle]
    cycle = held[-1] if held else int(cycles[0])
    office_name = {"president": "Presidential", "us_senate": "Senate"}[office]
    # The source file still marks a few contests unofficial (five Senate general elections
    # from 2018 to 2024). They are named, so that the card does not call them certified.
    shown = figures.history_contests(results, office, cycle)
    unofficial = sorted(shown.loc[~shown["certified_flag"].astype(bool), "state_po"])
    basis = "Certified counts"
    if unofficial:
        basis += f", except {', '.join(unofficial)}, which the source file marks unofficial"
    caption = Caption(
        period=f"{cycle} general election",
        unit="State",
        source="MIT Election Data and Science Lab returns; " + _sources_text(m),
        snapshot=m.as_of,
        uncertainty=f"{basis}; no modelled uncertainty. Third-party votes excluded.",
        summary=(
            f"{office_name} two-party Democratic share by state in {cycle}. Grey states "
            "had no contest that year or an uncontested race."
        ),
    )
    return [
        html.Div(className="status status-historical", children=html.Strong(m.status_label)),
        chart_card(
            f"{office_name} results, {cycle}",
            _graph(figures.history_map(results, office, cycle), "history-map"),
            caption,
        ),
    ]


def _projection_frame(
    store: BundleStore, run_id: str, assumption: str
) -> tuple[RunManifest, pd.DataFrame, dict[str, Any]]:
    m = store.manifest(run_id)
    seats = store.table(run_id, "seats")
    band = store.document(run_id, "band")
    return m, seats[seats["assumption"] == assumption], band


def page_overview(store: BundleStore, run_id: str, assumption: str) -> list[Any]:
    m, _, band = _projection_frame(store, run_id, assumption)
    br = band["band_results"]
    corr = band.get("correlation_parameters") or {}
    ne = band["national_environment"]
    return [
        _status_banner(m),
        html.Section(
            className="card",
            children=[
                html.H3("What this run says"),
                html.Ul([html.Li(c) for c in band["conclusions"]]),
                html.P(_coverage_only(m.summary, band["conclusions"]), className="summary"),
                _caveats(m),
            ],
        ),
        chart_card(
            "House seats across the assumption band",
            _graph(figures.house_band_chart(br), "band-chart"),
            Caption(
                period="2026 general election (November 3)",
                unit="U.S. House, national seat total",
                source=_sources_text(m),
                snapshot=m.as_of,
                uncertainty=(
                    "Bars span the correlated simulation's 5th–95th percentile; the "
                    "shrinkage assumption is swept, not estimated."
                ),
                summary=(
                    "Each point is one shrinkage assumption. The spread across points is "
                    "assumption uncertainty; the bars are simulation uncertainty within one."
                ),
            ),
        ),
        chart_card(
            "Chamber control across the assumption band",
            _graph(figures.control_chart(br), "control-chart"),
            Caption(
                period="2026 general election (November 3)",
                unit="Chamber",
                source=_sources_text(m),
                snapshot=m.as_of,
                uncertainty=(
                    f"Correlated error split {_split_text(corr.get('house'))} "
                    "(national/regional/state), asserted, not estimated."
                ),
                summary=(
                    "Probability of Democratic control at each assumption. Where the line "
                    "crosses 50%, the band cannot resolve the chamber."
                ),
            ),
        ),
        html.Section(
            className="card",
            children=[
                html.H3("National environment"),
                html.P(
                    f"Estimator: {ne.get('estimator')} · status: {ne.get('status')} · "
                    f"identified: {ne.get('identified')}",
                    className="summary",
                ),
                DataTable(
                    data=[
                        {
                            "Assumption": b["assumption"],
                            "National two-party Dem share": f"{b['national_dem_share']:.3f}",
                            "Std. error": f"{b['share_std_error']:.4f}",
                        }
                        for b in ne.get("band") or []
                    ],
                    style_as_list_view=True,
                    style_cell={"fontFamily": figures.FONT, "padding": "6px"},
                ),
            ],
        ),
    ]


def page_map(store: BundleStore, run_id: str, assumption: str) -> list[Any]:
    m, seats, _ = _projection_frame(store, run_id, assumption)
    common = dict(period="2026 general election (November 3)", source=_sources_text(m), snapshot=m.as_of)
    house = seats["office"].eq("us_house")
    n_fallback = int((house & seats["source"].isin(figures.FALLBACK_SOURCES)).sum())
    return [
        _status_banner(m),
        chart_card(
            f"Senate contests · {assumption}",
            _graph(figures.senate_map(seats), "senate-map"),
            Caption(
                unit="State",
                uncertainty="Hover shows each contest's 90% interval on two-party share.",
                summary="Colour is the probability of a Democratic win; grey-white means close to even.",
                **common,
            ),
        ),
        chart_card(
            f"House seats · {assumption}",
            _graph(figures.house_strip(seats), "house-strip"),
            Caption(
                unit="Congressional district (2026 lines)",
                uncertainty=(
                    "Ordering shows per-seat probabilities only; chamber odds come "
                    "from the correlated simulation, not from counting dots."
                ),
                summary=(
                    f"All {int(house.sum())} House seats, most Democratic-leaning first. {n_fallback} hollow "
                    "markers sit on redrawn lines with only a state-lean prior and are "
                    "the least informed seats."
                ),
                **common,
            ),
        ),
    ]


def races_table(seats: pd.DataFrame) -> pd.DataFrame:
    lo, hi = figures.interval_90(seats["mean_dem_share"], seats["sigma"])
    district = seats["district_num"].fillna(0).astype(int).astype(str).str.zfill(2)
    out = pd.DataFrame(
        {
            "Office": seats["office"].map({"us_house": "House", "us_senate": "Senate"}),
            "Race": seats["state_po"].where(
                seats["office"] == "us_senate", seats["state_po"] + "-" + district
            ),
            "P(Dem win)": seats["dem_win_prob"].round(3),
            "Dem two-party share": seats["mean_dem_share"].round(3),
            "90% low": lo.round(3),
            "90% high": hi.round(3),
            "Prior": seats["source"].str.replace("_", " "),
            "Boundaries": seats["boundary_confidence"].fillna("n/a"),
            "Litigation": seats["litigation_risk"].fillna("n/a"),
        }
    )
    return out.sort_values(["Office", "P(Dem win)"], ascending=[False, False])


def page_races(store: BundleStore, run_id: str, assumption: str) -> list[Any]:
    m, seats, _ = _projection_frame(store, run_id, assumption)
    table = races_table(seats)
    return [
        _status_banner(m),
        html.Section(
            className="card",
            children=[
                html.H3(f"Every race · {assumption}"),
                html.P(
                    "Filter any column (e.g. type TX in Race, or >0.4 in P(Dem win)). The 90% "
                    "interval is each race's own marginal interval on two-party share.",
                    className="summary",
                ),
                DataTable(
                    id="races-table",
                    data=table.to_dict("records"),
                    columns=[{"name": c, "id": c} for c in table.columns],
                    filter_action="native",
                    sort_action="native",
                    page_size=25,
                    style_as_list_view=True,
                    style_cell={"fontFamily": figures.FONT, "padding": "6px", "textAlign": "left"},
                    style_header={"fontWeight": "600"},
                ),
                html.P(f"Snapshot {m.as_of} · {_sources_text(m)}", className="footnote"),
            ],
        ),
    ]


def page_diagnostics(store: BundleStore) -> list[Any]:
    runs = [m for m in store.runs() if m.kind is RunKind.BACKTEST]
    if not runs:
        return [_empty("No backtest has been exported yet.")]
    m = runs[0]
    offices = store.document(m.run_id, "diagnostics")["offices"]
    rows = [
        {
            "Office": figures.OFFICE_TITLES.get(o, o),
            "n": d["n"],
            "MAE (share)": round(d["mae_vote_share"], 4),
            "Naive persistence MAE": round(d["naive_persistence_mae"], 4),
            "Brier": round(d["brier"], 4),
            "Log score": round(d["log_score"], 4),
            "ECE": round(d["ece"], 4),
            "90% coverage": round(d["coverage_90"], 3),
            "95% coverage": round(d["coverage_95"], 3),
        }
        for o, d in offices.items()
    ]
    return [
        _status_banner(m),
        html.Section(
            className="card",
            children=[
                html.H3("Backtest scores"),
                html.P(
                    "Lower MAE, Brier and log score are better; coverage should sit near its "
                    "nominal 90% / 95%. Every office is compared with naive persistence.",
                    className="summary",
                ),
                DataTable(
                    data=rows,
                    style_as_list_view=True,
                    style_cell={"fontFamily": figures.FONT, "padding": "6px"},
                ),
                _caveats(m),
            ],
        ),
        chart_card(
            "Calibration (reliability curves)",
            _graph(figures.calibration_chart(offices), "calibration-chart"),
            Caption(
                period="Held-out cycles, 1976–2024",
                unit="State (president, Senate); district (House)",
                source=_sources_text(m),
                snapshot=m.as_of,
                uncertainty="Bins with few races (see n in hover) are noisy.",
                summary="Points on the dotted diagonal mean predicted probabilities came "
                "true as often as stated.",
            ),
        ),
    ]


def page_runs(stores: Sequence[BundleStore]) -> list[Any]:
    rows = [
        {
            "Run": m.run_id,
            "Status": m.status_label,
            "As of": m.as_of,
            "Audience": m.tier.value,
            "Build commit": (m.source_git_commit or "")[:12],
            "Exporter commit": (m.exporter_git_commit or "")[:12],
            "Sources": "; ".join(f"{k} sha256:{v[:12]}" for k, v in sorted(m.sources.items())),
        }
        for s in stores
        for m in s.runs()
    ]
    return [
        html.Section(
            className="card",
            children=[
                html.H3("Run registry"),
                html.P(
                    "Every bundle the dashboard can show, with the commit and input hashes it was "
                    "built from.",
                    className="summary",
                ),
                DataTable(
                    data=rows,
                    style_as_list_view=True,
                    page_size=25,
                    style_cell={
                        "fontFamily": figures.FONT,
                        "padding": "6px",
                        "textAlign": "left",
                        "whiteSpace": "normal",
                    },
                ),
            ],
        )
    ]


def _race_label(office: pd.Series, state: pd.Series, district: pd.Series) -> pd.Series:
    number = pd.to_numeric(district, errors="coerce").fillna(0).astype(int).astype(str).str.zfill(2)
    return state.where(office == "us_senate", state + "-" + number) + office.map(
        {"us_senate": " Senate", "us_house": ""}
    )


def page_results(store: BundleStore, run_id: str, assumption: str) -> list[Any]:
    """2026 results as observed, beside the selected run. Displays; never scores."""
    results_run = _latest(store, RunKind.RESULTS)
    if results_run is None:
        return [_empty("No 2026 results have been exported yet.")]
    m, seats, _ = _projection_frame(store, run_id, assumption)
    results = store.table(results_run.run_id, "results_2026")
    cov = store.document(results_run.run_id, "coverage")
    joined = results.merge(
        seats[["office", "geography_id", "mean_dem_share", "sigma", "dem_win_prob"]],
        on=["office", "geography_id"],
        how="left",
    )
    joined["label"] = _race_label(joined["office"], joined["state_po"], joined["district_num"])
    plotted = joined.dropna(subset=["mean_dem_share", "two_party_dem_share"])
    lo, hi = figures.interval_90(joined["mean_dem_share"], joined["sigma"])
    table = pd.DataFrame(
        {
            "Race": joined["label"],
            "Status": joined["status"],
            "Round": joined["election_round"],
            "Observed Dem share": joined["two_party_dem_share"].round(3),
            "Winner": joined["winner_party"].replace("", "unresolved").str.title(),
            "Predicted share": joined["mean_dem_share"].round(3),
            "90% low": lo.round(3),
            "90% high": hi.round(3),
            "P(Dem win)": joined["dem_win_prob"].round(3),
            "Observed on": joined["observed_on"],
        }
    ).sort_values(["Status", "Race"])
    states = ", ".join(f"{k} ({v})" for k, v in sorted(cov["states_observed"].items()))
    # The total is whatever the exporter counted from its seat list. A bundle exported before
    # the exporter read a seat list carries no such count, and none is supplied for it here.
    total = cov.get("seats_in_universe")
    observed = f"{cov['seats_observed']} of {total}" if total else f"{cov['seats_observed']}"
    # An unresolved seat is never certified, so it is counted inside the unofficial seats. The
    # ledger says only that no outcome is recorded, not whether the runoff, the recount, the
    # court case or the ranked-choice count (a first round without a majority) is over.
    unresolved = cov["seats_unresolved"]
    why = "runoff, recount, court case or ranked-choice count"
    pending = f", of which {unresolved} recorded as unresolved ({why})" if unresolved else ""
    absent = len(joined) - len(plotted)
    unplotted = (
        f" Listed below but not drawn: {absent} without a two-party share or without a prediction in "
        "the selected run."
        if absent
        else ""
    )
    return [
        html.Div(
            className="status status-results",
            children=[
                html.Strong(results_run.status_label),
                html.Span(f" · observed through {cov['as_of']}"),
            ],
        ),
        html.Section(
            className="card",
            children=[
                html.H3("Coverage"),
                html.P(
                    f"{observed} House and Senate seats observed; {cov['seats_certified']} certified, "
                    f"{cov['seats_observed'] - cov['seats_certified']} unofficial{pending}. "
                    f"Ledger snapshots: {len(cov['snapshots'])}, latest {cov['latest_observation']}.",
                    className="summary",
                ),
                html.P(
                    f"States observed (seats): {states}. Every other state is not yet captured.",
                    className="summary",
                ),
                _caveats(results_run),
            ],
        ),
        _status_banner(m),
        chart_card(
            f"Observed against predicted · {assumption}",
            _graph(figures.results_vs_run(plotted), "results-scatter"),
            Caption(
                period="2026 general election (November 3); results as observed through " + cov["as_of"],
                unit="Seat (state for Senate, congressional district for House)",
                source=f"Official state releases via the results ledger ({results_run.run_id}); "
                + _sources_text(m),
                snapshot=cov["latest_observation"],
                uncertainty="Bars are the run's 90% interval per seat. Unofficial counts still change "
                "and are not scored; scoring uses certified seats only (see the scorecards).",
                summary="Each marker is one seat: where the selected run put its two-party share, and "
                "where the count stands. Hollow markers are unofficial. A seat at 0% or 100% had only "
                "one of the two parties in the count." + unplotted,
            ),
        ),
        html.Section(
            className="card",
            children=[
                html.H3("Observed seats"),
                DataTable(
                    id="results-table",
                    data=table.to_dict("records"),
                    columns=[{"name": c, "id": c} for c in table.columns],
                    filter_action="native",
                    sort_action="native",
                    page_size=25,
                    style_as_list_view=True,
                    style_table={"overflowX": "auto"},
                    style_cell={"fontFamily": figures.FONT, "padding": "6px", "textAlign": "left"},
                    style_header={"fontWeight": "600"},
                ),
            ],
        ),
    ]


def _latest(store: BundleStore, kind: RunKind, prefix: str = "") -> RunManifest | None:
    runs = [m for m in store.runs() if m.kind is kind and m.run_id.startswith(prefix)]
    return runs[0] if runs else None


def _table(rows: list[dict[str, Any]], *, markdown_columns: Sequence[str] = ()) -> Any:
    columns = [
        {"name": c, "id": c, "presentation": "markdown"} if c in markdown_columns else {"name": c, "id": c}
        for c in (rows[0] if rows else {})
    ]
    return DataTable(
        data=rows,
        columns=columns,
        style_as_list_view=True,
        style_cell={
            "fontFamily": figures.FONT,
            "padding": "6px",
            "textAlign": "left",
            "whiteSpace": "normal",
        },
        style_header={"fontWeight": "600"},
        markdown_options={"link_target": "_blank"},
        style_table={"overflowX": "auto"},
    )


def _border_share(row: Any, shares: pd.Series, statewide: float) -> float:
    if row.office == "us_house":
        return float(shares.get(int(row.district_num_base), float("nan")))
    return statewide


def page_texas(store: BundleStore) -> list[Any]:
    """Texas: Senate runs with the poll cross-check, governor polls and history, the South
    Texas scenario, regional history and the Senate specification gate."""
    refreshes = [m for m in store.runs() if m.kind is RunKind.REFRESH]
    seal = _latest(store, RunKind.PREREGISTRATION)
    scenario = _latest(store, RunKind.SCENARIO, "scenario_south_texas")
    polls_run = _latest(store, RunKind.CROSS_CHECK, "poll_cross_check_texas")
    context = _latest(store, RunKind.HISTORICAL, "texas_context")
    if not refreshes:
        return [_empty("No refresh has been exported yet.")]
    latest = refreshes[0]
    out: list[Any] = [
        html.Div(
            className="status status-refresh",
            children=[
                html.Strong(
                    "Texas — modelled runs, a poll cross-check and certified history, labelled apart"
                ),
                html.Span(f" · latest refresh {latest.as_of}"),
            ],
        )
    ]

    poll_avg: dict[str, dict[str, Any]] = {}
    polls = None
    governor_history: dict[int, float] = {}
    if polls_run is not None:
        payload = store.document(polls_run.run_id, "poll_average")
        poll_avg = {r["office"]: r for r in payload["averages"]["half_life_21d_all"]}
        governor_history = {int(k): v for k, v in payload.get("governor_history_two_party_dem", {}).items()}
        polls = store.table(polls_run.run_id, "polls")

    # -- Senate across runs ------------------------------------------------------------
    runs: list[tuple[str, str, pd.DataFrame]] = []
    if seal is not None:
        runs.append((f"Seal {seal.as_of}", "seal", store.table(seal.run_id, "seats")))
    if len(refreshes) > 1:
        prev = refreshes[1]
        runs.append((f"Refresh {prev.as_of}", "previous", store.table(prev.run_id, "seats")))
    runs.append((f"Refresh {latest.as_of}", "latest", store.table(latest.run_id, "seats")))
    if scenario is not None:
        runs.append(
            (f"South Texas scenario {scenario.as_of}", "scenario", store.table(scenario.run_id, "seats"))
        )
    run_ids = [m.run_id for m in (seal, *refreshes[:2][::-1], scenario) if m is not None]
    sources = "runs " + ", ".join(run_ids)
    gate = store.document(latest.run_id, "band").get("senate_specification_gate")
    senate_summary = "How the Texas Senate fundamentals moved between runs."
    if gate:
        senate_summary += f" The latest refresh uses the {gate['selected']} specification, chosen by "
        senate_summary += "the chronological backtest gate (table below)."
    border_note = ""
    if scenario is not None:
        statewide = store.document(scenario.run_id, "scenario")["statewide_region_share"]
        border_note = (
            f" (its line nearly overlaps the refresh: the border counties cast {statewide:.0%} "
            "of the statewide vote)"
        )
        senate_summary += f" The scenario adds a partial South Texas reversion{border_note}."
    senate_summary += " Polls are shown, not blended."
    out.append(
        chart_card(
            "U.S. Senate: fundamentals across runs, with the poll cross-check",
            _graph(figures.senate_runs_chart(runs, "TX", poll_avg.get("us_senate")), "tx-senate-runs"),
            Caption(
                period="2026 general election (November 3)",
                unit="State (Texas), two-party Democratic share",
                source=f"{sources}. Polls: {polls_run.run_id if polls_run else 'not exported'}",
                snapshot=latest.as_of,
                uncertainty=(
                    "Each point is one shrinkage assumption (swept, not estimated); hover for the "
                    "90% interval and win probability. The shaded band is the poll average ± its "
                    "sampling-and-floor sigma, which omits historical polling error."
                ),
                summary=senate_summary,
            ),
        )
    )

    # -- Polls -------------------------------------------------------------------------
    if polls is not None and polls_run is not None:
        for office, title, history in (
            ("us_senate", "Senate polls", None),
            ("governor", "Governor polls and history (no governor model)", governor_history),
        ):
            rows = [
                {
                    "Pollster": r.pollster,
                    "Field": f"{r.field_start}–{r.field_end}",
                    "n": int(r.sample_size),
                    "Pop.": r.population,
                    "Dem": f"{r.dem_pct:.0%}" if r.dem_pct <= 1 else f"{r.dem_pct:.0f}%",
                    "Rep": f"{r.rep_pct:.0%}" if r.rep_pct <= 1 else f"{r.rep_pct:.0f}%",
                    "Two-party Dem": f"{r.two_party_dem_share:.1%}",
                    "Release": f"[link]({r.source_url})",
                }
                for r in polls[polls["office"] == office].sort_values("field_end").itertuples()
            ]
            avg = poll_avg.get(office)
            out.append(
                chart_card(
                    title,
                    html.Div(
                        [
                            _graph(
                                figures.polls_chart(polls, office, average=avg, history=history),
                                f"tx-polls-{office}",
                            ),
                            _table(rows, markdown_columns=("Release",)),
                        ]
                    ),
                    Caption(
                        period="Field dates August–October 2026",
                        unit="State (Texas)",
                        source=f"Pollsters' own releases, linked per row; run {polls_run.run_id}",
                        snapshot=polls_run.as_of,
                        uncertainty=(
                            f"Average {avg['poll_mean_dem_share']:.1%} ± {avg['poll_sigma']:.1%} from "
                            f"{avg['n_polls']} polls; no house effects applied."
                            if avg
                            else "No average."
                        ),
                        summary=(
                            "Every poll read on its pollster's release and cited. Hollow markers are "
                            "registered-voter polls (down-weighted)."
                            + (
                                " Dotted lines are past certified governor results, for context."
                                if history
                                else ""
                            )
                        ),
                    ),
                )
            )
        out.append(_caveats(polls_run))

    # -- South Texas scenario ----------------------------------------------------------
    if scenario is not None:
        sc = store.document(scenario.run_id, "scenario")
        base = store.table(latest.run_id, "seats")
        alt = store.table(scenario.run_id, "seats")
        key = ["office", "geography_id", "assumption"]
        merged = base.merge(alt, on=key, suffixes=("_base", "_scen"))
        mid = sorted(merged["assumption"].unique())[len(merged["assumption"].unique()) // 2]
        moved = merged[
            (merged["state_po_base"] == "TX")
            & (merged["assumption"] == mid)
            & ((merged["mean_dem_share_scen"] - merged["mean_dem_share_base"]).abs() > 1e-4)
        ]
        shares = (
            store.table(scenario.run_id, "region_shares").set_index("new_district")["region_share"]
            if "region_shares" in scenario.tables
            else pd.Series(dtype=float)
        )
        rows = [
            {
                "Race": "TX Senate" if r.office == "us_senate" else f"TX-{int(r.district_num_base):02d}",
                "Border vote share": f"{_border_share(r, shares, sc['statewide_region_share']):.1%}",
                "Share: refresh": f"{r.mean_dem_share_base:.3f}",
                "Share: scenario": f"{r.mean_dem_share_scen:.3f}",
                "P(D): refresh": f"{r.dem_win_prob_base:.2f}",
                "P(D): scenario": f"{r.dem_win_prob_scen:.2f}",
            }
            for r in moved.sort_values(["office", "district_num_base"]).itertuples()
        ]
        sw = sc["swing"]
        out.append(
            html.Section(
                className="card",
                children=[
                    html.H3(f"South Texas reversion scenario · {mid}"),
                    html.P(sc["assumption"], className="summary"),
                    html.P(
                        f"Border counties moved {100 * sw['region_swing']:+.1f} points (two-party, "
                        f"president {sw['from_cycle']}→{sw['to_cycle']}) against "
                        f"{100 * sw['state_swing']:+.1f} statewide: an excess of "
                        f"{100 * sw['excess_swing']:+.1f}. Each Texas seat recovers {sc['fraction']:.0%} "
                        "of that excess, scaled by its border vote share, before the correlated "
                        "simulation.",
                        className="summary",
                    ),
                    _table(rows),
                    html.P(sc.get("not_measured", ""), className="footnote"),
                    html.P(
                        f"Run {scenario.run_id} · base {sc.get('base_refresh')} · weights reproduce "
                        f"the registered TX transfer to {sc.get('prior_reproduction_max_abs_error', 0):.0e}",
                        className="footnote",
                    ),
                ],
            )
        )

    # -- Regional history --------------------------------------------------------------
    if context is not None:
        history = store.table(context.run_id, "region_history")
        out.append(
            chart_card(
                "Regional history (certified)",
                _graph(figures.region_history_chart(history), "tx-region-history"),
                Caption(
                    period="Governor 2018, 2022; president 2020, 2024",
                    unit="Named county groups (see run for county lists)",
                    source="MEDSL precinct returns aggregated to county; " + _sources_text(context),
                    snapshot=context.as_of,
                    uncertainty="Certified counts; no modelled uncertainty.",
                    summary=(
                        "Two-party Democratic share by region. County aggregates only: they do not say "
                        "how any group of voters moved."
                    ),
                ),
            )
        )

    # -- Senate specification gate -----------------------------------------------------
    if gate:
        rows = [
            {
                "Specification": name + (" (selected)" if name == gate["selected"] else ""),
                "Chronological MAE": f"{ev['mae']:.4f}",
                "Open-seat MAE": "n/a" if ev["open_seat_mae"] is None else f"{ev['open_seat_mae']:.4f}",
                "90% coverage": f"{ev['coverage_90']:.3f}",
                "Races (open)": f"{ev['n']} ({ev['n_open_seats']})",
            }
            for name, ev in gate["evaluations"].items()
        ]
        out.append(
            html.Section(
                className="card",
                children=[
                    html.H3("Senate specification gate (latest refresh)"),
                    html.P(" ".join(gate["reasons"]), className="summary"),
                    _table(rows),
                    html.P(
                        "Expanding-window backtest: every fitted parameter uses only earlier cycles. "
                        "The sealed pre-registration is never refit.",
                        className="footnote",
                    ),
                ],
            )
        )
    return out


# Each statement below can be checked against a committed file: the registration's
# ``registered_on`` (reports/preregistration_2026-11-03.json), the comparison set's
# ``frozen_on`` (reports/comparison_set_2026-11-03.json), the publication line of
# blog/posts/07-what-the-model-says-and-how-i-will-grade-it.md, and the attestation rule of
# scripts/capture_daily.py (data/reference/certifications_2026.csv). The text says what each
# site shows, so it differs by tier; it announces nothing that has not happened.
_ABOUT_HEAD = """
### About

A nonpartisan, reproducible, calibration-first look at U.S. elections by
[Savepoint Analytics](https://www.alexoswald.ca). Every number on this site is rebuilt from
public, licensed data by code, and every chart states its period, unit, source, snapshot
date and uncertainty.

**Certified, unofficial and modelled numbers are labelled distinctly.** The 2026 projection
was fixed before the election of November 3, 2026: a registration sealed on 2026-09-30 and
a final run frozen on 2026-10-29. The final run was published on 2026-11-03 as a band of
assumptions, not a single figure. Both are scored on certified returns only.
"""

_ABOUT_SHOWS = {
    Tier.PUBLIC: """
This site shows results of past elections only. They are certified, except for the few
contests that the source file marks unofficial, which are named under the chart. It does not
show the 2026 projection or any 2026 result.
""",
    Tier.VAULT: """
This private site shows the projection runs, their diagnostics and the 2026 results as
observed. A 2026 result is labelled certified only where that state's certification has
been attested, with a link to its evidence, in the project's certification record. Every
other count is labelled unofficial; it is never shown as certified and never scored.
""",
}

_ABOUT_SOURCES = {
    Tier.PUBLIC: """
Historical results: MIT Election Data and Science Lab, *U.S. President 1976–2024*, *U.S.
Senate 1976–2024* (Harvard Dataverse).
""",
    Tier.VAULT: """
Historical results: MIT Election Data and Science Lab, *U.S. President 1976–2024*, *U.S.
Senate 1976–2024* (Harvard Dataverse). 2026 results: official state election releases.
""",
}


def about(tier: Tier) -> dcc.Markdown:
    """The About card for one audience: the same facts, and what that site shows."""
    tier = Tier(tier)
    return dcc.Markdown(_ABOUT_HEAD + _ABOUT_SHOWS[tier] + _ABOUT_SOURCES[tier], className="card")


# --- app --------------------------------------------------------------------------------


def _install_access(server: flask.Flask, verifier: AccessVerifier | None) -> None:
    @server.before_request
    def _require_access() -> flask.Response | None:
        if flask.request.path in OPEN_PATHS or verifier is None:
            return None
        try:
            claims = verifier.verify_request(flask.request.headers, flask.request.cookies)
        except AccessDenied:
            return flask.Response("Forbidden", status=403, mimetype="text/plain")
        flask.g.viewer = claims.get("email")
        return None


def _install_headers(server: flask.Flask, tier: Tier, frame_ancestors: str) -> None:
    @server.after_request
    def _headers(resp: flask.Response) -> flask.Response:
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        ancestors = "'none'" if tier is Tier.VAULT else frame_ancestors
        resp.headers["Content-Security-Policy"] = f"frame-ancestors {ancestors}"
        if tier is Tier.VAULT:
            resp.headers["Cache-Control"] = "private, no-store"
            resp.headers["X-Robots-Tag"] = "noindex, nofollow"
        return resp


def create_app(
    tier: Tier,
    public_store: BundleStore,
    vault_store: BundleStore | None = None,
    *,
    verifier: AccessVerifier | None = None,
    insecure_local: bool = False,
    frame_ancestors: str = "'self' https://www.alexoswald.ca https://alexoswald.ca",
) -> Dash:
    tier = Tier(tier)
    if public_store.tier is not Tier.PUBLIC:
        raise ValueError("public_store must be a public-tier store")
    if tier is Tier.PUBLIC and vault_store is not None:
        raise ValueError("the public app is never given a vault store")
    if tier is Tier.VAULT:
        if vault_store is None or vault_store.tier is not Tier.VAULT:
            raise ValueError("the vault app needs a vault-tier store")
        if verifier is None and not insecure_local:
            raise ValueError("the vault app needs an Access verifier (or insecure_local for dev)")

    server = flask.Flask(__name__)

    @server.get("/healthz")
    def _health() -> str:
        return "ok"

    _install_access(server, verifier if tier is Tier.VAULT else None)
    _install_headers(server, tier, frame_ancestors)

    title = "US Elections · Savepoint Analytics" + (" · Vault" if tier is Tier.VAULT else "")
    # Dash accepts a Flask instance as ``server``; its type hint does not say so.
    app = Dash(
        __name__,
        server=server,  # type: ignore[arg-type]
        title=title,
        assets_folder=str(ASSETS),
        suppress_callback_exceptions=True,
    )

    if tier is Tier.PUBLIC:
        nav = [("/", "Results history"), ("/about", "About")]
    else:
        nav = [
            ("/", "Chambers"),
            ("/map", "Map"),
            ("/races", "Races"),
            ("/diagnostics", "Diagnostics"),
            ("/history", "Results history"),
            ("/results", "Results"),
            ("/texas", "Texas"),
            ("/runs", "Runs"),
            ("/about", "About"),
        ]

    projection_runs = [m for m in vault_store.runs() if m.kind in PROJECTION_KINDS] if vault_store else []
    # Open on the latest refresh, not a scenario that happens to share its date.
    refreshes = [m for m in projection_runs if m.kind is RunKind.REFRESH]
    default_run = (refreshes or projection_runs)[0].run_id if projection_runs else None
    controls: list[Any] = []
    if tier is Tier.VAULT:
        controls = [
            html.Label("Run", htmlFor="run-select"),
            dcc.Dropdown(
                id="run-select",
                options=[{"label": f"{m.as_of} · {m.title}", "value": m.run_id} for m in projection_runs],
                value=default_run,
                clearable=False,
            ),
            html.Label("Assumption", htmlFor="assumption-select"),
            dcc.RadioItems(id="assumption-select", inline=True),
        ]
    history_controls = [
        dcc.RadioItems(
            id="history-office",
            inline=True,
            value="president",
            options=[{"label": "President", "value": "president"}, {"label": "Senate", "value": "us_senate"}],
        ),
        dcc.Slider(
            id="history-cycle",
            min=1976,
            max=2024,
            step=2,
            value=2024,
            marks={y: str(y) for y in range(1976, 2025, 8)},
        ),
    ]

    app.layout = html.Div(
        className=f"app tier-{tier.value}",
        children=[
            dcc.Location(id="url"),
            html.Header(
                className="topbar",
                children=[
                    html.Div(
                        className="brand",
                        children=[
                            html.A("US Elections", href="/"),
                            html.Span("Vault — private, not for redistribution", className="vault-tag")
                            if tier is Tier.VAULT
                            else None,
                        ],
                    ),
                    html.Nav([dcc.Link(label, href=href) for href, label in nav]),
                ],
            ),
            html.Div(id="controls", className="controls", children=controls),
            html.Div(id="history-controls", className="controls", children=history_controls),
            html.Main(id="page"),
            html.Footer(
                "Savepoint Analytics · nonpartisan, reproducible election analysis · "
                "certified, unofficial and modelled numbers are labelled distinctly"
            ),
        ],
    )

    if tier is Tier.VAULT:

        @app.callback(
            Output("assumption-select", "options"),
            Output("assumption-select", "value"),
            Input("run-select", "value"),
        )
        def _assumptions(run_id: str | None) -> tuple[list[dict[str, str]], str | None]:
            if not run_id or vault_store is None:
                return [], None
            band = vault_store.document(run_id, "band")["band_results"]
            names = [b["assumption"] for b in band]
            options = [{"label": n.replace("shrinkage=", "shrinkage "), "value": n} for n in names]
            return options, names[len(names) // 2]

    @app.callback(
        Output("page", "children"),
        Output("controls", "style"),
        Output("history-controls", "style"),
        Input("url", "pathname"),
        Input("history-office", "value"),
        Input("history-cycle", "value"),
        Input("run-select", "value") if tier is Tier.VAULT else Input("url", "search"),
        Input("assumption-select", "value") if tier is Tier.VAULT else Input("url", "hash"),
    )
    def _route(path: str | None, office: str, cycle: int, run_id: Any, assumption: Any):
        hide: dict[str, str] = {"display": "none"}
        show: dict[str, str] = {}
        path = path or "/"
        is_history = path == "/history" or (tier is Tier.PUBLIC and path == "/")
        if is_history:
            return page_history(public_store, office, cycle), hide, show
        if path == "/about":
            return [about(tier)], hide, hide
        if tier is Tier.PUBLIC or vault_store is None:
            return [_empty("Page not found.")], hide, hide
        if path == "/diagnostics":
            return page_diagnostics(vault_store), hide, hide
        if path == "/runs":
            return page_runs([public_store, vault_store]), hide, hide
        if path == "/texas":
            return page_texas(vault_store), hide, hide
        if not run_id or not assumption:
            return [_empty("No projection runs have been exported yet.")], show, hide
        pages = {"/": page_overview, "/map": page_map, "/races": page_races, "/results": page_results}
        if path not in pages:
            return [_empty("Page not found.")], hide, hide
        return pages[path](vault_store, run_id, assumption), show, hide

    return app
