"""Words that the official spelling dictionaries have as headwords
(evaluation/official/rasmiy-yozuvlar.tsv; see the README there).

Each converts from Latin to Cyrillic and back unchanged; and where lex.uz
writes it in both scripts (evaluation/lexuz-2026-12/, in at least 3
documents), the library writes lex.uz's Cyrillic and back.
"""

from __future__ import annotations

import gzip
from pathlib import Path

import pytest

from akademtranslit import LATIN_1995, to_cyrillic, to_latin

REPO = Path(__file__).resolve().parent.parent
OFFICIAL = REPO / "evaluation" / "official" / "rasmiy-yozuvlar.tsv"
LEXUZ = REPO / "evaluation" / "lexuz-2026-12" / "lexuz-core-2026-12-06.tsv.gz"

#: The documents a lex.uz row must be in to count as how lex.uz writes the
#: word, as for the table (tools/build_lexicon.py): marganes and slanes have
#: rows in two documents only (марганес, сланес).
MIN_DOCS = 3

#: Month names that come back as the Katta lugʻat writes them (the rule of
#: 0.3.2): only the way to Cyrillic holds. Which spelling is right is open.
MONTHS = {"sentyabr": "sentabr", "oktyabr": "oktabr"}


def _rows(path: Path, opener=open) -> list:
    """The rows of a TSV after its ``#`` lines, as dicts by its header."""
    if not path.is_file():
        pytest.skip(f"{path.relative_to(REPO)} is not here")
    with opener(path, "rt", encoding="utf-8") as f:
        lines = [line.rstrip("\r\n").split("\t") for line in f if not line.startswith("#")]
    return [dict(zip(lines[0], fields)) for fields in lines[1:]]


def _words() -> list:
    if not OFFICIAL.is_file():
        return []
    return [row["word"] for row in _rows(OFFICIAL)]


WORDS = _words()


def _lexuz() -> dict:
    """Word -> the Cyrillic of its most frequent lex.uz row in at least
    MIN_DOCS documents."""
    words = set(WORDS)
    best = {}
    for row in _rows(LEXUZ, gzip.open):
        if row["latn"] in words and row["kind"] == "word" and int(row["docs"]) >= MIN_DOCS:
            count = int(row["count"])
            if count > best.get(row["latn"], (0, ""))[0]:
                best[row["latn"]] = (count, row["cyrl"])
    return {word: cyrillic for word, (_, cyrillic) in best.items()}


@pytest.fixture(scope="module")
def lexuz():
    return _lexuz()


def test_the_list():
    if not OFFICIAL.is_file():
        pytest.skip("evaluation/ is not here")
    rows = _rows(OFFICIAL)
    assert len(rows) == 36 and list(rows[0]) == ["word", "katta", "oquv"]
    assert all("yes" in (row["katta"], row["oquv"]) for row in rows)


@pytest.mark.parametrize("word", WORDS)
def test_latin_to_cyrillic_and_back(word):
    back = to_latin(to_cyrillic(word), variant=LATIN_1995)
    assert back == MONTHS.get(word, word)


@pytest.mark.parametrize("word", WORDS)
def test_as_lexuz_writes_it(word, lexuz):
    if word not in lexuz:
        pytest.skip(f"lex.uz has no {word} in {MIN_DOCS} documents or more")
    cyrillic = lexuz[word]
    assert to_cyrillic(word) == cyrillic
    assert to_latin(cyrillic, variant=LATIN_1995) == MONTHS.get(word, word)


def test_the_examples(lexuz):
    assert {word: lexuz.get(word) for word in ("byudjet", "obyekt", "pavilyon", "sex", "sirk")} == {
        "byudjet": "бюджет", "obyekt": "объект", "pavilyon": "павильон", "sex": "цех", "sirk": "цирк",
    }
    assert to_cyrillic("byudjet obyekt pavilyon sex sirk") == "бюджет объект павильон цех цирк"
    # Without the table the rules cannot restore ъ, ь or ц: obyekt, sex, sirk.
    assert to_cyrillic("byudjet obyekt pavilyon sex sirk", lexicon=False) == "бюджет обект павилён сех сирк"
    assert set(lexuz) == set(WORDS) - {
        "regulyator", "parashyut", "marganes", "shpris", "slanes", "gilyotina", "medalyon", "bulyon",
        "syomka", "fotosyomka", "e-imzo", "e-meyl", "e-xat",
    }
