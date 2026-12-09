"""The medical stems (0.4.1): ``evaluation/medical-2026-12/stems.tsv``.

Each row whose Latin is the 1995 spelling of its Cyrillic -- the library
converts the Cyrillic to that Latin, with nothing protected -- is written in
Cyrillic as the row has it, from ``latin_1995`` and from ``latin_2026``: by
the rules, by the table made from lex.uz, or by an entry made from the row
(``tools/build_lexicon.py``, step 7). Three rows are not the 1995 spelling and
make no entry.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from akademtranslit import CYRILLIC, LATIN_1995, LATIN_2026, convert, to_cyrillic

STEMS = Path(__file__).resolve().parent.parent / "evaluation" / "medical-2026-12" / "stems.tsv"


def _rows() -> list:
    if not STEMS.is_file():
        return []
    rows = []
    header = None
    for line in STEMS.read_text(encoding="utf-8").split("\n"):
        if not line or line.startswith("#"):
            continue
        fields = line.split("\t")
        if header is None:
            header = fields
            continue
        rows.append(dict(zip(header, fields)))
    return rows


ROWS = _rows()


def _standard(row) -> bool:
    return convert(row["cyrl"], source=CYRILLIC, target=LATIN_1995, protect=False) == row["latn"]


STANDARD = [(row["latn"], row["cyrl"]) for row in ROWS if _standard(row)]

# The rows whose Latin is not the 1995 spelling of their Cyrillic, and what is.
NOT_1995 = {
    "patsient": "patsiyent",
    "nitrogliserin": "nitroglitserin",
    "braxiosefal": "braxiotsefal",
}


@pytest.fixture(autouse=True)
def _the_file():
    if not ROWS:
        pytest.skip("evaluation/medical-2026-12 is not here")


def test_the_file():
    assert len(ROWS) == 80
    assert {row["status"] for row in ROWS} == {"confirmed", "listed"}
    assert len(STANDARD) == 77


def test_the_rows_that_are_not_the_1995_spelling():
    found = {
        row["latn"]: convert(row["cyrl"], source=CYRILLIC, target=LATIN_1995, protect=False)
        for row in ROWS if not _standard(row)
    }
    assert found == NOT_1995


@pytest.mark.parametrize("latin, cyrillic", STANDARD or [("", "")])
def test_a_medical_stem(latin, cyrillic):
    assert convert(latin, source=LATIN_1995, target=CYRILLIC) == cyrillic
    assert convert(latin.capitalize(), source=LATIN_1995, target=CYRILLIC) == cyrillic.capitalize()
    latin_2026 = convert(latin, source=LATIN_1995, target=LATIN_2026)
    assert convert(latin_2026, source=LATIN_2026, target=CYRILLIC) == cyrillic
    assert to_cyrillic(latin) == cyrillic
