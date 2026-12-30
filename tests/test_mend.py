"""Text copied from a PDF, mended: ``mend`` and ``mend_detailed`` (0.18.0)."""

from __future__ import annotations

import gzip
import re
import sys
from pathlib import Path

import pytest

import mend_samples as samples
from akademtranslit import Mended, WordList, convert, mend, mend_detailed
from akademtranslit.hyphenation import syllables
from timing import linear

#: The module: ``akademtranslit.mend`` is the function, as with ``normalize``.
module = sys.modules["akademtranslit.mend"]

LEXUZ = Path(__file__).resolve().parent.parent / "evaluation" / "lexuz-2026-12" / "lexuz-core-2026-12-06.tsv.gz"
RIGHT = frozenset(samples.right_words())

#: The options that mend() may have.
OPTIONS = (
    {}, {"lines": True}, {"words": frozenset(samples.WORDS)}, {"lines": True, "words": frozenset(samples.WORDS)},
)


def frequent(least: int) -> list:
    """The words that lex.uz has ``least`` times or more, whole and with their marks."""
    out = {}
    for line in gzip.decompress(LEXUZ.read_bytes()).decode("utf-8").split("\n"):
        cells = line.split("\t")
        if len(cells) > 3 and cells[2] == "word":
            out[cells[1]] = out.get(cells[1], 0) + int(cells[3])
    return sorted(word for word, count in out.items() if count >= least)


# --- the sentences of evaluation/mend-2026-12 ----------------------------------------------------


@pytest.mark.parametrize("text, right, group", samples.damaged())
def test_a_damaged_sentence(text, right, group):
    options = {"satr": {"lines": True}, "ichki": {"words": RIGHT}}.get(group, {})
    assert mend(text, **options) == right
    assert mend(right, **options) == right
    if group == "ichki":  # only with words
        assert mend(text) == text


@pytest.mark.parametrize("text", samples.untouched())
def test_a_sentence_with_nothing_to_mend(text):
    for options in ({}, {"lines": True}, {"words": RIGHT}, {"lines": True, "words": RIGHT}):
        assert mend(text, **options) == text


# --- the rules ---------------------------------------------------------------------------------------


@pytest.mark.parametrize("text, right", samples.MARKS + samples.CHARACTERS)
def test_marks_and_characters(text, right):
    assert mend(text) == right


@pytest.mark.parametrize("text", samples.KEPT)
def test_what_stays(text):
    for options in OPTIONS:
        assert mend(text, **options) == text
        assert mend_detailed(text, **options) == []


@pytest.mark.parametrize("text, right", samples.at_lines())
def test_the_end_of_a_line(text, right):
    assert mend(text) == right


@pytest.mark.parametrize("text, right", samples.LINES)
def test_lines(text, right):
    assert mend(text, lines=True) == right


@pytest.mark.parametrize("text, right", samples.WITH_WORDS)
def test_words(text, right):
    assert mend(text, words=WordList(samples.WORDS)) == right


def test_the_pairs_with_a_hyphen():
    pairs = module.PAIRS.split()
    assert len(pairs) == len(set(pairs)) == 406
    for pair in pairs:
        broken = pair.replace("-", "-\n")
        assert mend(broken) == pair
        assert mend(convert(broken, "latin_1995", "cyrillic")) == convert(pair, "latin_1995", "cyrillic")
        assert not module._pair_by_rule(*pair.split("-")), pair  # what a rule finds is not listed


def _another(word, right, script):
    """``right`` in another script and divided where ``word`` is."""
    left, _ = word.split("\n")
    whole = convert(right, "latin_1995", script)
    if "-" in right:
        return whole.replace("-", "-\n", 1), whole
    head = convert(left[:-1], "latin_1995", script)
    while not whole.startswith(head):  # январь, but январнинг
        head = head[:-1]
    return f"{head}-\n{whole[len(head):]}", whole


@pytest.mark.parametrize("script", ("latin_1995", "cyrillic", "latin_2026"))
def test_pairs_and_divided_words_of_the_evaluation(script):
    assert len(samples.pairs()) == 348
    for text, right, _ in samples.pairs():
        broken, whole = _another(text, right, script)
        assert mend(broken) == whole
        assert mend(f"Bu {broken} edi.") == f"Bu {whole} edi."


def test_a_pair_takes_any_suffix():
    for text, right, group in samples.pairs():
        for suffix in ("ning", "dagi", "da") if group == "juft" else ():
            assert mend(text + suffix) == right + suffix


@pytest.mark.parametrize("text, known, right", samples.with_known())
def test_words_that_are_suffixes_too(text, known, right):
    for words in (known, known.__contains__, WordList(known)):
        assert mend(text, words=words) == right


def test_every_frequent_word_divided_at_its_syllables_is_put_together():
    wrong = []
    for word in frequent(300):
        pieces = syllables(word) or [word]
        for n in range(1, len(pieces)):
            left, right = "".join(pieces[:n]), "".join(pieces[n:])
            # One letter alone is not left at the end of a line.
            if min(len(re.sub("[ʻʼ]", "", part)) for part in (left, right)) > 1 and mend(f"{left}-\n{right}") != word:
                wrong.append(f"{left}-{right}")
    # sen-chi, boʻldi-da and the like are read as a verb and a particle, or as twice the same.
    assert len(wrong) < 12, wrong


def test_words_make_no_divided_word_worse():
    # A list that has every word, the suffixes that texts write alone, and not
    # the word itself.
    words = frequent(2000)
    known = {*frequent(300), *"si dan siz gan kin lar ning ni ga da i lik man di cha chi mi".split()}
    worse = []
    for word in words:
        pieces = syllables(word) or [word]
        for n in range(1, len(pieces)):
            text = f"{''.join(pieces[:n])}-\n{''.join(pieces[n:])}"
            if mend(text) == word and not mend(text, words=known) == mend(text, words=known - {word}) == word:
                worse.append(text)
    assert worse == []


def test_every_frequent_word_with_a_mark_apart():
    words = [word for word in frequent(100) if re.search("[ʻʼ](?=[a-z])", word)]
    assert len(words) > 1500
    apart = [re.sub("(?=[ʻʼ][a-z])", " ", word).replace("ʻ", "‘").replace("ʼ", "’") for word in words]
    wrong = [text for text, word in zip(apart, words) if mend(text) != word]
    assert len(wrong) < 6, wrong


# --- properties -----------------------------------------------------------------------------------------


def letters(text: str) -> str:
    """``text`` without marks, spaces, hyphens and what does not show; ``ö`` is ``oʻ``."""
    for glyph, plain in module.LIGATURES.items():
        text = text.replace(glyph, plain)
    text = text.translate({ord(a): b for a, b in zip("öÖğĞ", "oOgG")})
    return re.sub("[ʻʼ‘’'`´ʹ \u00a0\t\r\n\u00ad\u200b\ufeff\u2010-]", "", text)


@pytest.mark.parametrize("options", OPTIONS)
def test_random_texts(options):
    changed = 0
    for text in samples.random_texts(1500, seed=18):
        got = mend(text, **options)
        assert mend(got, **options) == got, text  # a mended text does not change again
        assert letters(got) == letters(text), text  # no letter is lost or made
        done, out = 0, []
        for change in mend_detailed(text, **options):
            assert done <= change.start <= change.end and change.old != change.new, text
            assert change.old == text[change.start:change.end] and change.kind in module.KINDS
            out += (text[done:change.start], change.new)
            done = change.end
        assert "".join([*out, text[done:]]) == got, text
        changed += got != text
    assert changed > 500


def test_a_text_of_whole_words_comes_back_byte_for_byte():
    # Without the words that end in a mark: before some word (obroʻ li) it is one of another word.
    words = [word for word in frequent(30) if word[-1] not in "ʻʼ"]
    for text in samples.whole_texts(words, 1500, seed=18):
        assert mend(text) == text


# --- the records --------------------------------------------------------------------------------------------


def test_the_records():
    text = "😀 o\ufb01s, to ‘g ‘ri masa-\nlani ota-\nona."
    assert mend_detailed(text) == [
        Mended(3, 4, "\ufb01", "fi", "character"),
        Mended(8, 11, "o ‘", "oʻ", "mark"),
        Mended(11, 14, "g ‘", "gʻ", "mark"),
        Mended(21, 23, "-\n", "", "hyphen"),
        Mended(31, 33, "-\n", "-", "hyphen"),
    ]
    assert [c.kind for c in mend_detailed("tad- qiqot", words={"tadqiqot"})] == ["inner-hyphen"]
    assert [c.kind for c in mend_detailed(samples.LINES[0][0], lines=True)] == ["line"]
    change = mend_detailed(text)[0]
    assert repr(change) == "Mended(start=3, end=4, old='\ufb01', new='fi', kind='character')"
    with pytest.raises(AttributeError):
        change.new = "x"
    assert hash(change) == hash(Mended(3, 4, "\ufb01", "fi", "character"))


def test_changes_of_two_steps_are_one():
    # U+200B between the space and the mark, and a mark in a word that is divided.
    assert mend_detailed("so \u200b‘z") == [Mended(1, 5, "o \u200b‘", "oʻ", "mark")]
    assert mend("bo ‘-\nlib") == "bo ‘-\nlib"  # a mark before a hyphen may close a quote
    assert mend("ma ’lu-\nmot") == "maʼlumot"


# --- words, and the errors ------------------------------------------------------------------------------------


def test_what_words_may_be():
    text = "tad- qiqot"
    for words in (
        WordList(["tadqiqot"]), {"tadqiqot"}, frozenset(["tadqiqot"]), ["tadqiqot"], ("tadqiqot",), {"tadqiqot": 1},
        lambda word: word == "tadqiqot", {"tadqiqot"}.__contains__,
    ):
        assert mend(text, words=words) == "tadqiqot"
        assert mend("Ma- lumot", words=words) == "Ma- lumot"
    for words in ("tadqiqot", b"tadqiqot", 3, object()):
        with pytest.raises(TypeError):
            mend(text, words=words)
    for given in (None, 3, b"kitob", ["kitob"]):
        with pytest.raises(TypeError):
            mend(given)
        with pytest.raises(TypeError):
            mend_detailed(given)
    with pytest.raises(TypeError):
        mend(text, True)


def test_words_are_asked_in_lowercase_with_the_marks_of_the_library():
    asked = []
    mend("ТАД- ҚИҚОТ o‘z- bek", words=lambda word: asked.append(word))
    assert {"тадқиқот", "tadqiqot", "oʻzbek"} <= set(asked)
    assert all(word == word.lower() and not re.search("[‘’'`]", word) for word in asked)


# --- the time ----------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("piece", [
    "o ‘", "o‘ ", "to ‘g ‘ri ", "ma ’lumot ", "‘a ", " ‘a", "a’ ", "‘", "a-\n", "ma-\nsa ", "-\n", "- ", "\u00ad", "\u00ad ", "\u00ad\n",
    "\n", "\n ", " \n", "\r", "o", "ъ ъ ", "ма ъ", "ma\n", "Bugun kun yaxshi boʻldi\nva ", "5-\n", "\ufb01", "o ‘-\n", "   ", "https://a.uz/o ‘",
])
def test_the_time_grows_with_the_length(piece):
    linear(lambda n: (piece * n)[:n], lambda text: mend(text, lines=True, words=lambda word: False), 8000)
