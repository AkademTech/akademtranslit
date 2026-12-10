"""The table of exceptions for Latin -> Cyrillic (0.4.0).

The 1995 Latin alphabet has no letter for ``ц`` after a consonant, ``ъ``,
``ь``, ``э`` inside a word, or ``йо``, ``йа``, ``йу`` apart from ``ё``, ``я``,
``ю``. The rules of :mod:`akademtranslit.rules` cannot tell from the letters
which words have them, so they write реконструксия, обект, автомобил for
``rekonstruksiya``, ``obyekt``, ``avtomobil``. Those are data, not rules: the
table has the stems that lex.uz writes otherwise, the same way in both
scripts, with their Cyrillic; since 0.4.1, medical stems from a list; and,
since 0.5.0, what a review of the table took out, added or made take
suffixes only.

``tools/build_lexicon.py`` makes the table, :mod:`akademtranslit.lexicon_data`,
from ``evaluation/lexuz-2026-12/``, ``evaluation/medical-2026-12/`` and
``evaluation/lexicon-review-2026-12/``; its docstring and the READMEs there
say how. Converting to Cyrillic uses it by
default (``lexicon=True``); ``lexicon=False`` gives the rules alone.

One entry per stem, not per word form: the stem alone and before a suffix,
which differ when lex.uz drops a final ``ь`` before a suffix (``avtomobil`` ->
``автомобиль``, ``avtomobillar`` -> ``автомобиллар``; a ``ь`` inside the stem
stays: ``kompyuterlar`` -> ``компьютерлар``). The rest of the word is written
by the rules. A few stems take suffixes only, where the stem alone would
change another word: ``sex`` is цех in ``sexlar`` (цехлар), not in
``sexrli``.

Since 0.5.0 the table also has the first parts of compound loanwords
(``foto``, ``kino``, ``avto``, ``ultra``; ``evaluation/lexicon-review-2026-12/
prefixes.tsv``), so that a stem is found after them: ``fotoobyektiv`` ->
``фото`` + ``объектив``, ``avtoinspeksiya`` -> ``авто`` + ``инспекция``.
:func:`~akademtranslit.rules.lexicon_word_to_cyrillic` says when.
"""

from __future__ import annotations

from .rules import STEM_SUFFIXES

#: After a stem in the table: the stem is found only alone or before
#: :data:`~akademtranslit.rules.STEM_SUFFIXES`.
SUFFIXES_ONLY = "+"


class Lexicon:
    """A table of ``latin_1995`` stems and their Cyrillic.

    ``entries`` has one stem a line: the stem in lowercase ``latin_1995``,
    with the marks ``ʻ`` and ``ʼ``; its Cyrillic alone; and, if it differs,
    its Cyrillic before a suffix, separated by one space. A ``+`` after the
    stem (``sex+ цех``) marks a stem that takes suffixes only: it is found in
    a word only alone or followed by
    :data:`~akademtranslit.rules.STEM_SUFFIXES` (``sexlar``, not ``sexrli``).
    ``source`` names the data it was made from. ``prefixes`` (0.5.0) are the
    first parts of compound words, in lowercase ``latin_1995``, after which
    a stem of the table is found too; none by default. The table that
    ``lexicon=True`` names has the 49 of
    ``evaluation/lexicon-review-2026-12/prefixes.tsv``.

    :func:`~akademtranslit.rules.lexicon_word_to_cyrillic` uses it through
    :meth:`find`: the longest stem that a word begins with, and that ends
    where a letter of the word ends, so that a stem ending in ``s`` is not
    found in a word with ``sh`` there.
    """

    __slots__ = ("_stems", "_suffixes_only", "_shortest", "_longest", "source", "prefixes", "_by_start")

    def __init__(self, entries: str, source: str = "", prefixes=()) -> None:
        stems = {}
        suffixes_only = set()
        for line in entries.split("\n"):
            if not line:
                continue
            stem, alone, *before = line.split(" ")
            if stem.endswith(SUFFIXES_ONLY):
                stem = stem[:-1]
                suffixes_only.add(stem)
            stems[stem] = (alone, before[0] if before else alone)
        if isinstance(prefixes, str):
            raise TypeError("prefixes takes a sequence of strings, not one str")
        prefixes = tuple(prefixes)
        for prefix in prefixes:
            if not isinstance(prefix, str) or not prefix:
                raise TypeError(f"a prefix must be a non-empty str, not {prefix!r}")
        self._stems = stems
        self._suffixes_only = frozenset(suffixes_only)
        self._shortest = min(map(len, stems), default=0)
        self._longest = max(map(len, stems), default=0)
        self.source = source
        #: The first parts of compound words, as given (0.5.0).
        self.prefixes = prefixes
        # By their first character, the longest first in each group: a word
        # is compared only with the prefixes that begin as it does.
        by_start: dict = {}
        for prefix in sorted(set(prefixes), key=lambda prefix: (-len(prefix), prefix)):
            by_start.setdefault(prefix[0], []).append(prefix)
        self._by_start = {start: tuple(group) for start, group in by_start.items()}

    def __len__(self) -> int:
        return len(self._stems)

    def __repr__(self) -> str:
        return f"<Lexicon {self.source or 'unnamed'}: {len(self._stems)} stems>"

    def get(self, stem: str):
        """``(alone, before_suffix)``, the Cyrillic of ``stem``, or ``None``."""
        return self._stems.get(stem)

    def items(self) -> list:
        """Every entry as ``(stem, alone, before_suffix, suffixes_only)``, in
        the order of the stems."""
        return [
            (stem, alone, before, stem in self._suffixes_only)
            for stem, (alone, before) in sorted(self._stems.items())
        ]

    def find(self, word: str, starts: list):
        """The longest stem of the table that ``word`` begins with and that
        ends where a letter of ``word`` ends, as ``(letters, cyrillic)``, or
        ``None``. A stem that takes suffixes only counts when the rest of
        ``word`` is suffixes, or nothing.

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
            stem = word[:end]
            entry = self._stems.get(stem)
            if entry is None:
                continue
            if end != length and stem in self._suffixes_only and STEM_SUFFIXES.fullmatch(word, end) is None:
                continue
            return letters, entry[0] if end == length else entry[1]
        return None

    def prefixes_of(self, word: str):
        """The prefixes of the table that ``word`` begins with, the longest
        first (0.5.0)."""
        return [prefix for prefix in self._by_start.get(word[:1], ()) if word.startswith(prefix)]


_BUILTIN = None


def builtin() -> Lexicon:
    """The table made from lex.uz, the medical stems and the review
    (:mod:`akademtranslit.lexicon_data`), with its prefixes, read on first
    use."""
    global _BUILTIN
    if _BUILTIN is None:
        from .lexicon_data import ENTRIES, PREFIXES, SOURCE

        _BUILTIN = Lexicon(ENTRIES, SOURCE, PREFIXES)
    return _BUILTIN


def resolve(lexicon):
    """The :class:`Lexicon` that ``lexicon``, the argument of
    :func:`~akademtranslit.convert`, :func:`~akademtranslit.to_cyrillic` and
    :func:`~akademtranslit.validate`, names, or ``None``: ``True`` is the
    table made from lex.uz, the medical stems and the review, ``False`` none.
    ``tools/build_lexicon.py`` passes
    a :class:`Lexicon` of its own."""
    if lexicon is True:
        return builtin()
    if lexicon is False:
        return None
    if isinstance(lexicon, Lexicon):
        return lexicon
    raise TypeError(f"lexicon must be True or False, not {lexicon!r}")
