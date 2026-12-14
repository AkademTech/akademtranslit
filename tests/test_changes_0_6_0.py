"""Changes in 0.6.0: the tutuq belgisi sorts after the letters.

``sort_key`` in ``latin_1995`` and ``latin_2026`` gives the tutuq belgisi a
weight of its own, right after the last letter of the alphabet: ``11 + 28``,
after ``z`` in 2026 and after ``ch`` in 1995, where the laws on both alphabets
list it. That is ``ʼ`` and every apostrophe mark the library reads as it (in a
word, not after ``o`` or ``g``). Before, it was not counted: ``maʼno`` had the
key of ``mano`` and sorted before ``mazza``; now it sorts after ``mazza`` and
before ``me``. Letters outside the alphabet still sort after it.

Unchanged: ``cyrillic``; punctuation and quotes around a word; the turned
comma of ``oʻ`` and ``gʻ`` (a unit in ``latin_1995``, read as ``o`` and ``g``
in ``latin_2026``); the 1995 order ``z oʻ gʻ sh ch``; ``Isʼhoq`` before
``Ishonch``.

The conversion rules are those of 0.5.1 (``RULES_VERSION`` is unchanged).
``js/test/changes-0.6.0.test.js`` has the same tables for the JavaScript port.
"""

from __future__ import annotations

import functools
import random

import pytest

from akademtranslit import (
    APOSTROPHE_VARIANTS,
    CYRILLIC,
    LATIN_1995,
    LATIN_1995_ALPHABET,
    LATIN_2026,
    LATIN_2026_ALPHABET,
    TUTUQ,
    sort_key,
)


def primary(text, orthography):
    return sort_key(text, orthography)[0]


def assert_sorts(expected, orthography):
    key = functools.partial(sort_key, orthography=orthography)
    rng = random.Random(1184)
    for _ in range(6):
        shuffled = list(expected)
        rng.shuffle(shuffled)
        assert sorted(shuffled, key=key) == expected
    assert sorted(reversed(expected), key=key) == expected


# --- the weight --------------------------------------------------------------------------

# (orthography, alphabet): 11 + k for the k-th letter, the tutuq belgisi 11 + 28.
LATIN = [(LATIN_1995, LATIN_1995_ALPHABET), (LATIN_2026, LATIN_2026_ALPHABET)]


@pytest.mark.parametrize("orthography, alphabet", LATIN)
def test_the_tutuq_belgisi_weighs_one_more_than_the_last_letter(orthography, alphabet):
    last = primary(alphabet[-1], orthography)
    assert last == (11 + len(alphabet) - 1,)
    assert primary(TUTUQ, orthography) == (11 + len(alphabet),) == (39,)
    assert primary("maʼno", orthography)[2] == 39


# --- the order ---------------------------------------------------------------------------

# (orthography, words in order): each list was in another order before 0.6.0,
# or is there to show what stays.
ORDER = [
    (LATIN_2026, ["mano", "mazza", "maʼno", "me"]),  # 0.5.1: mano, maʼno, mazza, me
    (LATIN_1995, ["mano", "mazza", "machit", "maʼno", "me"]),  # after ch, the last 1995 unit
    (LATIN_2026, ["az", "aʼ", "aw"]),  # after z; w is not in the alphabet
    (LATIN_1995, ["az", "ach", "aʼ", "aw"]),
    (LATIN_1995, ["Isʼhoq", "Ishonch"]),  # s + ʼ + h before sh, as before
    (LATIN_1995, ["zarar", "oʻrik", "gʻoz", "shamol", "choy"]),  # as before
    (LATIN_2026, ["sabr", "şahar", "çaqmoq", "tabiat"]),  # as before
]


@pytest.mark.parametrize("orthography, expected", ORDER)
def test_the_tutuq_belgisi_sorts_after_the_last_letter(orthography, expected):
    assert_sorts(expected, orthography)


def test_the_examples():
    assert sort_key("maʼno", LATIN_2026) > sort_key("mazza", LATIN_2026)
    assert sort_key("maʼno", LATIN_2026) < sort_key("me", LATIN_2026)
    assert sort_key("Isʼhoq", LATIN_1995) < sort_key("Ishonch", LATIN_1995)


# --- every mark the library reads as the tutuq belgisi ------------------------------------


@pytest.mark.parametrize("orthography", [LATIN_1995, LATIN_2026])
@pytest.mark.parametrize("mark", APOSTROPHE_VARIANTS)
def test_every_form_of_the_mark_in_a_word_weighs_the_same(mark, orthography):
    assert primary(f"ma{mark}no", orthography) == primary("maʼno", orthography)
    assert primary(f"MA{mark}NO", orthography) == primary("maʼno", orthography)


# --- what stays as it was ----------------------------------------------------------------


def test_cyrillic_does_not_count_the_mark():
    assert primary("maʼno", CYRILLIC) == primary("mano", CYRILLIC)
    assert primary("маъно", CYRILLIC) != primary("мано", CYRILLIC)  # ъ is a letter, as before


@pytest.mark.parametrize("orthography", [LATIN_1995, LATIN_2026])
@pytest.mark.parametrize("text", ["'taʼqib'", "‘taʼqib’", "«taʼqib»", "(taʼqib)"])
def test_quotes_and_punctuation_around_a_word_are_not_counted(text, orthography):
    # Not after o or g: a closing quote there reads as the turned comma of oʻ, gʻ.
    assert primary(text, orthography) == primary("taʼqib", orthography)


@pytest.mark.parametrize("mark", APOSTROPHE_VARIANTS)
def test_a_mark_after_o_or_g_is_the_turned_comma(mark):
    # In latin_1995 part of oʻ and gʻ; in latin_2026 not counted (oʻ reads as o).
    assert primary(f"go{mark}zal", LATIN_1995) == primary("goʻzal", LATIN_1995)
    assert primary(f"go{mark}zal", LATIN_2026) == primary("gozal", LATIN_2026)
    assert primary(f"bog{mark}", LATIN_2026) == primary("bog", LATIN_2026)
