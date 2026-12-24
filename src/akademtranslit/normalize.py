"""Cross-script normalization -- one search key for all three orthographies.

Transliteration answers "how is this written in the other alphabet?".
Normalization answers a different question: "are these two strings the same
word?" -- across orthographies, apostrophe styles, casing and punctuation.

The two are not the same function and must not be confused.
:func:`~akademtranslit.to_latin` is reversible and display-grade;
:func:`normalize` is deliberately lossy and produces a key nobody should ever
show to a reader.

The key is what makes a search index work when the same author, journal or
institution is spelled three ways in three different records:

>>> normalize("Şoşimova") == normalize("Shoshimova") == normalize("Шошимова")
True

A Latin letter with a diacritic, and a letter of another living Cyrillic
alphabet, is folded to the ASCII letter nearest to it, not lost (0.10.0): see
:func:`normalize`.

**Out of scope.** Romanization-variant folding (``kh`` <-> ``x``,
``zh`` <-> ``j``, ``ye`` <-> ``e``), translation, and fuzzy or edit-distance
matching are all deliberately excluded. Folding them here would collapse names
that are genuinely different -- ``Karimov`` and ``Xarimov`` are not the same
person. Handle those upstream, as scored candidates, not as an equality key.
"""

from __future__ import annotations

import re
import unicodedata

from .rules import _map_runs, cyrillic_word_to_latin_1995
from .tables import APOSTROPHE_VARIANTS, CYRILLIC_FIRST, CYRILLIC_LAST, TURNED_COMMA, TUTUQ

# Cyrillic bounds, U+0400-U+052F, as everywhere in the package. Anything in
# this range that the tables below do not cover is dropped rather than passed
# through, so a stray Old Church Slavonic letter cannot leak into a key.
_CYRILLIC_LO = CYRILLIC_FIRST
_CYRILLIC_HI = CYRILLIC_LAST

# Residual Cyrillic fold, applied AFTER the real transliteration has run. Its
# job is the leftovers: a homoglyph sitting inside an otherwise Latin word, or a
# letter from a neighbouring Cyrillic orthography. Context-free by design --
# anything positional was already handled by the transliterator.
_CYRILLIC_FOLD = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo",
    "ж": "j", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m",
    "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "x", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sh",
    "ъ": "", "ы": "i", "ь": "", "э": "e", "ю": "yu", "я": "ya",
    # Uzbek-specific letters, folded to their bare Latin base so that ў/oʻ/ö
    # and ғ/gʻ/ğ each collapse to one character.
    "ў": "o", "ғ": "g", "қ": "q", "ҳ": "h",
    # Homoglyphs from neighbouring Cyrillic orthographies, seen in metadata
    # harvested from mixed-script sources.
    "ј": "j", "і": "i", "ї": "i", "є": "e", "ѓ": "g", "ќ": "k",
}

# The reformed letters, folded to the same base the Cyrillic table produces.
# ``ş`` -> ``sh`` matches ``ш`` -> ``sh``; ``ö`` -> ``o`` matches ``ў`` -> ``o``
# and matches ``oʻ`` once the mark is stripped.
_LATIN_2026_FOLD = {
    "ş": "sh",
    "ç": "ch",
    "ğ": "g",
    "ö": "o",
    # The other input forms (LATIN_2026_INPUT_ALIASES).
    "\u014d": "o",  # o with macron
    "\u01d2": "o",  # o with caron
    "\u0219": "sh",  # s with comma below
}

# The letters of other living Cyrillic alphabets that neither the transliterator
# nor _CYRILLIC_FOLD has, and that are not a letter and a mark (0.10.0).
# normalize() folds them before fold_cyrillic, which drops them, and whose own
# output does not change. What it still drops: ъ and ь, the palochka ӏ of the
# languages of the Caucasus and the semisoft sign ҍ of Kildin Sami, which are
# signs, not sounds of their own, and the historic letters (ѣ ѫ ѳ ..., and
# those of alphabets given up in the 1920s and 1930s, ԁ ԃ ԕ ԡ ...).
_CYRILLIC_LETTERS = {
    # Karakalpak, Kazakh, Kyrgyz, Tatar, Bashkir; Mongolian, Buryat, Tuvan,
    # Kalmyk, Yakut. ә ө ү ң are á ó ú ń in the Karakalpak Latin alphabet of
    # 2016, and a' o' u' n' in the one of 1995.
    "ә": "a", "ө": "o", "ү": "u", "ұ": "u", "ң": "n", "һ": "h",
    "җ": "j", "ҙ": "z", "ҫ": "s", "ҡ": "q",
    # Tajik; Khakas; Azerbaijani: one sound, j.
    "ҷ": "j", "ӌ": "j", "ҹ": "j", "ҝ": "g",
    # Yakut, Altai, Mari.
    "ҕ": "g", "ҥ": "n",
    # Ukrainian and Belarusian.
    "ґ": "g",
    # Serbian, as its Latin alphabet (đ lj nj ć dž) without the diacritics, and
    # Macedonian.
    "ђ": "d", "љ": "lj", "њ": "nj", "ћ": "c", "џ": "dz", "ѕ": "dz",
    # Ossetian.
    "ӕ": "ae",
    # Abkhaz; ҧ is the older form of ԥ.
    "ӷ": "g", "ӡ": "dz", "ҟ": "q", "ԥ": "p", "ҧ": "p", "ҭ": "t", "ҵ": "ts",
    "ҽ": "ch", "ҿ": "ch", "ҩ": "o",
    # Kurdish; Juhuri.
    "ԛ": "q", "ԝ": "w", "ԧ": "h",
    # Siberia, the Far East and the North: Khanty, Nenets, Enets, Evenki,
    # Chukchi, Koryak, Itelmen, Nivkh, Orok, Kildin Sami.
    "ӄ": "q", "ӈ": "n", "ӊ": "n", "ԩ": "n", "ӎ": "m", "ҏ": "r", "ӆ": "l",
    "ԓ": "l", "ԯ": "l", "ҋ": "y", "ԑ": "e", "ӻ": "g", "ӽ": "x", "ӿ": "x",
}


def _cyrillic_bases() -> dict:
    """The lowercase letters of U+0400-U+052F that are a letter and a mark
    (NFD), each with that letter (0.10.0): Chuvash ``ӑ ӗ ӳ``, Altai ``ӧ ӱ``,
    Mari ``ӓ ӹ``, Udmurt ``ӝ ӟ ӥ ӵ``, Tajik ``ӣ ӯ``, ``ѐ ѝ``... Not those that
    _CYRILLIC_FOLD reads whole, ``й ё ў ї ѓ ќ``."""
    bases = {}
    for ch in map(chr, range(_CYRILLIC_LO, _CYRILLIC_HI + 1)):
        base = unicodedata.normalize("NFD", ch)[0]
        if base != ch and ch == ch.lower() and ch not in _CYRILLIC_FOLD:
            bases[ch] = base
    return bases


# The Latin letters that NFKD does not take apart into an ASCII letter and a
# mark (0.10.0); the others need no table. From Latin Extended-B and IPA
# Extensions, the letters with a capital, so those that some alphabet writes,
# but not the ones with no one ASCII letter near them: the tone letters
# (ƅ ƨ ƽ), ƹ, ƕ ȝ, and ɒ ɥ ɯ ʇ ʌ ʞ. Those, the letters of phonetic
# transcription only and the clicks (ǀ ǁ ǂ ǃ) are a space, as before. The
# glottal stop ɂ is in _SIGNS.
_LATIN_LETTERS = {
    "ı": "i", "ø": "o", "æ": "ae", "œ": "oe", "ß": "ss", "đ": "d", "ð": "d",
    "þ": "th", "ł": "l", "ħ": "h", "ŋ": "n", "ĸ": "k", "ŧ": "t",
    # Azerbaijani, the same letter as the Cyrillic ә.
    "ə": "a",
    # Latin Extended-B; ⱥ and ⱦ are there as capitals only.
    "ⱥ": "a", "ⱦ": "t", "ƀ": "b", "ƃ": "b", "ƈ": "c", "ƌ": "d", "ƒ": "f", "ƙ": "k", "ƚ": "l",
    "ƞ": "n", "ƥ": "p", "ƭ": "t", "ƴ": "y", "ƶ": "z", "ƿ": "w", "ǝ": "e",
    "ǥ": "g", "ȣ": "ou", "ȥ": "z", "ȼ": "c", "ȿ": "s", "ɀ": "z", "ɇ": "e",
    "ɉ": "j", "ɋ": "q", "ɍ": "r", "ɏ": "y",
    # IPA Extensions.
    "ɐ": "a", "ɑ": "a", "ɓ": "b", "ɔ": "o", "ɖ": "d", "ɗ": "d", "ɛ": "e",
    "ɜ": "e", "ɠ": "g", "ɡ": "g", "ɣ": "g", "ɦ": "h", "ɨ": "i", "ɩ": "i",
    "ɪ": "i", "ɫ": "l", "ɬ": "l", "ɱ": "m", "ɲ": "n", "ɵ": "o", "ɽ": "r",
    "ʀ": "r", "ʂ": "s", "ʃ": "sh", "ʈ": "t", "ʉ": "u", "ʊ": "u", "ʋ": "v",
    "ʒ": "z", "ʝ": "j",
    # The Latin alphabets of the Turkic languages, Uzbek among them, in the
    # 1920s and 1930s (ƣ is gha, now gʻ), and the Uyghur one of 1965-1982.
    "ƣ": "g", "ʙ": "b", "ꞑ": "n", "ⱨ": "h", "ⱪ": "k", "ⱬ": "z",
}

# A base may be in _CYRILLIC_LETTERS itself: ӛ is ә and a mark, so a.
_CYRILLIC_LETTERS_TABLE = str.maketrans({
    **_CYRILLIC_LETTERS,
    **{ch: _CYRILLIC_LETTERS.get(base, base) for ch, base in _cyrillic_bases().items()},
})
_LATIN_LETTERS_TABLE = str.maketrans(_LATIN_LETTERS)

# The combining diacritical marks, which NFKD takes off a Latin letter. Not
# U+034F COMBINING GRAPHEME JOINER: it is in the block, but it is an invisible
# character, not a mark, and a space as the other invisible ones are.
_DIACRITICS_RE = re.compile("[\u0300-\u034e\u0350-\u036f]")

_MARKS = frozenset(APOSTROPHE_VARIANTS) | {TURNED_COMMA, TUTUQ}

# The signs of romanization and of stress, and the letters of the glottal stop
# and of ayn, that go as the marks do, without a space (0.10.0): Qurʾān, ʿAlī,
# Qurʔān. Here only: the conversion does not read them as a mark. U+02B9
# MODIFIER LETTER PRIME (Pʹyer) is an apostrophe variant, so it is in _MARKS.
# U+2033 and U+0241 are here for the whole list: NFKC makes ″ two ′ (and ‴
# three), and lower() makes Ɂ ɂ, before the signs go.
_SIGNS = frozenset((
    "\u02be",  # MODIFIER LETTER RIGHT HALF RING: hamza
    "\u02bf",  # MODIFIER LETTER LEFT HALF RING: ayn
    "\u02bd",  # MODIFIER LETTER REVERSED COMMA: ayn; Greek, Armenian
    "\u02c0",  # MODIFIER LETTER GLOTTAL STOP: hamza
    "\u02c1",  # MODIFIER LETTER REVERSED GLOTTAL STOP: ayn
    "\u0294",  # LATIN LETTER GLOTTAL STOP: hamza
    "\u0295",  # LATIN LETTER PHARYNGEAL VOICED FRICATIVE: ayn
    "\u0241",  # LATIN CAPITAL LETTER GLOTTAL STOP
    "\u0242",  # LATIN SMALL LETTER GLOTTAL STOP
    "\u02ba",  # MODIFIER LETTER DOUBLE PRIME: ъ
    "\u2032",  # PRIME: ь
    "\u2033",  # DOUBLE PRIME: ъ
    "\u02c8",  # MODIFIER LETTER VERTICAL LINE: stress
    "\u02cc",  # MODIFIER LETTER LOW VERTICAL LINE: secondary stress
))
_NOT_IN_KEY = _MARKS | _SIGNS

# U+00B4 ACUTE ACCENT, the one apostrophe variant that NFKC decomposes.
_ACUTE_ACCENT = "´"

_NON_ALNUM_RE = re.compile(r"[^a-z0-9]")
_WHITESPACE_RE = re.compile(r"\s+")
_LATIN_RE = re.compile(r"[A-Za-z]")


def fold_cyrillic(text: str) -> str:
    """Fold Cyrillic characters to Latin; pass everything else through.

    Lowercase-oriented and lossy -- the building block for :func:`normalize`,
    which lowercases first. Characters in U+0400-U+052F absent from the fold
    table are dropped.
    """
    out: list[str] = []
    for ch in text:
        if ch in _CYRILLIC_FOLD:
            out.append(_CYRILLIC_FOLD[ch])
        elif _CYRILLIC_LO <= ord(ch) <= _CYRILLIC_HI:
            continue
        else:
            out.append(ch)
    return "".join(out)


def fold_latin_2026(text: str) -> str:
    """Fold the reformed letters to their ``latin_1995``-shaped bases."""
    return "".join(_LATIN_2026_FOLD.get(ch, ch) for ch in text)


def normalize(text: str) -> str:
    """Return the cross-script match key for ``text``.

    Lowercase Latin alphanumerics, single-space separated. The same word written
    in Cyrillic, ``latin_1995`` or ``latin_2026`` yields the same key, and so do
    all the apostrophe styles and any amount of punctuation.

    Cyrillic is put through the real transliterator first, rather than a flat
    character table. That is what makes the positional rules carry into the key:
    Чоршанбиев folds to ``chorshanbiyev`` -- matching the Latin spelling
    ``Chorshanbiyev`` -- where a context-free table would produce
    ``chorshanbiev`` and miss the match. Marks are stripped afterwards, so
    ``oʻ``, ``ö`` and ``ў`` all converge on ``o``.

    >>> normalize("Oʻzbekiston Respublikasi")
    'ozbekiston respublikasi'
    >>> normalize("Ўзбекистон Республикаси")
    'ozbekiston respublikasi'
    >>> normalize("Özbekiston  Respublikasi!")
    'ozbekiston respublikasi'

    A letter that Uzbek does not have becomes the ASCII letter nearest to it
    (0.10.0; before, it left a gap, or a space that split the word). A Latin
    letter loses its diacritics (``é`` -> ``e``, ``ń`` -> ``n``) or is in a
    table (``ı`` -> ``i``, ``ł`` -> ``l``, ``ß`` -> ``ss``, ``ɓ`` -> ``b``,
    ``ɔ`` -> ``o``). So does a Cyrillic letter of any living alphabet: Chuvash
    ``ӑ`` is ``а`` and a mark, so ``a``, and ``ә`` -> ``a``, ``ң`` -> ``n``,
    ``ӕ`` -> ``ae`` are in a table. So a Karakalpak word has one key in the
    Latin alphabet of 2016, in the one of 1995 and in Cyrillic:

    >>> normalize("Jańalıqlar"), normalize("Jan'ali'qlar"), normalize("Жаңалықлар")
    ('janaliqlar', 'janaliqlar', 'janaliqlar')
    >>> normalize("José"), normalize("Łódź"), normalize("Straße")
    ('jose', 'lodz', 'strasse')
    >>> normalize("чӑваш"), normalize("Соьлжа-ГӀала"), normalize("bɔgɔlanfini")
    ('chavash', 'solja gala', 'bogolanfini')

    but not where the Uzbek rules read a Cyrillic letter in another way than
    Karakalpak Latin writes it: ``ў`` is ``o``, not ``w``, and ``е`` at the
    start of a word or after a vowel is ``ye``, not ``e`` (``еки``, ``eki``).

    The key is wider than the word: ``José`` and ``Jose`` have one. That is on
    purpose, as the key is for matching. The letters of the 2026 alphabet are
    read as Uzbek in any word: ``Işık`` gives ``ishik`` and ``Çelik`` gives
    ``chelik``.

    The signs of romanization and of stress go as the apostrophes do, and do
    not split the word (0.10.0): hamza and ayn, written ``ʾ ʿ``, ``ʽ``,
    ``ˀ ˁ`` or ``ʔ ʕ``, the letter ``Ɂ ɂ`` of the glottal stop, the primes
    ``ʹ ʺ`` and ``′ ″`` (so ``5′10″`` is ``510``, as ``5'10`` is), ``ˈ`` and
    ``ˌ``; so does the palochka ``ӏ``.

    >>> normalize("Qurʾān"), normalize("ʿAlī"), normalize("Pʹyer")
    ('quran', 'ali', 'pyer')
    >>> normalize("Qurʔān"), normalize("Saʕīd"), normalize("ob″yekt")
    ('quran', 'said', 'obyekt')

    Historic Cyrillic letters (``ѣ``, ``ѫ``) are dropped, and any other letter
    -- of another script, or a Latin one in no table, such as the clicks ``ǀ
    ǁ`` -- is a space, as before.

    Idempotent: ``normalize(normalize(x)) == normalize(x)``.
    """
    if not text or not text.strip():
        return ""

    # U+00B4 is one of the apostrophe variants, but NFKC would turn it into a
    # space and a combining accent (o´zbek -> "o zbek"). Make it a mark first.
    text = text.replace(_ACUTE_ACCENT, TUTUQ)
    text = unicodedata.normalize("NFKC", text)
    text = text.lower()
    # A mark that NFKC leaves on its own -- the stress of то́шкент, the dot that
    # İ has in lower case -- goes before the words are read: it splits none.
    text = _DIACRITICS_RE.sub("", text)
    if is_cyrillic(text):
        # The words as 0.6.0 read them, quote marks included: the key does not
        # change in a patch release (ʼЕрʼ is still er).
        text = _map_runs(text, cyrillic_word_to_latin_1995)
    text = "".join(ch for ch in text if ch not in _NOT_IN_KEY)
    text = fold_latin_2026(text)
    text = fold_cyrillic(text.translate(_CYRILLIC_LETTERS_TABLE))
    # No Cyrillic is left, so NFKD cannot take й or ў apart; the Uzbek ş ç ğ ö
    # are read by now, so it takes apart only the letters Uzbek does not have.
    text = _DIACRITICS_RE.sub("", unicodedata.normalize("NFKD", text))
    text = text.translate(_LATIN_LETTERS_TABLE)
    text = _NON_ALNUM_RE.sub(" ", text)
    return _WHITESPACE_RE.sub(" ", text).strip()


# What to_ascii writes for a Cyrillic letter that the conversion to Latin has
# left (0.12.0): as the key has it. The palochka and the semisoft sign are
# signs, as ъ and ь are.
_ASCII_CYRILLIC = {
    # A letter and a mark is a Cyrillic letter in that table: ӑ is а, so a. The
    # historic ѷ is ѵ, which is in no table: it is not lost unseen.
    **{chr(code): _CYRILLIC_FOLD.get(letter, letter) for code, letter in _CYRILLIC_LETTERS_TABLE.items()},
    **_CYRILLIC_FOLD,
    "ӏ": "", "ҍ": "",
}
#: What :func:`~akademtranslit.to_ascii` writes for a letter that it cannot
#: write in ASCII (0.12.0).
LOST_LETTER = "?"


def _cased_letters(text: str, table: dict) -> str:
    """``text`` with the letters of ``table``, lowercase, in either case. A
    capital that becomes two letters is written by the characters around it,
    as :data:`~akademtranslit.tables.ASCII_CAPITALS` are."""
    if not any(ch in table for ch in text.lower()):
        return text
    out = []
    for i, ch in enumerate(text):
        new = table.get(ch)
        if new is None:
            new = table.get(ch.lower())
            if new is None:
                new = ch
            elif text[i - 1:i].isupper() or text[i + 1:i + 2].isupper():
                new = new.upper()
            else:
                new = new[:1].upper() + new[1:]
        out.append(new)
    return "".join(out)


def ascii_letters(text: str) -> str:
    """The last step of :func:`~akademtranslit.to_ascii` (0.12.0): ``text``,
    converted to Latin and without its apostrophes, in ASCII. A letter that
    Uzbek does not have is the letter :func:`normalize` writes for it, in its
    own case; one that is in no table there is :data:`LOST_LETTER`. What is
    not a letter, and the signs that do not split a word in the key
    (``ʾ ʿ``...), are removed."""
    if text.isascii():
        return text
    text = _cased_letters(text, _ASCII_CYRILLIC)
    text = _DIACRITICS_RE.sub("", unicodedata.normalize("NFKD", text))
    text = _cased_letters(text, _LATIN_LETTERS)
    return "".join(
        ch if ch.isascii() else LOST_LETTER for ch in text if ch.isascii() or (ch.isalpha() and ch not in _SIGNS)
    )


def is_cyrillic(text: str) -> bool:
    """True if ``text`` contains any character in U+0400-U+052F.

    That is the Cyrillic block and Cyrillic Supplement, the range every function
    in the package counts as Cyrillic.

    First-hit detection is sufficient in practice: Uzbek Cyrillic strings are
    wholly Cyrillic, and a Latin string carrying one stray Cyrillic letter is a
    homoglyph contamination that should be treated as Cyrillic-adjacent anyway.
    """
    return any(_CYRILLIC_LO <= ord(ch) <= _CYRILLIC_HI for ch in text)
