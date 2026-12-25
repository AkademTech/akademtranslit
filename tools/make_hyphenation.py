#!/usr/bin/env python3
"""Hyphenation patterns for TeX and LibreOffice, made from the rules of
``akademtranslit.hyphenate``.

    .venv/bin/python tools/make_hyphenation.py            # write hyphenation/
    .venv/bin/python tools/make_hyphenation.py --check    # exit 1 if a file differs
    .venv/bin/python tools/make_hyphenation.py --measure  # the patterns against hyphenate, on evaluation/lexuz-2026-12

The patterns are Liang's: letters with digits between them. A digit is a
value for that place; of all the patterns that match, the highest value
counts, and a word may be divided where it is odd. ``1ba`` allows a division
before any ``ba``, ``k2r`` takes back the one that ``1ra`` allows in ``kra``,
``3lar`` allows it before a suffix all the same, ``dek4lar`` takes that back in
``deklaratsiya``, and ``.a8`` forbids one after a first letter ``a``. No list
of words is used: the patterns say what the rules say, so they know a word
nobody has written down, as ``hyphenate`` does.

:func:`places` is a small reader of the patterns, by the same algorithm as
TeX, and :func:`places_libhyphen` by that of libhyphen;
``tests/test_hyphenation.py`` compares them with ``hyphenate``. In a word the patterns never divide where ``hyphenate`` does
not. In Cyrillic they leave out some rare places that it finds, about ``ь``,
``ъ`` and ``ц``. What they cannot know is the word as a whole: ``hyphenate``
leaves an abbreviation (capitals) and a word with a letter that Uzbek does not
have as they are, while the patterns may divide them (``BMT-da``), and a
program that uses the patterns has its own setting for capitals.

Not part of the installed package; the files are in the source distribution.
"""

from __future__ import annotations

import argparse
import gzip
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
FOLDER = REPO / "hyphenation"
DATA = REPO / "evaluation" / "lexuz-2026-12" / "lexuz-core-2026-12-06.tsv.gz"

sys.path.insert(0, str(REPO / "src"))

from akademtranslit import convert, hyphenation  # noqa: E402
from akademtranslit.hyphenation import NOT_SUFFIXES, STOPS, SUFFIX_STARTS, may_open  # noqa: E402
from akademtranslit.rules import (  # noqa: E402
    CYRILLIC_WORD,
    LATIN_2026_WORD,
    PLAIN_WORD,
    cyrillic_letters_to_latin_1995,
    latin_1995_word_to_cyrillic,
)
from akademtranslit.tables import CYRILLIC_ALPHABET, LATIN_1995_ALPHABET, LATIN_2026_ALPHABET, REFORM_PAIRS, TUTUQ  # noqa: E402

#: Orthography -> (the class of a word in it, the name of the TeX file, the
#: name of the LibreOffice file, the name of the language).
FILES = {
    "latin_1995": (PLAIN_WORD, "hyph-uz-latn.tex", "hyph_uz_Latn.dic", "Uzbek, Latin script, alphabet of 1995"),
    "latin_2026": (LATIN_2026_WORD, "hyph-uz-latn-2026.tex", "hyph_uz_Latn_2026.dic", "Uzbek, Latin script, alphabet of 2026"),
    "cyrillic": (CYRILLIC_WORD, "hyph-uz-cyrl.tex", "hyph_uz_Cyrl.dic", "Uzbek, Cyrillic script"),
}

VOWELS = ("a", "e", "i", "o", "u", "oʻ")


# --- the patterns -------------------------------------------------------------------


def latin(new: bool) -> set:
    """The patterns of ``latin_2026``, or without ``new`` of ``latin_1995``."""
    sound = {letter: letter for letter in LATIN_1995_ALPHABET}
    if new:
        sound = {letter: letter for letter in LATIN_2026_ALPHABET}
        sound.update((ours, old) for old, ours in REFORM_PAIRS)
    vowels = [letter for letter, old in sound.items() if old in VOWELS]
    consonants = [letter for letter, old in sound.items() if old not in VOWELS]
    first = sorted({vowel[0] for vowel in vowels})  # oʻ begins as o does
    out = {f"1{c}{v}" for c in consonants for v in first}  # ki-tob, mak-tab, ilm-dan
    out |= {f"{v}1{w}" for v in vowels + [TUTUQ] for w in first}  # so-at, sanʼ-at
    # Where the letters do not tell.
    out |= {f"{a}2{b}" for a in consonants for b in "rl" if sound[a] in STOPS} | {"n2g"}
    before = sorted({c if c.endswith("ʻ") else c[-1] for c in consonants})  # the end of a consonant: sh and ch end in h
    out |= {f"{x}2yu" for x in before}
    out |= {
        f"{x}{a}2{b}" for x in before + [TUTUQ] for a in consonants for b in consonants
        if _unsure(sound[a], sound[b]) and x + a not in ("sh", "ch")
    }
    if not new:
        out |= {"s2h", "c2h"} | {f"n3gʻ{v}" for v in first}  # one letter; n + gʻ is not ng
        # What is said of s is not said of sh.
        out |= {f"{a}3sh{v}" for a in consonants for v in first if _unsure(a, "s") and not may_open(a, "sh")}
    ours = {old: letter for letter, old in sound.items() if len(old) > 1}
    out |= suffixes(lambda letters: [re.sub("oʻ|gʻ|sh|ch", lambda m: ours[m.group()], letters)])
    # One letter alone, and two consonants without a vowel.
    out |= {f".{letter}8" for letter in sound} | {f".{v}{TUTUQ}8" for v in vowels}
    out |= {f".{a}{b}8" for a in consonants for b in consonants + [TUTUQ]}
    out |= {f"8{v}{sign}." for v in vowels for sign in ("", TUTUQ)}
    return out


def suffixes(spell) -> set:
    """The patterns of a suffix after a consonant: ``3lar`` over ``b2l``, and
    ``dek4lar`` in ``deklaratsiya``. ``spell`` gives the spellings, in the
    orthography of the patterns, of some letters of ``latin_1995``."""
    out = {f"3{ours}" for start in SUFFIX_STARTS for ours in spell(start)}
    return out | {f"{a}4{b}" for before, after in NOT_SUFFIXES for a in spell(before) for b in spell(after)}


def _spell_cyrillic(letters: str) -> list:
    """The spellings of ``letters`` in Cyrillic: ``е`` or ``э`` for ``e``, and
    ``с`` or ``ц`` for ``s`` before a vowel."""
    word = letters.strip(".")
    ours = letters.replace(word, latin_1995_word_to_cyrillic(word).replace("э", "е"))
    out = [ours]
    for one, other in (("е", "э"), ("си", "ци"), ("са", "ца")):
        out += [some.replace(one, other) for some in out if one in some and letters not in SUFFIX_STARTS]
    return out


def _unsure(a: str, b: str) -> bool:
    """Two consonants that :func:`may_open` a syllable, but for those that are
    not parted wherever they stand (``k2r``, ``n2g``)."""
    return may_open(a, b) and b not in ("r", "l") and (a, b) != ("n", "g")


def cyrillic() -> set:
    """The patterns of Cyrillic."""
    plain, iotated = "аэиоуў", "еёюя"
    vowels = plain + iotated
    consonants = [ch for ch in CYRILLIC_ALPHABET if ch not in vowels + "ъьц"]
    sound = {ch: cyrillic_letters_to_latin_1995(ch)[0] for ch in consonants}
    out = {f"1{c}{v}" for c in consonants for v in plain + "е"}
    out |= {f"{v}1{w}" for v in vowels for w in vowels} | {f"ъ1{v}" for v in plain} | {f"{v}ъ1{w}" for v in vowels for w in iotated}
    # y opens the syllable: дар-ё, объ-ект, буль-он.
    out |= {f"{v}{c}1{w}" for v in vowels for c in consonants for w in "ёя"}
    out |= {f"{v}{c}ъ1{w}" for v in vowels for c in "бвдзнст" for w in "еёя"}
    out |= {f"{v}{c}ь1о" for v in vowels for c in "лн"} | {"сен1тябр", "ок1тябр"}
    # Where the letters do not tell; ь between two of them changes nothing.
    out |= {f"{a}{soft}2{b}" for a in consonants for b in "рл" if sound[a] in STOPS for soft in ("", "ь")} | {"н2г", "нь2г"}
    out |= {f"{c}2йу" for c in consonants + ["ь"]}
    before = consonants + ["ъ", "ь", "ц"]
    out |= {
        f"{x}{a}2{b}" for x in before for a in consonants for b in consonants
        if _unsure(sound[a], sound[b]) and a + b != "сҳ"  # Ис-ҳоқ, Isʼ-hoq
    }
    out |= {f"{x}{a}ь2" for x in before for a in consonants} | {"ць2"}
    # ц is s after a consonant (лек-ция); after a vowel it is ts, and the
    # place would be inside it.
    out |= {f"{c}1ц{v}" for c in consonants for v in plain + "е"}
    out |= {f"{x}{a}2ц" for x in before for a in consonants if _unsure(sound[a], "s")}
    out |= {f"ц2{b}" for b in consonants if may_open("s", sound[b])}
    out |= suffixes(_spell_cyrillic)
    # One letter alone, and two consonants without a vowel.
    out |= {f".{ch}8" for ch in vowels + "ц"} | {f".{c}{sign}8" for c in consonants for sign in ["", "ъ", "ь", "ц"] + consonants}
    out |= {f".{v}ъ8" for v in vowels} | {f"8{v}{sign}." for v in vowels for sign in ("", "ъ", "ь")}
    return out


def patterns(orthography: str) -> list:
    """The patterns of ``orthography``, sorted by their letters."""
    made = cyrillic() if orthography == "cyrillic" else latin(orthography == "latin_2026")
    return sorted(made, key=lambda pattern: (re.sub("[0-9]", "", pattern), pattern))


# --- the files ----------------------------------------------------------------------

LICENSE = "MIT License, Copyright (c) 2026 AkademTech (https://akademtech.org)"


def _about(name: str, orthography: str, count: int) -> list:
    return [
        f"{name}: hyphenation patterns for {FILES[orthography][3]}",
        LICENSE,
        "Source: https://github.com/AkademTech/akademtranslit",
        "",
        f"{count} patterns, made from the rules of akademtranslit by",
        "tools/make_hyphenation.py. Do not edit: change the rules and make it again.",
        "At least 2 letters on either side; the patterns see to it themselves.",
    ]


def tex(orthography: str) -> str:
    """The file for TeX."""
    made = patterns(orthography)
    lines = _about(FILES[orthography][1], orthography, len(made))
    if orthography != "cyrillic":
        lines += [
            "",
            "The marks U+02BB and U+02BC are letters here. TeX hyphenates a word with",
            'them only if they have a \\lccode: \\lccode"02BB="02BB \\lccode"02BC="02BC',
        ]
    return "".join(f"% {line}".rstrip() + "\n" for line in lines) + "\\patterns{\n" + "\n".join(made) + "\n}\n"


def _values(pattern: str) -> tuple:
    """The letters of ``pattern``, and its values: one before each letter and
    one after the last."""
    letters, values = "", [0]
    for ch in pattern:
        if ch in "0123456789":
            values[-1] = int(ch)
        else:
            letters += ch
            values.append(0)
    return letters, values


def for_libhyphen(made: list) -> list:
    """``made`` with what libhyphen needs besides. At each letter it takes one
    pattern, that of the longest beginning of a pattern that it has read, where
    TeX takes every pattern that ends there: in ``октябрига`` it has read
    ``октябр``, the beginning and the whole of a pattern, and does not see
    ``бр``. So each beginning of a pattern gets the values of the patterns that
    end with it, as ``substrings.pl`` of libhyphen does."""
    table = dict(_values(pattern) for pattern in made)
    out = []
    for letters in sorted({letters[:end] for letters in table for end in range(1, len(letters) + 1)}):
        values = [0] * (len(letters) + 1)
        for start in range(len(letters)):
            for i, value in enumerate(table.get(letters[start:], ()), start):
                values[i] = max(values[i], value)
        if any(values):
            out.append("".join(f"{value or ''}{letter}" for value, letter in zip(values, letters + " ")).rstrip())
    return out


def dic(orthography: str) -> str:
    """The file for LibreOffice (libhyphen)."""
    made = for_libhyphen(patterns(orthography))
    head = "UTF-8\nLEFTHYPHENMIN 2\nRIGHTHYPHENMIN 2\n"
    about = "".join(f"% {line}".rstrip() + "\n" for line in _about(FILES[orthography][2], orthography, len(made)))
    return head + about + "\n".join(made) + "\n"


def files() -> dict:
    """The name of each file -> what is in it."""
    out = {}
    for orthography, (_, tex_name, dic_name, _) in FILES.items():
        out[tex_name] = tex(orthography)
        out[dic_name] = dic(orthography)
    return out


# --- a small reader -----------------------------------------------------------------


def read(text: str) -> dict:
    """The patterns of a file, TeX's or LibreOffice's: the letters of each ->
    its values, one before each letter and one after the last."""
    lines = [line for line in text.split("\n") if line and not line.startswith("%")]
    if "\\patterns{" in lines:
        lines = lines[lines.index("\\patterns{") + 1:lines.index("}")]
    else:
        lines = lines[3:]  # the encoding and the two limits
    table = {}
    for pattern in " ".join(lines).split():
        letters, values = _values(pattern)
        old = table.get(letters, values)
        table[letters] = [max(pair) for pair in zip(old, values)]
    # Every beginning of a pattern is in the table, so that places() can stop.
    for letters in list(table):
        for end in range(1, len(letters)):
            table.setdefault(letters[:end], ())
    return table


def places(word: str, table: dict, least: int = 2) -> list:
    """Where the patterns divide ``word``, with ``least`` characters or more
    on either side, as TeX does."""
    dotted = f".{word.lower()}."
    values = [0] * (len(dotted) + 1)
    for start in range(len(dotted)):
        for end in range(start + 1, len(dotted) + 1):
            found = table.get(dotted[start:end])
            if found is None:
                break
            for i, value in enumerate(found):
                values[start + i] = max(values[start + i], value)
    return [at for at in range(least, len(word) - least + 1) if values[at + 1] % 2]


def places_libhyphen(word: str, table: dict, least: int = 2) -> list:
    """:func:`places` as libhyphen reads: one pattern at each letter, that of
    the longest beginning of a pattern that ends there (:func:`for_libhyphen`)."""
    dotted = f".{word.lower()}."
    values = [0] * (len(dotted) + 1)
    start = 0
    for end in range(1, len(dotted) + 1):
        while start < end and dotted[start:end] not in table:
            start += 1
        for i, value in enumerate(table.get(dotted[start:end], ()), start):
            values[i] = max(values[i], value)
    return [at for at in range(least, len(word) - least + 1) if values[at + 1] % 2]


def compare(orthography: str, words, table=None) -> tuple:
    """``(places both find, places only the patterns find, places only
    hyphenate finds)`` for ``words`` in ``orthography``, the last two as lists
    of ``(word, place)``."""
    kind, _, dic_name, _ = FILES[orthography]
    table = table or read((FOLDER / dic_name).read_text(encoding="utf-8"))
    both, false, missed = 0, [], []
    for word in words:
        if hyphenation.cuts(word, kind, True)[1] is None:
            continue  # a letter that Uzbek does not have
        ours, theirs = set(hyphenation.marked(word, kind)), set(places(word, table))
        both += len(ours & theirs)
        false += [(word, at) for at in sorted(theirs - ours)]
        missed += [(word, at) for at in sorted(ours - theirs)]
    return both, false, missed


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--check", action="store_true", help="write nothing; exit 1 if a file differs")
    parser.add_argument("--measure", action="store_true", help="compare the patterns with hyphenate on the words of evaluation/")
    args = parser.parse_args(argv)
    if args.measure:
        words = set()
        for line in gzip.decompress(DATA.read_bytes()).decode("utf-8").split("\n"):
            cells = line.split("\t")
            if len(cells) > 3 and cells[2] == "word":
                words.add(cells[1])
        whole = sum(hyphenation.syllables(word) is not None for word in words)
        marked = sum(bool(hyphenation.marked(word, PLAIN_WORD)) for word in words)
        print(f"{len(words)} words; syllables divides {100 * whole / len(words):.1f} %, hyphenate marks {100 * marked / len(words):.1f} %")
        for orthography in FILES:
            listed = sorted({convert(word, "latin_1995", orthography) for word in words})
            both, false, missed = compare(orthography, listed)
            print(f"{orthography}: {len(listed)} words; places found by both {both}, by the patterns only {len(false)}, "
                  f"by hyphenate only {len(missed)} ({100 * len(missed) / (both + len(missed)):.2f} %)")
            # An abbreviation with a suffix has no vowel before the place: bmt|da.
            kind = FILES[orthography][0]
            odd = [(word, at) for word, at in false if any(set(some) & set(VOWELS) for some in hyphenation._sounds(word[:at], kind))]
            print(f"    by the patterns only, in words: {odd[:10]}; in abbreviations: {false[:5]}")
            print(f"    by hyphenate only: {missed[:: max(1, len(missed) // 10)][:10]}")
        return 0
    differ = []
    for name, text in files().items():
        path = FOLDER / name
        data = text.encode("utf-8")
        if args.check:
            if not path.exists() or path.read_bytes() != data:
                differ.append(name)
        else:
            path.write_bytes(data)
            print(f"wrote hyphenation/{name} ({len(data):,} bytes)")
    if differ:
        print("differ: " + ", ".join(differ) + "; run tools/make_hyphenation.py")
        return 1
    if args.check:
        print(f"ok: {len(files())} files match")
    return 0


if __name__ == "__main__":
    sys.exit(main())
