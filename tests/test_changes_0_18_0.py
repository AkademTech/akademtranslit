"""Changes in 0.18.0, in the conversion of words and in their forms.

A. Terms in ``-oz`` and ``-oza`` written with ``s``: ``glukosa`` глюкоза,
   ``stenos`` стеноз, ``sellulosa`` целлюлоза; ``dosa``, ``basa``, ``fasa``.
   By their stems, from Latin to Cyrillic only: ``asos``, ``kosmos``,
   ``fasad`` and ``trombosit`` are as they were.
B. ``stems``, ``is_form``: ``-ki`` after an imperative, ``aytingki``,
   ``bilingizki``.

``mend`` is in ``tests/test_mend.py`` and ``tests/test_document_mend.py``, the
words of formulas in ``tests/test_formulas.py``. ``js/test/changes-0.18.0.test.js``
has the same tables for the JavaScript port.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from akademtranslit import CYRILLIC, LATIN_1995, LATIN_2026, convert, fold_cyrillic, is_form, normalize, stems, to_cyrillic

REPO = Path(__file__).resolve().parent.parent


def _capital(word: str) -> str:
    return word[:1].upper() + word[1:]


def _rows() -> list:
    path = REPO / "evaluation" / "misspellings-2026-12" / "oz.tsv"
    if not path.is_file():
        pytest.skip("evaluation/misspellings-2026-12 is not here")
    lines = path.read_bytes().decode("utf-8").splitlines()
    return [tuple(line.split("\t")) for line in lines if not line.startswith("#")][1:]


# --- A: s for z ----------------------------------------------------------------------------------


@pytest.mark.parametrize("case", [str, _capital, str.upper])
def test_every_word_of_the_file(case):
    rows = _rows()
    assert len(rows) == 97 and {row[2] for row in rows} == {"misspelt", "as-before"}
    assert [row for row in rows if to_cyrillic(case(row[0])) != case(row[1])] == []


def test_the_file_and_the_other_alphabets():
    for latin, cyrillic, _ in _rows():
        in_2026 = convert(latin, LATIN_1995, LATIN_2026)
        assert convert(in_2026, LATIN_2026, CYRILLIC) == cyrillic
        # The 2026 Latin and the search keys of a misspelt word are as they were: letter by letter.
        assert in_2026 == convert(latin, LATIN_1995, LATIN_2026, lexicon=False)
    assert convert("глюкоза, стеноз, туберкулёз, доза", CYRILLIC, LATIN_1995) == "glyukoza, stenoz, tuberkulyoz, doza"
    assert convert("глюкоса, стенос, доса", CYRILLIC, LATIN_1995) == "glyukosa, stenos, dosa"
    for wrong, right in (("stenos", "stenoz"), ("стенос", "стеноз")):
        assert normalize(wrong) != normalize(right) and fold_cyrillic(wrong) != fold_cyrillic(right)


SUFFIXES = [
    ("", ""), ("lar", "лар"), ("i", "и"), ("ni", "ни"), ("ning", "нинг"), ("larimizdan", "ларимиздан"), ("da", "да"), ("dagi", "даги"),
    ("ga", "га"), ("li", "ли"), ("siz", "сиз"), ("mi", "ми"), ("ku", "ку"),
]


def test_the_same_cyrillic_for_both_spellings():
    """With every suffix a misspelt term is written as the right one."""
    done = 0
    for wrong, cyrillic, kind in _rows():
        if kind != "misspelt" or wrong == "glukosamin":
            continue
        for suffix, written in SUFFIXES:
            if suffix == "i" and wrong.endswith("a"):
                suffix, written = "si", "си"
            assert to_cyrillic(wrong + suffix) == cyrillic + written, wrong + suffix
        done += 1
    assert done == 55


@pytest.mark.parametrize("latin,cyrillic", [
    # They begin as a stem that takes suffixes only.
    ("fasadda, fasadning, fasadlar", "фасадда, фасаднинг, фасадлар"), ("psixosotsial, nefrostoma", "психосоциал, нефростома"),
    ("artroskopik, fibroskopiya", "артроскопик, фиброскопия"), ("nekrosperm, mikosfera", "некросперм, микосфера"),
    ("trombositoz, trombositlarning", "тромбоцитоз, тромбоцитларнинг"), ("basalt, basavur", "басалт, басавур"),
    # Uzbek words with an s of their own, and forms of verbs.
    ("asosi, asoslar, asosiy", "асоси, асослар, асосий"), ("bosa, basharti, bas", "боса, башарти, бас"),
    ("qiyosi, libosi, qasosi", "қиёси, либоси, қасоси"), ("hosa, kosasi, rosa", "ҳоса, косаси, роса"),
])
def test_words_with_an_s_of_their_own(latin, cyrillic):
    assert to_cyrillic(latin) == cyrillic
    assert to_cyrillic(latin.upper()) == cyrillic.upper()


# --- B: -ki after an imperative --------------------------------------------------------------------


@pytest.mark.parametrize("form,verb", [
    ("aytingki", "aytmoq"), ("aytingizki", "aytmoq"), ("bilingki", "bilmoq"), ("bilingizki", "bilmoq"), ("koʻringki", "koʻrmoq"),
    ("koʻringizki", "koʻrmoq"), ("oʻylangki", "oʻylamoq"), ("bilinglarki", "bilmoq"), ("aytmangizki", "aytmoq"),
])
def test_the_imperative_and_ki(form, verb):
    assert is_form(form, verb)
    assert stems(form, {verb, "ayt", "bil", "kitob"}) == [verb]
    # In every alphabet, as the other forms are.
    for target in (LATIN_2026, CYRILLIC):
        assert is_form(convert(form, LATIN_1995, target), convert(verb, LATIN_1995, target))


def test_ki_follows_the_imperative_only():
    assert not is_form("kitobingki", "kitob") and not is_form("kitobingizki", "kitob")
    assert not is_form("aytingkilar", "aytmoq") and not is_form("aytingkida", "aytmoq")
    assert is_form("kitobing", "kitob") and is_form("ayting", "aytmoq")
