"""Spelling suggestions (0.5.0): akademtranslit.spelling.

The list of words is a small one written for the tests; the library ships
none.
"""

from __future__ import annotations

import time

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
    # The caller opens the file; the library reads the lines it is given.
    path = tmp_path / "words.txt"
    path.write_text("# a comment\nkitob\n\nTaʼqib\r\nikki soʻz\n  \n#\n", encoding="utf-8")
    with open(path, encoding="utf-8") as f:
        words = WordList.from_file(f)
    assert list(words) == ["kitob", "taʼqib"] and words.skipped == 1
    # Any lines will do: a list, a generator, io.StringIO.
    import io

    assert list(WordList.from_file(["kitob\n", "# x\n", "Daftar"])) == ["daftar", "kitob"]
    assert list(WordList.from_file(line for line in ("kitob",))) == ["kitob"]
    assert list(WordList.from_file(io.StringIO("kitob\ntaʼqib\n"))) == ["kitob", "taʼqib"]


def test_word_list_from_a_file_takes_no_path(tmp_path):
    path = tmp_path / "words.txt"
    path.write_text("kitob\n", encoding="utf-8")
    for given in (path, str(path), b"words.txt"):
        with pytest.raises(TypeError, match="not a path"):
            WordList.from_file(given)
    # A file opened in binary mode gives bytes, not words.
    with open(path, "rb") as f, pytest.raises(TypeError):
        WordList.from_file(f)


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
    with pytest.raises(AttributeError):
        first[0].word = "x"
    with pytest.raises(AttributeError):
        del first[0].word


@pytest.mark.parametrize("record, fields", [
    (Suggestion(0, 8, "patsient", ("patsiyent",), ("ye",)), ("start", "end", "word", "suggestions", "rules")),
    (Change(0, 8, "patsient", "patsiyent", "ye"), ("start", "end", "old", "new", "rule")),
])
def test_suggestion_and_change_are_records(record, fields):
    """As a frozen dataclass: fields by position or by name, ==, hash, repr,
    pickle and copy; immutable; no __dict__."""
    import copy
    import pickle

    cls = type(record)
    values = tuple(getattr(record, name) for name in fields)
    assert cls(**dict(zip(fields, values))) == record == cls(*values)
    assert record != cls(*values[:-1], "other") and record != values
    assert hash(record) == hash(cls(*values)) and len({record, cls(*values)}) == 1
    assert repr(record) == f"{cls.__name__}(" + ", ".join(f"{n}={v!r}" for n, v in zip(fields, values)) + ")"
    assert pickle.loads(pickle.dumps(record)) == record
    assert copy.copy(record) == record and copy.deepcopy(record) == record
    assert cls.__match_args__ == fields
    assert not hasattr(record, "__dict__")
    with pytest.raises(AttributeError):
        record.start = 1
    with pytest.raises(TypeError):
        cls(*values[:-1])
    assert Suggestion(0, 1, "a", ("b",), ("ye",)) != Change(0, 1, "a", "b", "ye")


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


def test_a_word_longer_than_any_of_the_list():
    """A suggestion needs a word of the list and its suffixes: a word longer
    than the longest and :data:`spelling.MAX_SUFFIXES` is not checked
    (0.12.0). The longest here is ``nitroglitserin``, 14 letters."""
    longest = 14 + spelling.MAX_SUFFIXES
    for times, checked in ((longest - 13) // 3, True), ((longest - 13) // 3 + 1, False):
        word = "nitrogliserin" + "siz" * times
        assert (len(word) <= longest) == checked
        assert suggestions(word) == ({word: ("nitroglitserin" + "siz" * times,)} if checked else {})
        assert apply_spelling(word, WORDS)[0] == ("nitroglitserin" + "siz" * times if checked else word)
    # The longest of two lists together, and an empty list.
    word = "patsient" + "siz" * 13
    assert suggestions(word, WordList(["patsiyent"])) == {word: ("patsiyent" + "siz" * 13,)}
    longer = "patsient" + "siz" * 15
    assert suggestions(longer, WordList(["patsiyent"])) == {}
    for words in (WordList(["patsiyent"]) | WordList(["a" * 20]), WordList(["a" * 20]).union(WordList(), WordList(["patsiyent"]))):
        assert suggestions(longer, words) == {longer: ("patsiyent" + "siz" * 15,)}
    assert suggest_spelling("patsient", WordList()) == [] == suggest_spelling("patsient", WordList() | WordList())
    # known() reads a word of any length.
    assert WORDS.known("kitob" + "siz" * 1000) and not WORDS.known("kitob" + "siz" * 1000 + "x")


def test_a_long_word_takes_linear_time():
    """A "word" of 100,000 letters took 20 s and 8 GB: each two of its fixes
    were tried."""
    for piece in ("a", "ae", "as", "nitrogliserin", "kitob", "chilik"):
        text = (piece * 100_000)[:100_000]
        start = time.perf_counter()
        assert suggest_spelling(text, WORDS) == []
        assert not WORDS.known(text)
        assert time.perf_counter() - start < 2, piece


def test_the_module_and_the_package_export_the_same_names():
    import akademtranslit

    for name in spelling.__all__:
        assert getattr(akademtranslit, name) is getattr(spelling, name)
        assert name in akademtranslit.__all__
