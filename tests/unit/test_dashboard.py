"""Dashboard: bundle contract, store isolation, Access verification and app wiring.

All fixtures are synthetic (CLAUDE.md §4). Two tests read committed files: the frozen 2026 seat
lists, to check the seat totals the dashboard shows, and the comparison set, to check which run
is described as published.
"""

from __future__ import annotations

import ast
import datetime as dt
import json
from pathlib import Path

import jwt
import pandas as pd
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from election_prediction.dashboard import figures
from election_prediction.dashboard.access import AccessDenied, AccessVerifier, insecure_local_allowed
from election_prediction.dashboard.app import create_app, races_table
from election_prediction.dashboard.bundle import BundleError, RunKind, RunManifest, Tier
from election_prediction.dashboard.export import (
    export_backtest,
    export_history,
    export_poll_cross_check,
    export_preregistration,
    export_refresh,
    export_texas_context,
    write_bundle,
)
from election_prediction.dashboard.store import BundleStore

BAND = [
    {
        "assumption": f"shrinkage={s}",
        "shrinkage": s,
        "nat_share": 0.5 + s / 10,
        "house_mean_seats": 200 + 40 * s,
        "house_5th": 150 + 40 * s,
        "house_95th": 260 + 40 * s,
        "house_p_dem": 0.4 + 0.3 * s,
        "sen_dem_seats_up": 15,
        "sen_mean_total": 48 + 4 * s,
        "sen_p_dem": 0.3 + 0.4 * s,
    }
    for s in (0.25, 0.5, 1.0)
]
NE = {
    "estimator": "specials_band",
    "status": "band",
    "identified": False,
    "band": [
        {"assumption": b["assumption"], "national_dem_share": b["nat_share"], "share_std_error": 0.003}
        for b in BAND
    ],
    "assumptions": ["shrinkage swept"],
    "caveats": ["specials are non-random"],
    "provenance": {"n": 8},
}


def _seats() -> pd.DataFrame:
    rows = []
    for b in BAND:
        for i, (office, geo, st, dn, src) in enumerate(
            [
                ("us_house", "state:51|district:cong_01", "VA", 1.0, "model"),
                ("us_house", "state:48|district:cong_02", "TX", 2.0, "model_transferred"),
                ("us_house", "state:01|district:cong_01", "AL", 1.0, "fallback_state_lean"),
                ("us_senate", "state:20", "KS", None, "model"),
                ("us_senate", "state:12", "FL", None, "model"),
            ]
        ):
            rows.append(
                {
                    "geography_id": geo,
                    "state_po": st,
                    "district_num": dn,
                    "office": office,
                    "mean_dem_share": 0.45 + 0.03 * i,
                    "sigma": 0.1,
                    "source": src,
                    "boundary_confidence": "unchanged" if office == "us_house" else None,
                    "litigation_risk": "none",
                    "incumbent_party": "REPUBLICAN",
                    "incumbency_assumed": True,
                    "dem_win_prob": 0.3 + 0.1 * i,
                    "assumption": b["assumption"],
                    "candidate_name": "SHOULD NOT SURVIVE EXPORT",
                }
            )
    return pd.DataFrame(rows)


@pytest.fixture
def refresh_dir(tmp_path: Path) -> Path:
    d = tmp_path / "refresh_2026-10-22"
    d.mkdir()
    _seats().to_csv(d / "projection_seats.csv", index=False)
    (d / "national_environment_2026-10-22.json").write_text(
        json.dumps(
            {
                "generated_on": "2026-10-22",
                "national_environment": NE,
                "band_results": BAND,
                "conclusions": ["House: favoured across the band.", "Senate: unresolved."],
                "correlation_parameters": {"house": {"national": 0.45, "regional": 0.25, "state": 0.3}},
                "house_coverage": {
                    "seats_by_source": {"model": 1, "model_transferred": 1, "fallback_state_lean": 1}
                },
            }
        )
    )
    (d / "refresh_summary.json").write_text(json.dumps({"as_of": "2026-10-22", "git_commit": "abc123"}))
    return d


@pytest.fixture
def race_results(tmp_path: Path) -> Path:
    df = pd.DataFrame(
        {
            "race_id": ["2024_president_ks_gen", "2024_president_va_gen", "2024_us_senate_ks_gen"],
            "cycle": [2024, 2024, 2024],
            "office": ["president", "president", "us_senate"],
            "state_po": ["KS", "VA", "KS"],
            "district_num": [None, None, None],
            "geography_id": ["state:20", "state:51", "state:20"],
            "two_party_dem_share": [0.42, 0.53, None],
            "winner_party": ["REPUBLICAN", "DEMOCRAT", "REPUBLICAN"],
            "winner": ["A", "B", "C"],
            "uncontested_flag": [False, False, True],
            "certified_flag": [True, True, True],
            "source_id": ["medsl"] * 3,
            "snapshot_date": ["2026-10-07"] * 3,
        }
    )
    p = tmp_path / "race_results.parquet"
    df.to_parquet(p)
    return p


@pytest.fixture
def bundles(tmp_path: Path, refresh_dir: Path, race_results: Path) -> Path:
    out = tmp_path / "bundles"
    export_refresh(refresh_dir, out)
    export_history(race_results, out)
    p1 = {
        k: {
            e: {
                "n": 10,
                "mae_vote_share": 0.04,
                "rmse_vote_share": 0.05,
                "brier": 0.1,
                "log_score": 0.3,
                "ece": 0.05,
                "coverage_90": 0.9,
                "coverage_95": 0.95,
                "calibration_curve": [
                    {"bin_low": 0, "bin_high": 0.5, "n": 5, "mean_pred": 0.2, "observed_freq": 0.25}
                ],
            },
            b: {"naive_persistence_mae": 0.05, "winner_accuracy": 0.9},
        }
        for k, e, b in (
            ("presidential", "demographics_eval", "demographics_backtest"),
            ("house", "evaluation", "backtest"),
            ("senate", "evaluation", "backtest"),
        )
    }
    (tmp_path / "p1_results.json").write_text(json.dumps(p1))
    export_backtest(tmp_path / "p1_results.json", out, as_of="2026-09-01")
    return out


# --- bundle contract --------------------------------------------------------------------


@pytest.mark.parametrize("kind", [k for k in RunKind if k is not RunKind.HISTORICAL])
def test_only_historical_runs_can_be_public(kind: RunKind) -> None:
    with pytest.raises(BundleError, match="cannot be public"):
        RunManifest(run_id="r", kind=kind, tier=Tier.PUBLIC, title="t", as_of="2026-10-22", summary="s")


def test_manifest_requires_summary_and_safe_run_id() -> None:
    with pytest.raises(BundleError, match="summary"):
        RunManifest(run_id="r", kind=RunKind.REFRESH, tier=Tier.VAULT, title="t", as_of="x", summary=" ")
    with pytest.raises(BundleError, match="run_id"):
        RunManifest(run_id="../r", kind=RunKind.REFRESH, tier=Tier.VAULT, title="t", as_of="x", summary="s")


def test_manifest_round_trips() -> None:
    m = RunManifest(
        run_id="r",
        kind=RunKind.REFRESH,
        tier=Tier.VAULT,
        title="t",
        as_of="2026-10-22",
        summary="s",
        tables=("seats",),
        caveats=("c",),
        sources={"a": "b"},
    )
    assert RunManifest.from_json(m.to_json()) == m


def test_export_keeps_only_declared_columns(bundles: Path) -> None:
    seats = pd.read_parquet(bundles / "vault" / "refresh_2026-10-22" / "seats.parquet")
    assert "candidate_name" not in seats.columns
    assert "incumbency_assumed" not in seats.columns
    results = pd.read_parquet(bundles / "public" / "certified_results_2026-10-07" / "results.parquet")
    assert "winner" not in results.columns
    assert set(results["race_type"]) == {"gen"}


def test_refresh_manifest_carries_provenance(bundles: Path) -> None:
    m = RunManifest.read(bundles / "vault" / "refresh_2026-10-22")
    assert m.tier is Tier.VAULT and m.kind is RunKind.REFRESH
    assert m.source_git_commit == "abc123"
    assert set(m.sources) == {
        "projection_seats.csv",
        "national_environment_2026-10-22.json",
        "refresh_summary.json",
    }
    assert "state-lean fallback" in m.summary
    assert any("asserted, not estimated" in c for c in m.caveats)


def test_bundles_are_immutable(bundles: Path, refresh_dir: Path) -> None:
    with pytest.raises(BundleError, match="immutable"):
        export_refresh(refresh_dir, bundles)
    export_refresh(refresh_dir, bundles, replace=True)


def test_write_bundle_rejects_missing_required_columns(tmp_path: Path) -> None:
    m = RunManifest(
        run_id="r",
        kind=RunKind.REFRESH,
        tier=Tier.VAULT,
        title="t",
        as_of="x",
        summary="s",
        tables=("seats",),
    )
    with pytest.raises(BundleError, match="missing required columns"):
        write_bundle(tmp_path, m, {"seats": pd.DataFrame({"office": ["us_house"]})})
    assert not (tmp_path / "vault" / "r").exists()


def test_preregistration_export(tmp_path: Path) -> None:
    reg = {
        "registered_on": "2026-09-30",
        "status": "PRE-REGISTERED",
        "national_environment": NE,
        "predictions": {"band": BAND},
        "conclusions": ["c"],
        "declared_defects": ["d"],
        "git_commit_at_registration": "9e4e",
        "predictions_sha256": "ff",
    }
    p = tmp_path / "preregistration_2026-11-03.json"
    p.write_text(json.dumps(reg))
    _seats().drop(columns=["incumbent_party"]).to_csv(
        tmp_path / "preregistration_2026-11-03_seats.csv", index=False
    )
    out = export_preregistration(p, tmp_path / "b")
    m = RunManifest.read(out)
    assert m.kind is RunKind.PREREGISTRATION and m.as_of == "2026-09-30" and "d" in m.caveats
    band = json.loads((out / "band.json").read_text())
    assert band["seal"]["predictions_sha256"] == "ff"


# --- store ------------------------------------------------------------------------------


def test_store_is_bound_to_one_tier(bundles: Path) -> None:
    public = BundleStore(bundles, Tier.PUBLIC)
    assert [m.kind for m in public.runs()] == [RunKind.HISTORICAL]
    vault = BundleStore(bundles, Tier.VAULT)
    assert {m.run_id for m in vault.runs()} == {"refresh_2026-10-22", "backtest_2026-09-01"}
    with pytest.raises(BundleError):
        public.manifest("refresh_2026-10-22")


def test_store_refuses_a_misfiled_vault_bundle(bundles: Path) -> None:
    (bundles / "vault" / "refresh_2026-10-22").rename(bundles / "public" / "refresh_2026-10-22")
    with pytest.raises(BundleError, match="vault bundle found in the public store"):
        BundleStore(bundles, Tier.PUBLIC)


# --- access -----------------------------------------------------------------------------

TEAM = "savepoint.cloudflareaccess.com"
AUD = "aud-tag-123"


class _StaticKeys:
    def __init__(self, public_key) -> None:
        self.public_key = public_key

    def get_signing_key_from_jwt(self, token: str):
        return type("K", (), {"key": self.public_key})()


@pytest.fixture(scope="module")
def rsa_key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


def _token(key, **overrides) -> str:
    now = dt.datetime.now(dt.UTC)
    claims = {
        "aud": [AUD],
        "iss": f"https://{TEAM}",
        "email": "reviewer@example.com",
        "iat": now,
        "exp": now + dt.timedelta(minutes=5),
    }
    claims.update(overrides)
    return jwt.encode(claims, key, algorithm="RS256")


def test_verifier_accepts_a_valid_token(rsa_key) -> None:
    v = AccessVerifier(TEAM, AUD, keys=_StaticKeys(rsa_key.public_key()))
    assert v.verify(_token(rsa_key))["email"] == "reviewer@example.com"


@pytest.mark.parametrize(
    "overrides",
    [
        {"aud": ["other-app"]},
        {"iss": "https://evil.cloudflareaccess.com"},
        {"exp": dt.datetime(2020, 1, 1, tzinfo=dt.UTC), "iat": dt.datetime(2019, 12, 31, tzinfo=dt.UTC)},
    ],
)
def test_verifier_rejects_bad_claims(rsa_key, overrides) -> None:
    v = AccessVerifier(TEAM, AUD, keys=_StaticKeys(rsa_key.public_key()))
    with pytest.raises(AccessDenied):
        v.verify(_token(rsa_key, **overrides))


def test_verifier_rejects_a_token_signed_by_another_key(rsa_key) -> None:
    other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    v = AccessVerifier(TEAM, AUD, keys=_StaticKeys(rsa_key.public_key()))
    with pytest.raises(AccessDenied):
        v.verify(_token(other))
    with pytest.raises(AccessDenied):
        v.verify(None)


def test_insecure_local_is_refused_on_cloud_run() -> None:
    assert insecure_local_allowed({"EP_DASH_INSECURE_LOCAL": "1"}) is True
    assert insecure_local_allowed({}) is False
    with pytest.raises(RuntimeError, match="Cloud Run"):
        insecure_local_allowed({"EP_DASH_INSECURE_LOCAL": "1", "K_SERVICE": "dash-vault"})


# --- app --------------------------------------------------------------------------------


def test_public_app_is_never_given_vault_data(bundles: Path) -> None:
    public, vault = BundleStore(bundles, Tier.PUBLIC), BundleStore(bundles, Tier.VAULT)
    with pytest.raises(ValueError, match="never given a vault store"):
        create_app(Tier.PUBLIC, public, vault)


def test_vault_app_requires_a_verifier(bundles: Path) -> None:
    public, vault = BundleStore(bundles, Tier.PUBLIC), BundleStore(bundles, Tier.VAULT)
    with pytest.raises(ValueError, match="Access verifier"):
        create_app(Tier.VAULT, public, vault)


def test_vault_app_rejects_requests_without_access(bundles: Path, rsa_key) -> None:
    public, vault = BundleStore(bundles, Tier.PUBLIC), BundleStore(bundles, Tier.VAULT)
    verifier = AccessVerifier(TEAM, AUD, keys=_StaticKeys(rsa_key.public_key()))
    client = create_app(Tier.VAULT, public, vault, verifier=verifier).server.test_client()
    assert client.get("/").status_code == 403
    assert client.get("/_dash-layout").status_code == 403
    assert client.get("/healthz").status_code == 200
    ok = client.get("/", headers={"Cf-Access-Jwt-Assertion": _token(rsa_key)})
    assert ok.status_code == 200
    assert ok.headers["Cache-Control"] == "private, no-store"
    assert "frame-ancestors 'none'" in ok.headers["Content-Security-Policy"]


def test_public_app_serves_without_access(bundles: Path) -> None:
    client = create_app(Tier.PUBLIC, BundleStore(bundles, Tier.PUBLIC)).server.test_client()
    resp = client.get("/_dash-layout")
    assert resp.status_code == 200
    assert b"run-select" not in resp.data


def test_pages_render_from_bundles(bundles: Path) -> None:
    from election_prediction.dashboard import app as app_mod

    public, vault = BundleStore(bundles, Tier.PUBLIC), BundleStore(bundles, Tier.VAULT)
    for page in (app_mod.page_overview, app_mod.page_map, app_mod.page_races):
        assert page(vault, "refresh_2026-10-22", "shrinkage=0.5")
    assert app_mod.page_diagnostics(vault)
    assert app_mod.page_history(public, "president", 2024)
    assert app_mod.page_runs([public, vault])


def _open(app, path: str, run_id: str | None = None, assumption: str | None = None):
    """Ask the app for one page the way a browser does: through its own routing callback."""
    client = app.server.test_client()
    spec = next(d for d in client.get("/_dash-dependencies").get_json() if "page.children" in d["output"])
    values = {
        "url.pathname": path,
        "history-office.value": "president",
        "history-cycle.value": 2024,
        "run-select.value": run_id,
        "assumption-select.value": assumption,
    }
    payload = {
        "output": spec["output"],
        "outputs": [
            {"id": "page", "property": "children"},
            {"id": "controls", "property": "style"},
            {"id": "history-controls", "property": "style"},
        ],
        "inputs": [{**i, "value": values.get(f"{i['id']}.{i['property']}", "")} for i in spec["inputs"]],
        "changedPropIds": ["url.pathname"],
    }
    resp = client.post("/_dash-update-component", json=payload)
    assert resp.status_code == 200, (path, resp.status_code)
    return json.dumps(resp.get_json()["response"]["page"]["children"])


def test_every_route_is_served_by_the_running_app(bundles: Path, tmp_path: Path) -> None:
    from election_prediction.dashboard.export import export_results

    export_results(_ledger(tmp_path), bundles, as_of="2026-11-20", universe=_seat_list(tmp_path))
    public, vault = BundleStore(bundles, Tier.PUBLIC), BundleStore(bundles, Tier.VAULT)
    public_app = create_app(Tier.PUBLIC, public)
    assert "Historical certified results" in _open(public_app, "/")
    assert "This site shows results of past elections only. They are certified" in _open(public_app, "/about")
    # The public site has no route to a projection or to 2026 results.
    for path in ("/map", "/races", "/results", "/texas", "/runs", "/diagnostics"):
        assert "Page not found." in _open(public_app, path), path

    vault_app = create_app(Tier.VAULT, public, vault, insecure_local=True)
    run = ("refresh_2026-10-22", "shrinkage=0.5")
    expected = {
        "/": "What this run says",
        "/map": "House seats",
        "/races": "Every race",
        "/results": "4 of 6 House and Senate seats observed",
        "/diagnostics": "Backtest scores",
        "/history": "Historical certified results",
        "/texas": "U.S. Senate: fundamentals across runs",
        "/runs": "Run registry",
        "/about": "This private site shows the projection runs",
    }
    for path, heading in expected.items():
        assert heading in _open(vault_app, path, *run), path
    assert "Page not found." in _open(vault_app, "/nope", *run)


def test_map_page_counts_house_seats_from_the_run(bundles: Path) -> None:
    from election_prediction.dashboard import app as app_mod

    text = str(app_mod.page_map(BundleStore(bundles, Tier.VAULT), "refresh_2026-10-22", "shrinkage=0.5"))
    assert "All 3 House seats" in text and "1 hollow" in text


def test_about_states_only_what_is_true_for_its_audience() -> None:
    from election_prediction.dashboard import app as app_mod

    public = " ".join(app_mod.about(Tier.PUBLIC).children.split())
    vault = " ".join(app_mod.about(Tier.VAULT).children.split())
    for text in (public, vault):
        assert "a registration sealed on 2026-09-30" in text
        assert "published on 2026-11-03 as a band of assumptions" in text
        assert "Both are scored on certified returns only." in text
        # The band is published, the dashboard is not deployed and no final scorecard exists.
        for stale_or_premature in ("is held", "not published", "will be scored", "final scorecard"):
            assert stale_or_premature not in text, stale_or_premature
    assert "It does not show the 2026 projection or any 2026 result." in public
    assert "except for the few contests that the source file marks unofficial" in public
    assert "labelled certified only where that state's certification has been attested" in vault
    assert "never shown as certified" in vault
    assert "2026 results as observed" not in public


# --- figures ----------------------------------------------------------------------------


def test_house_strip_marks_fallback_seats_hollow() -> None:
    seats = _seats().query("assumption == 'shrinkage=0.5'")
    fig = figures.house_strip(seats)
    solid, hollow = fig.data
    assert solid.marker.symbol == "circle" and len(solid.x) == 2
    assert hollow.marker.symbol == "circle-open" and len(hollow.x) == 1


def test_history_map_never_colours_uncontested_races(race_results: Path) -> None:
    df = pd.read_parquet(race_results)
    df["race_type"] = "gen"
    fig = figures.history_map(df, "us_senate", 2024)
    assert len(fig.data) == 2
    assert len(fig.data[0].locations) == 0
    assert list(fig.data[1].locations) == ["KS"]


def test_history_page_names_the_contests_its_source_marks_unofficial(
    tmp_path: Path, race_results: Path
) -> None:
    """The card once said "Certified counts" of contests whose own hover said they were not."""
    from election_prediction.dashboard import app as app_mod

    export_history(race_results, tmp_path / "a")
    page = str(app_mod.page_history(BundleStore(tmp_path / "a", Tier.PUBLIC), "president", 2024))
    assert "Certified counts; no modelled uncertainty" in page and "unofficial" not in page

    df = pd.read_parquet(race_results)
    df.loc[df["race_id"] == "2024_president_va_gen", "certified_flag"] = False
    df.to_parquet(race_results)
    export_history(race_results, tmp_path / "b")
    page = str(app_mod.page_history(BundleStore(tmp_path / "b", Tier.PUBLIC), "president", 2024))
    assert "Certified counts, except VA, which the source file marks unofficial; no modelled" in page


def test_interval_is_clipped() -> None:
    lo, hi = figures.interval_90(pd.Series([0.02, 0.98]), pd.Series([0.1, 0.1]))
    assert lo.min() == 0 and hi.max() == 1


def test_races_table_labels_districts() -> None:
    t = races_table(_seats().query("assumption == 'shrinkage=0.5'"))
    assert {"VA-01", "TX-02", "AL-01", "KS", "FL"} == set(t["Race"])


# --- Texas: scenario, poll cross-check and context bundles ---------------------------------

SCENARIO = {
    "name": "south_texas_reversion",
    "assumption": "50% of the border counties' excess swing reverses.",
    "fraction": 0.5,
    "statewide_region_share": 0.04,
    "swing": {
        "region_swing": -0.105,
        "state_swing": -0.041,
        "excess_swing": -0.064,
        "from_cycle": 2020,
        "to_cycle": 2024,
    },
    "not_measured": "No 2026 data supports or rejects the assumption.",
    "base_refresh": "reports/refresh_2026-10-22",
    "prior_reproduction_max_abs_error": 0.0,
}


def _texas_seats(shift: float = 0.0) -> pd.DataFrame:
    seats = _seats()
    seats.loc[seats["state_po"] == "TX", "mean_dem_share"] += shift
    return seats


@pytest.fixture
def scenario_dir(tmp_path: Path) -> Path:
    d = tmp_path / "scenario_south_texas_2026-10-22"
    d.mkdir()
    _texas_seats(0.02).to_csv(d / "projection_seats.csv", index=False)
    (d / "national_environment_2026-10-22.json").write_text(
        json.dumps(
            {
                "generated_on": "2026-10-22",
                "national_environment": NE,
                "band_results": BAND,
                "conclusions": ["House: favoured."],
                "scenario": SCENARIO,
            }
        )
    )
    (d / "scenario_summary.json").write_text(json.dumps({"as_of": "2026-10-22", "git_commit": "def456"}))
    pd.DataFrame(
        {"new_district": [2], "region_share": [0.6], "two_party_votes": [1000.0], "dem_share": [0.45]}
    ).to_csv(d / "district_region_shares.csv", index=False)
    return d


@pytest.fixture
def polls_dir(tmp_path: Path) -> Path:
    d = tmp_path / "poll_cross_check_texas_2026-10-22"
    d.mkdir()
    pd.DataFrame(
        {
            "poll_id": ["a", "b"],
            "pollster": ["P1", "P2"],
            "sponsor": ["", ""],
            "office": ["us_senate", "governor"],
            "state_po": ["TX", "TX"],
            "field_start": ["2026-10-01", "2026-10-02"],
            "field_end": ["2026-10-04", "2026-10-05"],
            "published_on": ["2026-10-06", "2026-10-07"],
            "sample_size": [800, 900],
            "population": ["LV", "RV"],
            "mode": ["online", "phone"],
            "dem_pct": [0.48, 0.46],
            "rep_pct": [0.47, 0.50],
            "two_party_dem_share": [0.505, 0.479],
            "source_url": ["https://example.org/a", "https://example.org/b"],
            "retrieved_on": ["2026-10-22", "2026-10-22"],
            "note": ["", ""],
            "respondent_id": ["SHOULD", "NOT SURVIVE"],
        }
    ).to_csv(d / "polls.csv", index=False)
    (d / "poll_average.json").write_text(
        json.dumps(
            {
                "as_of": "2026-10-22",
                "status": "cross-check only; not blended into the projection",
                "excluded_from_average": [],
                "git_commit": "abc",
                "averages": {
                    "half_life_21d_all": [
                        {
                            "office": "us_senate",
                            "poll_mean_dem_share": 0.505,
                            "poll_sigma": 0.03,
                            "n_polls": 1,
                        },
                        {
                            "office": "governor",
                            "poll_mean_dem_share": 0.479,
                            "poll_sigma": 0.03,
                            "n_polls": 1,
                        },
                    ]
                },
                "governor_history_two_party_dem": {"2018": 0.432, "2022": 0.445},
            }
        )
    )
    return d


@pytest.fixture
def context_dir(tmp_path: Path) -> Path:
    d = tmp_path / "texas_context_2026-10-22"
    d.mkdir()
    rows = [
        {
            "region": r,
            "counties": "x",
            "office": o,
            "cycle": c,
            "two_party_dem_share": 0.45,
            "two_party_votes": 1000,
            "n_counties": 2,
        }
        for r in ("Border", "Texas statewide")
        for o, c in (("governor", 2018), ("president", 2020))
    ]
    pd.DataFrame(rows).to_csv(d / "region_history.csv", index=False)
    (d / "context.json").write_text(json.dumps({"as_of": "2026-10-22", "caveat": "County aggregates."}))
    return d


def test_scenario_export_carries_its_assumption(tmp_path: Path, scenario_dir: Path) -> None:
    out = export_refresh(scenario_dir, tmp_path / "b", kind=RunKind.SCENARIO)
    m = RunManifest.read(out)
    assert m.kind is RunKind.SCENARIO and m.tier is Tier.VAULT
    assert m.summary.startswith(SCENARIO["assumption"])
    assert set(m.tables) == {"seats", "region_shares"} and "scenario" in m.documents
    assert SCENARIO["not_measured"] in m.caveats


def test_a_scenario_cannot_be_exported_as_a_refresh(tmp_path: Path, scenario_dir: Path) -> None:
    with pytest.raises(BundleError, match="--kind scenario"):
        export_refresh(scenario_dir, tmp_path / "b")


def test_a_refresh_cannot_be_exported_as_a_scenario(tmp_path: Path, refresh_dir: Path) -> None:
    with pytest.raises(BundleError, match="scenario"):
        export_refresh(refresh_dir, tmp_path / "b", kind=RunKind.SCENARIO)


def test_poll_cross_check_keeps_only_declared_columns(tmp_path: Path, polls_dir: Path) -> None:
    out = export_poll_cross_check(polls_dir, tmp_path / "b")
    assert RunManifest.read(out).kind is RunKind.CROSS_CHECK
    assert "respondent_id" not in pd.read_parquet(out / "polls.parquet").columns


def test_poll_cross_check_must_declare_it_is_not_blended(tmp_path: Path, polls_dir: Path) -> None:
    payload = json.loads((polls_dir / "poll_average.json").read_text())
    payload["status"] = "blended"
    (polls_dir / "poll_average.json").write_text(json.dumps(payload))
    with pytest.raises(BundleError, match="not blended"):
        export_poll_cross_check(polls_dir, tmp_path / "b")


def test_texas_page_renders_every_section(
    bundles: Path, scenario_dir: Path, polls_dir: Path, context_dir: Path
) -> None:
    from election_prediction.dashboard import app as app_mod

    export_refresh(scenario_dir, bundles, kind=RunKind.SCENARIO)
    export_poll_cross_check(polls_dir, bundles)
    export_texas_context(context_dir, bundles)
    vault = BundleStore(bundles, Tier.VAULT)
    page = app_mod.page_texas(vault)
    text = str(page)
    for heading in (
        "U.S. Senate: fundamentals across runs",
        "Senate polls",
        "Governor polls",
        "South Texas reversion scenario",
        "Regional history",
    ):
        assert heading in text, heading
    assert "TX-02" in text  # the district the scenario moved


def test_texas_page_degrades_without_optional_bundles(bundles: Path) -> None:
    from election_prediction.dashboard import app as app_mod

    page = app_mod.page_texas(BundleStore(bundles, Tier.VAULT))
    assert "U.S. Senate: fundamentals across runs" in str(page)
    assert "South Texas" not in str(page)


# --- 2026 results bundle and page ------------------------------------------------------------


def _ledger(tmp_path: Path) -> Path:
    from election_prediction.data import results_2026

    rows = pd.DataFrame(
        {
            "state_po": ["VA", "TX", "KS", "LA"],
            "district_num": [1, 2, None, 5],
            "office": ["us_house", "us_house", "us_senate", "us_house"],
            "dem_votes": [60, 40, 45, 30],
            "rep_votes": [40, 60, 55, 45],
            "other_votes": [0, 0, 0, 25],
            "certified": [True, False, False, False],
            "source_url": ["https://example.gov/r"] * 4,
            "retrieved_on": ["2026-11-20"] * 4,
            "winner_party": ["DEMOCRAT", "REPUBLICAN", "REPUBLICAN", ""],
            "election_round": ["general", "general", "general", "first_round"],
            "outcome_resolved": [True, True, True, False],
        }
    )
    d = tmp_path / "ledger"
    results_2026.write_snapshot(rows, observed_on="2026-11-20", directory=d)
    return d


def _seat_list(tmp_path: Path, *, with_louisiana: bool = True) -> Path:
    """A synthetic seat list shaped like a projection file: each seat once per assumption.

    Six seats in eighteen rows: the ledger's four and two it has not observed.
    """
    seats = _seats()
    if with_louisiana:
        la = seats[seats["state_po"] == "AL"].assign(
            state_po="LA", district_num=5.0, geography_id="state:22|district:cong_05"
        )
        seats = pd.concat([seats, la], ignore_index=True)
    path = tmp_path / "seat_list.csv"
    seats.to_csv(path, index=False)
    return path


def _capture_universe() -> Path:
    """The seat list ``scripts/capture_daily.py`` checks every state against, read unexecuted."""
    for node in ast.parse(Path("scripts/capture_daily.py").read_text()).body:
        if isinstance(node, ast.Assign) and [getattr(t, "id", None) for t in node.targets] == ["UNIVERSE"]:
            assert isinstance(node.value, ast.Call)
            return Path(ast.literal_eval(node.value.args[0]))
    raise AssertionError("scripts/capture_daily.py no longer names its seat list as UNIVERSE")


def test_results_bundle_labels_status_from_the_ledger_only(tmp_path: Path) -> None:
    from election_prediction.dashboard.export import export_results

    out = export_results(_ledger(tmp_path), tmp_path / "b", as_of="2026-11-20", universe=_seat_list(tmp_path))
    m = RunManifest.read(out)
    assert m.kind is RunKind.RESULTS and m.tier is Tier.VAULT
    t = pd.read_parquet(out / "results_2026.parquet").set_index("state_po")
    assert t.loc["VA", "status"] == "certified" and t.loc["TX", "status"] == "unofficial"
    assert t.loc["LA", "winner_party"] == "" and not t.loc["LA", "outcome_resolved"]
    cov = json.loads((out / "coverage.json").read_text())
    assert (cov["seats_observed"], cov["seats_certified"], cov["seats_unresolved"]) == (4, 1, 1)


def test_results_seat_total_is_counted_from_the_seat_list(tmp_path: Path) -> None:
    """Distinct seats in the list given: not its rows, and not a figure typed in the code."""
    from election_prediction.dashboard.export import export_results

    ledger, seat_list = _ledger(tmp_path), _seat_list(tmp_path)
    assert len(pd.read_csv(seat_list)) == 18
    out = export_results(ledger, tmp_path / "b", as_of="2026-11-20", universe=seat_list)
    cov = json.loads((out / "coverage.json").read_text())
    assert (cov["seats_observed"], cov["seats_in_universe"]) == (4, 6)
    assert cov["universe_source"] == "seat_list.csv" and "seats_registered" not in cov
    m = RunManifest.read(out)
    assert m.summary.startswith("4 of 6 House and Senate seats observed in 4 states; 1 certified")
    assert "seat_list.csv" in m.sources  # the list is hashed with the ledger snapshots

    # A longer list moves the total with it.
    longer = pd.read_csv(seat_list)
    extra = longer[longer["state_po"] == "KS"].assign(state_po="WY", geography_id="state:56")
    pd.concat([longer, extra], ignore_index=True).to_csv(seat_list, index=False)
    again = export_results(ledger, tmp_path / "c", as_of="2026-11-20", universe=seat_list)
    assert json.loads((again / "coverage.json").read_text())["seats_in_universe"] == 7
    assert RunManifest.read(again).summary.startswith("4 of 7 ")


def test_results_export_refuses_a_seat_that_is_not_in_the_seat_list(tmp_path: Path) -> None:
    """Otherwise "observed of total" would count seats the total does not contain."""
    from election_prediction.dashboard.export import export_results

    ledger = _ledger(tmp_path)
    with pytest.raises(BundleError, match="not in the seat list"):
        export_results(
            ledger, tmp_path / "b", as_of="2026-11-20", universe=_seat_list(tmp_path, with_louisiana=False)
        )
    with pytest.raises(BundleError, match="seat list not found"):
        export_results(ledger, tmp_path / "b", as_of="2026-11-20", universe=tmp_path / "missing.csv")
    assert not (tmp_path / "b").exists()


@pytest.mark.parametrize(
    "extra",
    [
        {"office": None, "geography_id": None},
        {"geography_id": None},
        {"office": "governor", "geography_id": "state:20"},
        {"geography_id": "state:48|district:cong_02 "},
        {"office": "us_senate", "geography_id": "state:48|district:cong_02"},
    ],
    ids=["blank row", "blank seat", "another office", "trailing space", "district as a Senate seat"],
)
def test_a_seat_list_row_that_is_not_a_seat_is_refused_not_counted(tmp_path: Path, extra: dict) -> None:
    """Each of these once added one to the total printed as "House and Senate seats"."""
    from election_prediction.dashboard.export import export_results, seat_universe

    path = _seat_list(tmp_path)
    assert len(seat_universe(path)) == 6
    rows = pd.read_csv(path)
    pd.concat([rows, rows.iloc[[0]].assign(**extra)], ignore_index=True).to_csv(path, index=False)
    with pytest.raises(BundleError, match="not a House or Senate seat"):
        seat_universe(path)
    with pytest.raises(BundleError, match="not a House or Senate seat"):
        export_results(_ledger(tmp_path), tmp_path / "b", as_of="2026-11-20", universe=path)


def test_the_default_seat_list_is_the_frozen_2026_universe() -> None:
    """The committed list the daily capture uses: 435 House and 35 Senate contests.

    The registration sealed on 2026-09-30 lists 468 of these 470 (it has no row for the
    Florida or Ohio special Senate election), so a total typed from one list is wrong for
    the other. This is the test a typed 468 fails.
    """
    from election_prediction.dashboard.export import DEFAULT_UNIVERSE, seat_universe

    assert DEFAULT_UNIVERSE == _capture_universe()
    seats = seat_universe(DEFAULT_UNIVERSE)
    assert seats.groupby("office").size().to_dict() == {"us_house": 435, "us_senate": 35}
    assert len(seats) == 470 and not seats.duplicated().any()
    assert len(pd.read_csv(DEFAULT_UNIVERSE)) == 5 * len(seats)  # rows are seats times assumptions
    assert (figures.HOUSE_SEATS, figures.HOUSE_MAJORITY) == (435, 218)

    sealed = seat_universe(Path("reports/preregistration_2026-11-03_seats.csv"))
    missing = seats.merge(sealed, how="left", indicator=True).query("_merge == 'left_only'")
    assert sorted(missing["geography_id"]) == ["state:12", "state:39"]
    assert set(missing["office"]) == {"us_senate"} and len(sealed) == len(seats) - 2


def test_only_the_final_run_is_labelled_published() -> None:
    """The final run was published on 2026-11-03; no other run may claim it, nor it deny it."""
    from election_prediction.dashboard.bundle import PUBLISHED_REFRESHES

    def label(run_id: str, kind: RunKind = RunKind.REFRESH) -> str:
        m = RunManifest(run_id=run_id, kind=kind, tier=Tier.VAULT, title="t", as_of="x", summary="s")
        return m.status_label

    frozen = json.loads(Path("reports/comparison_set_2026-11-03.json").read_text())
    final = [r["run_id"] for r in frozen["runs"] if "final pre-election refresh" in r["role"]]
    assert list(PUBLISHED_REFRESHES) == final == ["refresh_2026-10-29"]
    assert "modelled projection, published as a band on 2026-11-03" in label("refresh_2026-10-29")
    assert "not published" not in label("refresh_2026-10-29")
    assert "not published as a forecast" in label("refresh_2026-10-22")
    assert "not a forecast" in label("scenario_south_texas_2026-10-29", RunKind.SCENARIO)
    # Published in the project's writing is not public on this site: the tier rule is unchanged.
    with pytest.raises(BundleError, match="cannot be public"):
        RunManifest(
            run_id="refresh_2026-10-29",
            kind=RunKind.REFRESH,
            tier=Tier.PUBLIC,
            title="t",
            as_of="x",
            summary="s",
        )


def test_the_published_run_name_cannot_be_given_to_another_run(refresh_dir: Path, tmp_path: Path) -> None:
    """The status line goes by the run's name, which ``--run-id`` can otherwise replace."""
    from election_prediction.dashboard.export import export_refresh

    out = tmp_path / "b"
    with pytest.raises(BundleError, match="keeps its own name"):
        export_refresh(refresh_dir, out, run_id="refresh_2026-10-29")
    final = refresh_dir.rename(refresh_dir.with_name("refresh_2026-10-29"))
    with pytest.raises(BundleError, match="keeps its own name"):
        export_refresh(final, out, run_id="another_name")
    assert not out.exists()
    m = RunManifest.read(export_refresh(final, out, run_id="refresh_2026-10-29"))
    assert m.status_label.startswith("Final pre-election run")


def test_results_cannot_be_public() -> None:
    with pytest.raises(BundleError, match="cannot be public"):
        RunManifest(run_id="r", kind=RunKind.RESULTS, tier=Tier.PUBLIC, title="t", as_of="x", summary="s")


def test_results_page_renders_beside_a_run(bundles: Path, tmp_path: Path) -> None:
    from election_prediction.dashboard import app as app_mod
    from election_prediction.dashboard.export import export_results

    vault = BundleStore(bundles, Tier.VAULT)
    assert "No 2026 results" in str(app_mod.page_results(vault, "refresh_2026-10-22", "shrinkage=0.5"))
    out = export_results(_ledger(tmp_path), bundles, as_of="2026-11-20", universe=_seat_list(tmp_path))
    vault = BundleStore(bundles, Tier.VAULT)
    text = str(app_mod.page_results(vault, "refresh_2026-10-22", "shrinkage=0.5"))
    for expected in (
        "Coverage",
        "4 of 6 House and Senate seats observed",
        "1 certified",
        "3 unofficial, of which 1 recorded as unresolved "
        "(runoff, recount, court case or ranked-choice count)",
        "Observed against predicted",
        "unresolved",
        "VA-01",
        "KS Senate",
    ):
        assert expected in text, expected

    # A bundle exported before the seat list was read carries a typed total under another
    # key. The page prints no total for it, and never that figure.
    cov = json.loads((out / "coverage.json").read_text())
    del cov["seats_in_universe"], cov["universe_source"]
    cov["seats_registered"] = 468
    (out / "coverage.json").write_text(json.dumps(cov))
    text = str(app_mod.page_results(vault, "refresh_2026-10-22", "shrinkage=0.5"))
    assert "4 House and Senate seats observed" in text and "468" not in text


def test_results_figure_separates_certified_from_unofficial() -> None:
    joined = pd.DataFrame(
        {
            "label": ["A", "B"],
            "status": ["certified", "unofficial"],
            "mean_dem_share": [0.5, 0.4],
            "sigma": [0.1, 0.1],
            "two_party_dem_share": [0.55, 0.42],
        }
    )
    fig = figures.results_vs_run(joined)
    symbols = {t.name: t.marker.symbol for t in fig.data if t.name}
    assert symbols == {"Certified": "circle", "Unofficial": "circle-open"}


def test_results_figure_shows_a_seat_with_one_party_in_the_count() -> None:
    """Such a seat is observed at exactly 0% or 100%; the axes once stopped at 10% and 90%."""
    joined = pd.DataFrame(
        {
            "label": ["A", "B"],
            "status": ["certified", "certified"],
            "mean_dem_share": [0.95, 0.05],
            "sigma": [0.1, 0.1],
            "two_party_dem_share": [1.0, 0.0],
        }
    )
    fig = figures.results_vs_run(joined)
    for axis in (fig.layout.xaxis, fig.layout.yaxis):
        assert axis.range[0] < 0 and axis.range[1] > 1


def test_results_page_counts_the_seats_it_does_not_draw(bundles: Path, tmp_path: Path) -> None:
    from election_prediction.dashboard import app as app_mod
    from election_prediction.dashboard.export import export_results

    export_results(_ledger(tmp_path), bundles, as_of="2026-11-20", universe=_seat_list(tmp_path))
    vault = BundleStore(bundles, Tier.VAULT)
    text = str(app_mod.page_results(vault, "refresh_2026-10-22", "shrinkage=0.5"))
    assert "Listed below but not drawn: 1 without a two-party share" in text
