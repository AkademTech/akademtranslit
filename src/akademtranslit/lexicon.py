"""The table of exceptions for Latin -> Cyrillic (0.4.0).

The 1995 Latin alphabet has no letter for ``ц`` after a consonant, ``ъ``,
``ь``, ``э`` inside a word, or ``йо``, ``йа``, ``йу`` apart from ``ё``, ``я``,
``ю``. The rules of :mod:`akademtranslit.rules` cannot tell from the letters
which words have them, so they write реконструксия, обект, автомобил for
``rekonstruksiya``, ``obyekt``, ``avtomobil``. Those are data, not rules: the
table has the stems that lex.uz writes otherwise, the same way in both
scripts, with their Cyrillic; since 0.4.1, medical stems from a list;
since 0.5.0, what a review of the table took out, added or made take
suffixes only; and, since 0.14.0, loanwords from a list (``budjet`` ->
``бюджет``, ``neft`` -> ``нефть``), over all of these.

``tools/build_lexicon.py`` makes the table, :mod:`akademtranslit.lexicon_data`,
from ``evaluation/lexuz-2026-12/``, ``evaluation/medical-2026-12/``,
``evaluation/lexicon-review-2026-12/`` and ``evaluation/loanwords-2026-12/``;
its docstring and the READMEs there say how. Converting to Cyrillic uses it by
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

Since 0.8.0 it also has official foreign names whose official Cyrillic no
rule gives back (``evaluation/places-2026-12/proper-names.tsv``): since
0.8.0, those whose Cyrillic writes ``тс`` or ``с`` where the rules write
``ц`` (``Botsvana`` -> ``Ботсвана``, ``San-Tome va Prinsipi`` -> ``Сан-Томе
ва Принсипи``); since 0.9.0, those with ``ь``, ``э`` or ``й`` that the Latin
does not show, and ``ц`` for a Latin ``s`` (``Polsha`` -> ``Польша``,
``Pitkern`` -> ``Питкэрн``, ``Fransiya`` -> ``Франция``); since 0.14.0,
``Sent-Kits`` on its own, as lex.uz writes it. A name is found
whole, as it is written or in capitals, before the stems and the rules (see
:meth:`Lexicon.name_forms`). Since 0.15.0 the names of
:data:`~akademtranslit.tables.KNOWN_NAMES` come after them: ``Irkutsk`` ->
``Иркутск``, ``Nyu-York`` -> ``Нью-Йорк``.

Since 0.17.0 it also has the families of scientific terms
(``evaluation/terms-2026-12/families.tsv``): not stems but roots, which are
found inside a word too, in what no stem of the table writes. ``sefal`` is
``цефал`` in ``gidrosefaliya`` and ``mikrosefal``, ``feks`` is ``фекц`` in
``reinfeksiya``. :meth:`Lexicon.find_families` says how.
"""

from __future__ import annotations

import re

from .rules import STEM_ENDINGS, latin_1995_word_to_2026, map_word
from .tables import KNOWN_NAMES, LATIN_1995, LATIN_2026

#: After a stem in the table: the stem is found only alone or before
#: :data:`~akademtranslit.rules.STEM_ENDINGS` (``STEM_SUFFIXES`` until 0.17.1).
SUFFIXES_ONLY = "+"

#: In the pattern of a family (0.17.0): only
#: :data:`~akademtranslit.rules.STEM_ENDINGS` (``STEM_SUFFIXES`` until 0.17.1),
#: or nothing, up to the end of the word.
ONLY_SUFFIXES = "~"

# The words of a name and what separates them: one space or one hyphen.
_NAME_PARTS_RE = re.compile("([ -])")
_NAME_WORD_RE = re.compile(r"[^\W\d_]+")
# The root of a family that begins with two letters as they are (0.17.0).
_TWO_LETTERS_RE = re.compile("[a-z]{2}")


def _name_parts(name: str, what: str) -> tuple:
    """``(words, separators)`` of a name: its words, and the space or hyphen
    between each two."""
    parts = _NAME_PARTS_RE.split(name)
    words, separators = tuple(parts[::2]), tuple(parts[1::2])
    if not all(_NAME_WORD_RE.fullmatch(word) for word in words):
        raise ValueError(f"a name's {what} must be words of letters joined by one space or hyphen, not {name!r}")
    return words, separators


class Lexicon:
    """A table of ``latin_1995`` stems and their Cyrillic.

    ``entries`` has one stem a line: the stem in lowercase ``latin_1995``,
    with the marks ``ʻ`` and ``ʼ``; its Cyrillic alone; and, if it differs,
    its Cyrillic before a suffix, separated by one space. A ``+`` after the
    stem (``sex+ цех``) marks a stem that takes suffixes only: it is found in
    a word only alone or followed by
    :data:`~akademtranslit.rules.STEM_ENDINGS` (``sexlar``, not ``sexrli``).
    ``source`` names the data it was made from. ``prefixes`` (0.5.0) are the
    first parts of compound words, in lowercase ``latin_1995``, after which
    a stem of the table is found too; none by default. The table that
    ``lexicon=True`` names has the 49 of
    ``evaluation/lexicon-review-2026-12/prefixes.tsv``.

    ``names`` (0.8.0) are proper names and their Cyrillic, as pairs
    ``(latin, cyrillic)``: the name in ``latin_1995``, its words of letters
    joined by one space or one hyphen, first letters capital as one writes
    it in a sentence, and its Cyrillic with the same words and separators.
    A name in lowercase (0.15.0) is found in any case: in lowercase, with the
    first letter of each word a capital, and in capitals. A third string is
    its Cyrillic before a suffix, if that is another (``("marsel",
    "марсель", "марсел")``).
    None by default; the table that ``lexicon=True`` names has the 25 of
    ``evaluation/places-2026-12/proper-names.tsv`` (four in 0.8.0), and
    :data:`~akademtranslit.tables.KNOWN_NAMES` (0.15.0).

    ``families`` (0.17.0) are roots of terms and their Cyrillic, as
    ``(before, root, after, cyrillic)``, the first three parts of a regular
    expression for a lowercase ``latin_1995`` word: ``root`` matches the root,
    ``before`` and ``after``, which may be empty, say in lookarounds what must
    or must not stand around it. None may have a capturing group. ``~`` in
    ``after`` is :data:`ONLY_SUFFIXES`. :meth:`find_families` finds them. None
    by default; the table that ``lexicon=True`` names has those of
    ``evaluation/terms-2026-12/families.tsv``.

    :func:`~akademtranslit.rules.lexicon_word_to_cyrillic` uses it through
    :meth:`find`: the longest stem that a word begins with, and that ends
    where a letter of the word ends, so that a stem ending in ``s`` is not
    found in a word with ``sh`` there.
    """

    __slots__ = (
        "_stems", "_suffixes_only", "_shortest", "_longest", "source", "prefixes", "_by_start",
        "names", "_names", "_names_2026", "_names_before", "families", "_roots_re", "_families_re",
    )

    def __init__(self, entries: str, source: str = "", prefixes=(), names=(), families=()) -> None:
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
        self.names, self._names, self._names_2026, self._names_before = _read_names(names)
        #: The families of terms, as given (0.17.0).
        self.families, self._roots_re, self._families_re = _read_families(families)

    def name_forms(self, first: str, script: str = LATIN_1995) -> tuple:
        """The forms of the names that begin with the character ``first``
        (0.8.0), the names of more words first: ``(words, separators,
        cyrillic, capitals)``, for each name as it is written and in
        capitals, and for one in lowercase with first letters capital too
        (0.15.0). ``words`` and ``cyrillic`` are the words of the name and
        of its Cyrillic, ``separators`` the space or hyphen between each two
        words; ``capitals`` is true for the form in capitals.
        :meth:`name_before_suffix` has the Cyrillic before a suffix.

        ``script`` (0.9.0) is ``"latin_1995"``, the default, for the names
        as the table writes them, or ``"latin_2026"`` for the names as
        ``latin_2026`` writes them: the same but for the words with ``sh``,
        ``ch``, ``oʻ`` or ``gʻ`` (``Polşa``, ``ŞVEYSARIYA``)."""
        if script == LATIN_2026:
            return self._names_2026.get(first, ())
        if script == LATIN_1995:
            return self._names.get(first, ())
        raise ValueError(f"script must be {LATIN_1995!r} or {LATIN_2026!r}, not {script!r}")

    def name_before_suffix(self, cyrillic: tuple) -> str:
        """The last word of a name before a suffix (0.15.0): of ``cyrillic``,
        the Cyrillic of one of :meth:`name_forms`, its last word, without the
        ``ь`` that ends it if the name has none there (``("Марсель",)``:
        ``Марсел``)."""
        return self._names_before.get(cyrillic, cyrillic[-1])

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
            if end != length and stem in self._suffixes_only and STEM_ENDINGS.fullmatch(word, end) is None:
                continue
            return letters, entry[0] if end == length else entry[1]
        return None

    def prefixes_of(self, word: str):
        """The prefixes of the table that ``word`` begins with, the longest
        first (0.5.0)."""
        return [prefix for prefix in self._by_start.get(word[:1], ()) if word.startswith(prefix)]

    def find_families(self, word: str, at: int = 0) -> list:
        """The families of the table in ``word``, a lowercase ``latin_1995``
        word, from the index ``at`` on (0.17.0): ``(begin, end, cyrillic)``
        for each root found, from left to right, none over another. Where two
        begin at one place, the one that the table has first is taken."""
        found = []
        if self._roots_re is None:
            return found
        # Few words have a root at all, so that is asked first, and what
        # stands around it only where there is one.
        root = self._roots_re.search(word, at)
        while root is not None:
            at = root.start() + 1
            match = self._families_re.match(word, root.start())
            if match is not None:
                at = match.end()
                found.append((root.start(), at, self.families[match.lastindex - 1][3]))
            root = self._roots_re.search(word, at)
        return found


def _read_families(families) -> tuple:
    """``families``, the argument of :class:`Lexicon`, as a tuple of tuples,
    and two regular expressions: any of the roots, and the families with a
    group for each. ``None`` for both if there are none (0.17.0)."""
    if isinstance(families, str):
        raise TypeError("families takes a sequence of (before, root, after, cyrillic), not one str")
    given = []
    for family in families:
        if (not isinstance(family, (tuple, list)) or len(family) != 4 or not all(isinstance(s, str) for s in family)
                or not family[1] or not family[3]):
            raise TypeError(f"a family must be four str, (before, root, after, cyrillic), not {family!r}")
        before, root, after, _ = family
        if re.compile(before + root + after).groups:
            raise ValueError(f"a family may have no capturing group: {family!r}")
        if re.compile(root).match(""):
            raise ValueError(f"a family's root may not be empty: {family!r}")
        given.append(tuple(family))
    if not given:
        return (), None, None
    suffixes = f"(?:{STEM_ENDINGS.pattern})$"
    # The roots that begin with one letter together: re compares each branch
    # with every character of a word, so 20 branches are quicker than 180.
    by_letter: dict = {}
    for _, root, _, _ in given:
        letter = root[0] if _TWO_LETTERS_RE.match(root) else ""
        by_letter.setdefault(letter, []).append(root[len(letter):])
    return (
        tuple(given),
        re.compile("|".join(f"{letter}(?:{'|'.join(rest)})" for letter, rest in by_letter.items())),
        re.compile("|".join(f"({before}{root}{after.replace(ONLY_SUFFIXES, suffixes)})" for before, root, after, _ in given)),
    )


def _read_names(names) -> tuple:
    """``names``, the argument of :class:`Lexicon`, as a tuple of tuples, the
    forms of :meth:`Lexicon.name_forms` by their first character: as the
    names are written, and as ``latin_2026`` writes them (0.9.0); and the last
    words of :meth:`Lexicon.name_before_suffix`, by the Cyrillic words of a
    form (0.15.0)."""
    if isinstance(names, str):
        raise TypeError("names takes a sequence of (latin, cyrillic) pairs, not one str")
    given = []
    forms: dict = {}
    forms_2026: dict = {}
    before_suffix: dict = {}
    for name in names:
        if not isinstance(name, (tuple, list)) or len(name) not in (2, 3) or not all(isinstance(s, str) for s in name):
            raise TypeError(f"a name must be a pair of str, (latin, cyrillic), or three, not {name!r}")
        latin, cyrillic, *before = name
        words, separators = _name_parts(latin, "Latin")
        cyrillic_words, cyrillic_separators = _name_parts(cyrillic, "Cyrillic")
        if cyrillic_separators != separators:
            raise ValueError(f"{cyrillic!r} must have the words and separators of {latin!r}")
        if before and before[0] + "ь" != cyrillic:
            raise ValueError(f"before a suffix {cyrillic!r} may only lose the ь that ends it, not be {before[0]!r}")
        given.append(tuple(name))
        # The words as latin_2026 writes them, Polsha -> Polşa (0.9.0).
        words_2026 = tuple(map_word(word, latin_1995_word_to_2026) for word in words)
        cases = [(str, False), (str.upper, True)]
        if latin.islower():
            cases.insert(1, (_first_capital, False))
        for case, capitals in cases:
            in_cyrillic = tuple(map(case, cyrillic_words))
            if before:
                before_suffix[in_cyrillic] = in_cyrillic[-1][:-1]
            for spelled, by_first in ((words, forms), (words_2026, forms_2026)):
                form = (tuple(map(case, spelled)), separators, in_cyrillic, capitals)
                by_first.setdefault(form[0][0][0], []).append(form)

    def _sorted(forms: dict) -> dict:
        return {
            first: tuple(sorted(group, key=lambda form: -len(form[0])))
            for first, group in forms.items()
        }

    return tuple(given), _sorted(forms), _sorted(forms_2026), before_suffix


def _first_capital(word: str) -> str:
    return word[:1].upper() + word[1:]


_BUILTIN = None
_KNOWN = None


def builtin() -> Lexicon:
    """The table made from lex.uz, the medical stems and the review
    (:mod:`akademtranslit.lexicon_data`), with its prefixes and, since 0.8.0,
    the official foreign names, since 0.15.0 the names of
    :data:`~akademtranslit.tables.KNOWN_NAMES`, and since 0.17.0 the families
    of terms, read on first use."""
    global _BUILTIN
    if _BUILTIN is None:
        from .lexicon_data import ENTRIES, FAMILIES, PREFIXES, PROPER_NAMES, SOURCE

        _BUILTIN = Lexicon(ENTRIES, SOURCE, PREFIXES, PROPER_NAMES + KNOWN_NAMES, FAMILIES)
    return _BUILTIN


def known_names() -> Lexicon:
    """:data:`~akademtranslit.tables.KNOWN_NAMES` alone, no stems, each found
    in any case, for :func:`~akademtranslit.convert_name` (0.15.0)."""
    global _KNOWN
    if _KNOWN is None:
        _KNOWN = Lexicon("", "known names", (), [tuple(map(str.lower, name)) for name in KNOWN_NAMES])
    return _KNOWN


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
