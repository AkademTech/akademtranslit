"""Check the proposed CLDR data for Uzbek against ICU and against AkademTranslit.

Usage:
    python tools/check_cldr.py GOLDEN_DIR [--write-tests]

GOLDEN_DIR holds ``inputs.json`` and ``golden-<version>.json`` from the
AkademTranslit release (the ``golden/`` folder of the repository, or the
release assets). Of several golden files, the one of the highest version is
taken. Inputs tagged ``normalize-letters`` or ``normalize-signs`` (0.10.0:
letters of other alphabets, Karakalpak, signs of romanization) test only
``normalize`` and are not Uzbek text, and those tagged
``technical-abbreviations`` or ``names`` (0.12.0) test only a word list or
``convert_name``: they are left out.

Needs PyICU (``pip install PyICU``; it needs the ICU library) and the
``akademtranslit`` package of the same version as the golden file. Neither is
a dependency of the library itself. From 0.3.0 the library's output is taken
with ``protect=False``: the transforms protect nothing. From 0.4.0 its
Cyrillic is taken with ``lexicon=False`` too: a transform has no word list.
From 0.12.0 it is taken without the closed list of technical abbreviations
that stay in Latin (``PDF``, ``HTML``) for the same reason.

What it checks:

1. Every proposed transform compiles in ICU, in both directions.
2. ``uz_Latn_1995 -> uz_Latn_2026`` and back: equal to the library on every
   golden input written in that orthography.
3. ``uz_Cyrl -> uz_Latn_2026``: equal to the existing ``uz_Cyrl-uz_Latn`` (``reference/``)
   followed by ``uz_Latn_1995 -> uz_Latn_2026``, except where the existing
   transform is ambiguous (с + ҳ) or drops ь before о. Differences from the
   library are counted by cause.
4. Round trips: Cyrillic -> 2026 -> Cyrillic, and 2026 -> 1995 -> 2026.
5. The proposed collations order the alphabet words the same way as the
   library's ``sort_key``.
6. ``proposed/uz_Cyrl-uz_Latn.xml``, the existing 1995 transform with its six
   defects fixed (CLDR ticket 1): it differs from the existing one only where
   a defect is, in both directions; the round trip Cyrillic -> 1995 ->
   Cyrillic and the count of э where the library writes е, both for the
   existing rules and the proposed ones, on the same inputs in one run.

With ``--write-tests`` it writes the test files in ``tests/``.
"""

from __future__ import annotations

import argparse
import collections
import difflib
import inspect
import json
import re
import sys
import unicodedata
from pathlib import Path

import icu

import akademtranslit as at

HERE = Path(__file__).resolve().parent.parent
FWD = icu.UTransDirection.FORWARD
REV = icu.UTransDirection.REVERSE


# golden-<version>.json, where the version is numbers with a dot between them.
_GOLDEN_NAME_RE = re.compile(r"golden-([0-9]+(?:\.[0-9]+)*)\.json")


def golden_version(path: Path) -> tuple[int, ...]:
    """The version in the name of a golden file, as numbers, so that 0.10.0 is
    after 0.9.0. A name without one stops the check: the file may be the one
    that was meant."""
    m = _GOLDEN_NAME_RE.fullmatch(path.name)
    if not m:
        raise SystemExit(f"{path}: not golden-<version>.json, with a version such as 0.10.0")
    return tuple(int(number) for number in m.group(1).split("."))


def newest_golden(golden_dir: Path) -> Path:
    """The golden file of the highest version in ``golden_dir``."""
    goldens = list(golden_dir.glob("golden-*.json"))
    if not goldens:
        raise SystemExit(f"no golden-<version>.json in {golden_dir}")
    return max(goldens, key=golden_version)


def load_rules(path: Path, tag: str) -> str:
    text = path.read_text(encoding="utf-8")
    m = re.search(r"<" + tag + r"><!\[CDATA\[(.*?)\]\]></" + tag + r">", text, re.S)
    if not m:
        raise SystemExit(f"no <{tag}> CDATA in {path}")
    return m.group(1)


def transliterator(path: Path, direction) -> icu.Transliterator:
    return icu.Transliterator.createFromRules(path.stem, load_rules(path, "tRule"), direction)


def collator(path: Path, kind: str = "standard") -> icu.RuleBasedCollator:
    """The collation of type ``kind`` in ``path``."""
    text = path.read_text(encoding="utf-8")
    found = dict(re.findall(r'<collation type="([^"]+)">\s*<cr><!\[CDATA\[(.*?)\]\]></cr>', text, re.S))
    if kind not in found:
        raise SystemExit(f"no {kind} collation in {path}")
    return icu.RuleBasedCollator(found[kind])


def nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s)


UZBEK_LATIN = set("abcdefghijklmnopqrstuvwxyzğöşçʻʼ")


# akademtranslit 0.6.1: ʼ and ʻ before a word are quotes, not letters of it,
# and two marks after o or g before a letter are one word (the turned comma and
# the tutuq belgisi). A character transform reads each mark by itself.
_QUOTES = ("ʼ ʻ before a word: quotes in the library (0.6.1), "
           "the tutuq belgisi or ʻ to a character transform")
_TWO_MARKS = ("two marks after o or g: one word in the library (0.6.1), "
              "a character transform reads each mark by itself")
_QUOTE_BEFORE_WORD_RE = re.compile(r"(?<!\w)[ʻʼ]+(?=[^\W\d_])")
_TWO_MARKS_RE = re.compile(r"[oOgGоОгГўЎғҒ][ʻʼ‘’'`´][ʻʼ‘’'`´](?=[^\W\d_])")


# akademtranslit 0.8.0: one of six marks after o or g at the end of a word
# closes a quote when a quote mark opens the word (after the start, a space or
# an opening bracket) and the end, a space or punctuation that is not a mark
# follows it. 0.9.0 pairs the quotes of a line: the mark closes the quote that
# opens before it on its line, in the same word or a later one ('Yaxshi
# boʻling' dedi), and an earlier mark after o or g is a letter's ('Sogʻ boʻl'
# dedi). A character transform reads each of them as the turned comma.
_CLOSING = ("a mark after o or g that closes a quote: a quote in the library (0.8.0; "
            "paired on its line, 0.9.0), the turned comma of oʻ gʻ to a character transform")
_QUOTE_MARKS = "'‘’ʻʼ`"
_APOSTROPHES = "ʻʼ’‘´ʹ'`"


def closing_quote(text: str) -> bool:
    """True if ``text`` has a mark after o or g that akademtranslit reads as a
    quote that closes, as the library pairs the quotes of each line (0.9.0:
    ``rules._closers``, the rule itself, so that this check explains a
    difference by the rule the library has)."""
    from akademtranslit import rules

    return bool(rules._closers(text, 0, len(text)))


def explain_marks(text: str) -> str | None:
    """The 0.6.1 and 0.8.0 word rules, if ``text`` has what they read, or None."""
    text = nfc(text)
    if _QUOTE_BEFORE_WORD_RE.search(text):
        return _QUOTES
    if _TWO_MARKS_RE.search(text):
        return _TWO_MARKS
    if closing_quote(text):
        return _CLOSING
    return None


def explain_common(text: str, got: str, lib: str) -> str | None:
    """Reasons shared by every direction, or None."""
    if text.strip() in {"ʻ", "ʼ", "'", "‘", "’"}:
        return "a lone mark outside a word"
    marks = explain_marks(text)
    if marks:
        return marks
    nfd = unicodedata.normalize("NFD", text)
    if ("\u0304" in nfd or "\u030c" in nfd) and re.search("[sScC][hH]", text):
        return ("ō ǒ: the library reads each word in its own orthography and does not count "
                "them as 2026 letters, so a word with sh or ch is read as 1995")
    if any(ch.isalpha() and ch not in UZBEK_LATIN and not ("а" <= ch <= "я" or ch in "ёўқғҳ")
           for ch in nfc(text).lower()):
        return "letters outside the Uzbek alphabet"
    return None


_MONTH_STEMS = (
    ("sentyabr", "sentabr"), ("oktyabr", "oktabr"),
    ("сентабр", "сентябр"), ("октабр", "октябр"),
)
_ROMAN_LOOKALIKE = str.maketrans("ивхлдмс", "ivxldmc")
_LIBRARY_ONLY = ("dates, month names and Roman numerals: rules of the library (0.3.2; "
                 "a numeral before a suffix, 0.5.0) that a character transform does not have")
_ROMAN_UPPER_LOOKALIKE = str.maketrans("ИВХЛДМС", "IVXLDMC")
# A Roman numeral of two letters or more before the letters of a suffix (XIXda).
_ROMAN_BEFORE_SUFFIX_RE = re.compile(r"\b[IVXLCDMИВХЛДМС]{2,}(?=[a-zа-яёўқғҳ])")

# Words with c or w (c not before h): the library leaves them as they are
# written, in every direction from Latin (0.5.0); the transforms convert
# their letters one by one.
_WORD_RE = re.compile(r"[^\W\d_]+(?:[ʻʼ’‘'][^\W\d_]+)*")
_CW_RE = re.compile(r"[wW]|[cC](?![hH])")
_CW = ("a word with c or w: the library leaves it as it is written (0.5.0), "
       "the transform converts its letters")


def without_cw(text: str, got: str, trans) -> str | None:
    """``got`` with the transform's output for each word of ``text`` that has
    c or w put back as the word is written, or None if ``text`` has none."""
    words = [m.group(0) for m in _WORD_RE.finditer(nfc(text)) if _CW_RE.search(m.group(0))]
    if not words:
        return None
    for word in words:
        converted = trans.transliterate(word)
        if converted != word:
            got = got.replace(converted, word, 1)
    return got


def _neutral(s: str) -> str:
    """``s`` without the differences that the library's lexical rules make."""
    s = nfc(s)
    # Dates: the separator after the number (hyphen, U+2011, space or U+00A0).
    s = re.sub(r"(?<=\d)[-\u2011 \u00a0](?=\w)", "", s)
    # A Roman numeral before a suffix (0.5.0): its look-alike letters, as one.
    s = _ROMAN_BEFORE_SUFFIX_RE.sub(lambda m: m.group(0).translate(_ROMAN_UPPER_LOOKALIKE), s)
    # Month names: the soft sign and the я of сентябрь and октябрь.
    low = s.lower()
    for old, new in _MONTH_STEMS:
        low = low.replace(old, new)
    low = re.sub(r"(январ|феврал|апрел|июн|июл|сентябр|октябр|ноябр|декабр)ь", r"\1", low)
    # Roman numerals: a word of the Roman letters, in either alphabet's look-alikes.
    return re.sub(r"\b[ivxlcdmивхлдмс]+\b", lambda m: m.group(0).translate(_ROMAN_LOOKALIKE), low)


def explain_library_only(got: str, lib: str) -> str | None:
    """The library's 0.3.2 lexical rules, if they are the whole difference."""
    if got != lib and _neutral(got) == _neutral(lib):
        return _LIBRARY_ONLY
    return None


def explain_latin(text: str, got: str, lib: str, trans) -> str:
    """Name the reason a Latin 1995/2026 result differs from the library."""
    common = explain_common(text, got, lib)
    if common:
        return common
    if without_cw(text, got, trans) == lib:
        return _CW
    if nfc(got) == nfc(lib):
        return "normalization form only (the transform outputs NFC)"
    if got.lower() == lib.lower():
        return "case: the library re-cases mixed-case words, the transform keeps each letter's case"
    return "unexplained"


# Inputs that test only normalize (0.10.0: letters of other alphabets,
# Karakalpak, signs of romanization) are not Uzbek text; those of 0.12.0 test
# only the closed list of technical abbreviations, and names for convert_name.
LEFT_OUT = frozenset({"normalize-letters", "normalize-signs", "technical-abbreviations", "names"})


def uzbek_cases(inputs: dict) -> list[dict]:
    """The golden inputs the check reads: all but those that test only normalize or a word list."""
    return [c for c in inputs["cases"] if not LEFT_OUT & set(c["tags"])]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("golden_dir", type=Path)
    ap.add_argument("--write-tests", action="store_true")
    args = ap.parse_args()

    inputs = json.loads((args.golden_dir / "inputs.json").read_text(encoding="utf-8"))
    golden = json.loads(newest_golden(args.golden_dir).read_text(encoding="utf-8"))
    if golden["library_version"] != at.__version__:
        raise SystemExit(f"golden {golden['library_version']} != installed {at.__version__}")
    results = golden["results"]
    # The transforms protect nothing (URLs, tokens such as pH), so they are
    # compared with the library's output without protected spans:
    # protect=False, from akademtranslit 0.3.0.
    unprotected = {"protect": False} if "protect" in inspect.signature(at.convert).parameters else {}
    # A transform is rules over characters and has no word list, so it is
    # compared with the library's rules alone: lexicon=False, from
    # akademtranslit 0.4.0 (its Latin -> Cyrillic table of stems).
    rules_only = {"lexicon": False} if "lexicon" in inspect.signature(at.convert).parameters else {}
    # Nor has it the list of technical abbreviations that the library keeps in
    # Latin (akademtranslit 0.12.0: PDF, HTML). No argument of convert turns
    # that list off, so the rule is taken out here, for this process.
    if hasattr(at, "technical_abbreviation"):
        at.technical_abbreviation = lambda *_args: None

    def lib_row(text: str, r: dict) -> dict:
        if not unprotected:
            return r
        r = dict(r)
        r["to_latin_2026"] = at.to_latin(text, variant="latin_2026", **unprotected)
        r["to_latin_1995"] = at.to_latin(text, variant="latin_1995", **unprotected)
        r["to_cyrillic"] = at.to_cyrillic(text, **unprotected, **rules_only)
        return r

    cases = [(c["id"], c["text"], lib_row(c["text"], results[c["id"]])) for c in uzbek_cases(inputs)]

    t = HERE / "transforms"
    l95_26 = transliterator(t / "uz_Latn_1995-uz_Latn_2026.xml", FWD)
    l26_95 = transliterator(t / "uz_Latn_1995-uz_Latn_2026.xml", REV)
    c_26 = transliterator(t / "uz_Cyrl-uz_Latn_2026.xml", FWD)
    l26_c = transliterator(t / "uz_Cyrl-uz_Latn_2026.xml", REV)
    # The existing CLDR transform, from reference/ (a copy of CLDR main), so the
    # baseline does not depend on the CLDR version inside the installed ICU.
    old_c_l = transliterator(HERE / "reference" / "uz_Cyrl-uz_Latn.xml", FWD)
    old_l_c = transliterator(HERE / "reference" / "uz_Cyrl-uz_Latn.xml", REV)

    # 2026 inputs: the golden ones, plus the library's 2026 output for every
    # Cyrillic and 1995 golden input (ids prefixed with "d"). Expected values
    # come from the library.
    cases26: list[tuple[str, str, str, str]] = []
    seen26: set[str] = set()
    def one_latin_orthography(text: str) -> bool:
        # A text with a 2026 letter and a 1995 word (Gödel ... oʻqitiladi) is
        # not a 2026 input; the library reads each word in its own orthography.
        if not hasattr(at, "script_spans"):
            return True
        return all(kind != "latin_1995" for _piece, kind in at.script_spans(text))

    for cid, text, r in cases:
        if r["detect_script"] == "latin_2026" and r["script_class"] != "mixed" \
                and one_latin_orthography(text):
            cases26.append((cid, text, r["to_latin_1995"], r["to_cyrillic"]))
            seen26.add(text)
    for cid, text, r in cases:
        if r["detect_script"] in ("cyrillic", "latin_1995") and r["script_class"] == "latin" \
                or r["detect_script"] == "cyrillic" and r["script_class"] == "cyrillic":
            y = r["to_latin_2026"]
            if y in seen26 or at.script_class(y) != "latin" or not any(ch.isalpha() for ch in y):
                continue
            seen26.add(y)
            cases26.append(("d" + cid, y, at.convert(y, source="latin_2026", target="latin_1995", **unprotected),
                            at.convert(y, source="latin_2026", target="cyrillic", **unprotected, **rules_only)))

    report: list[str] = [f"ICU {icu.ICU_VERSION}, Unicode {icu.UNICODE_VERSION}, "
                         f"akademtranslit {at.__version__}, {len(cases)} golden inputs, "
                         f"{len(cases26)} inputs in the 2026 orthography (golden and derived)", ""]
    failures = 0

    def section(title: str) -> None:
        report.append(f"## {title}")

    # 2. 1995 <-> 2026 against the library.
    section("1995 -> 2026 and 2026 -> 1995 against the library")
    tests_95_26, tests_26_95 = [], []
    rows_95 = [(cid, text, r["to_latin_2026"]) for cid, text, r in cases
               if r["detect_script"] == "latin_1995" and r["script_class"] != "mixed"]
    rows_26 = [(cid, text, exp95) for cid, text, exp95, _cyr in cases26]
    for direction, rows, trans, store in (
        ("1995->2026", rows_95, l95_26, tests_95_26),
        ("2026->1995", rows_26, l26_95, tests_26_95),
    ):
        n = 0
        kinds: collections.Counter[str] = collections.Counter()
        for cid, text, lib in rows:
            n += 1
            got = trans.transliterate(text)
            store.append((cid, text, got))
            if got == lib:
                continue
            kind = explain_latin(text, got, lib, trans)
            kinds[kind] += 1
            report.append(f"- {direction} {cid} [{kind}]: {text!r} -> CLDR {got!r}, library {lib!r}")
        report.append(f"{direction}: {n} inputs, {sum(kinds.values())} differ — " +
                      (", ".join(f"{k}: {v}" for k, v in kinds.most_common()) or "none"))
        failures += kinds["unexplained"]
    report.append("")

    # 3. Cyrillic -> 2026: consistency with the existing transform, and the library.
    section("Cyrillic -> 2026")
    tests_c_26 = []
    chain_diff = []
    causes: collections.Counter[str] = collections.Counter()
    lib_diff = []
    for cid, text, r in cases:
        if r["detect_script"] != "cyrillic" or r["script_class"] == "mixed":
            continue
        got = c_26.transliterate(text)
        tests_c_26.append((cid, text, got))
        via_old = l95_26.transliterate(old_c_l.transliterate(text))
        if got != via_old:
            chain_diff.append((cid, text, got, via_old))
        lib = r["to_latin_2026"]
        if got != lib:
            low = text.lower()
            if explain_marks(text):
                cause = explain_marks(text)
            elif "сҳ" in low:
                cause = "с+ҳ"
            elif "ц" in low:
                cause = "ц: library ts/s by position, CLDR ts"
            elif "ъ" in low:
                cause = "ъ: library drops it before е ё ю я after a consonant and after ў"
            elif any(ch.isupper() for ch in text) and got.lower() == lib.lower():
                cause = "case"
            elif explain_library_only(got, lib):
                cause = _LIBRARY_ONLY
            elif set(low) & set("щыңәөүһ"):
                cause = "letters outside the Uzbek alphabet (щ ы and others): the library folds them, CLDR keeps them"
            else:
                cause = "other"
            causes[cause] += 1
            lib_diff.append((cid, text, got, lib, cause))
    report.append(f"inputs: {len(tests_c_26)}")
    report.append(f"differs from existing uz_Cyrl-uz_Latn + 1995->2026: {len(chain_diff)}")
    for cid, text, got, via in chain_diff:
        report.append(f"- {cid}: {text!r} -> new {got!r}, via existing {via!r}")
    report.append(f"differs from the library: {len(lib_diff)} — " +
                  ", ".join(f"{k}: {v}" for k, v in causes.most_common()))
    for cid, text, got, lib, cause in lib_diff:
        report.append(f"- {cid} [{cause}]: {text!r} -> CLDR {got!r}, library {lib!r}")
    unexplained = [d for d in chain_diff
                   if "сҳ" not in d[1].lower() and "ьо" not in d[1].lower()
                   and d[2].lower() != d[3].lower()]
    report.append("  (expected: с + ҳ, which the existing transform writes as the digraph sh; "
                  "ь before о, now y; and a single capital Е Ё Ю Я Ц, now Ye Yo Yu Ya Ts)")
    failures += len(unexplained) + causes["other"]
    report.append("")

    # 4. Round trips.
    section("Round trips")
    rt_bad = []
    old_ok = 0
    for cid, text, got in tests_c_26:
        back = l26_c.transliterate(got)
        old_back = old_l_c.transliterate(old_c_l.transliterate(text))
        old_ok += old_back == text
        if back != text:
            rt_bad.append((cid, text, got, back, old_back))
    report.append(f"Cyrillic -> 2026 -> Cyrillic: {len(tests_c_26) - len(rt_bad)} of {len(tests_c_26)} come back unchanged "
                  f"(the existing Cyrillic -> 1995 -> Cyrillic: {old_ok})")
    for cid, text, got, back, old_back in rt_bad:
        report.append(f"- {cid}: {text!r} -> {got!r} -> {back!r} (existing 1995 round trip: {old_back!r})")
    rt26 = alias = apostrophe = closing = 0
    for cid, text, got in tests_26_95:
        back = l95_26.transliterate(got)
        if back != nfc(text):
            if set(unicodedata.normalize("NFD", text)) & {"\u0304", "\u030c", "\u0326"}:
                alias += 1
                continue
            if closing_quote(nfc(text)):
                # A mark after o or g that closes a quote (0.8.0): 2026 -> 1995
                # reads it as the turned comma of oʻ gʻ, so it comes back as ö ğ.
                closing += 1
                report.append(f"- 2026 round trip {cid} [{_CLOSING}]: "
                              f"{text!r} -> {got!r} -> {back!r}")
                continue
            if back == nfc(text).replace("'", "ʼ"):
                # A word with c or w keeps its ' in the library's 2026 output
                # (0.5.0); the transforms write every ' as ʼ.
                apostrophe += 1
                report.append(f"- 2026 round trip {cid} [an apostrophe written ', which the transforms write ʼ]: "
                              f"{text!r} -> {got!r} -> {back!r}")
                continue
            rt26 += 1
            report.append(f"- 2026 round trip {cid}: {text!r} -> {got!r} -> {back!r}")
    report.append(f"2026 -> 1995 -> 2026: {len(tests_26_95) - rt26 - alias - apostrophe - closing} of {len(tests_26_95)} come back unchanged; "
                  f"{alias} more are the spellings ō ǒ ș, which come back as ö ş; "
                  f"{apostrophe} more: an apostrophe written ', which comes back as ʼ; "
                  f"{closing} more: a mark after o or g that closes a quote, which comes back as ö ğ")
    failures += rt26
    report.append("")

    # 2026 -> Cyrillic against the library and the existing 1995 -> Cyrillic.
    section("2026 -> Cyrillic")
    tests_26_c = []
    lc: collections.Counter[str] = collections.Counter()
    for cid, text, _exp95, lib in cases26:
        got = l26_c.transliterate(text)
        tests_26_c.append((cid, text, got))
        if got == lib:
            continue
        low = text.lower()
        common = explain_common(text, got, lib)
        fixed = without_cw(text, got, l26_c)
        if common:
            cause = common
        elif fixed == lib:
            cause = _CW
        elif fixed is not None and explain_library_only(fixed, lib):
            cause = _CW + "; and " + _LIBRARY_ONLY
        elif "ts" in low:
            cause = "ts: the library reads т + с before an Uzbek suffix, CLDR always ц"
        elif got.lower() == lib.lower():
            cause = "case"
        elif explain_library_only(got, lib):
            cause = _LIBRARY_ONLY
        else:
            cause = "unexplained"
        lc[cause] += 1
        report.append(f"- {cid} [{cause}]: {text!r} -> CLDR {got!r}, library {lib!r}")
    report.append(f"2026 -> Cyrillic: {len(tests_26_c)} inputs, {sum(lc.values())} differ from the library — " +
                  (", ".join(f"{k}: {v}" for k, v in lc.most_common()) or "none"))
    failures += lc["unexplained"]
    report.append("")

    # 6. Ticket 1: the existing 1995 transform with its six defects fixed.
    section("Ticket 1: proposed/uz_Cyrl-uz_Latn.xml (1995) against the existing transform")
    new_c_l = transliterator(HERE / "proposed" / "uz_Cyrl-uz_Latn.xml", FWD)
    new_l_c = transliterator(HERE / "proposed" / "uz_Cyrl-uz_Latn.xml", REV)
    tests_c_95, tests_95_c = [], []
    fwd_kinds: collections.Counter[str] = collections.Counter()
    rt_old = rt_new = n_cyr = 0
    for cid, text, r in cases:
        if r["detect_script"] != "cyrillic" or r["script_class"] == "mixed":
            continue
        n_cyr += 1
        old, new = old_c_l.transliterate(text), new_c_l.transliterate(text)
        tests_c_95.append((cid, text, new))
        rt_old += old_l_c.transliterate(old) == text
        rt_new += new_l_c.transliterate(new) == text
        if old == new:
            continue
        low = text.lower()
        if "сҳ" in low:
            kind = "3: с + ҳ"
        elif "ьо" in low:
            kind = "6: ь before о"
        elif old.lower() == new.lower():
            kind = "4: a capital written with two letters"
        else:
            kind = "unexplained"
        fwd_kinds[kind] += 1
        report.append(f"- Cyrillic -> 1995 {cid} [{kind}]: {text!r} -> existing {old!r}, proposed {new!r}")
    report.append(f"Cyrillic -> 1995: {n_cyr} inputs, {sum(fwd_kinds.values())} differ from the existing transform — " +
                  (", ".join(f"{k}: {v}" for k, v in sorted(fwd_kinds.items())) or "none"))
    report.append(f"Cyrillic -> 1995 -> Cyrillic: existing {rt_old} of {n_cyr} come back unchanged, proposed {rt_new} of {n_cyr}")
    failures += fwd_kinds["unexplained"]

    def e_for_ye(got: str, lib: str) -> bool:
        """An э (Э) where the library writes е (Е): defect 1."""
        for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, got, lib, autojunk=False).get_opcodes():
            if tag == "replace" and set(got[i1:i2]) & set("эЭ") and set(lib[j1:j2]) & set("еЕ"):
                return True
        return False

    rev_kinds: collections.Counter[str] = collections.Counter()
    n_lat = e_old = e_new = 0
    for cid, text, r in cases:
        if r["detect_script"] != "latin_1995" or r["script_class"] == "mixed" \
                or not any(ch.isalpha() for ch in text):
            continue
        n_lat += 1
        old, new = old_l_c.transliterate(text), new_l_c.transliterate(text)
        tests_95_c.append((cid, text, new))
        lib = r["to_cyrillic"]
        e_old += e_for_ye(old, lib)
        e_new += e_for_ye(new, lib)
        if old == new:
            continue
        if re.search("[oOgG][ʼ‘’'`´ʹ]", text):
            kind = "5: an apostrophe after o or g"
        elif re.search("[yY][oO]ʻ", text):
            kind = "2: y before oʻ"
        elif "sʼh" in text.lower():
            kind = "3: s + ʼ + h"
        elif old.replace("э", "е").replace("Э", "Е") == new.replace("э", "е").replace("Э", "Е"):
            kind = "1: e after a consonant"
        else:
            kind = "unexplained"
        rev_kinds[kind] += 1
        report.append(f"- 1995 -> Cyrillic {cid} [{kind}]: {text!r} -> existing {old!r}, proposed {new!r}")
    report.append(f"1995 -> Cyrillic: {n_lat} inputs with letters, {sum(rev_kinds.values())} differ from the existing transform — " +
                  (", ".join(f"{k}: {v}" for k, v in sorted(rev_kinds.items())) or "none"))
    report.append(f"э where the library writes е (defect 1): existing {e_old} of {n_lat}, proposed {e_new} of {n_lat}")
    failures += rev_kinds["unexplained"]
    report.append("")

    # 5. Collation.
    section("Collation against the library's sort_key")
    col = HERE / "collation"
    uz = collator(col / "uz.xml", "standard")
    uz_trad = collator(col / "uz.xml", "traditional")
    uz_cyrl = collator(col / "uz_Cyrl.xml")
    for c in (uz, uz_trad, uz_cyrl):
        c.setStrength(icu.Collator.PRIMARY)
    singles_1995 = {x for x in at.LATIN_1995_ALPHABET if len(x) == 1}

    def only_alphabet(w: str, key: str) -> bool:
        if key == "latin_2026":
            return set(w) <= set(at.LATIN_2026_ALPHABET) | {at.TUTUQ}
        if key == "latin_1995":
            rest = w
            for unit in ("oʻ", "gʻ", "sʼh", "sh", "ch"):
                rest = rest.replace(unit, "")
            return set(rest) <= singles_1995 | {at.TUTUQ}
        return set(w) <= set(at.CYRILLIC_ALPHABET)

    words: dict[str, set[str]] = {k: set() for k in ("latin_2026", "latin_1995", "cyrillic")}
    for _cid, _text, r in cases:
        for key, field in (("latin_2026", "to_latin_2026"), ("latin_1995", "to_latin_1995"),
                           ("cyrillic", "to_cyrillic")):
            for w in re.findall(r"[^\W\d_]+(?:[ʻʼ][^\W\d_]+)*ʻ?", r[field].lower()):
                # A "word" that begins with ʼ or ʻ is a word in quotes, which
                # the library's sort_key reads without them (0.6.1): no entry
                # of a sorted word list.
                if w[:1] not in "ʻʼ" and only_alphabet(w, key):
                    words[key].add(w)
    sort_lists = {}
    for key, c, label in (("latin_2026", uz, "standard"), ("latin_1995", uz_trad, "traditional"),
                          ("cyrillic", uz_cyrl, "")):
        ws = sorted(words[key])
        lib = sorted(ws, key=lambda w: at.sort_key(w, key))
        cl = sorted(ws, key=c.getSortKey)
        bad = 0
        for a, b in zip(lib, lib[1:]):
            lw = at.sort_key(a, key)[0] < at.sort_key(b, key)[0]
            if lw and c.compare(a, b) > 0:
                bad += 1
                report.append(f"- {key} {label}: library {a!r} < {b!r}, ICU the other way")
        sort_lists[(key, label)] = cl
        name = f"{key}" + (f" ({label} collation)" if label else "")
        report.append(f"{name}: {len(ws)} words, {bad} order differences")
        failures += bad
    report.append("")

    # The test files: written with --write-tests, otherwise compared.
    files: dict[str, str] = {}

    def esc(x: str) -> str:
        return (x.replace("\\", "\\\\").replace("\t", "\\t")
                 .replace("\n", "\\n").replace("\r", "\\r"))

    def tsv(rows) -> str:
        head = "# id\tsource\texpected  (backslash escapes: \\\\ \\t \\n \\r)\n"
        return head + "".join(f"{cid}\t{esc(src)}\t{esc(exp)}\n" for cid, src, exp in rows)

    files["uz-Latn-2026-t-uz-latn-1995.tsv"] = tsv(tests_95_26)
    files["uz-Latn-1995-t-uz-latn-2026.tsv"] = tsv(tests_26_95)
    files["uz-Latn-2026-t-uz-cyrl.tsv"] = tsv(tests_c_26)
    files["uz-Cyrl-t-uz-latn-2026.tsv"] = tsv(tests_26_c)
    files["uz-Latn-t-uz-cyrl.tsv"] = tsv(tests_c_95)
    files["uz-Cyrl-t-uz-latn.tsv"] = tsv(tests_95_c)

    # The same cases in CLDR's common/testData/transforms format: source TAB
    # expected, no header; cases with a tab or a line break are left out.
    def cldr(rows) -> str:
        seen, lines = set(), []
        for _cid, src, exp in rows:
            if any(ch in src + exp for ch in "\t\n\r") or src in seen or not src.strip():
                continue
            seen.add(src)
            lines.append(f"{src}\t{exp}\n")
        return "".join(lines)

    files["cldr/uz-Latn-2026-t-uz-Latn-1995.txt"] = cldr(tests_95_26)
    files["cldr/uz-Latn-1995-t-uz-Latn-2026.txt"] = cldr(tests_26_95)
    files["cldr/uz-Latn-2026-t-uz-Cyrl.txt"] = cldr(tests_c_26)
    files["cldr/uz-Cyrl-t-uz-Latn-2026.txt"] = cldr(tests_26_c)
    files["cldr/uz-Latn-t-uz-Cyrl.txt"] = cldr(tests_c_95)
    files["cldr/uz-Cyrl-t-uz-Latn.txt"] = cldr(tests_95_c)
    for key, label, name in (("latin_2026", "standard", "collation-uz-latn-2026.txt"),
                             ("latin_1995", "traditional", "collation-uz-latn-1995.txt"),
                             ("cyrillic", "", "collation-uz-cyrl.txt")):
        files[name] = "\n".join(sort_lists[(key, label)]) + "\n"
    out = HERE / "tests"
    if args.write_tests:
        (out / "cldr").mkdir(parents=True, exist_ok=True)
        for name, body in files.items():
            with (out / name).open("w", encoding="utf-8", newline="\n") as f:
                f.write(body)
    else:
        def read(path: Path) -> str:
            with path.open(encoding="utf-8", newline="") as f:
                return f.read()

        stale = [n for n, body in files.items() if not (out / n).exists() or read(out / n) != body]
        report.append(f"test files in tests/: {len(files) - len(stale)} of {len(files)} match"
                      + (f"; differ: {', '.join(stale)}" if stale else ""))
        failures += len(stale)
        report.append("")

    report.append(f"RESULT: {'ok' if failures == 0 else f'{failures} unexplained difference(s)'}")
    print("\n".join(report))
    if args.write_tests:
        with (out / "check-report.txt").open("w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(report) + "\n")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
