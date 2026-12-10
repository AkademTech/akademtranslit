"""Spelling suggestions (0.5.0): akademtranslit.spelling.

The list of words is a small one written for the tests; the library ships
none.
"""

from __future__ import annotations

import dataclasses

import pytest

from akademtranslit import Change, Protect, Suggestion, WordList, apply_spelling, suggest_spelling, spelling

WORDS = WordList([
    "patsiyent", "nitroglitserin", "braxiotsefal", "aʼzo", "taʼqib", "taʼmirlash", "maʼlumot", "reyestr",
    "poeziya", "duel", "statut", "status", "kitob",
])


def suggestions(text: str, words: WordList = WORDS, **options) -> dict:
    return {item.word: item.suggestions for item in suggest_spelling(text, words, **options)}


# --- WordList --------------------------------------------------------------------------


def test_word_list():
    words = WordList(["Kitob", "a'zo", "aʼzo", "O'zbek", "oddiy soʻz", "", "  daftar  "])
    assert len(words) == 4 and words.skipped == 1
    assert list(words) == ["aʼzo", "daftar", "kitob", "oʻzbek"]
    assert "KITOB" in words and "a’zo" in words and "oʻzbek" in words
    assert "oddiy soʻz" not in words and 5 not in words
    assert repr(words) == "<WordList: 4 words>"


def test_word_list_from_a_file(tmp_path):
    path = tmp_path / "words.txt"
    path.write_text("# a comment\nkitob\n\nTaʼqib\nikki soʻz\n", encoding="utf-8")
    words = WordList.from_file(path)
    assert list(words) == ["kitob", "taʼqib"] and words.skipped == 1
    assert list(WordList.from_file(str(path))) == ["kitob", "taʼqib"]


def test_word_lists_together():
    a, b = WordList(["kitob", "ikki soʻz"]), WordList(["daftar"])
    assert list(a | b) == list(WordList.union(a, b)) == list(a.union(b)) == ["daftar", "kitob"]
    assert (a | b).skipped == 1
    assert len(WordList.union(a, b, WordList(["qalam"]))) == 3


def test_word_list_takes_strings():
    with pytest.raises(TypeError):
        WordList("kitob")
    with pytest.raises(TypeError):
        WordList(["kitob", 1])
    with pytest.raises(TypeError):
        suggest_spelling("kitob", ["kitob"])


@pytest.mark.parametrize("word, known", [
    ("kitob", True),
    ("Kitoblar", True),
    ("kitoblarimizdan", True),
    ("kitobcha", False),  # cha is no suffix here
    ("aʼzolar", True),
    ("a'zolar", True),
    ("azolar", False),
    ("statusi", True),
    ("kit", False),
])
def test_known(word, known):
    assert WORDS.known(word) is known


# --- suggest_spelling -------------------------------------------------------------------


@pytest.mark.parametrize("word, suggested, rules", [
    ("patsient", "patsiyent", ("ye",)),
    ("patsientga", "patsiyentga", ("ye",)),
    ("nitrogliserin", "nitroglitserin", ("ts",)),
    ("braxiosefal", "braxiotsefal", ("ts",)),
    ("reestri", "reyestri", ("ye",)),
    ("taqib", "taʼqib", ("tutuq",)),
    ("azolar", "aʼzolar", ("tutuq",)),
    ("azolarning", "aʼzolarning", ("tutuq",)),
    ("Patsient", "Patsiyent", ("ye",)),
    ("PATSIENT", "PATSIYENT", ("ye",)),
])
def test_a_suggestion(word, suggested, rules):
    found = suggest_spelling(word, WORDS)
    assert found == [Suggestion(0, len(word), word, (suggested,), rules)]


@pytest.mark.parametrize("word", ["poeziya", "duel", "kitoblar", "statusi", "azo"])
def test_no_suggestion(word):
    assert suggest_spelling(word, WORDS) == []


def test_a_short_word_and_the_tutuq():
    # azo has three letters: the tutuq is tried only from tutuq_min_length.
    assert suggestions("azo") == {}
    assert suggestions("azo", tutuq_min_length=3) == {"azo": ("aʼzo",)}
    assert suggestions("taqib", tutuq_min_length=6) == {}


def test_a_fix_in_a_suffix_is_not_suggested():
    # Without status in the list, statusi is unknown; statutsi would be statut + si,
    # the fix ts in the suffix.
    assert suggestions("statusi", WordList(["statut", "kitob"])) == {}
    assert suggestions("statuslari", WordList(["statut"])) == {}


def test_what_is_not_checked():
    text = "https://x.uz/patsient patsient@x.uz 2patsient patsient2 пациент şahar patsient Patsientchi wpatsient"
    found = suggest_spelling(text, WORDS)
    # Only the free word, and Patsientchi -> Patsiyentchi.
    assert [(item.word, item.suggestions) for item in found] == [
        ("patsient", ("patsiyent",)),
        ("Patsientchi", ("Patsiyentchi",)),
    ]
    # A term is protected; so, with protect=True, is a token.
    assert suggestions("patsient", protect=Protect(terms=("patsient",))) == {}
    assert suggestions("https://x.uz/patsient", protect=False) == {"patsient": ("patsiyent",)}


def test_a_word_with_a_letter_uzbek_does_not_have_is_not_checked():
    # The sign conversion keeps a word by (rules.foreign_word): c, w, and any
    # other Latin letter that Uzbek does not have.
    words = WordList(["pátsiyent", "patsiyent"])
    assert suggestions("pátsient Nókis patsient", words) == {"patsient": ("patsiyent",)}


def test_the_parts_of_a_hyphenated_word():
    found = suggest_spelling("patsient-taqib", WORDS)
    assert [(item.start, item.end, item.suggestions) for item in found] == [(0, 8, ("patsiyent",)), (9, 14, ("taʼqib",))]


def test_two_suggestions_and_two_fixes():
    words = WordList(["bayes", "baets", "taʼsiyer"])
    assert suggestions("baes", words) == {"baes": ("baets", "bayes")}
    assert suggest_spelling("baes", words)[0].rules == ("ts", "ye")
    # Two fixes in one word: tutuq and ye.
    assert suggest_spelling("tasier", words) == [Suggestion(0, 6, "tasier", ("taʼsiyer",), ("tutuq", "ye"))]


def test_suggestions_are_frozen_and_the_same_every_time():
    text = "Patsientga taqib, azolar va baes; PATSIENT"
    words = WORDS | WordList(["bayes", "baets"])
    first = suggest_spelling(text, words)
    assert first == suggest_spelling(text, words)
    assert [item.start for item in first] == sorted(item.start for item in first)
    assert dataclasses.is_dataclass(first[0])
    with pytest.raises(dataclasses.FrozenInstanceError):
        first[0].word = "x"


# --- apply_spelling ---------------------------------------------------------------------


def test_apply_spelling():
    text = "Patsientga taqib, azolar va baes; PATSIENT. Kitob."
    words = WORDS | WordList(["bayes", "baets"])
    fixed, changes = apply_spelling(text, words)
    assert fixed == "Patsiyentga taʼqib, aʼzolar va baes; PATSIYENT. Kitob."
    assert changes == [
        Change(0, 10, "Patsientga", "Patsiyentga", "ye"),
        Change(11, 16, "taqib", "taʼqib", "tutuq"),
        Change(18, 24, "azolar", "aʼzolar", "tutuq"),
        Change(34, 42, "PATSIENT", "PATSIYENT", "ye"),
    ]
    # Each change is at its place in the text as given.
    assert all(text[c.start:c.end] == c.old for c in changes)
    assert apply_spelling(text, words) == (fixed, changes)


def test_apply_spelling_leaves_protected_spans_and_foreign_words():
    text = "https://x.uz/patsient wpatsient patsient"
    assert apply_spelling(text, WORDS)[0] == "https://x.uz/patsient wpatsient patsiyent"
    assert apply_spelling("", WORDS) == ("", [])
    assert apply_spelling("tasier", WordList(["taʼsiyer"])) == (
        "taʼsiyer", [Change(0, 6, "tasier", "taʼsiyer", "tutuq+ye")]
    )


def test_the_module_and_the_package_export_the_same_names():
    import akademtranslit

    for name in spelling.__all__:
        assert getattr(akademtranslit, name) is getattr(spelling, name)
        assert name in akademtranslit.__all__
