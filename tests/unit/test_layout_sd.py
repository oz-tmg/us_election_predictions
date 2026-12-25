"""South Dakota: the signed 2026 State Canvass, read from its reviewed transcription.

The saved results page is tested in ``test_layout_bpro_results.py``.
"""

import hashlib
import json
from collections.abc import Callable
from pathlib import Path

import pandas as pd
import pytest

from election_prediction.data import state_extraction as se
from election_prediction.data.state_layouts import sd

Reviewed = tuple[Path, Path]


@pytest.fixture
def reviewed(tmp_path: Path) -> Reviewed:
    """Synthetic PDF bytes bound to the reviewed transcription of the public canvass."""
    meta = json.loads(sd.REVIEW_MANIFEST.read_text())
    for kind in ("candidate", "county"):
        name = meta[f"{kind}_file"]
        (tmp_path / name).write_bytes((sd.REVIEW_MANIFEST.parent / name).read_bytes())
    pdf = tmp_path / "synthetic.pdf"
    pdf.write_bytes(b"%PDF-synthetic aggregate fixture, not a real election release\n")
    meta["pdf_sha256"] = hashlib.sha256(pdf.read_bytes()).hexdigest()
    manifest = tmp_path / "review.json"
    manifest.write_text(json.dumps(meta))
    return pdf, manifest


def _rewrite(manifest: Path, kind: str, change: Callable[[pd.DataFrame], pd.DataFrame]) -> None:
    """Change a transcription and record its new checksum, as a careless correction would."""
    meta = json.loads(manifest.read_text())
    path = manifest.parent / meta[f"{kind}_file"]
    data = change(pd.read_csv(path, dtype=str, keep_default_na=False))
    data.to_csv(path, index=False)
    meta |= {f"{kind}_sha256": hashlib.sha256(path.read_bytes()).hexdigest(), f"{kind}_rows": len(data)}
    manifest.write_text(json.dumps(meta))


def test_the_certified_totals_as_read_on_the_page_images(reviewed: Reviewed) -> None:
    pdf, manifest = reviewed
    senate, house = sd.certified_races(pdf, manifest_path=manifest).to_dict(orient="records")
    # The Senate rival is an independent: there was no Democrat.
    assert senate["office"] == "us_senate" and pd.isna(senate["district_num"])
    assert (senate["dem_votes"], senate["rep_votes"], senate["other_votes"]) == (0, 184590, 120513)
    assert (house["office"], house["district_num"]) == ("us_house", 0)
    assert (house["dem_votes"], house["rep_votes"], house["other_votes"]) == (109997, 195589, 0)
    assert senate["winner_party"] == house["winner_party"] == "REPUBLICAN"


def test_changed_canvass_or_transcription_is_refused(reviewed: Reviewed) -> None:
    pdf, manifest = reviewed
    county = manifest.parent / json.loads(manifest.read_text())["county_file"]
    original = county.read_text()
    county.write_text(original.replace("34362", "34363", 1))
    with pytest.raises(ValueError, match="reviewed county transcription is not the recorded file"):
        sd.certified_races(pdf, manifest_path=manifest)
    county.write_text(original)
    pdf.write_bytes(pdf.read_bytes() + b"revised")
    with pytest.raises(ValueError, match="canvass changed"):
        sd.certified_races(pdf, manifest_path=manifest)


@pytest.mark.parametrize(
    ("kind", "change", "message"),
    [
        ("county", lambda d: d.replace({"votes": {"34362": "34363"}}), "do not add up"),
        ("county", lambda d: d.replace({"votes": {"34362": ""}}), "must be a whole number"),
        ("county", lambda d: d.iloc[1:], "same 66 counties"),
        ("county", lambda d: d.replace({"county": {"Aurora": "Beadle"}}), "a county is repeated"),
        (
            "county",
            lambda d: d.assign(county=["Aurore", *d["county"].iloc[1:]]),
            "same 66 counties",
        ),
        ("candidate", lambda d: d.replace({"votes": {"109997": "109979"}}), "do not add up"),
        ("candidate", lambda d: d[~d["office"].eq("us_house")], "at-large House contest"),
        ("candidate", lambda d: d.assign(winner=(~d["party"].eq("REP")).astype(int)), "winner conflicts"),
        ("candidate", lambda d: d.assign(winner="yes"), "must be 0 or 1"),
    ],
)
def test_a_misread_figure_is_refused_even_with_a_new_checksum(
    reviewed: Reviewed, kind: str, change: Callable[[pd.DataFrame], pd.DataFrame], message: str
) -> None:
    pdf, manifest = reviewed
    _rewrite(manifest, kind, change)
    with pytest.raises(ValueError, match=message):
        sd.certified_races(pdf, manifest_path=manifest)


def test_status_and_year_belong_to_the_reviewed_bytes_only(
    reviewed: Reviewed, monkeypatch: pytest.MonkeyPatch
) -> None:
    pdf, manifest = reviewed
    with pytest.raises(ValueError, match="canvass changed"):
        se.printed_facts("SD", [pdf])  # not the bytes that were reviewed
    meta = sd.reviewed_manifest(manifest)
    monkeypatch.setattr(sd, "reviewed_manifest", lambda path=None: meta)
    assert se.printed_facts("SD", [pdf]) == {"election_years": {2026}, "label": "official"}


def test_the_canvass_is_read_alone(reviewed: Reviewed, tmp_path: Path) -> None:
    pdf, _ = reviewed
    page = tmp_path / "statewide.html"
    page.write_text("<html></html>")
    for paths in ([pdf, page], [page, pdf], [pdf, pdf]):
        with pytest.raises(ValueError, match="canvass PDF alone"):
            se.extract("SD", paths)
    with pytest.raises(ValueError, match="canvass changed"):
        se.extract("SD", [pdf])
