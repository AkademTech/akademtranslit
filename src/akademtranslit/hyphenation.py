"""Syllables, and the places where a word may be divided at the end of a line (0.13.0).

:func:`syllables` divides one word and :func:`hyphenate` puts soft hyphens
into the words of a text, both in all three orthographies:

    >>> syllables("maktab"), syllables("ўқитувчи"), syllables("şahar")
    (['mak', 'tab'], ['ў', 'қи', 'тув', 'чи'], ['şa', 'har'])
    >>> hyphenate("Maktabimiz yangi", "-")
    'Mak-ta-bi-miz yangi'

A syllable has one vowel. Between two vowels the letters go by the rules of
the 1995 spelling (resolution No. 339, rules 75, 77 and 78): one consonant
opens the next syllable (``ki-tob``), two are parted (``mak-tab``), and the
tutuq belgisi stays with what comes before it (``sanʼ-at``, ``maʼ-no``).

A suffix that begins with ``l`` or ``r`` opens a syllable after any consonant
(0.15.0): ``ki-tob-lar``, ``doʻst-lik``, ``so-vuq-roq``.

**Where the letters do not tell, there is no answer.** A stop or a fricative
with ``r`` or ``l`` after it, and no suffix there (:data:`SUFFIX_STARTS`), may
be parted or not (``tak-rim``, but ``dia-gramma``); ``ng`` is one sound
(``si-ngil``) or two (``men-ga``); three consonants are parted after the second
in an Uzbek word and after the first in many others (``ilm-dan``,
``silin-drik``). :func:`syllables` then gives ``None``: a word is divided whole
or not at all. :func:`hyphenate` needs single places only, so it marks those
that are certain and leaves out the rest: in ``taklifda`` only ``-da`` is
parted, and ``ilmdan`` is ``ilm-dan``, since no syllable begins with ``md``.

The rules read the word in ``latin_1995``, so a word is divided at the same
places in each orthography. In Cyrillic one letter may hold two sounds: ``ё``
opens a syllable with its ``y`` (``дар-ё``, as ``dar-yo``), ``ъ`` and ``ь``
stay with what comes before them, and where the division would fall inside a
letter (``милиция``, ``mi-lit-si-ya``) there is no answer either.
"""

from __future__ import annotations

import re
import unicodedata

from .protect import _settings, _spans
from .rules import (
    CYRILLIC_WORD,
    LATIN_2026_WORD,
    O_FORM_WORD,
    SH_CH_WORD,
    _words,
    canonicalize_marks,
    cyrillic_letters_to_latin_1995,
    latin_2026_canonical_word,
    word_class,
)
from .tables import CYRILLIC_ALPHABET, LATIN_1995_ALPHABET, LATIN_2026_ALPHABET, REFORM_PAIRS, TUTUQ

__all__ = ["hyphenate", "syllables"]

SOFT_HYPHEN = "\u00ad"

_VOWELS = frozenset(("a", "e", "i", "o", "u", "oʻ"))
_LETTERS_1995 = frozenset(LATIN_1995_ALPHABET) | {TUTUQ}
_LETTERS_2026 = frozenset(LATIN_2026_ALPHABET) | {TUTUQ}
_LETTERS_CYRILLIC = frozenset(CYRILLIC_ALPHABET)
_TO_1995 = {new: old for old, new in REFORM_PAIRS}

#: The consonants that may stand before r or l at the beginning of a syllable.
STOPS = frozenset(("b", "p", "d", "t", "g", "k", "f", "v", "gʻ", "q", "x", "s", "z", "sh", "ch"))

#: How the suffixes ``-lar``, ``-li``, ``-lik`` (``-liq``), ``-lash``,
#: ``-lab``, ``-lan``, ``-la``, ``-lim`` and ``-roq`` go on, in
#: ``latin_1995``; a dot is the end of the word. After a consonant such a
#: suffix opens a syllable (``ki-tob-lar``, ``so-vuq-roq``; 0.15.0). ``-la`` is
#: here with what follows it in a verb, since ``la`` alone ends ``tesla`` too,
#: and ``-lik`` without ``-lika``, which ends ``respublika``.
SUFFIX_STARTS = (
    "lar", "lash", "lab.", "labk",
    "lan.", "lana", "landi", "langa", "langʻ", "lani", "lanm", "lansa", "lansi", "lantir", "lanu",
    "lagan", "lagich", "lagu", "lam.", "lama", "lamch", "lamd", "lamg", "lami", "laml", "lamn", "lamo", "lams",
    "lasa", "lasin", "latad", "latay", "latg", "latib", "latil", "latish", "latm", "latuv",
    "laya", "laydi", "laym", "layo", "layv",
    "li.", "licha", "lida.", "lidag", "lidan.", "liga.", "ligi", "ligʻ",
    "lik.", "likch", "likd", "likk", "likl", "likn", "liks", "lilar", "liligi", "lilik",
    "lim.", "limd", "limg", "limi", "liml", "limn", "limsh", "lini.", "lining.", "liq", "liroq", "lisi",
    "roq.", "roqb", "roqch", "roqd", "roql", "roqn", "roqq", "roqs", "roqsh",
)

#: Where one of :data:`SUFFIX_STARTS` is not a suffix but a part of a
#: loanword, as ``(what comes before it, how it begins)``: ``reklama``,
#: ``deklaratsiya``, ``sikli``, ``ansambli``, ``publitsistik``.
NOT_SUFFIXES = (
    ("ag", "landi"), ("akk", "lam"), (".ap", "lana"), (".bub", "li"), ("dek", "lam"), ("dek", "lar"), ("df", "lam"),
    ("dip", "lam"), ("drav", "li"), (".dub", "li."), (".keg", "li"), ("komp", "lana"), ("ktak", "li"), ("p", "lan."),
    ("p", "lani."), ("pab", "li"), ("prok", "lam"), ("pub", "li"), ("rek", "lam"), (".rub", "li"), ("samb", "li"),
    ("sik", "li"),
)

# What may not stand beside a word that hyphenate divides: a letter, a digit
# or _ (a word with a number, the suffix of a protected token), an invisible
# character (a word that has its soft hyphens) and a combining mark; before
# it, the sign of a name or a tag.
_WORD_CHAR_RE = re.compile(r"\w")
_INVISIBLE = frozenset("\u00ad\u200b\u200c\u200d\u2060\ufeff")
_NAME_SIGNS = frozenset("@#")


def _sounds(word: str, kind: str):
    """What each character of ``word`` begins, as letters of ``latin_1995``: a
    list of tuples, one for each character, or ``None`` if ``word`` has a
    character that is not a letter of its orthography, ``kind`` (a class of
    :func:`~akademtranslit.rules.word_class`).

    ``oʻ`` is ``("oʻ",)`` and ``()``, ``ё`` is ``("y", "o")``, ``ь`` is ``()``.
    """
    lower = word.lower()
    if len(lower) != len(word):
        return None
    if kind == CYRILLIC_WORD:
        if not _LETTERS_CYRILLIC.issuperset(lower):
            return None
        out = [_units(piece, True) for piece in cyrillic_letters_to_latin_1995(lower)]
        for i, ch in enumerate(lower):
            if ch == "ь" and out[i]:  # бульон, bulyon: the y opens the next syllable, буль-он
                out[i + 1] = out[i] + out[i + 1]
                out[i] = ()
        return out
    lower = canonicalize_marks(lower)
    old = kind not in (LATIN_2026_WORD, O_FORM_WORD)
    if not old:
        lower = latin_2026_canonical_word(lower)
    out = []
    for unit in _units(lower, old):
        if unit not in (_LETTERS_1995 if old or len(unit) > 1 else _LETTERS_2026):
            return None
        out.append((_TO_1995.get(unit, unit),))
        out.extend(((),) * (len(unit) - 1))
    return out


def _units(word: str, old: bool) -> tuple:
    """The letters of ``word``, lowercase with the marks of the library:
    ``oʻ`` and ``gʻ`` are one letter, and with ``old`` ``sh`` and ``ch``."""
    out, i = [], 0
    while i < len(word):
        two = word[i:i + 2]
        size = 2 if two in ("oʻ", "gʻ") or old and two in ("sh", "ch") else 1
        out.append(word[i:i + size])
        i += size
    return tuple(out)


def may_open(first: str, second: str) -> bool:
    """A syllable may begin with these two consonants, letters of
    ``latin_1995``: in a word of any origin (``gramma``, ``sport``,
    ``kvartira``, ``psixika``, ``byudjet``), so before them the place of a
    division is not certain. ``ng`` may be one sound."""
    if second in ("r", "l"):
        return first in STOPS
    if second in ("y", "v") or first == "n" and second == "g":
        return True
    if first in ("s", "sh", "z"):
        return second not in ("b", "d", "g", "gʻ", "j", "s", "z", "sh")
    if first in ("p", "t", "k", "b", "d", "g") and second in ("s", "z", "j"):
        return True
    return first + second in ("pt", "ft", "pn", "gn", "kn")


def opens_suffix(letters: str, at: int) -> bool:
    """The ``l`` or ``r`` at ``at`` begins a suffix: one of
    :data:`SUFFIX_STARTS`, and none of :data:`NOT_SUFFIXES`. ``letters`` is a
    word in ``latin_1995``, with a dot before and after it."""
    if not letters.startswith(SUFFIX_STARTS, at):
        return False
    return not any(letters.startswith(after, at) and letters.endswith(before, 0, at) for before, after in NOT_SUFFIXES)


def _cut(middle: list, vowel: str, certain: bool, suffix: bool):
    """Where the letters between two vowels are parted: how many of ``middle``
    stay with the first, or ``None`` if the letters do not tell. ``vowel`` is
    the second vowel; with ``suffix`` the last of ``middle`` begins a suffix
    (:func:`opens_suffix`), and the place before it is certain.

    With ``certain``, as :func:`hyphenate` asks: of three consonants or more
    the last one opens the syllable if it cannot do so with the one before it
    (``ilm-dan``, ``doʻst-ga``), and a consonant and ``yu`` are not parted
    (``de-byut``, ``rezyume``).
    """
    size = len(middle)
    if suffix:
        return size - 1
    if TUTUQ in middle:
        cut = middle.index(TUTUQ) + 1
        if size - cut < 2:
            return cut
    elif size < 2:
        return 0
    elif size == 2:
        first, second = middle
        if first in STOPS and second in ("r", "l") or first == "n" and second == "g":
            return None
        return None if certain and second == "y" and vowel == "u" else 1
    if not certain or may_open(middle[-2], middle[-1]):
        return None
    return size - 1


def cuts(word: str, kind: str, certain: bool):
    """The places in ``word`` between its syllables, as offsets, one for each
    pair of vowels, ``None`` where there is no answer; and what
    :func:`_sounds` says. ``(None, None)`` if it cannot be read."""
    sounds = _sounds(word, kind)
    if sounds is None:
        return None, None
    # Each sound, with its character and whether it is the first of it.
    flat = [(sound, at, not n) for at, some in enumerate(sounds) for n, sound in enumerate(some)]
    vowels = [i for i, (sound, _, _) in enumerate(flat) if sound in _VOWELS]
    letters = f".{''.join([sound for sound, _, _ in flat])}."
    starts = [1]  # of each sound in letters
    for sound, _, _ in flat:
        starts.append(starts[-1] + len(sound))
    out = []
    for a, b in zip(vowels, vowels[1:]):
        suffix = b - a > 2 and flat[b - 1][0] in ("l", "r") and opens_suffix(letters, starts[b - 1])
        cut = _cut([sound for sound, _, _ in flat[a + 1:b]], flat[b][0], certain, suffix)
        if cut is not None:
            _, at, first = flat[a + 1 + cut]
            cut = at if first else None  # inside a letter: ц
        out.append(cut)
    return out, sounds


def syllables(word: str):
    """The syllables of ``word``, a list whose items joined are ``word``, or
    ``None`` where the rules give no one answer (0.13.0).

    >>> syllables("kitob"), syllables("Oʻzbekiston"), syllables("sanʼat")
    (['ki', 'tob'], ['Oʻz', 'be', 'kis', 'ton'], ['sanʼ', 'at'])
    >>> syllables("дарё"), syllables("объект"), syllables("mühim")
    (['дар', 'ё'], ['объ', 'ект'], None)

    A suffix with ``l`` or ``r`` is parted from the consonant before it
    (0.15.0; ``None`` before):

    >>> syllables("kitoblar"), syllables("doʻstlik"), syllables("совуқроқ")
    (['ki', 'tob', 'lar'], ['doʻst', 'lik'], ['со', 'вуқ', 'роқ'])

    There is no answer, and no guess, for a stop or a fricative before another
    ``r`` or ``l``, for ``ng`` and for three consonants between two vowels; for a
    word of one vowel or none, which has nothing to divide; and for what is
    not one word in one of the three orthographies: with a letter Uzbek does
    not have (``c``, ``w``, ``щ``, ``ы``), of both alphabets, with a digit, a
    space or a hyphen.

    >>> [syllables(word) for word in ("taklif", "singil", "ilmdan", "non", "ota-ona")]
    [None, None, None, None, None]

    A word may be in any of the three; one with ``sh`` or ``ch`` and no letter
    that shows the orthography is read in ``latin_1995``, where they are one
    letter each. The word is composed (NFC) first.
    """
    if not isinstance(word, str):
        raise TypeError(f"word must be a str, not {type(word).__name__}")
    word = unicodedata.normalize("NFC", word)
    places, _ = cuts(word, word_class(word), False)
    if not places or None in places:
        return None
    return [word[a:b] for a, b in zip([0] + places, places + [len(word)])]


def marked(word: str, kind: str) -> list:
    """The places where :func:`hyphenate` puts its mark in ``word``, an
    orthography of class ``kind``: the certain ones that leave two letters or
    more on either side. The tutuq belgisi, ``ъ`` and ``ь`` do not count."""
    places, sounds = cuts(word, kind, True)
    if not places:
        return []
    cyrillic = kind == CYRILLIC_WORD
    letters = [at for at, some in enumerate(sounds) if (word[at] not in "ъьЪЬ" if cyrillic else some and some != (TUTUQ,))]
    if len(letters) < 4:
        return []
    return [at for at in places if at is not None and letters[1] < at <= letters[-2]]


def hyphenate(text: str, mark: str = SOFT_HYPHEN, *, protect=True) -> str:
    """``text`` with ``mark`` at the places where its words may be divided at
    the end of a line: by default a soft hyphen (U+00AD), which shows only
    where a line ends (0.13.0).

    >>> hyphenate("Kutubxonamizda yangi daftarlar bor.", "-")
    'Ku-tub-xo-na-miz-da yangi daf-tar-lar bor.'
    >>> hyphenate("Кутубхонамизда янги дафтарлар бор.", "-")
    'Ку-туб-хо-на-миз-да янги даф-тар-лар бор.'

    Only places that are certain are marked (see the module), and none that
    would leave one letter alone: ``aka`` and ``oila`` are not divided after
    their first letter, nor ``mudofaa`` before its last.

    What is not marked: the protected spans of
    :func:`~akademtranslit.convert` (URLs, e-mail addresses, file names,
    ``SpO2``; ``protect`` is as there); a word in capitals or with a capital
    inside (an abbreviation: ``AQSH``, ``ToshDU``, ``BMTga``); a word with a
    digit or ``_`` beside it, or after ``@`` or ``#``; a word with a letter
    that Uzbek does not have; and one that has a soft hyphen already, so no
    word is divided twice. The parts of a word with a hyphen are read as
    words, and the hyphen stays.

    In a text of ``latin_2026``, a word with ``sh`` or ``ch`` and no letter
    that shows the orthography is not marked: there they are two letters
    (``mus-haf``), and in ``latin_1995`` one.

    The text between protected spans is composed (NFC), as by ``convert``;
    nothing else changes, and without the marks it is the text again. Convert
    first and hyphenate after: ``convert`` keeps a soft hyphen, but reads what
    is on each side of it as a word.
    """
    if not isinstance(text, str):
        raise TypeError(f"text must be a str, not {type(text).__name__}")
    if not isinstance(mark, str):
        raise TypeError(f"mark must be a str, not {type(mark).__name__}")
    settings = _settings(protect)
    if not text:
        return text
    pieces = []
    for a, b, kind in _spans(text, settings):
        piece = text[a:b] if kind is not None else unicodedata.normalize("NFC", text[a:b])
        pieces.append((piece, [] if kind is not None else [
            (word.start(), word.end(), word_class(word.group())) for word in _words(piece, closing=True)
        ]))
    new = any(kind == LATIN_2026_WORD for _, words in pieces for _, _, kind in words)
    out = []
    for i, (piece, words) in enumerate(pieces):
        done = 0
        for start, end, kind in words:
            word = piece[start:end]
            if new and kind == SH_CH_WORD or word[1:] != word[1:].lower():
                continue
            before = piece[start - 1] if start else pieces[i - 1][0][-1:] if i else ""
            after = piece[end] if end < len(piece) else pieces[i + 1][0][:1] if i + 1 < len(pieces) else ""
            if before in _NAME_SIGNS or _joins(before) or _joins(after):
                continue
            for at in marked(word, kind):
                out += (piece[done:start + at], mark)
                done = start + at
        out.append(piece[done:])
    return "".join(out)


def _joins(ch: str) -> bool:
    """``ch``, beside a word, makes it a part of something longer."""
    return bool(ch) and (ch in _INVISIBLE or _WORD_CHAR_RE.match(ch) is not None or unicodedata.combining(ch) != 0)
