"""The first and the second run of the 2028 economics test stay as they were written on December 24, 2026."""

from pathlib import Path

import pytest

from election_prediction.data.manifest import sha256_file

REPORTS = Path(__file__).resolve().parents[2] / "reports"
FIRST, SECOND = "economics_2028_2026-12-24", "economics_2028_2026-12-24_run2"
WRITTEN = {
    FIRST: {
        "inputs_national.csv": "1ff43d75a815a2b6bbe4247a312b082898b31503343ccf405529424462c05596",
        "inputs_states.csv": "aebfbe54e7b22e2e9a44a62fe0ed99ccd83b0cd925afea25da5f7b6f9f409dbf",
        "predictions_national.csv": "df2d98b9f5710b564c1dacf9c131e079d8f02cc5a88d8aadb8375c1936a30f39",
        "predictions_states.csv": "747b6885cd06a3965788a8656eb525afdd620298a7021968f19c24aa9a75711d",
        "targets_national.csv": "b6da89f187aaa234a16170ee54f6c350263282a31ed4ccfcc4f405c4372735b8",
        "commits.json": "8e3732e041c607dbaa262f158180f78270adcd7c861133157eb9b490504c6425",
        "economics_2028_backtest.json": "6bc9ea4cab4ab15746060980f7c16f8c38b5e3d721cc92afa58462185337c5b6",
        "economics_2028_backtest.png": "e5862b2bde69ee0cfe7118cad3a06978b48159588abd2a4e98dc91599744df80",
    },
    SECOND: {
        "inputs_national.csv": "bb59f5345a9e20a000be2e881c282421dc323e6b3f8f475d5cc7eea9b73979b5",
        "inputs_states.csv": "aebfbe54e7b22e2e9a44a62fe0ed99ccd83b0cd925afea25da5f7b6f9f409dbf",
        "predictions_national.csv": "cbd28886d8419b7331662d485ac928a11ef9970042079cc8192bb4d0f85a3c88",
        "predictions_states.csv": "cef2d20b2f7017653bcb6afd678436adacb30eef757b80bfae04e94020d144bf",
        "targets_national.csv": "ca2302e75555bbc68b3e921e28506622091146f5e786f679ebc783c81add2400",
        "commits.json": "9ea8980359df1a78e630ced50ec3581d9444dda8ee4c57434055cb976ae775da",
        "second_calculation.json": "144733799b4b22569eac083e4c44464985f8c2c8ec972c9ee9ea220b02ec85e8",
        "economics_2028_backtest.json": "c1b29ba001a2cbddde635a2d1d7be3dba836167d17cf277cb6b760da872525b3",
        "economics_2028_backtest.png": "1914807baa9cfbcbb9329a5d0d5aa6741004f2f362e4bdfdad0ea5949fa67e41",
    },
}


@pytest.mark.parametrize(("folder", "name"), [(f, n) for f, files in WRITTEN.items() for n in files])
def test_tables_numbers_and_figure_are_unchanged(folder, name):
    assert sha256_file(REPORTS / folder / name) == WRITTEN[folder][name]


@pytest.mark.parametrize(
    ("folder", "run", "next_run"), [(FIRST, "first", "second"), (SECOND, "second", "third")]
)
def test_its_page_says_that_it_is_not_the_current_one(folder, run, next_run):
    page = (REPORTS / folder / "economics_2028_backtest.md").read_text()
    top = " ".join(page[: page.index("## In Short")].split())
    assert f"This is the {run} run. It is kept, but a {next_run} run replaces it." in top
    assert "../economics_2028_backtest.md" in top
