"""Certified workbook guards and individual winners in same-party contests."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import pytest

from election_prediction.data import california_certified as ca
from election_prediction.data.state_layouts import ca as layout


@pytest.fixture
def table() -> pd.DataFrame:
    rows = []
    for district in range(1, 53):
        suffix = "st" if district in {1, 21, 31, 41, 51} else "th"
        rows.extend(
            [
                [f"{district}{suffix} Congressional District", None, None],
                [None, None, None],
                [None, "Candidate One", "Candidate Two"],
                [None, "DEM", "DEM" if district == 4 else "REP"],
                ["County One", 20, 30],
                ["County Two", 10, 20],
                ["District Totals", 30, 50],
                ["Percent", 37.5, 62.5],
            ]
        )
    return pd.DataFrame(rows)


def test_individual_candidate_winner_and_same_party_totals(table: pd.DataFrame) -> None:
    rows = ca.workbook_races(table).set_index("district_num")
    assert len(rows) == 52 and rows.loc[1, "winner_party"] == "REPUBLICAN"
    assert rows.loc[4, "dem_votes"] == 80 and rows.loc[4, "rep_votes"] == 0
    assert rows.loc[4, "winner_party"] == "DEMOCRAT"


def test_county_sum_must_reconcile(table: pd.DataFrame) -> None:
    table.iloc[4, 1] = 21
    with pytest.raises(ValueError, match="do not match"):
        ca.workbook_races(table)


def test_tied_candidate_counts_require_review(table: pd.DataFrame) -> None:
    table.iloc[4, 1], table.iloc[6, 1] = 40, 50
    with pytest.raises(ValueError, match="tied"):
        ca.workbook_races(table)


def test_missing_district_cannot_pass(table: pd.DataFrame) -> None:
    with pytest.raises(ValueError, match="all 52"):
        ca.workbook_races(table.iloc[8:])


def test_revised_workbook_bytes_require_review(tmp_path: Path) -> None:
    path = tmp_path / "synthetic.xlsx"
    path.write_bytes(b"PK synthetic aggregate fixture")
    meta = {
        "election_date": "2026-11-03",
        "source_url": ca.WORKBOOK_URL,
        "checksum_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }
    manifest = tmp_path / "review.json"
    manifest.write_text(json.dumps(meta))
    path.write_bytes(path.read_bytes() + b" revision")
    with pytest.raises(ValueError, match="workbook changed"):
        ca.extract(path, manifest_path=manifest)


@pytest.mark.parametrize("body", [None, b"<html>unavailable</html>"])
def test_no_fallback_to_stale_media_on_source_failure(tmp_path: Path, monkeypatch, body) -> None:
    class ReviewedDate(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 12, 16, 22, tzinfo=UTC)

    calls = []

    def get(opener, url):
        calls.append(url)
        if body is None:
            raise OSError("unreadable")
        return body

    monkeypatch.setattr(layout, "datetime", ReviewedDate)
    monkeypatch.setattr(layout.state_fetchers, "_get", get)
    monkeypatch.setattr(ca, "reviewed_manifest", lambda: {"checksum_sha256": "unused"})
    with pytest.raises((OSError, RuntimeError)):
        layout.fetch_california(tmp_path)
    assert calls == [ca.WORKBOOK_URL]
