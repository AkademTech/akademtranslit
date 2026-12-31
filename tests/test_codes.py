"""Codes, and what ``convert_detailed`` marks (0.18.0).

A code such as ``ID-CH-0045`` is a protected token; the letters of ``SH-200`` are converted, with the reason
``code-or-abbreviation``; a name with ``Ц`` is written with ``S``, with the reason ``name-with-ts``; ``°C``, ``CO``,
``kWh`` and ``Wi-Fi`` are certain. ``tests/code_samples.py`` has the texts.
"""

from __future__ import annotations

import gzip
from pathlib import Path

import pytest

import code_samples
from akademtranslit import (
    CYRILLIC,
    LATIN_1995,
    LATIN_2026,
    Protect,
    convert,
    convert_detailed,
    migration_report,
    segments,
    validate,
)
from akademtranslit.detailed import AMBIGUOUS_REASONS, CODE_OR_ABBREVIATION, FOREIGN_LETTER_C_W, NAME_WITH_TS, REASONS
from akademtranslit.documents import convert_document
from akademtranslit.tables import SH_CH_ABBREVIATIONS, TS_NAMES, TS_WORDS
from timing import linear

REPO = Path(__file__).resolve().parent.parent


def marked(text, target, reason, **options):
    return [w for w in convert_detailed(text, target=target, **options) if reason in w.reasons]


# --- codes ---------------------------------------------------------------------------------------


@pytest.mark.parametrize("text, latin, cyrillic, codes", code_samples.CODES)
def test_codes(text, latin, cyrillic, codes):
    for target, expected in ((LATIN_2026, latin), (CYRILLIC, cyrillic)):
        assert convert(text, target=target) == expected
        words = marked(text, target, CODE_OR_ABBREVIATION)
        assert " ".join(w.source for w in words) == codes
        for word in words:
            assert word.confidence == "ambiguous" and word.alternatives == (word.source,) != (word.result,)
    # Nothing is converted, and nothing marked, from the 1995 alphabet to itself.
    assert marked(text, LATIN_1995, CODE_OR_ABBREVIATION) == []


def test_a_code_is_a_token():
    assert segments("Kod ID-CH-0045ga, SCH-15-X.") == [
        ("Kod ", None), ("ID-CH-0045", "token"), ("ga, ", None), ("SCH-15-X", "token"), (".", None),
    ]
    assert segments("ID-CH-0045", Protect(tokens=False)) == [("ID-CH-0045", None)]
    assert convert("ID-CH-0045", target=LATIN_2026, protect=False) == "ID-Ç-0045"
    # It starts first, and so it is whole with a term in it; a URL has it in it.
    assert segments("ID-CH-0045", Protect(terms=["CH"])) == [("ID-CH-0045", "token")]
    assert segments("https://a.uz/ID-CH-0045 {n, plural, other {ID-CH-1}}")[0] == ("https://a.uz/ID-CH-0045", "url")
    assert ("ID-CH-1", "token") in segments("{n, plural, other {ID-CH-1}}")


def test_a_code_in_a_text_of_each_alphabet():
    """It is written in ASCII; a code in Cyrillic letters is converted as before."""
    assert convert("Код: ID-CH-0045, ИД-Ч-0045", target=LATIN_2026) == "Kod: ID-CH-0045, ID-Ç-0045"
    assert convert("Код: ИД-Ч-0045", CYRILLIC, LATIN_1995) == "Kod: ID-Ch-0045"
    # Back from what conversion writes.
    for text, _, cyrillic, _ in code_samples.CODES[:6]:
        assert convert(cyrillic, CYRILLIC, LATIN_1995) == text
    assert validate("Buyurtma UZ-SH-2026-17", LATIN_2026) == []
    report = migration_report("Buyurtma UZ-SH-2026-17 oʻtdi")
    assert (report["result"], report["protected"]) == ("Buyurtma UZ-SH-2026-17 ötdi", 1)


def test_the_abbreviations_are_short_and_sorted():
    assert list(SH_CH_ABBREVIATIONS) == sorted(SH_CH_ABBREVIATIONS)
    assert all(name.isupper() and len(name) <= 4 and ("SH" in name or "CH" in name) for name in SH_CH_ABBREVIATIONS)


# --- names with Ц --------------------------------------------------------------------------------


@pytest.mark.parametrize("text, latin, names", code_samples.NAMES)
def test_names_with_ts(text, latin, names):
    assert convert(text, target=LATIN_1995) == latin
    words = marked(text, LATIN_1995, NAME_WITH_TS)
    assert [(w.source, w.alternatives) for w in words] == [(source, (other,)) for source, other in names]
    assert all(w.confidence == "ambiguous" for w in words)
    assert [w.source for w in marked(text, LATIN_2026, NAME_WITH_TS)] == [source for source, _ in names]
    assert marked(text, CYRILLIC, NAME_WITH_TS) == marked(latin, CYRILLIC, NAME_WITH_TS) == []


def test_the_common_words_of_lexuz():
    """Of the words of lex.uz with ц first, capitalized, all but the pieces of divided words and one city are common."""
    data = gzip.decompress((REPO / "evaluation/lexuz-2026-12/lexuz-core-2026-12-06.tsv.gz").read_bytes()).decode("utf-8")
    words = [line.split("\t")[0] for line in data.split("\n") if line.startswith("ц")]
    assert len(words) == 329
    names = {word for word in words if marked(word.capitalize(), LATIN_2026, NAME_WITH_TS)}
    assert names == set("цта цо цал цен циялари цияси циу цияларини цам цереюбрал циялар цнов цод цюрих".split())
    assert all(name.startswith(TS_WORDS) or any(word.startswith(name) for word in TS_WORDS) for name in TS_NAMES if name != "центер")


# --- what is certain ------------------------------------------------------------------------------


@pytest.mark.parametrize("text", code_samples.UNITS)
def test_units(text):
    for target in (CYRILLIC, LATIN_1995, LATIN_2026):
        for protect in (True, False):
            assert convert(text, target=target, protect=protect) == text
            assert all(w.confidence == "certain" for w in convert_detailed(text, target=target, protect=protect))


@pytest.mark.parametrize("text", code_samples.NOT_UNITS)
def test_what_is_no_unit(text):
    assert [w.reasons for w in marked(text, LATIN_2026, FOREIGN_LETTER_C_W)] == [(FOREIGN_LETTER_C_W,)]


def test_a_letter_after_no_degree():
    assert convert("F, 68 F, °Fga", target=CYRILLIC) == "Ф, 68 Ф, °Фга"
    assert convert("68 °F, 68 °F.", target=CYRILLIC) == "68 °F, 68 °F."


# --- the records, and a document ------------------------------------------------------------------


def test_the_reasons():
    assert REASONS[-3:] == (CODE_OR_ABBREVIATION, NAME_WITH_TS, "soft-sign-lost")
    assert {CODE_OR_ABBREVIATION, NAME_WITH_TS} < AMBIGUOUS_REASONS


@pytest.mark.parametrize("text", code_samples.texts())
def test_the_records_make_the_text(text):
    for target in (CYRILLIC, LATIN_1995, LATIN_2026):
        words = convert_detailed(text, target=target)
        assert "".join(w.source for w in words) == text and "".join(w.result for w in words) == convert(text, target=target)
        assert [w.start for w in words] == [0] + [w.end for w in words[:-1]] or not words


def test_in_a_document():
    page = "<p>Model <b>SH</b>&#45;200, UZ-SH-2026-17. Цой, Эргашев Ц&#46;</p>".encode("utf-8")
    result = convert_document(page, format="html", target=LATIN_2026)
    # Only the letters are written: the hyphen and the dot are as they were.
    assert result.data.decode("utf-8") == "<p>Model <b>Ş</b>&#45;200, UZ-SH-2026-17. Soy, Ergaşev S&#46;</p>"
    assert result.report["ambiguous"] == {"SH-200": 1, "Цой": 1, "Ц.": 1}


@pytest.mark.parametrize("piece", ["SH", "CH-", "SH-2", "A-SH-1", "ID-CH-0045 ", "-", "SH-A-", "CH-1a", "Ц.", "°F"])
def test_linear(piece):
    linear(lambda n: (piece * n)[:n], segments, 40_000)
    linear(lambda n: (piece * n)[:n], convert_detailed, 8_000)
