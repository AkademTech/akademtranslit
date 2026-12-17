"""Changes in 0.8.0.

B. A quote that closes a word after ``o`` or ``g``. In Latin text, one of
   the six marks ``' ‘ ’ ʻ ʼ``` after ``o``, ``O``, ``g`` or ``G`` at the end
   of a word closes a quote, and is not the mark of ``oʻ`` or ``gʻ``, when
   the end of the text, a space or punctuation (not another mark) follows
   it and the word begins with a quote mark after the start of the text, a
   space or an opening bracket: ``'ma'no'`` -> ``'маъно'``. Otherwise the
   mark is ``oʻ`` or ``gʻ``, as before. ``convert`` (every direction from
   Latin), ``normalize_apostrophes``, ``validate``, ``migration_report`` and
   ``apply_spelling`` read it; the closing mark comes out as it went in.

``js/test/changes-0.8.0.test.js`` has the same tables for the JavaScript
port.
"""

from __future__ import annotations

import pytest

from akademtranslit import (
    CYRILLIC,
    LATIN_1995,
    LATIN_2026,
    WordList,
    apply_spelling,
    convert,
    migration_report,
    normalize,
    normalize_apostrophes,
    script_spans,
    sort_key,
    to_ascii,
    to_cyrillic,
    to_latin,
    validate,
)
from akademtranslit.rules import QUOTE_MARKS, _closing_quote, _words
from akademtranslit.tables import APOSTROPHE_VARIANTS

# --- B: the closing quote ------------------------------------------------------------------

# (text, source, target, 0.8.0, 0.7.0).
CLOSING = [
    ("'ma'no'", LATIN_1995, CYRILLIC, "'маъно'", "'маънў"),
    ("‘ma’no’", LATIN_1995, CYRILLIC, "‘маъно’", "‘маънў"),
    ("'bog'", LATIN_1995, CYRILLIC, "'бог'", "'боғ"),
    ("'bog'", LATIN_1995, LATIN_2026, "'bog'", "'boğ"),
    ("'bog'", LATIN_1995, LATIN_1995, "'bog'", "'bogʻ"),
    ("'bog'", LATIN_2026, LATIN_1995, "'bog'", "'bogʻ"),
    ("'bog'", LATIN_2026, CYRILLIC, "'бог'", "'боғ"),
    ("'bog'", "auto", CYRILLIC, "'бог'", "'боғ"),
    ("U 'tog' dedi.", "auto", LATIN_2026, "U 'tog' dedi.", "U 'toğ dedi."),
    ("('bog')", LATIN_1995, CYRILLIC, "('бог')", "('боғ)"),
    ("['bog'] {'bog'}", LATIN_1995, CYRILLIC, "['бог'] {'бог'}", "['боғ] {'боғ}"),
    ("'BOG', 'Tog'!", LATIN_1995, CYRILLIC, "'БОГ', 'Тог'!", "'БОҒ, 'Тоғ!"),
    ("'o'", LATIN_1995, CYRILLIC, "'о'", "'ў"),
    ("ʼbogʻ", LATIN_1995, CYRILLIC, "ʼбогʻ", "ʼбоғ"),
    ("`bog`", LATIN_1995, CYRILLIC, "`бог`", "`боғ"),
    ("'Toshkentga bordik' dedi va 'bog'?", LATIN_1995, CYRILLIC,
     "'Тошкентга бордик' деди ва 'бог'?", "'Тошкентга бордик' деди ва 'боғ?"),
]

# (text, source, target, output): as 0.7.0 gives them.
UNCHANGED = [
    ("'bog''", LATIN_1995, CYRILLIC, "'боғ'"),  # two marks: the first is ʻ
    ("Bu 'yo'q' degani", LATIN_1995, CYRILLIC, "Бу 'йўқ' дегани"),
    ("(to'g'ri')", LATIN_1995, CYRILLIC, "(тўғри')"),
    ("bog'", LATIN_1995, CYRILLIC, "боғ"),  # no quote before the word
    ("tog'.", LATIN_1995, CYRILLIC, "тоғ."),
    ("'bog'5", LATIN_1995, CYRILLIC, "'боғ5"),  # a digit after the mark
    ("'bog'x", LATIN_1995, CYRILLIC, "'боғх"),  # a letter: the mark joins it
    ("\"'bog'\"", LATIN_1995, CYRILLIC, "\"'боғ\""),  # " before the quote mark
    ("x 'bog´", LATIN_1995, CYRILLIC, "х 'боғ"),  # ´ does not close
    ("x 'bogʹ", LATIN_1995, CYRILLIC, "х 'боғ"),  # nor does ʹ
    ("ʻbogʻ", LATIN_1995, CYRILLIC, "ʻбогʻ"),  # the same mark around the word: 0.6.1
    ("'Тоғ'", "auto", LATIN_1995, "'Togʻ'"),  # Cyrillic: no o or g of Latin
]


@pytest.mark.parametrize("text, source, target, new, old", CLOSING)
def test_a_quote_that_closes_a_word_after_o_or_g(text, source, target, new, old):
    assert convert(text, source, target) == new
    assert new != old


@pytest.mark.parametrize("text, source, target, expected", UNCHANGED)
def test_the_mark_of_o_and_g_where_no_quote_closes(text, source, target, expected):
    assert convert(text, source, target) == expected


def test_the_six_marks_and_what_may_follow():
    assert QUOTE_MARKS == frozenset("'‘’ʻʼ`")
    assert QUOTE_MARKS < frozenset(APOSTROPHE_VARIANTS)
    for mark in QUOTE_MARKS:
        # Each mark closes a quote that ' opens, and opens one that ' closes.
        for after in ("", " ", ",", ".", "!", "?", ")", "»", ":", "\n", "\u00a0"):
            text = "'bog" + mark + after
            assert convert(text, LATIN_1995, CYRILLIC) == "'бог" + mark + after, repr(text)
            text = mark + "bog'" + after
            assert convert(text, LATIN_1995, CYRILLIC) == mark + "бог'" + after, repr(text)
        for after in APOSTROPHE_VARIANTS + ("5", "+", "x"):
            text = "'bog" + mark + after
            assert "бог" + mark not in convert(text, LATIN_1995, CYRILLIC), repr(text)


def test_the_closing_quote_helper():
    assert _closing_quote("'ma'no'", 1, 7)
    assert not _closing_quote("'ma'no'", 1, 7, 1)  # the opening mark outside the text
    assert _closing_quote("x 'bog' y", 3, 7)
    assert _closing_quote("x('bog' y", 3, 7)
    assert not _closing_quote("x'bog' y", 2, 6)  # a letter before the opening mark
    assert not _closing_quote("'bog'y", 1, 5)  # a letter after the mark
    assert _closing_quote("'bog'y", 1, 5, 0, 5)  # the text ends at the mark
    assert [m.group() for m in _words("'ma'no' va bog'", closing=True)] == ["ma'no", "va", "bog'"]
    assert [m.group() for m in _words("'ma'no' va bog'")] == ["ma'no'", "va", "bog'"]


def test_normalize_apostrophes_keeps_a_closing_quote():
    assert normalize_apostrophes("‘ma’no’") == "‘maʼno’"
    assert normalize_apostrophes("'ma'no'", "ascii") == "'ma'no'"
    assert normalize_apostrophes("'bog' va bog'") == "'bog' va bogʻ"
    assert normalize_apostrophes("'bog''") == "'bogʻ'"
    assert normalize_apostrophes("(to'g'ri')") == "(toʻgʻri')"


def test_validate_reads_the_word_without_its_closing_quote():
    assert validate("'ma'no'", LATIN_1995) == [(1, 6, "mark-form", "maʼno")]
    assert validate("'bog'", LATIN_1995) == []
    assert validate("bog'", LATIN_1995) == [(0, 4, "mark-form", "bogʻ")]
    assert validate("'bog'", LATIN_2026) == []
    assert validate("Тоғ 'bog'", CYRILLIC) == []


def test_migration_report_and_apply_spelling():
    report = migration_report("'bog' va bog'")
    assert report["result"] == "'bog' va boğ"
    assert (report["words"], report["changed"]) == (3, 1)
    words = WordList(["aʼzo"])
    assert apply_spelling("'azo'", words, tutuq_min_length=3)[0] == "'aʼzo'"
    assert apply_spelling("azo'", words, tutuq_min_length=3)[0] == "azo'"


def test_to_latin_to_cyrillic_and_to_ascii_go_through_convert():
    assert to_cyrillic("'bog'") == "'бог'"
    assert to_latin("'bog'") == "'bog'"
    assert to_ascii("'tog' bog'") == "tog bog"  # the marks go, as before


def test_the_other_functions_keep_the_words_of_0_7_0():
    """sort_key, script_spans, homoglyph_spans, fold_homoglyphs and normalize
    are not among the functions the rule is for: they read the word as 0.7.0
    does."""
    assert script_spans("'bog'") == [("'", None), ("bog'", "latin_1995")]
    assert normalize("'bog'") == normalize("'bogʻ")
    assert sort_key("'bog'", LATIN_1995)[0] == sort_key("'bogʻ", LATIN_1995)[0]
