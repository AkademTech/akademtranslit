"""The forms of a word: ``stems`` and ``is_form`` (0.12.0)."""

from __future__ import annotations

import re

import pytest

from akademtranslit import WordList, convert, is_form, normalize, stems
from akademtranslit import forms
from form_samples import DERIVED_FORMS, FORMS, OTHERS
from timing import linear

#: What a word is repeated of, for the time.
TAILS = ("la", "lashla", "li", "chi", "da", "dagi", "lar", "siz", "olma", "aver", "avermayver", "arkan", "gilar", "mishlar", "dirlar")


@pytest.mark.parametrize("form, stem", FORMS)
def test_a_form(form, stem):
    assert stems(form, {stem}) == [stem]
    assert stems(form, {stem}, derived=True) == [stem]
    assert is_form(form, stem)


@pytest.mark.parametrize("form, stem", DERIVED_FORMS)
def test_a_derived_word(form, stem):
    assert stems(form, {stem}) == []
    assert stems(form, {stem}, derived=True) == [stem]


@pytest.mark.parametrize("word, other", OTHERS)
def test_another_word(word, other):
    assert not is_form(word, other)
    assert not is_form(word, other, derived=True)


def test_a_misspelt_word_is_linked_with_derived_only():
    # The reason for two levels: xamkor (for hamkor) is xam + kor, and
    # senchi (for sen-chi) sen + chi.
    for word, stem in (("xamkor", "xam"), ("senchi", "sen")):
        assert stems(word, {stem}) == []
        assert stems(word, {stem}, derived=True) == [stem]


def test_the_word_itself_comes_first_and_the_longest_stem_next():
    words = {"ish", "ishchi", "ishchilar"}
    assert stems("ishchilar", words, derived=True) == ["ishchilar", "ishchi", "ish"]
    assert stems("ishchilar", words) == ["ishchilar", "ishchi"]
    assert stems("yozmoqda", {"yozmoq"}) == ["yozmoq"]  # as a noun and as a verb: once
    assert stems("oʻtkazdi", {"oʻtmoq", "oʻtkazmoq"}) == ["oʻtkazmoq", "oʻtmoq"]
    assert stems("yozdan", {"yoz", "yozmoq"}) == ["yoz"]
    assert stems("ishlar", {"ish", "ishlamoq"}) == ["ishlamoq", "ish"]


def test_all_three_orthographies():
    words = {"shahar", "oʻqimoq", "qishloq", "patsiyent", "sentabr"}
    for form, stem in [("shahrimizdan", "shahar"), ("oʻqituvchilar", "oʻqimoq"), ("qishlogʻida", "qishloq"),
                       ("patsiyentlarning", "patsiyent"), ("sentabrda", "sentabr")]:
        for target in ("cyrillic", "latin_2026"):
            for text in (form, form.upper(), form.capitalize()):
                assert stems(convert(text, "latin_1995", target), words) == [stem], (text, target)
    assert stems("SHAHRI", words) == stems("shahri", words) == ["shahar"]
    assert stems("o'qidi", words) == stems("o\u2018qidi", words) == ["oʻqimoq"]


def test_the_defective_verb_and_abbreviations_in_all_orthographies():
    """0.15.0."""
    words = {"emoq", "dnk", "bobo", "oaq"}
    for text in ("эдингиз", "ЭДИНГИЗ", "Edingiz", "экансиз", "эмасман", "эмиш", "эса"):
        assert stems(text, words) == ["emoq"], text
    for text in ("ДНКга", "ДНКка", "DNKga", "DNKka", "DNKgaça", "ДНКгача", "ОАҚга", "ОАҚқа", "OAQga"):
        assert len(stems(text, words)) == 1, text
    for text in ("днкга", "ДНКГА", "DNKGA", "Днкга"):
        assert stems(text, words) == [], text
    # Small letters in it, in each orthography and with each apostrophe.
    for text in ("МЖтКга", "MJtKga", "МЖтКка", "ЎРҚга", "OʻRQga", "O'RQga", "O\u2018RQga", "ÖRQga", "СЎҚга", "SO'Qga", "SÖQga"):
        assert len(stems(text, {"mjtk", "oʻrq", "soʻq"})) == 1, text
    # As a word of the list, and as a form of the verb.
    assert stems("emasligi", {"emas", "emoq"}, derived=True) == ["emas", "emoq"]
    assert stems("emish", {"emmoq", "emoq"}) == ["emmoq", "emoq"]
    assert stems("edi", {"ed", "e"}) == ["ed"] and stems("emoqda", {"emoq"}) == ["emoq"]


def test_a_particle_with_a_hyphen():
    assert stems("sen-chi", {"sen"}) == ["sen"]
    assert stems("oldi-yu", {"olmoq"}) == ["olmoq"]
    assert stems("kitobi-da", {"kitob"}) == ["kitob"]
    assert stems("ilmiy-tadqiqotlar", {"ilmiy-tadqiqot", "tadqiqot"}) == ["ilmiy-tadqiqot"]
    assert stems("-chi", {"chi"}) == stems("-", {"-a"}) == []


def test_what_words_may_be():
    for words in ({"kitob"}, frozenset({"kitob"}), {"kitob": 1}, ["kitob"], ("kitob",), WordList(["Kitob"])):
        assert stems("kitoblar", words) == ["kitob"]
    assert stems("kitoblar", set()) == []
    with pytest.raises(TypeError):
        stems("kitoblar")
    for words in ("kitob", None, 3, iter(["kitob"])):
        with pytest.raises(TypeError, match="words must be a collection"):
            stems("kitoblar", words)
    for call in (lambda: stems(3, {"a"}), lambda: is_form("a", None), lambda: is_form(None, "a")):
        with pytest.raises(TypeError, match="must be a str"):
            call()


def test_empty_and_odd_words():
    words = {"kitob", "", "a", "moq", "ʻ"}
    for word in ("", "ʻ", "lar", "ʼlar", " ", "-", "--", "1", "moq", "a"):
        assert isinstance(stems(word, words, derived=True), list)
    assert stems("", {"kitob"}) == []
    assert is_form("kitob", "kitob")


def test_the_search_key_does_not_change():
    assert normalize("kitoblar") != normalize("kitob")
    assert is_form("kitoblar", "kitob")


# --- the grammar -----------------------------------------------------------------


def test_the_grammar_is_whole():
    """Every state that a suffix leads to is a line of the grammar, every line
    is used, and the closed classes are keys of the lists."""
    starts = {"N", "U", "T", "I", "J", "O", "H", "Y", "X", "Z", "1", "2", "3", "V", "OV", "DE", "DY", "MY", "EM", "D", "P", "L", "PC", "KD", "WI"}
    starts |= {state for states in forms.CAUSATIVES.values() for state in states}
    for derived in (False, True):
        states = forms._states(derived)
        reached = {after for row in states.values() for _, _, after in row}
        assert reached <= set(states) and all(reached)
        assert set(states) - reached - starts == set()
        assert forms.ENDS - {"N2"} <= set(states)
        for row in states.values():
            for consonant, vowel, _ in row:
                assert consonant or vowel
                assert all(piece is None or re.fullmatch("G?[a-zʻ]+", piece) for piece in (consonant, vowel))
    assert "N2" not in forms._states(False)
    for words in (forms.PRONOUNS, forms.MY_PRONOUNS, forms.DROPPED, forms.Y_WORDS, forms.I_WORDS, forms.KEEPS, forms.CHANGES,
                  forms.GI_WORDS, forms.KI_WORDS, forms.QI_WORDS, forms.OQ_WORDS, forms.THAT_WORDS, forms.NUMERALS,
                  forms.COLLECTIVES.values(), forms.CAUSATIVES, forms.DE_YE):
        assert all(forms._key(word) == word for word in words)


@pytest.mark.parametrize("tail", TAILS)
def test_the_time_is_linear(tail):
    """A long word is not read; and a word that every suffix fits, with a list
    that has every beginning of it, takes no longer than its letters: 60 of
    them against 7 (0.13.0: until then, all of the words below ten seconds)."""

    def make(letters):
        word = ("ish" + tail * letters)[:letters]
        return word, {word[:n] for n in range(2, letters)} | {word[:n] + "moq" for n in range(2, letters)}

    def read(given):
        for _ in range(20):
            stems(*given, derived=True)

    assert 60 <= forms.MAX_WORD
    linear(make, read, 30)


def test_a_long_word_takes_linear_time():
    """It is not read: a form of itself only."""
    words = {"kitob", "ishmoq"}
    for one in ("lar", "a", "olma", "aver"):
        assert stems("kitob" + one * 100_000, words, derived=True) == []
        linear(lambda n: "kitob" + one * n, lambda word: stems(word, words, derived=True), 100_000)
