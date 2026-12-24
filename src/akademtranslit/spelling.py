"""Spelling suggestions for ``latin_1995`` text, from a list of words (0.5.0).

Three slips are common in Uzbek Latin text and the letters alone cannot tell
them: ``e`` for ``ye`` after a vowel (``patsient`` for ``patsiyent``), ``s``
for ``ts`` after a vowel (``nitrogliserin`` for ``nitroglitserin``), and the
tutuq belgisi left out between a vowel and a consonant (``taqib`` for
``taʼqib``). A list of correctly spelt words can: :func:`suggest_spelling`
finds the words of a text that the list does not have, and suggests the
spellings that one or two of those fixes make and that the list does have;
:func:`apply_spelling` makes the fixes where there is only one suggestion.

The list is a :class:`WordList`, of words or of the lines of a file the
caller has opened: the library opens no file. It does not ship a list.

    >>> words = WordList(["patsiyent", "taʼqib", "kitob"])
    >>> suggest_spelling("Patsientga taqib kitoblar", words)  # doctest: +NORMALIZE_WHITESPACE
    [Suggestion(start=0, end=10, word='Patsientga', suggestions=('Patsiyentga',), rules=('ye',)),
     Suggestion(start=11, end=16, word='taqib', suggestions=('taʼqib',), rules=('tutuq',))]
    >>> apply_spelling("Patsientga taqib kitoblar", words)[0]
    'Patsiyentga taʼqib kitoblar'

Python only: the JavaScript port has no spelling functions.
"""

from __future__ import annotations

import unicodedata

from .protect import _settings, _spans
from .rules import (
    LATIN_1995_WORD,
    PLAIN_WORD,
    SH_CH_WORD,
    STEM_SUFFIXES,
    canonicalize_marks,
    foreign_word,
    word_class,
)
from .rules import _words as _word_matches
from .tables import TURNED_COMMA, TUTUQ

__all__ = ["Change", "Suggestion", "WordList", "apply_spelling", "suggest_spelling"]

#: The letters a head of a word must have for :meth:`WordList.known` (the marks
#: ``ʻ`` and ``ʼ`` not counted).
MIN_HEAD_LETTERS = 3

#: How many characters a word may have beyond the longest word of the list to
#: get a suggestion (0.12.0): room for its suffixes. The fixes are tried two
#: at a time, so the time grows with the third power of the length: a "word"
#: of 100,000 letters, a line of a broken file, took 20 s and 8 GB.
MAX_SUFFIXES = 40

_MARKS = frozenset((TURNED_COMMA, TUTUQ))
_VOWELS = frozenset("aeiou")
# The consonants before which the tutuq may be missing; y is not one here.
_CONSONANTS = frozenset("bdfghjklmnpqrstvxz")
# The orthographies of a word that suggest_spelling checks: the 1995 Latin.
_LATIN_1995_CLASSES = frozenset((LATIN_1995_WORD, SH_CH_WORD, PLAIN_WORD))

#: The names of the fixes, as :class:`Suggestion` and :class:`Change` give them.
YE, TS, TUTUQ_RULE = "ye", "ts", "tutuq"


def _letters(word: str) -> int:
    return sum(ch not in _MARKS for ch in word)


def normalize_word(word: str) -> str:
    """``word`` as a :class:`WordList` holds it: in lowercase and NFC, with
    every apostrophe mark written as the library writes it -- ``ʻ`` after
    ``o`` and ``g``, ``ʼ`` anywhere else (``O'zbek`` -> ``oʻzbek``, ``a'zo`` ->
    ``aʼzo``)."""
    return canonicalize_marks(unicodedata.normalize("NFC", word.lower()))


class WordList:
    """A list of correctly spelt ``latin_1995`` words.

    ``WordList(words)`` takes any iterable of strings, and
    :meth:`from_file` the lines of a text file the caller has opened, one
    word a line. Each word is
    normalised (:func:`normalize_word`); one with a space in it is left out
    and counted in :attr:`skipped`. ``a | b`` and ``WordList.union(a, b,
    ...)`` give the words of both. ``len()`` is the number of words, and
    ``word in words`` asks for ``word`` normalised.

    >>> words = WordList(["Kitob", "aʼzo", "oddiy soʻz"])
    >>> len(words), words.skipped, "KITOB" in words, "a'zo" in words
    (2, 1, True, True)
    >>> words.known("kitoblarimiz"), words.known("kitobcha")
    (True, False)
    """

    __slots__ = ("_words", "_longest", "skipped")

    def __init__(self, words=()) -> None:
        if isinstance(words, str):
            raise TypeError("WordList takes an iterable of words, not one str")
        found = set()
        skipped = 0
        for word in words:
            if not isinstance(word, str):
                raise TypeError(f"a word must be a str, not {type(word).__name__}")
            word = normalize_word(word.strip())
            if not word:
                continue
            if any(ch.isspace() for ch in word):
                skipped += 1
                continue
            found.add(word)
        self._words = frozenset(found)
        self._longest = max(map(len, found), default=0)
        #: How many words were left out because they have a space in them.
        self.skipped = skipped

    @classmethod
    def from_file(cls, fp) -> "WordList":
        """The words of ``fp``, one a line: a text file the caller has
        opened, or any iterable of lines. Empty lines and lines that start
        with ``#`` are left out; the end of each line is stripped.

        The library opens no file (see PRIVACY.md): the caller opens it, as
        UTF-8::

            with open("sozlar.txt", encoding="utf-8") as f:
                words = WordList.from_file(f)

        >>> WordList.from_file(["# a list\\n", "kitob\\n", "\\n", "taʼqib\\n"])
        <WordList: 2 words>
        """
        if isinstance(fp, (str, bytes)) or hasattr(fp, "__fspath__"):
            raise TypeError(
                "from_file takes an open text file or an iterable of lines, not a path: "
                'with open(path, encoding="utf-8") as f: WordList.from_file(f)'
            )
        return cls(line for line in fp if line.strip() and not line.startswith("#"))

    def union(self, *others: "WordList") -> "WordList":
        """A list with the words of this one and ``others``; ``skipped`` is
        the sum of theirs."""
        out = WordList()
        out._words = self._words.union(*(other._words for other in others))
        out._longest = max(words._longest for words in (self, *others))
        out.skipped = self.skipped + sum(other.skipped for other in others)
        return out

    def __or__(self, other):
        if not isinstance(other, WordList):
            return NotImplemented
        return self.union(other)

    def __len__(self) -> int:
        return len(self._words)

    def __contains__(self, word) -> bool:
        return isinstance(word, str) and normalize_word(word) in self._words

    def __iter__(self):
        return iter(sorted(self._words))

    def __repr__(self) -> str:
        return f"<WordList: {len(self._words)} words>"

    def known(self, word: str) -> bool:
        """True if ``word`` is in the list, or begins with a word of the list
        of three letters or more that only Uzbek suffixes
        (:data:`~akademtranslit.rules.STEM_SUFFIXES`) follow: ``kitoblar``
        with ``kitob``."""
        return bool(self._heads(normalize_word(word)))

    def _heads(self, word: str) -> list:
        """The lengths of the heads of ``word``, normalised, that make it
        known: its own if the list has it, and each head of
        :data:`MIN_HEAD_LETTERS` letters or more in the list that only
        suffixes follow."""
        heads = [len(word)] if word in self._words else []
        # No head is longer than the longest word of the list.
        for cut in range(min(len(word) - 1, self._longest), 0, -1):
            if word[:cut] in self._words and _letters(word[:cut]) >= MIN_HEAD_LETTERS \
                    and STEM_SUFFIXES.fullmatch(word, cut):
                heads.append(cut)
        return heads


class _Record:
    """An immutable record of the fields named in ``__slots__``: equal, hashed,
    shown, pickled and copied by them, as a frozen dataclass is (the library
    does not import :mod:`dataclasses`; see PRIVACY.md)."""

    __slots__ = ()

    def __init__(self, *values) -> None:
        if len(values) != len(self.__slots__):
            raise TypeError(f"{type(self).__name__} takes {len(self.__slots__)} values, not {len(values)}")
        for name, value in zip(self.__slots__, values):
            object.__setattr__(self, name, value)

    def _values(self) -> tuple:
        return tuple(getattr(self, name) for name in self.__slots__)

    def __setattr__(self, name, value):
        raise AttributeError(f"{type(self).__name__} is immutable; cannot set {name!r}")

    def __delattr__(self, name):
        raise AttributeError(f"{type(self).__name__} is immutable; cannot delete {name!r}")

    def __eq__(self, other):
        if other.__class__ is self.__class__:
            return self._values() == other._values()
        return NotImplemented

    def __hash__(self) -> int:
        return hash(self._values())

    def __repr__(self) -> str:
        fields = ", ".join(f"{name}={value!r}" for name, value in zip(self.__slots__, self._values()))
        return f"{type(self).__name__}({fields})"

    def __reduce__(self):
        return (type(self), self._values())


class Suggestion(_Record):
    """A word of the text that the list does not have, and how it may be
    spelt. ``text[start:end]`` is ``word``; ``suggestions`` are the
    spellings, sorted and each once, in the case of ``word``; ``rules`` are
    the names of the fixes that make them (``"ye"``, ``"ts"``,
    ``"tutuq"``), sorted. Immutable, comparable and hashable."""

    __slots__ = ("start", "end", "word", "suggestions", "rules")
    __match_args__ = __slots__

    def __init__(self, start: int, end: int, word: str, suggestions: tuple, rules: tuple) -> None:
        super().__init__(start, end, word, suggestions, rules)


class Change(_Record):
    """A fix :func:`apply_spelling` made: ``text[start:end]`` of the text it
    was given was ``old`` and is now ``new``, by ``rule`` -- the name of the
    fix, or two names joined by ``+`` (``"tutuq+ye"``). Immutable,
    comparable and hashable."""

    __slots__ = ("start", "end", "old", "new", "rule")
    __match_args__ = __slots__

    def __init__(self, start: int, end: int, old: str, new: str, rule: str) -> None:
        super().__init__(start, end, old, new, rule)


def _fixes(word: str, tutuq: bool) -> list:
    """Every single fix that may apply to ``word``, normalised, as ``(index,
    rule)``: ``ye`` and ``ts`` replace the letter at ``index``, ``tutuq``
    puts the mark before it."""
    out = []
    for i in range(1, len(word)):
        before, ch = word[i - 1], word[i]
        if before not in _VOWELS:
            continue
        if ch == "e":
            out.append((i, YE))
        elif ch == "s" and word[i + 1:i + 2] != "h":
            out.append((i, TS))
        if tutuq and ch in _CONSONANTS and not any(mark in word[max(0, i - 2):i + 2] for mark in _MARKS):
            out.append((i, TUTUQ_RULE))
    return out


_REPLACEMENT = {YE: "ye", TS: "ts", TUTUQ_RULE: TUTUQ}


def _apply(word: str, fixes) -> tuple:
    """``word`` with ``fixes`` made, and where each one is in the result as
    ``(start, end)``."""
    out, spans, last, shift = [], [], 0, 0
    for i, rule in sorted(fixes):
        out.append(word[last:i])
        new = _REPLACEMENT[rule]
        start = i + shift
        spans.append((start, start + len(new)))
        out.append(new)
        # ye and ts take the place of one letter, the tutuq comes before it:
        # either way the word is one character longer.
        last = i if rule == TUTUQ_RULE else i + 1
        shift += 1
    out.append(word[last:])
    return "".join(out), spans


def _cased(source: str, word: str) -> str:
    """``word``, lowercase, in the case of ``source``: all capitals, an
    initial capital, or lowercase."""
    cased = [ch for ch in source if ch.lower() != ch.upper()]
    if len(cased) > 1 and all(ch.isupper() for ch in cased):
        return word.upper()
    if cased and source[:1].isupper():
        return word[:1].upper() + word[1:]
    return word


def _suggest_word(word: str, words: WordList, tutuq_min_length: int):
    """The spellings of one word of the text, lowercase and normalised, each
    with the names of the fixes that make it, as a dict; or ``None``."""
    fixes = _fixes(word, _letters(word) >= tutuq_min_length)
    # One fix, then two at different letters, in the order of _fixes.
    choices = [(fix,) for fix in fixes] + [
        (a, b) for n, a in enumerate(fixes) for b in fixes[n + 1:] if a[0] != b[0]
    ]
    found = {}
    for chosen in choices:
        new, spans = _apply(word, chosen)
        if new in found:
            continue
        heads = words._heads(new)
        # Each fix inside the head that makes it known, not in its suffixes:
        # statutsi is statut + si, so statusi is not it.
        if any(all(end <= head for _, end in spans) for head in heads):
            found[new] = tuple(sorted({rule for _, rule in chosen}))
    return found or None


def _words(text: str, protect):
    """``(start, end, word)`` for each word of ``text`` that suggest_spelling
    checks: outside the protected spans, in the 1995 Latin, without a digit
    beside it, and without a letter that Uzbek Latin does not have (c, w,
    ó...: rules.foreign_word)."""
    settings = _settings(protect)
    if not text:
        return
    for a, b, kind in _spans(text, settings):
        if kind is not None:
            continue
        for match in _word_matches(text, a, b, closing=True):
            start, end = match.start(), match.end()
            word = match.group()
            if text[start - 1:start].isdigit() or text[end:end + 1].isdigit():
                continue
            if word_class(word) not in _LATIN_1995_CLASSES:
                continue  # a Cyrillic letter, a letter of latin_2026
            if foreign_word(word) or all(ch in _MARKS or not ch.isalpha() for ch in normalize_word(word)):
                continue
            yield start, end, word


def suggest_spelling(text: str, words: WordList, *, protect=True, tutuq_min_length: int = 5) -> list:
    """The words of ``text`` that ``words`` does not know, with spellings it
    does know, as a list of :class:`Suggestion` in the order of the text.

    ``text`` is split as :func:`~akademtranslit.segments` splits it with
    ``protect`` (as for :func:`~akademtranslit.convert`): a protected span is
    not checked. Of the rest, each word -- each part of a hyphenated word on
    its own -- is checked if it is ``latin_1995``: not a word with a Cyrillic
    letter or a letter of ``latin_2026``, with no digit beside it, and with
    no letter that Uzbek Latin does not have -- ``c``, ``w``, ``ó``, ``ı``
    ...: a foreign word (:func:`~akademtranslit.rules.foreign_word`). A word that
    :meth:`WordList.known` knows has no suggestion, nor does one that is more
    than :data:`MAX_SUFFIXES` characters longer than the longest word of
    ``words`` (0.12.0).

    The other words get one fix or two of these:

    ``ye``
        ``e`` after a vowel (``a e i o u``) is ``ye``: ``patsient`` ->
        ``patsiyent``, ``reestri`` -> ``reyestri``;
    ``ts``
        ``s`` after a vowel, not the ``s`` of ``sh``, is ``ts``:
        ``nitrogliserin`` -> ``nitroglitserin``;
    ``tutuq``
        the tutuq belgisi ``ʼ`` between a vowel and a consonant (not ``y``),
        not beside ``oʻ``, ``gʻ`` or another mark: ``taqib`` -> ``taʼqib``.
        Only in a word of ``tutuq_min_length`` letters or more, suffixes
        included (``azolar`` -> ``aʼzolar``; ``azo``, three letters, only
        with ``tutuq_min_length=3``).

    A spelling is suggested when ``words`` knows it and every fix is inside
    the word of the list that it begins with, not in the suffixes after it:
    ``statusi`` is not ``statutsi`` (``statut`` + ``si``). Suggestions take
    the case of the word (``Patsient`` -> ``Patsiyent``, ``PATSIENT`` ->
    ``PATSIYENT``). The result depends only on the arguments.
    """
    if not isinstance(words, WordList):
        raise TypeError(f"words must be a WordList, not {type(words).__name__}")
    out = []
    cache: dict = {}
    limit = words._longest + MAX_SUFFIXES
    for start, end, word in _words(text, protect):
        lower = normalize_word(word)
        if len(lower) > limit:
            continue
        if lower not in cache:
            cache[lower] = None if words._heads(lower) else _suggest_word(lower, words, tutuq_min_length)
        found = cache[lower]
        if found is None:
            continue
        spellings = tuple(sorted({_cased(word, new) for new in found}))
        rules = tuple(sorted({rule for names in found.values() for rule in names}))
        out.append(Suggestion(start, end, word, spellings, rules))
    return out


def apply_spelling(text: str, words: WordList, *, protect=True, tutuq_min_length: int = 5) -> tuple:
    """``text`` with the suggestions of :func:`suggest_spelling` made where
    a word has only one, and the list of :class:`Change` made, in the order
    of the text; ``start`` and ``end`` are in ``text`` as given. A word with
    two suggestions or more is left as it is; so are protected spans and
    foreign words (``c``, ``w``, ``ó``...).
    """
    changes = []
    pieces, last = [], 0
    for item in suggest_spelling(text, words, protect=protect, tutuq_min_length=tutuq_min_length):
        if len(item.suggestions) != 1:
            continue
        new = item.suggestions[0]
        pieces += (text[last:item.start], new)
        last = item.end
        changes.append(Change(item.start, item.end, item.word, new, "+".join(item.rules)))
    pieces.append(text[last:])
    return "".join(pieces), changes
