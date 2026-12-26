"""Certified NC counts must not be replaced by a stale precinct export."""

from datetime import UTC, datetime
from pathlib import Path
from urllib.error import HTTPError

import pytest

from election_prediction.data import state_fetchers as sf
from election_prediction.data.nc_certified_abstract import parse_lines


def test_federal_scope_continuations_and_blank_party_writeins() -> None:
    rows = parse_lines(
        [
            "US SENATE  Candidate A  DEM  60  20  30  5  5",
            "Candidate B  REP  40  10  20  5  5",
            "Page 2 of 18",
            "US HOUSE OF REPRESENTATIVES DISTRICT 02  Write-In (Miscellaneous)  3  1  1  1  0",
            "Candidate C  REP  70  30  30  5  5",
            "Candidate D  DEM  30  10  10  5  5",
            "NC HOUSE OF REPRESENTATIVES DISTRICT 062  State Candidate  DEM  999  999  0  0  0",
            "Other State Candidate  REP  888  888  0  0  0",
        ]
    ).set_index("office")
    assert len(rows) == 2
    assert rows.loc["us_house", "other_votes"] == 3
    assert rows.loc["us_house", "rep_votes"] == 70
    assert rows.loc["us_senate", "dem_votes"] == 60


def test_method_total_disagreement_and_duplicate_candidates_are_refused() -> None:
    with pytest.raises(ValueError, match="vote-method sum"):
        parse_lines(["US SENATE  Candidate A  DEM  60  20  30  5  4"])
    with pytest.raises(ValueError, match="repeated candidate"):
        parse_lines(
            [
                "US SENATE  Candidate A  DEM  60  20  30  5  5",
                "Candidate A  DEM  60  20  30  5  5",
            ]
        )


def test_certified_download_failure_never_falls_back_to_precincts(tmp_path, monkeypatch) -> None:
    class AfterPublication(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 25, tzinfo=UTC)

    monkeypatch.setattr(sf, "datetime", AfterPublication)
    urls = []

    def unavailable(opener, url, data=None, headers=None):
        urls.append(url)
        raise HTTPError(url, 403, "Forbidden", {}, None)

    monkeypatch.setattr(sf, "_get", unavailable)
    with pytest.raises(HTTPError):
        sf.north_carolina(Path(tmp_path))
    assert urls == [sf.NC_CANVASS_URL]


@pytest.mark.parametrize("day", [23, 24])
def test_publication_selects_source_without_attesting_certification(tmp_path, monkeypatch, day) -> None:
    class OnPublication(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, day, tzinfo=UTC)

    monkeypatch.setattr(sf, "datetime", OnPublication)
    urls = []

    def download(opener, url, data=None, headers=None):
        urls.append(url)
        return b"%PDF-1.7" if day == 24 else b"PK"

    monkeypatch.setattr(sf, "_get", download)
    release = sf.north_carolina(Path(tmp_path))
    assert release.labelled == "unknown"
    assert urls == [sf.NC_CANVASS_URL if day == 24 else sf.NC_URL]
