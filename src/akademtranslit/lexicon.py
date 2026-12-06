"""The table of exceptions for Latin -> Cyrillic (0.4.0).

The 1995 Latin alphabet has no letter for ``ц`` after a consonant, ``ъ``,
``ь``, ``э`` inside a word, or ``йо``, ``йа``, ``йу`` apart from ``ё``, ``я``,
``ю``. The rules of :mod:`akademtranslit.rules` cannot tell from the letters
which words have them, so they write реконструксия, обект, автомобил for
``rekonstruksiya``, ``obyekt``, ``avtomobil``. Those are data, not rules: the
table has the stems that lex.uz writes otherwise, the same way in both
scripts, with their Cyrillic.

``tools/build_lexicon.py`` makes the table, :mod:`akademtranslit.lexicon_data`,
from ``evaluation/lexuz-2026-12/``; its docstring and
``evaluation/lexuz-2026-12/README.md`` say how. Converting to Cyrillic uses it
by default (``lexicon=True``); ``lexicon=False`` gives the rules alone.

One entry per stem, not per word form: the stem alone and before a suffix,
which differ when lex.uz drops a final ``ь`` before a suffix (``avtomobil`` ->
``автомобиль``, ``avtomobillar`` -> ``автомобиллар``; a ``ь`` inside the stem
stays: ``kompyuterlar`` -> ``компьютерлар``). The rest of the word is written
by the rules.
"""

from __future__ import annotations


class Lexicon:
    """A table of ``latin_1995`` stems and their Cyrillic.

    ``entries`` has one stem a line: the stem in lowercase ``latin_1995``,
    with the marks ``ʻ`` and ``ʼ``; its Cyrillic alone; and, if it differs,
    its Cyrillic before a suffix, separated by one space. ``source`` names
    the data it was made from.

    :func:`~akademtranslit.rules.lexicon_word_to_cyrillic` uses it through
    :meth:`find`: the longest stem that a word begins with, and that ends
    where a letter of the word ends, so that a stem ending in ``s`` is not
    found in a word with ``sh`` there.
    """

    __slots__ = ("_stems", "_shortest", "_longest", "source")

    def __init__(self, entries: str, source: str = "") -> None:
        stems = {}
        for line in entries.split("\n"):
            if not line:
                continue
            stem, alone, *before = line.split(" ")
            stems[stem] = (alone, before[0] if before else alone)
        self._stems = stems
        self._shortest = min(map(len, stems), default=0)
        self._longest = max(map(len, stems), default=0)
        self.source = source

    def __len__(self) -> int:
        return len(self._stems)

    def __repr__(self) -> str:
        return f"<Lexicon {self.source or 'unnamed'}: {len(self._stems)} stems>"

    def get(self, stem: str):
        """``(alone, before_suffix)``, the Cyrillic of ``stem``, or ``None``."""
        return self._stems.get(stem)

    def items(self) -> list:
        """Every entry as ``(stem, alone, before_suffix)``, in the order of
        the stems."""
        return [(stem, alone, before) for stem, (alone, before) in sorted(self._stems.items())]

    def find(self, word: str, starts: list):
        """The longest stem of the table that ``word`` begins with and that
        ends where a letter of ``word`` ends, as ``(letters, cyrillic)``, or
        ``None``.

        ``starts`` holds the index in ``word`` where each letter begins.
        ``letters`` is how many letters of ``word`` the stem has;
        ``cyrillic`` is the stem's Cyrillic alone when it is the whole word,
        and before a suffix otherwise.
        """
        length = len(word)
        for letters in range(len(starts), 0, -1):
            end = starts[letters] if letters < len(starts) else length
            if end < self._shortest:
                break
            if end > self._longest:
                continue
            entry = self._stems.get(word[:end])
            if entry is not None:
                return letters, entry[0] if end == length else entry[1]
        return None


_BUILTIN = None


def builtin() -> Lexicon:
    """The table made from lex.uz (:mod:`akademtranslit.lexicon_data`),
    read on first use."""
    global _BUILTIN
    if _BUILTIN is None:
        from .lexicon_data import ENTRIES, SOURCE

        _BUILTIN = Lexicon(ENTRIES, SOURCE)
    return _BUILTIN


def resolve(lexicon):
    """The :class:`Lexicon` that ``lexicon``, the argument of
    :func:`~akademtranslit.convert`, :func:`~akademtranslit.to_cyrillic` and
    :func:`~akademtranslit.validate`, names, or ``None``: ``True`` is the
    table made from lex.uz, ``False`` none. ``tools/build_lexicon.py`` passes
    a :class:`Lexicon` of its own."""
    if lexicon is True:
        return builtin()
    if lexicon is False:
        return None
    if isinstance(lexicon, Lexicon):
        return lexicon
    raise TypeError(f"lexicon must be True or False, not {lexicon!r}")
