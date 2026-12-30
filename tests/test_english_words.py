"""Single English words in an Uzbek text (0.18.0): what ``skip_english=True`` keeps besides the passages.

The words are those of :mod:`akademtranslit.english_words`; ``tests/english_samples.py`` has the texts, and
``js/test/changes-0.18.0.test.js`` reads them from the fixture. Nothing of it is on by default in text.
"""

from __future__ import annotations

import gzip
import io
import json
import re
import sys
from pathlib import Path

import pytest

import english_samples
from akademtranslit import (
    CYRILLIC,
    LATIN_1995,
    LATIN_2026,
    Protect,
    convert,
    convert_detailed,
    english_spans,
    mend,
    migration_report,
    to_cyrillic,
    to_latin,
)
from akademtranslit import english, english_words
from akademtranslit.cli import main
from timing import linear

REPO = Path(__file__).resolve().parent.parent


def found(text):
    return [text[a:b] for a, b in english_spans(text)]


# --- the list ------------------------------------------------------------------------------------


def test_the_list():
    words, names, abbreviations = (text.split() for text in (english_words.WORDS, english_words.NAMES, english_words.ABBREVIATIONS))
    assert (len(words), len(names), len(abbreviations)) == (581, 104, 6)
    for listed in (words, names):
        assert listed == sorted(set(listed)) and all(re.fullmatch("[a-z]+", word) for word in listed)
    # The quick test for a text with none of them.
    assert all(re.search("sh|ch", word.lower()) for word in words + names + abbreviations)
    assert not set(words) & english.UZBEK_WORDS
    assert set(words) & english.STRONG_WORDS == {"each", "should", "such"}


def test_the_forms_that_are_uzbek_words():
    """Each of them would be read as a form of a listed word."""
    for word in sorted(english.NOT_ENGLISH_FORMS):
        assert not english._listed(word) and found(word) == [], word
        stem = word[:-3] + "e" if word.endswith("ing") else word[:-2]
        assert stem in english.LISTED_WORDS or stem[:-1] in english.LISTED_WORDS, word
    assert english.ONLY_IN_PASSAGES <= english.LISTED_WORDS


def test_the_beginnings_of_the_words():
    """The quick test that tells most words of an Uzbek text leaves out no form of a listed word."""
    forms = 0
    for word in sorted(english.LISTED_WORDS):
        for stem in (word, word[:-1], word[:-1] + "i", word[:-1] + "e", word + word[-1], word + "e"):
            for ending in ("", *english.ENGLISH_ENDINGS):
                if english._listed(stem + ending):
                    forms += 1
                    assert english._english_part(stem + ending) == len(stem + ending), stem + ending
    assert forms > 5000
    for word in sorted(english.LISTED_NAMES) + sorted(english.LISTED_ABBREVIATIONS):
        shown = word.capitalize() if word.islower() else word
        assert english._english_part(shown) == len(word), shown


# --- what is found -------------------------------------------------------------------------------


@pytest.mark.parametrize("text, expected", english_samples.WORDS)
def test_words_and_passages(text, expected):
    assert found(text) == expected
    spans = english_spans(text)
    assert all(a < b for a, b in spans) and all(one[1] <= two[0] for one, two in zip(spans, spans[1:]))


def test_the_files_of_the_evaluation():
    rows, uzbek = english_samples.rows(), english_samples.uzbek()
    assert (len(rows), len(uzbek)) == (48, 52)
    assert [text for text, latin, _ in rows if convert(text, target=LATIN_2026, skip_english=True) != latin] == []
    assert [text for text, _, cyrillic in rows if convert(text, target=CYRILLIC, skip_english=True) != cyrillic] == []
    # From the 2026 alphabet too, and back.
    for text, latin, cyrillic in rows:
        assert convert(latin, LATIN_2026, CYRILLIC, skip_english=True) == cyrillic
        assert convert(latin, LATIN_2026, LATIN_1995, skip_english=True) == text
    for text in uzbek:
        for shape in (text, text.upper(), convert(text, target=LATIN_2026)):
            assert found(shape) == [], shape


def test_the_words_of_lexuz():
    """Of 105,832 words, these alone are kept: English words that a law has in Cyrillic letters."""
    data = gzip.decompress((REPO / "evaluation/lexuz-2026-12/lexuz-core-2026-12-06.tsv.gz").read_bytes()).decode("utf-8")
    forms = [line.split("\t")[1] for line in data.split("\n") if line and not line.startswith(("#", "cyrl\t"))]
    assert len(forms) == 105_832
    kept = {word for word in forms if ("sh" in word or "ch" in word) and english_spans(word)}
    assert kept == {"fashion", "rich", "road-shou", "shopping", "sponsorship"}


# --- what is kept --------------------------------------------------------------------------------


def test_off_by_default():
    for text, latin, _ in english_samples.rows():
        assert convert(text, target=LATIN_2026) == convert(text, target=LATIN_2026, skip_english=False)
    assert to_latin("Chrome va Search") == "Çrome va Searç"
    assert to_cyrillic("Search tugmasi") == "Сеарч тугмаси"


@pytest.mark.parametrize("word", ["Chrome", "English", "branch", "Photoshop", "Shell"])
@pytest.mark.parametrize("suffix", ["", "ga", "larning", "siz", "dagi", "ʼni", "'da", "-uz"])
def test_a_suffix_is_converted_as_after_a_term(word, suffix):
    protect = Protect(terms=[word])
    for target in (CYRILLIC, LATIN_1995, LATIN_2026):
        assert convert(word + suffix, target=target, skip_english=True) == convert(word + suffix, target=target, protect=protect)


def test_the_reason():
    text = "Chromega Englishcha yozdim."
    words = convert_detailed(text, target=CYRILLIC, skip_english=True)
    assert "".join(w.result for w in words) == "Chromeга Englishча ёздим."
    assert [w.source for w in words if w.reasons == ("english-skipped",)] == ["Chrome", "English"]
    assert all(w.confidence == "certain" for w in words if "english-skipped" in w.reasons)


def test_a_kept_word_does_not_count_for_auto():
    # Chrome has the sh or ch of latin_1995; sahar has nothing.
    assert convert("Chrome, Işonç", target=LATIN_1995, skip_english=True) == "Chrome, Ishonch"


def test_the_protected_spans_come_first():
    text = "https://shell.uz/search sahifasi, search@shell.uz"
    assert convert(text, target=CYRILLIC, skip_english=True) == "https://shell.uz/search саҳифаси, search@shell.uz"


def test_mend_reads_the_passages_only():
    """A word of the list may be divided, or have a mark apart from it: ``mend`` mends it."""
    assert mend("Shell ʼning va Chrome-\nga") == mend("Bahor ʼning va daftar-\nga").replace("Bahor", "Shell").replace("daftar", "Chrome")
    text = "Maqola «The guide speaks English to chil-\ndren» deb nomlangan."
    assert mend(text) == text or "children" in mend(text)


# --- migration_report, the command line ----------------------------------------------------------


def test_migration_report():
    text = "Chromega oʻtdim. Search tugmasi."
    off = migration_report(text)
    assert off == migration_report(text, skip_english=False)
    assert [code for _, _, code, _ in off["check"]] == [] and off["result"] == "Çromega ötdim. Searç tugmasi."
    on = migration_report(text, skip_english=True)
    assert list(on) == list(off)
    assert on["result"] == convert(text, LATIN_1995, LATIN_2026, skip_english=True) == "Chromega ötdim. Search tugmasi."
    assert on["check"] == [(0, 6, "english-skipped", None), (17, 23, "english-skipped", None)]
    assert on["round_trip"] is True and (on["words"], on["changed"], on["protected"]) == (3, 1, 0)
    # A finding in what is kept is left out, and one beside it is not.
    text = "«The café speaks English to thé children» va oʹzbek"
    assert {code for _, _, code, _ in migration_report(text)["check"]} >= {"mark-form"}
    codes = [code for _, _, code, _ in migration_report(text, skip_english=True)["check"]]
    assert codes == ["english-skipped", "wrong-mark"] or codes == ["english-skipped", "mark-form"]
    with pytest.raises(TypeError, match="skip_english must be True or False"):
        migration_report("a", skip_english=None)


def _run(monkeypatch, arguments, text):
    out = io.BytesIO()
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(text.encode("utf-8")), encoding="utf-8"))
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(out, encoding="utf-8", write_through=True))
    code = main(arguments)
    return code, out.getvalue().decode("utf-8")


def test_the_command_line(monkeypatch):
    text = "Chromega oʻtdim. Search tugmasi."
    assert _run(monkeypatch, ["convert", "--skip-english"], text) == (0, "Chromega ötdim. Search tugmasi.")
    code, out = _run(monkeypatch, ["report", "--skip-english"], text)
    assert code == 0 and "to check: 2" in out and "<stdin>:1:1: english-skipped: Chrome" in out
    code, out = _run(monkeypatch, ["report", "--skip-english", "--json"], text)
    assert code == 0 and [item["code"] for item in json.loads(out)["check"]] == ["english-skipped"] * 2


# --- linear time ---------------------------------------------------------------------------------

LONG = {
    "words": "search Chromega ",
    "one word": "search",
    "marks": "Chrome'ga'",
    "suffixes": "Englishlarlar",
    "chi": "chi",
    "a run": "The search of the machine ",
    "a run of listed words": "Teaching English to children ",
    "names before islands": "Marshall  ",
    "spaces after a name": "Marshall" + " " * 50,
    "commas": "the search, ",
    "quotes": "«the search va» ",
}


@pytest.mark.parametrize("name", LONG)
def test_linear(name):
    linear(lambda n: (LONG[name] * n)[:n], english_spans, 40_000)
