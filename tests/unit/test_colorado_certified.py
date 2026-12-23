"""The scanned certified abstract includes write-ins missing from Clarity XML."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import pytest

from election_prediction.data import colorado_certified as co
from election_prediction.data import state_fetchers as sf


@pytest.fixture
def reviewed(tmp_path: Path) -> tuple[Path, Path, Path]:
    """Synthetic source bytes bound to the reviewed public candidate transcription."""
    meta = json.loads(co.REVIEW_MANIFEST.read_text())
    candidate = tmp_path / meta["candidate_file"]
    candidate.write_bytes((co.REVIEW_MANIFEST.parent / candidate.name).read_bytes())
    pdf = tmp_path / "synthetic.pdf"
    pdf.write_bytes(b"%PDF-synthetic aggregate fixture, not a real election release\n")
    meta["pdf_sha256"] = hashlib.sha256(pdf.read_bytes()).hexdigest()
    manifest = tmp_path / "review.json"
    manifest.write_text(json.dumps(meta))
    return pdf, manifest, candidate


def test_all_nine_contests_include_qualified_write_ins(reviewed: tuple[Path, Path, Path]) -> None:
    pdf, manifest, _ = reviewed
    result = co.extract(pdf, manifest_path=manifest)
    senate = result.loc[result.office.eq("us_senate")].iloc[0]
    house = result.loc[result.office.eq("us_house")].set_index("district_num")
    assert len(result) == 9 and set(house.index) == set(range(1, 9))
    # Write-ins retain their printed party; they are not all classified as OTHER.
    assert (senate.dem_votes, senate.rep_votes, senate.other_votes) == (1629604, 942168, 121956)
    assert (house.loc[1, "dem_votes"], house.loc[1, "other_votes"]) == (239087, 22971)
    assert house.loc[4, "rep_votes"] == 184314
    assert house.loc[5, "other_votes"] == 11687
    assert set(result.winner_party) == {"DEMOCRAT", "REPUBLICAN"}
    assert house.loc[4, "winner_party"] == "DEMOCRAT"
    assert result.outcome_resolved.all() and set(result.election_round) == {"general"}


def test_changed_source_pdf_requires_review(reviewed: tuple[Path, Path, Path]) -> None:
    pdf, manifest, _ = reviewed
    pdf.write_bytes(pdf.read_bytes() + b"revised")
    with pytest.raises(ValueError, match="abstract changed"):
        co.extract(pdf, manifest_path=manifest)


def test_changed_candidate_transcription_is_rejected(reviewed: tuple[Path, Path, Path]) -> None:
    pdf, manifest, candidate = reviewed
    candidate.write_text(candidate.read_text().replace("942159", "942160", 1))
    with pytest.raises(ValueError, match="transcription checksum"):
        co.extract(pdf, manifest_path=manifest)


def test_explicit_winner_cannot_conflict_with_counts(reviewed: tuple[Path, Path, Path]) -> None:
    pdf, manifest, candidate = reviewed
    data = pd.read_csv(candidate, dtype=str, keep_default_na=False)
    data.loc[data.office.eq("us_senate"), "winner"] = "0"
    data.loc[data.candidate.eq("Mark Baisley"), "winner"] = "1"
    data.to_csv(candidate, index=False)
    meta = json.loads(manifest.read_text())
    meta["candidate_sha256"] = hashlib.sha256(candidate.read_bytes()).hexdigest()
    manifest.write_text(json.dumps(meta))
    with pytest.raises(ValueError, match="winner conflicts"):
        co.extract(pdf, manifest_path=manifest)


@pytest.mark.parametrize("response", [None, b"<html>source unavailable</html>"])
def test_certified_fetch_never_silently_falls_back_to_xml(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, response: bytes | None
) -> None:
    class ReviewedDate(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 12, 15, 22, tzinfo=UTC)

    requests = []

    def get(opener, url):
        requests.append(url)
        if response is None:
            raise OSError("unreadable certified source")
        return response

    monkeypatch.setattr(sf, "datetime", ReviewedDate)
    monkeypatch.setattr(sf, "_get", get)
    with pytest.raises((OSError, RuntimeError)):
        sf.colorado(tmp_path)
    assert requests == [co.PDF_URL]
