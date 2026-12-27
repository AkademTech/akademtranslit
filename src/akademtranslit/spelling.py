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

A caller who knows the mistakes of its readers gives them as a table,
``mistakes={"kitop": "kitob"}`` (0.14.0). For any other word that the list does
not have, :func:`suggest_near` finds the words of the list that differ from it
in one letter or so (``xafta``: ``hafta``), and for a word in Cyrillic,
:func:`cyrillic_spelling` gives the ``ь``, ``ъ``, ``ц`` or ``э`` that it lacks
(``албом``: ``альбом``). Two more look for a word of the list with any number of
one kind of mistake (0.15.0): :func:`suggest_marks` for marks left out
(``ozbek``: ``oʻzbek``, ``укувчи``: ``ўқувчи``; with ``u=True`` ``tulov``:
``toʻlov`` too, 0.17.0), and :func:`suggest_x_h` for ``x`` and ``h`` in each
other's place (``raxmat``: ``rahmat``). None of them changes a text: they are for
a reader to choose.

Python only: the JavaScript port has no spelling functions.
"""

from __future__ import annotations

import re
import unicodedata

from .detailed import PROPER_NAME
from .forms import DROPPED, MAX_WORD, _softens, _two_capitals
from .forms import _heads as _form_heads
from .forms import _key as _form_key
from .protect import _settings, _spans
from .rules import (
    CYRILLIC_WORD,
    LATIN_1995_WORD,
    PLAIN_WORD,
    SH_CH_WORD,
    STEM_SUFFIXES,
    _WORD_RE,
    canonicalize_marks,
    convert_cyrillic_word,
    foreign_word,
    word_class,
)
from .rules import _words as _word_matches
from .tables import CYRILLIC, LATIN_1995, TURNED_COMMA, TUTUQ

__all__ = [
    "Budget",
    "Change",
    "Mistakes",
    "Suggestion",
    "WordList",
    "apply_spelling",
    "cyrillic_spelling",
    "suggest_marks",
    "suggest_near",
    "suggest_spelling",
    "suggest_x_h",
]

#: The letters a head of a word must have for :meth:`WordList.known` (the marks
#: ``ʻ`` and ``ʼ`` not counted).
MIN_HEAD_LETTERS = 3

#: How many characters a word may have beyond the longest word of the list to
#: get a suggestion (0.12.0): room for its suffixes. The fixes are tried two
#: at a time, so the time grows with the third power of the length: a "word"
#: of 100,000 letters, a line of a broken file, took 20 s and 8 GB.
MAX_SUFFIXES = 40

# An abbreviation in K or Q with -ka or -qa: its letters, and the suffix after
# its first letter. STEM_SUFFIXES has -ga, as the names of the letters take it.
_SPELT_KA_RE = re.compile("^(.*(?:K(?=k)|Q(?=q)))[kq](a.*)$", re.S)

_MARKS = frozenset((TURNED_COMMA, TUTUQ))
_VOWELS = frozenset("aeiou")
# The consonants before which the tutuq may be missing; y is not one here.
_CONSONANTS = frozenset("bdfghjklmnpqrstvxz")
# The orthographies of a word that suggest_spelling checks: the 1995 Latin.
_LATIN_1995_CLASSES = frozenset((LATIN_1995_WORD, SH_CH_WORD, PLAIN_WORD))

#: The names of the fixes, as :class:`Suggestion` and :class:`Change` give them;
#: the last is that of the caller's own table (0.14.0).
YE, TS, TUTUQ_RULE, MISTAKE = "ye", "ts", "tutuq", "mistake"


def _letters(word: str) -> int:
    return sum(ch not in _MARKS for ch in word)


def normalize_word(word: str) -> str:
    """``word`` as a :class:`WordList` holds it: in lowercase and NFC, with
    every apostrophe mark written as the library writes it -- ``ʻ`` after
    ``o`` and ``g``, ``ʼ`` anywhere else (``O'zbek`` -> ``oʻzbek``, ``a'zo`` ->
    ``aʼzo``)."""
    return canonicalize_marks(unicodedata.normalize("NFC", word.lower()))


# The letters of a word: oʻ, gʻ, sh and ch are one each.
_LETTER_RE = re.compile(f"[og]{TURNED_COMMA}|[sc]h|.", re.S)

# What is typed for a letter of latin_1995 when its mark is left out, in Latin
# and in Cyrillic (ў қ ғ ҳ as у к г х), and h as x.
_LATIN_MARKS = {f"o{TURNED_COMMA}": "o", f"g{TURNED_COMMA}": "g"}
_CYRILLIC_MARKS = {f"o{TURNED_COMMA}": "u", "q": "k", f"g{TURNED_COMMA}": "g", "h": "x"}
_X_H = {"h": "x"}
_LATIN_U = {f"o{TURNED_COMMA}": "u", f"g{TURNED_COMMA}": "g"}  # as the ear has it: tulov (0.17.0)
_TYPED = {"latin": _LATIN_MARKS, "cyrillic": _CYRILLIC_MARKS, "x_h": _X_H, "latin_u": _LATIN_U}
#: The shortest word whose ``u`` :func:`suggest_marks` reads as ``oʻ`` (0.17.0).
MIN_U_LETTERS = 4


def _typed(letters, typed: dict) -> str:
    """``letters``, a list, as they are typed: a spelling that the right word
    and the wrong one share. ``sʼh`` is ``s`` and ``h``, with a mark that only
    ``sh`` needs (``asʼhob``)."""
    return "".join([typed.get(letter, letter) for letter in letters]).replace(f"s{TUTUQ}x", "sx")


def _noun_heads(word: str) -> list:
    """The spellings of ``word``, normalised, that a suffix of a noun may
    follow: its own, with ``k`` or ``q`` changed (``qishlogʻ``) and with its last
    vowel gone (``shahr``)."""
    out = [word]
    if word[-1] in "kq" and _softens(word):
        out.append(word[:-1] + ("g" if word[-1] == "k" else "g" + TURNED_COMMA))
    if word in DROPPED:
        out.append(DROPPED[word])
    return out


def _verb_heads(word: str) -> list:
    """The stem of ``word`` if it is a verb, a ``-moq`` word (``oʻqi``), and
    with the vowel that it has before ``-v`` (``oʻqu`` in ``oʻquvchi``)."""
    if not word.endswith("moq") or len(word) < 4:
        return []
    stem = word[:-3]
    return [stem, stem[:-1] + ("o" if stem[-1] == "a" else "u")] if stem[-1] in "ai" else [stem]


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

    __slots__ = ("_words", "_longest", "_by_typing", "skipped")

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
        self._by_typing: dict = {}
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
        with ``kitob``. An abbreviation that ends in a capital ``K`` or ``Q``
        may have ``-ka``, ``-qa`` as well as ``-ga`` (``DNKka``; 0.16.0).

        An abbreviation of two letters is read before a suffix too, when both
        are capitals and the suffix is in small letters, in any of the three
        orthographies (0.16.0), as :func:`akademtranslit.stems` reads it.

        >>> words = WordList(["pq"])
        >>> [words.known(word) for word in ("PQda", "ПҚда", "pqda", "PQDA")]
        [True, True, False, False]
        """
        if self._heads(normalize_word(word)) or self._after_two_capitals(word):
            return True
        found = _SPELT_KA_RE.search(unicodedata.normalize("NFC", word))
        if found is None:
            return False
        head = normalize_word(found.group(1))
        return len(head) in self._heads(head + "g" + normalize_word(found.group(2)))

    def _after_two_capitals(self, word: str) -> bool:
        """``word`` is an abbreviation of two letters that the list has, in
        capitals, and suffixes in small letters: ``PQda``, ``GʻKda``."""
        # Most words have no second capital.
        if not word[:1].isupper() or word[1:].islower():
            return False
        key = _form_key(word)
        end = _two_capitals(word, key)
        if not end or key[:end] not in self._words:
            return False
        if key[end:end + 2] == key[end - 1] + "a" and key[end - 1] in "kq":
            key = key[:end] + "g" + key[end + 1:]  # -ka, -qa: as -ga
        return STEM_SUFFIXES.fullmatch(key, end) is not None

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

    def _typed_as(self, kind: str) -> dict:
        """The heads of the words (:func:`_noun_heads`, :func:`_verb_heads`)
        that have a letter of ``kind``, a key of :data:`_TYPED`, by how they are
        typed: made at the first call and kept. With it a word is looked up
        once for each place where its stem may end, however many letters may be
        wrong."""
        table = self._by_typing.get(kind)
        if table is None:
            typed = _TYPED[kind]
            wanted = {*typed, "x"} if kind == "x_h" else {*typed}
            table = {}
            for word in sorted(self._words):
                for head in _noun_heads(word) + _verb_heads(word):
                    letters = _LETTER_RE.findall(head)
                    if not wanted.isdisjoint(letters):
                        table.setdefault(_typed(letters, typed), []).append(head)
            self._by_typing[kind] = table
        return table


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
    ``"tutuq"``), sorted, or ``("mistake",)`` for the caller's own table
    (0.14.0). Immutable, comparable and hashable."""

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


class Mistakes:
    """A table of mistakes for :func:`suggest_spelling` and
    :func:`apply_spelling`, read once (0.15.0): a ``dict``, a wrong spelling ->
    the right one, both in ``latin_1995``. The functions take the ``dict``
    itself too, and then read it at each call. A change of the ``dict`` does not
    change the object. ``len()`` is the number of mistakes: a word that the
    table gives as its own right spelling is none.

    >>> mistakes = Mistakes({"kitop": "kitob", "qishlok": "qishloq"})
    >>> suggest_spelling("kitopi", WordList(["kitob"]), mistakes=mistakes)[0].suggestions
    ('kitobi',)
    >>> mistakes
    <Mistakes: 2 words>
    """

    __slots__ = ("_table", "_heads", "_longest")

    def __init__(self, table) -> None:
        if not isinstance(table, dict):
            raise TypeError(f"mistakes must be a dict, word -> right spelling, not {type(table).__name__}")
        #: A wrong word, normalised -> the right one, with its marks as the
        #: library writes them and its capitals.
        self._table: dict = {}
        #: A head of a wrong word that a suffix may follow -> (the right word,
        #: its heads that may stand there), for each such word.
        self._heads: dict = {}
        for wrong, right in table.items():
            for word in (wrong, right):
                if not isinstance(word, str):
                    raise TypeError(f"a word of mistakes must be a str, not {type(word).__name__}")
                if not word.strip():
                    raise ValueError(f"a word of mistakes must not be empty: {wrong!r}: {right!r}")
            lower = normalize_word(right.strip())
            composed = unicodedata.normalize("NFC", right.strip())
            if len(lower) == len(composed):
                right = "".join(a.upper() if b.isupper() else a for a, b in zip(lower, composed))
            else:
                right = lower
            wrong = normalize_word(wrong.strip())
            if wrong != right:
                self._table[wrong] = right
        for wrong, right in self._table.items():
            lower = right.lower()
            nouns = _noun_heads(wrong)
            letters = _LETTER_RE.findall(wrong)
            if lower in DROPPED and len(letters) > 2 and letters[-2][0] in _VOWELS and letters[-1][0] not in _VOWELS:
                nouns.append("".join(letters[:-2]) + letters[-1])  # shaxr, as shahr
            pairs = [(head, _noun_heads(lower)) for head in nouns]
            pairs += [(head, [other]) for head, other in zip(_verb_heads(wrong), _verb_heads(lower))]
            for head, heads in pairs:
                self._heads.setdefault(head, []).append((right, heads))
        self._longest = max(map(len, self._heads), default=0)

    def __len__(self) -> int:
        return len(self._table)

    def __repr__(self) -> str:
        return f"<Mistakes: {len(self)} words>"

    def _corrected(self, word: str):
        """The right spelling of ``word``, normalised, whose stem is a wrong
        one of the table, with its suffixes; or ``None``. What this gives has
        to be a form of the right stem, so a suffix that does not fit it is no
        reason to write a third spelling. The end of the wrong stem may be
        changed as that of the right one is before a suffix, or as its own
        letters ask: ``shaxri`` is ``shahri``, and ``xuquqi`` ``huquqi``."""
        if len(word) > MAX_WORD:
            return None
        for at in range(min(len(word) - 1, self._longest), 0, -1):
            if word[at] in _MARKS:
                continue
            suffixes = word[at:]
            for right, heads in self._heads.get(word[:at], ()):
                for head in heads:
                    # The head with the capitals of the right word.
                    stem = "".join([a if a.lower() == b else b for a, b in zip(right, head)]) + head[len(right):]
                    spellings = [stem + suffixes]
                    if suffixes[0] in "gkq":  # qishlok: qishlokka is qishloqqa
                        spellings.append(stem + (head[-1] if head[-1] in "kq" else "g") + suffixes[1:])
                    for new in spellings:
                        if _form_heads(new.lower(), {right.lower()}, False):
                            return new
        return None


def suggest_spelling(
    text: str, words: WordList, *, protect=True, tutuq_min_length: int = 5, mistakes=None
) -> list:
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

    ``mistakes`` (0.14.0) is a table of your own, a ``dict``: a wrong spelling
    -> the right one, both in ``latin_1995``. The library has none. A word that
    is in it is suggested as the table has it, even if ``words`` knows it; so is
    a word that ``words`` does not know whose stem is in it, with its suffixes,
    as :func:`~akademtranslit.stems` reads them. ``rules`` is then
    ``("mistake",)``, and none of the fixes above is tried. A verb is in the
    table as its ``-moq`` word. A ``dict`` is read at each call; for many calls
    make a :class:`Mistakes` of it once and give that (0.15.0).

    >>> suggest_spelling("Kitoplar", WordList(["kitob"]), mistakes={"kitop": "kitob"})
    [Suggestion(start=0, end=8, word='Kitoplar', suggestions=('Kitoblar',), rules=('mistake',))]
    """
    if not isinstance(words, WordList):
        raise TypeError(f"words must be a WordList, not {type(words).__name__}")
    if mistakes is not None and not isinstance(mistakes, Mistakes):
        mistakes = Mistakes(mistakes)
    out = []
    cache: dict = {}
    corrected: dict = {}
    limit = words._longest + MAX_SUFFIXES
    for start, end, word in _words(text, protect):
        lower = normalize_word(word)
        if mistakes:
            if lower not in corrected:
                corrected[lower] = mistakes._table.get(lower)
                if corrected[lower] is None and not _is_known(lower, words):
                    corrected[lower] = mistakes._corrected(lower)
            if corrected[lower] is not None:
                out.append(Suggestion(start, end, word, (_cased(word, corrected[lower]),), (MISTAKE,)))
                continue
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


def apply_spelling(
    text: str, words: WordList, *, protect=True, tutuq_min_length: int = 5, mistakes=None
) -> tuple:
    """``text`` with the suggestions of :func:`suggest_spelling` made where
    a word has only one, and the list of :class:`Change` made, in the order
    of the text; ``start`` and ``end`` are in ``text`` as given. A word with
    two suggestions or more is left as it is; so are protected spans and
    foreign words (``c``, ``w``, ``ó``...).
    """
    changes = []
    pieces, last = [], 0
    for item in suggest_spelling(
        text, words, protect=protect, tutuq_min_length=tutuq_min_length, mistakes=mistakes
    ):
        if len(item.suggestions) != 1:
            continue
        new = item.suggestions[0]
        pieces += (text[last:item.start], new)
        last = item.end
        changes.append(Change(item.start, item.end, item.word, new, "+".join(item.rules)))
    pieces.append(text[last:])
    return "".join(pieces), changes


# --- words near an unknown one (0.14.0) ----------------------------------------------

# Endings and stems that are written as they are said.
_AS_SAID = (("yabdi", "yapti"), ("yabti", "yapti"), ("yapdi", "yapti"), ("ayap", "yap"), ("boʻma", "boʻlma"))

# Letters that are written for one another: the sounds are near, or the mark
# of oʻ or gʻ is left out.
_NEAR_LETTERS = {
    "k": ("q", "g"), "q": ("k",), "g": ("gʻ", "k"), "gʻ": ("g",),
    "o": ("a", "oʻ"), "a": ("o",), "oʻ": ("o", "u"), "u": ("i", "oʻ"), "i": ("u", "e"), "e": ("i",),
    "b": ("p",), "p": ("b",), "d": ("t",), "t": ("d",), "z": ("s",), "s": ("z",), "v": ("f",), "f": ("v",),
    "j": ("sh",), "sh": ("j",), "n": ("ng",),
}


class Budget:
    """How many spellings :func:`suggest_near`, :func:`suggest_marks` and
    :func:`suggest_x_h` may still ask a list about, in ``left``. One for a text,
    given to each call, is the limit of the work for the whole of it (0.14.0).

    >>> words = WordList(["hafta", "kitob"])
    >>> budget = Budget(100)
    >>> suggest_near("xafta", words, budget=budget), budget.left < 100
    (['hafta'], True)
    >>> suggest_near("kitop", words, budget=Budget(1))
    []
    """

    __slots__ = ("left",)

    def __init__(self, left: int) -> None:
        self.left = _count(left, "a budget", 0)

    def __repr__(self) -> str:
        return f"Budget({self.left})"


def _count(value, name: str, least: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be an int, not {type(value).__name__}")
    if value < least:
        raise ValueError(f"{name} must be at least {least}, not {value}")
    return value


def _reading(word: str, words: WordList, least: int = MIN_HEAD_LETTERS):
    """How many letters of ``word``, normalised, are read as suffixes, at
    least, for ``words`` to know it: 0 when it has the word itself; ``None``
    when it does not know it. As :meth:`WordList.known`, and besides with the
    grammar of :mod:`akademtranslit.forms`, which reads the verbs, for a stem of
    ``least`` letters or more."""
    heads = words._heads(word) or [at for at, _ in _form_heads(word, words._words, False, least)]
    return len(word) - max(heads) if heads else None


def _is_known(word: str, words: WordList) -> bool:
    """True if ``word``, normalised, is right: the short stems count too
    (``dedi`` of ``demoq``, ``otlar``), though none is suggested."""
    return _reading(word, words, 0) is not None


def _near(word: str) -> list:
    """The spellings that differ from ``word``, normalised, by one mistake, in
    four lists: what is confused most often, what is known as a mistake of
    spelling, letters whose sounds are near, and slips of the hand. Each is in
    one list, the first of them."""
    letters = _LETTER_RE.findall(word)
    last = len(letters) - 1
    out: list = [[], [], [], []]
    seen = {word}

    def add(level: int, spelling: str) -> None:
        if spelling not in seen:
            seen.add(spelling)
            out[level].append(spelling)

    def write(level: int, k: int, new: str, count: int = 1) -> None:
        """``new`` in place of ``count`` letters from the one numbered ``k``."""
        add(level, "".join(letters[:k]) + new + "".join(letters[k + count:]))

    for k, letter in enumerate(letters):
        if letter in "hx":
            write(0, k, "x" if letter == "h" else "h")
    for said, written in _AS_SAID:
        at = word.find(said)
        while at >= 0:
            add(1, word[:at] + written + word[at + len(said):])
            at = word.find(said, at + 1)
    for fix in _fixes(word, True):
        add(1, _apply(word, (fix,))[0])
    if letters[0] == "e":
        write(1, 0, "ye")
    if letters[last] == "i":
        write(1, last, "iy")
    for k, letter in enumerate(letters):
        if letter == TUTUQ or k and letter == letters[k - 1]:
            write(1, k, "")
        elif letter[0] not in _VOWELS:
            write(1, k, letter + letter)
        elif k and letters[k - 1][0] in _CONSONANTS:  # sanat
            write(1, k, TUTUQ + letter)
    # The tutuq in every other place: meyor, hayat, mavzu, ashob (0.15.0).
    for k in range(1, last + 2):
        if TUTUQ not in (letters[k - 1], letters[min(k, last)]):
            add(1, "".join(letters[:k]) + TUTUQ + "".join(letters[k:]))
        if letters[k - 1] == "sh":
            write(1, k - 1, f"s{TUTUQ}h")
    for k, letter in enumerate(letters):
        for new in _NEAR_LETTERS.get(letter, ()):
            write(2, k, new)
        if k and letter[0] not in _VOWELS and letter != TUTUQ:
            if letters[k - 1][0] not in _VOWELS and letters[k - 1] != TUTUQ:
                for vowel in "iaueo":  # universtet
                    write(2, k, vowel + letter)
            elif letter == "y":  # ijtimoy
                write(2, k, "iy")
    for k, letter in enumerate(letters):
        if k and letter[0] in _VOWELS and letters[k - 1][0] in _VOWELS:
            write(3, k, "y" + letter)
        if 0 < k < last:
            write(3, k, "")
        if k < last and TUTUQ not in (letter, letters[k + 1]):
            write(3, k, letters[k + 1] + letter, 2)
    return out


def _asked(word, words, most, budget) -> tuple:
    """The arguments of a function that suggests, checked: ``most`` and the
    :class:`Budget`, or ``None``."""
    if not isinstance(word, str):
        raise TypeError(f"word must be a str, not {type(word).__name__}")
    if not isinstance(words, WordList):
        raise TypeError(f"words must be a WordList, not {type(words).__name__}")
    most = _count(most, "most", 1)
    if budget is not None and not isinstance(budget, Budget):
        budget = Budget(budget)
    return most, budget


def suggest_near(word: str, words: WordList, *, most: int = 3, budget=None) -> list:
    """The spellings that ``words`` knows near ``word``, which it does not
    know: at most ``most`` of them, the likeliest first (0.14.0).

    ``word`` is one word in ``latin_1995``. It is known as
    :meth:`WordList.known` says, or if :func:`~akademtranslit.stems` finds its
    stem in ``words``, which reads the forms of a verb too. For a known word the
    list is empty; so it is for a word in another orthography, with a letter
    that Uzbek Latin does not have, with a digit or a hyphen in it, of one
    letter, or of more than 64 characters. What is suggested is known in the
    same way, by a stem of three letters or more.

    What is tried is one mistake, in this order:

    1. ``x`` for ``h``, and ``h`` for ``x`` (``xafta``: ``hafta``);
    2. a consonant written once for twice, or twice for once
       (``mutaxasis``), ``e`` for ``ye`` (``etkazmoq``), ``s`` for ``ts``, a
       tutuq too many, or too few at any place (``meyor``, ``hayat``; before
       0.15.0 not beside ``y``), ``-i`` for ``-iy``, ``-yabdi`` for ``-yapti``;
    3. letters whose sounds are near, such as ``k`` and ``q``, ``o`` and ``a``,
       ``b`` and ``p``; ``oʻ`` and ``gʻ`` without their mark; a vowel left out
       between two consonants (``universtet``);
    4. a letter too many, or two that changed places.

    Of one kind, those that ``words`` has as they are come first, then those
    with the fewest letters read as suffixes. Any other consonant that is
    missing is not looked for, nor are two mistakes. Capitals are as in
    ``word``.

    ``budget`` limits the work: a :class:`Budget`, which the calls for all
    words of a text share, or a number, for this word alone. It is of spellings
    that ``words`` is asked about: up to about 100 for a word of 15 letters.
    When it runs out before the word is done, the list is empty.

    >>> words = WordList(["hafta", "kitob", "mutaxassis", "kelmoq"])
    >>> suggest_near("Xaftada", words), suggest_near("mutaxasisi", words)
    (['Haftada'], ['mutaxassisi'])
    >>> suggest_near("kelyabdi", words), suggest_near("kitob", words)
    (['kelyapti'], [])
    """
    most, budget = _asked(word, words, most, budget)
    if len(word) > MAX_WORD or not _WORD_RE.fullmatch(word):
        return []
    lower = normalize_word(word)
    if _letters(lower) < 2 or word_class(lower) not in _LATIN_1995_CLASSES or foreign_word(lower):
        return []
    if _is_known(lower, words):
        return []
    out: list = []
    for spellings in _near(lower):
        found = []
        for n, spelling in enumerate(spellings):
            if budget is not None:
                if not budget.left:
                    return []
                budget.left -= 1
            suffixes = _reading(spelling, words)
            if suffixes is not None:
                found.append((suffixes, n, spelling))
        out += [_cased(word, spelling) for _, _, spelling in sorted(found)]
        if len(out) >= most:
            break
    return out[:most]


# --- one kind of mistake, at any number of places (0.15.0) ----------------------------

_CYRILLIC_WORD_RE = re.compile("[а-яёўқғҳ]+", re.I)
_UNMARKED = str.maketrans("ўқғҳ", "укгх")
# Two letters for ю: left of йў without its mark.
_SPLIT_RE = re.compile("йу")

# Suffixes with a mark left out, in latin_1995: -rogʻi, -mogʻi; and in Cyrillic
# also -roq, -moq (-рок, -мок) and -oq, -yoq.
_ROGI_RE = re.compile("(ro|mo)g(?=i)")
_ROK_RE = re.compile("(ro|mo)k|ok$")


def _suffixes_marked(suffixes: str, head: str) -> str:
    """``suffixes``, typed in Cyrillic without the marks and read in
    ``latin_1995``, with them, after ``head``."""
    if suffixes[:1] == "k" and head.endswith("q"):  # қишлокка
        suffixes = "q" + suffixes[1:]
    return _ROK_RE.sub(lambda m: m.group()[:-1] + "q", suffixes)


def _respelt(word: str, words: WordList, marks: bool, most, budget, u: bool = False) -> list:
    """What :func:`suggest_marks` and, without ``marks``, :func:`suggest_x_h`
    give. The list has its words by how they are typed (``WordList._typed_as``),
    so the work grows with the length of ``word`` and with the words that are
    typed alike, not with the number of ways to put the marks."""
    most, budget = _asked(word, words, most, budget)
    word = unicodedata.normalize("NFC", word)
    if len(word) > MAX_WORD or not _WORD_RE.fullmatch(word):
        return []
    lower = normalize_word(word)
    kind = word_class(lower)
    cyrillic = kind == CYRILLIC_WORD
    if not (_CYRILLIC_WORD_RE.fullmatch(lower) if cyrillic else kind in _LATIN_1995_CLASSES and not foreign_word(lower)):
        return []
    from . import convert

    latin = convert_cyrillic_word(lower) if cyrillic else lower
    if _letters(latin) < 2:
        return []
    # йул is read as yul, a word, but that is юл: here йўл was meant.
    split = cyrillic and _SPLIT_RE.search(lower) and convert(latin, LATIN_1995, CYRILLIC, protect=False) != lower
    if not split and _is_known(latin, words):
        return []

    kind = "x_h" if not marks else "cyrillic" if cyrillic else "latin"
    found = _respelt_as(kind, latin, lower, words, budget)
    if not found and u and kind == "latin" and "u" in latin and _letters(latin) >= MIN_U_LETTERS:
        found = _respelt_as("latin_u", latin, lower, words, budget)
    return [_cased(word, spelling) for _, _, spelling in found[:most]]


def _respelt_as(kind: str, latin: str, lower: str, words: WordList, budget) -> list:
    """The spellings of ``lower``, in ``latin_1995`` ``latin``, that ``words``
    knows, with the letters of ``kind``, a key of :data:`_TYPED`: each after what
    it is sorted by."""
    from . import convert

    marks, cyrillic = kind != "x_h", _CYRILLIC_WORD_RE.fullmatch(lower) is not None
    table, typed = words._typed_as(kind), _TYPED[kind]
    letters = _LETTER_RE.findall(latin)
    spellings = []
    for cut in range(len(letters), -1, -1):
        rest = "".join(letters[cut:])
        for head in table.get(_typed(letters[:cut], typed), ()) if cut else ("",):
            suffixes = _suffixes_marked(rest, head) if kind == "cyrillic" else rest
            if marks:
                suffixes = _ROGI_RE.sub(r"\1g" + TURNED_COMMA, suffixes)
            spellings += [head + rest, head + suffixes]
    found, seen = [], {latin}
    for spelling in spellings:
        if spelling in seen:
            continue
        seen.add(spelling)
        if kind in ("latin", "latin_u"):  # a mark that is there stays
            there = _LETTER_RE.findall(spelling)
            if any(a != b and typed.get(b) != a for a, b in zip(letters, there)):
                continue
        if budget is not None:
            if not budget.left:
                return []
            budget.left -= 1
        suffixes = _reading(spelling, words, 2)  # узи is ўз + и
        if suffixes is None:
            continue
        if cyrillic:
            spelling = convert(spelling, LATIN_1995, CYRILLIC, protect=False)
            # Nothing but the marks may change, and those that are there stay.
            if marks and any(a != b and b.translate(_UNMARKED) != a for a, b in zip(lower, spelling)) \
                    or lower.translate(_UNMARKED) != spelling.translate(_UNMARKED):
                continue
        changed = sum(a != b for a, b in zip(lower, spelling)) if len(lower) == len(spelling) else len(spelling)
        found.append((suffixes, changed, spelling))
    return sorted(found)


def suggest_marks(word: str, words: WordList, *, most: int = 3, budget=None, u: bool = False) -> list:
    """The spellings that ``words`` knows of ``word``, which it does not know,
    with the marks that were left out: at most ``most`` of them, the longest
    stem first (0.15.0).

    In Latin (``latin_1995``) ``o`` and ``g`` may be ``oʻ`` and ``gʻ``, and in
    Cyrillic ``у``, ``к``, ``г`` and ``х`` may be ``ў``, ``қ``, ``ғ`` and ``ҳ``,
    as they are typed where the keyboard has no such letters. Any number of them
    may be wrong; a mark that is there stays. ``words`` is in ``latin_1995`` for
    both, and what is suggested is in the script of ``word``.

    What is known is as in :func:`suggest_near`, and so is ``budget``, of which a
    word takes one or two; but a stem of two letters will do (``узи``: ``ўзи``).
    For a known word the list is empty: ``oz`` is a word (few), though ``oʻz``
    was meant. So it is for a word in ``latin_2026``, with a letter that Uzbek does
    not have, with a digit or a hyphen in it, of one letter, or of more than 64
    characters.

    >>> words = WordList(["toʻgʻri", "oʻzbek", "oʻquvchi", "qishloq"])
    >>> suggest_marks("togri", words), suggest_marks("Ozbeklar", words), suggest_marks("укувчи", words)
    (['toʻgʻri'], ['Oʻzbeklar'], ['ўқувчи'])
    >>> suggest_marks("qishlogi", words), suggest_marks("oʻzbek", words)
    (['qishlogʻi'], [])

    With ``u=True`` (0.17.0) ``u`` may be ``oʻ`` too, as some write it in Latin:
    in a word of :data:`MIN_U_LETTERS` letters or more, and only if nothing is
    found with ``o``. It is for a short text that has no marks in it at all. A word
    that the list knows is still right: nothing is found for ``buladi``, a form of
    ``bulamoq``, if ``words`` has that.

    >>> suggest_marks("tugri", words), suggest_marks("tugri", words, u=True)
    ([], ['toʻgʻri'])
    """
    return _respelt(word, words, True, most, budget, u)


def suggest_x_h(word: str, words: WordList, *, most: int = 3, budget=None) -> list:
    """The spellings that ``words`` knows of ``word``, which it does not know,
    with ``x`` for ``h`` or ``h`` for ``x``, in Cyrillic ``х`` for ``ҳ`` or ``ҳ``
    for ``х``: at most ``most`` of them, the longest stem first (0.15.0).

    Any number of the letters may be wrong. The ``h`` of ``sh`` and ``ch`` is
    not one: ``shaxar`` is ``shahar``, and nothing is found for ``nusha``
    (``nusxa``). The arguments, what is known, and what
    has no suggestion are as for :func:`suggest_marks`.

    >>> words = WordList(["rahmat", "xursand", "shahar"])
    >>> suggest_x_h("raxmat", words), suggest_x_h("Hursandman", words), suggest_x_h("шахри", words)
    (['rahmat'], ['Xursandman'], ['шаҳри'])
    """
    return _respelt(word, words, False, most, budget)


# --- a word in Cyrillic (0.14.0) ------------------------------------------------------

# The letters that are left out of a loanword, or written as they are said; and з, for
# which some have с (0.17.1).
_CYRILLIC_EXTRA = "ьъцэз"
# Words with с that a stem of the table would write with another letter, but that are
# words of their own (0.17.1): висит (визит), сокол (цоколь), with suffixes too.
_OWN_WORD_RE = re.compile("висит$|сокол")
# Russian words, and names, where the two letters are not ц: Братск, считается, отсутствие.
_RUSSIAN_TS_RE = re.compile("тс[кят]|отсут")
#: The shortest word whose тс may be ц inside it (0.15.0): атс, квтс.
MIN_TS_LETTERS = 5
# A ц that is т + с before a suffix or in a compound (0.17.0), as versions of the
# library before 0.16.0 wrote some: айцайдим, ҳаёциз, тижорацарой; and -са and -син
# (кеца), as which many right words end (столовица, вакцин), after a few verbs only.
_FORM_WITH_C_RE = re.compile(
    "(?<=.)ц(?=а(?:йди|рой|ноат))|(?<=[аеёиоуэюяў])ц(?=из(?:$|ли|ла))"
    "|^(?:ай|ке|ё|қай|кўрса|эши|уну|йўқо|ўқи|ишла)ц(?=а|ин)"
)


def _as_said(word: str) -> str:
    """``word``, lowercase Cyrillic, as those spell it who leave those letters
    out: ``ь`` and ``ъ`` are nothing, ``ц`` and ``тс`` are ``с``, ``э`` is ``е``; and
    ``з`` is ``с`` (0.17.1)."""
    return word.replace("ь", "").replace("ъ", "").replace("ц", "с").replace("тс", "с").replace("э", "е").replace("з", "с")


def _with_ts(word: str):
    """``word``, whose ``ц`` is ``тс`` in the table of stems or a name
    (``спорцмен``: ``спортсмен``), in its right spelling, or ``None`` (0.16.0).

    Only where the rules alone would write that ``ц`` for the ``ts`` of the
    right word: they are how it got there, and what the table says of it is
    certain. ``лицей`` and ``карбетоцин`` have a ``ц`` of their own. Or where
    the rules read т + с and the ending is one of :data:`_FORM_WITH_C_RE`
    (``айцайдим``: ``айтсайдим``; 0.17.0)."""
    from . import convert

    old = word.lower()
    latin = convert(word.replace("ц", "тс").replace("Ц", "Тс"), CYRILLIC, LATIN_1995, protect=False)
    if not _FORM_WITH_C_RE.search(old) and convert(latin, LATIN_1995, CYRILLIC, lexicon=False, protect=False).lower() != old:
        return None
    found = convert(latin, LATIN_1995, CYRILLIC, protect=False)
    new = found.lower()
    if new.count("ц") >= old.count("ц") or _as_said(old) != _as_said(new):
        return None
    return found if all(old.count(letter) <= new.count(letter) for letter in "ьъэ") else None


def cyrillic_spelling(word: str):
    """The right spelling of a word in Cyrillic that lacks a ``ь``, ``ъ``,
    ``ц``, ``э`` or ``з``, or ``None`` (0.14.0).

    The library writes such a loanword by its table of stems, so the word goes
    into Latin and back. What comes is given when it has a letter of those five
    that ``word`` has not, and lacks none that it has, and when the two are the
    same without ``ь`` and ``ъ``, with ``ц``, ``тс`` and ``з`` as ``с`` and ``э``
    as ``е``. Nothing else of the word changes. A ``ц`` for the ``тс`` of a stem or
    a name of the table is found too (``спорцмен``: ``спортсмен``; 0.16.0), and
    one for the ``т`` and the ``с`` of a few endings (``айцайдим``:
    ``айтсайдим``, ``ҳаёциз``: ``ҳаётсиз``; 0.17.0); and a ``с`` for the ``з`` of
    a stem (``депосит``: ``депозит``; 0.17.1).

    ``None`` is for a word that is right, or that the library cannot tell to be
    wrong (``висит`` and ``сокол`` are words too, not only визит and цоколь
    misspelt); for one of less than three letters, or with a letter that is not
    Cyrillic; for one with the Russian ``-тск-``, ``-тся`` or ``-тств-``; for
    ``тс`` inside a word of less than five letters (``атс``, but ``тсех`` is
    ``цех``; 0.15.0); and for one with a capital after its first letter, since an
    abbreviation (``АТС``) is not to be read as a word: give a heading in
    lowercase. A word with a hyphen is read only if the library has the whole of
    it as a name (``Ню-Йорк``: ``Нью-Йорк``; 0.15.0). ``е`` for ``э`` at the
    start of a word or after a vowel (``електр``) is not found, since the Latin
    letters of the two differ; nor is a missing ``ъ`` of most words
    (``подезд``; ``обект`` and ``субект`` since 0.15.0), nor ``ь`` in its place
    (``обьект``).

    >>> cyrillic_spelling("албом"), cyrillic_spelling("Аксия"), cyrillic_spelling("патсиентлар")
    ('альбом', 'Акция', 'пациентлар')
    >>> cyrillic_spelling("альбом"), cyrillic_spelling("китоб"), cyrillic_spelling("АТС")
    (None, None, None)
    >>> cyrillic_spelling("Марсел"), cyrillic_spelling("Иркутск")
    ('Марсель', None)
    >>> cyrillic_spelling("спорцмен"), cyrillic_spelling("спортсмен")
    ('спортсмен', None)
    >>> cyrillic_spelling("айцайдим"), cyrillic_spelling("лицей")
    ('айтсайдим', None)
    >>> cyrillic_spelling("депосит"), cyrillic_spelling("висит")
    ('депозит', None)
    """
    if not isinstance(word, str):
        raise TypeError(f"word must be a str, not {type(word).__name__}")
    parts = word.split("-")
    if len(word) < 3 or not all(_CYRILLIC_WORD_RE.fullmatch(part) and part[1:].islower() for part in parts):
        return None
    from . import convert, convert_detailed

    latin = convert(word, CYRILLIC, LATIN_1995, protect=False)
    if len(parts) > 1:
        records = convert_detailed(latin, LATIN_1995, CYRILLIC, protect=False)
        if not all(PROPER_NAME in record.reasons for record in records if record.result != "-"):
            return None
    found = convert(latin, LATIN_1995, CYRILLIC, protect=False)
    old, new = word.lower(), found.lower()
    if "ц" in old[1:] and len(parts) == 1:
        with_ts = _with_ts(word)
        if with_ts is not None:
            return with_ts
    if old == new or _as_said(old) != _as_said(new) or _RUSSIAN_TS_RE.search(old) or _OWN_WORD_RE.match(old):
        return None
    if "тс" in old[1:]:
        # Too short; or a name in lowercase, which the table has with a capital (ватсон).
        named = convert(latin[:1].upper() + latin[1:], LATIN_1995, CYRILLIC, protect=False)
        if len(old) < MIN_TS_LETTERS or named.lower() == old:
            return None
    counts = [(old.count(letter), new.count(letter)) for letter in _CYRILLIC_EXTRA]
    return found if all(a <= b for a, b in counts) and any(a < b for a, b in counts) else None
