"""The first run of the 2028 economics test stays as it was written on December 24, 2026."""

from pathlib import Path

import pytest

from election_prediction.data.manifest import sha256_file

FOLDER = Path(__file__).resolve().parents[2] / "reports/economics_2028_2026-12-24"
WRITTEN = {
    "inputs_national.csv": "1ff43d75a815a2b6bbe4247a312b082898b31503343ccf405529424462c05596",
    "inputs_states.csv": "aebfbe54e7b22e2e9a44a62fe0ed99ccd83b0cd925afea25da5f7b6f9f409dbf",
    "predictions_national.csv": "df2d98b9f5710b564c1dacf9c131e079d8f02cc5a88d8aadb8375c1936a30f39",
    "predictions_states.csv": "747b6885cd06a3965788a8656eb525afdd620298a7021968f19c24aa9a75711d",
    "targets_national.csv": "b6da89f187aaa234a16170ee54f6c350263282a31ed4ccfcc4f405c4372735b8",
    "commits.json": "8e3732e041c607dbaa262f158180f78270adcd7c861133157eb9b490504c6425",
    "economics_2028_backtest.json": "6bc9ea4cab4ab15746060980f7c16f8c38b5e3d721cc92afa58462185337c5b6",
    "economics_2028_backtest.png": "e5862b2bde69ee0cfe7118cad3a06978b48159588abd2a4e98dc91599744df80",
}


@pytest.mark.parametrize("name", WRITTEN)
def test_tables_numbers_and_figure_are_unchanged(name):
    assert sha256_file(FOLDER / name) == WRITTEN[name]


def test_its_page_says_that_it_is_not_the_current_one():
    page = (FOLDER / "economics_2028_backtest.md").read_text()
    top = page[: page.index("## In Short")]
    assert "This is the first run. It is kept, but a second run replaces it." in top
    assert "../economics_2028_backtest.md" in top
