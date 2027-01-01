#!/usr/bin/env python3
"""Test vectors for the JavaScript port that the golden file does not hold.

    .venv/bin/python js/tools/make-fixtures.py           # write the fixtures
    .venv/bin/python js/tools/make-fixtures.py --check   # exit 1 if one differs

The library is imported from ``src/`` of this repository, as
``tools/golden.py`` imports it, and its output is written under
``js/test/fixtures/``. Each file is program output: never edit one by hand.

``migration-<version>.json``
    ``migration_report(text)`` and ``migration_report(text, protect=False)``
    for every input of ``golden/inputs.json``.
``options-<version>.json``
    The calls the golden file does not make -- ``protect=False``, a
    ``Protect`` with terms, the ``strip_*`` options, ``homoglyph_spans``,
    ``lexicon=False`` (what the port gives without the table) -- on every
    input of ``golden/inputs.json``.
``traps-<version>.json``
    Inputs that the golden inputs lack and on which a JavaScript port is
    likely to differ (characters outside the BMP, the characters Python's
    ``re.IGNORECASE`` and ``str.isspace()`` treat specially, numbers that are
    letters to ``re``, special casing), through every golden field and every
    call above; and calls that raise, with the exception they raise.
``tables-<version>.json``
    The library's tables, for comparison with the port's constants.
``russian-<version>.json``
    ``russian_spans(text)`` and ``to_latin(text, "latin_1995",
    skip_russian=True)`` for every sentence of
    ``evaluation/russian-2026-12/sentences.tsv`` (0.9.0, when the port got
    them); and ``russian_spans(text)`` for ``one-word.tsv`` there (0.16.0).
``english-<version>.json``
    ``english_spans(text)`` and ``to_cyrillic(text, skip_english=True)`` for
    every row of ``evaluation/english-2026-12/sentences.tsv`` (0.11.0); and
    for the texts of ``tests/english_samples.py``, with single English words,
    what each call with ``skip_english=True`` gives (0.18.0).
``documents-<version>.json``
    The documents of ``tests/document_samples.py`` (0.11.0), and the workbooks
    of ``tests/workbook_samples.py`` and ``tests/program_workbooks.py`` and the
    books of ``tests/page_samples.py`` (0.12.0): the parts of each, the
    arguments, and what ``convert_document``
    makes of them: the parts that changed and the report, or the code and the
    message of the error. The parts as text, since the two languages compress
    differently. ``texts`` has the files that are texts: HTML pages, and those
    of ``tests/text_samples.py`` (0.12.0). ``replaced`` of each has what
    ``document_texts`` reads, and what ``replace_in_document`` makes with some
    of its words (0.14.0). ``formula_words`` has what is a word in a formula
    of Word, and the documents and texts of ``tests/mend_documents.py`` are
    converted with ``mend=True`` (0.18.0).
``forms-<version>.json``
    ``stems`` and ``is_form`` (0.12.0): the grammar and its lists, the pairs
    of ``tests/form_samples.py``, and the stems of every 40th word of
    ``evaluation/lexuz-2026-12`` among its frequent words.
``names-<version>.json``
    ``convert_name`` on the names of ``tests/name_samples.py``, in three cases,
    with endings and in both Latin alphabets (0.13.0).
``hyphenation-<version>.json``
    ``syllables(text)`` and ``hyphenate(text, "|")`` (0.13.0) for the words and
    texts of ``tests/hyphenation_samples.py`` and every 60th word of
    ``evaluation/lexuz-2026-12``, in the three orthographies.
``mend-<version>.json``
    What ``mend_detailed`` changes in the texts of ``tests/mend_samples.py``
    and of ``evaluation/mend-2026-12``, and in random ones, without options,
    with ``lines``, with ``words`` and with both; and the closed classes of
    ``akademtranslit.mend`` (0.18.0).
``unicode-<unidata version>.json``
    Python's view of every code point: the character classes of ``str`` and
    ``re`` the library relies on, case mappings and NFC, NFKC and NFKD of
    single code points; and the code points the Unicode version leaves
    unassigned, where another Unicode version may differ.

Every file has a header with the library version, the rules version and the
SHA-256 of the inputs it was made from.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import importlib
import io
import itertools
import json
import re
import sys
import unicodedata
import warnings
import zipfile
from pathlib import Path

JS = Path(__file__).resolve().parent.parent
REPO = JS.parent
FIXTURES = JS / "test" / "fixtures"
INPUTS = REPO / "golden" / "inputs.json"
SENTENCES = REPO / "evaluation" / "russian-2026-12" / "sentences.tsv"
ONE_WORD = REPO / "evaluation" / "russian-2026-12" / "one-word.tsv"
LEXUZ = REPO / "evaluation" / "lexuz-2026-12" / "lexuz-core-2026-12-06.tsv.gz"
ENGLISH_SENTENCES = REPO / "evaluation" / "english-2026-12" / "sentences.tsv"

sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(REPO / "tests"))

import akademtranslit as lib  # noqa: E402
import code_samples  # noqa: E402  tests/code_samples.py
import document_samples  # noqa: E402  tests/document_samples.py
import english_samples  # noqa: E402  tests/english_samples.py
import form_samples  # noqa: E402  tests/form_samples.py
import golden  # noqa: E402  tools/golden.py: the golden fields, as the golden file has them
import hyphenation_samples  # noqa: E402  tests/hyphenation_samples.py
import kept_samples  # noqa: E402  tests/kept_samples.py
import limit_samples  # noqa: E402  tests/limit_samples.py
import mend_documents  # noqa: E402  tests/mend_documents.py
import mend_samples  # noqa: E402  tests/mend_samples.py
import name_samples  # noqa: E402  tests/name_samples.py
import page_samples  # noqa: E402  tests/page_samples.py
import program_workbooks  # noqa: E402  tests/program_workbooks.py
import text_samples  # noqa: E402  tests/text_samples.py
import workbook_samples  # noqa: E402  tests/workbook_samples.py
from akademtranslit import forms as lib_forms  # noqa: E402
from akademtranslit import parts as lib_parts  # noqa: E402
from akademtranslit import rules as lib_rules  # noqa: E402
from akademtranslit.documents import DocumentError, convert_document, document_texts, replace_in_document  # noqa: E402

golden.lib = lib

ORTHOGRAPHIES = ("cyrillic", "latin_1995", "latin_2026")

# --- serialisation -------------------------------------------------------------------


def dump(obj, compact: bool = False) -> bytes:
    """Like the golden files, but keys keep their order: the order of a
    migration_report dict is part of the result. The two large tables are
    written ``compact``, without whitespace."""
    if compact:
        text = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    else:
        text = json.dumps(obj, ensure_ascii=False, indent=1)
    return (text + "\n").encode("utf-8")


#: The calls of extra_fields() that options-<version>.json makes on every
#: golden input; traps-<version>.json makes all of them.
OPTION_FIELDS = (
    "convert_auto_to_cyrillic_protect_false",
    "convert_auto_to_latin_1995_protect_false",
    "convert_auto_to_latin_2026_protect_false",
    "convert_terms_to_cyrillic",
    "segments_terms",
    "segments_terms_ci",
    "validate_cyrillic_protect_false",
    "validate_latin_1995_protect_false",
    "validate_latin_2026_protect_false",
    "normalize_apostrophes_unicode_strip_both",
    "normalize_apostrophes_ascii_strip_invisible",
    "normalize_apostrophes_unicode_strip_stress",
    "homoglyph_spans",
    "to_cyrillic_lexicon_false",
    "convert_auto_to_cyrillic_lexicon_false",
    "convert_latin_2026_to_cyrillic_lexicon_false",
    "validate_cyrillic_lexicon_false",
    "validate_counts_cyrillic",
    "validate_counts_latin_1995",
    "validate_counts_latin_2026",
    "validate_cyrillic_codes_shown",
    "validate_latin_1995_codes_shown",
    "validate_latin_2026_codes_shown",
    # 0.9.0: convert_detailed in full, with the defaults and with every option
    # changed, and skip_russian, which the port has since 0.9.0.
    "convert_detailed_full_to_cyrillic",
    "convert_detailed_full_to_latin_1995",
    "convert_detailed_full_to_latin_2026",
    "convert_detailed_options_to_cyrillic",
    "convert_detailed_options_to_latin_1995",
    "convert_detailed_options_to_latin_2026",
    "convert_skip_russian_to_cyrillic",
    "convert_skip_russian_to_latin_1995",
    "convert_skip_russian_to_latin_2026",
    "to_latin_skip_russian_latin_1995",
    # 0.11.0: english_spans and skip_english.
    "english_spans",
    "convert_skip_english_to_cyrillic",
    "convert_skip_english_to_latin_1995",
    "convert_skip_english_to_latin_2026",
)

#: The codes of validate(..., codes=...) in the fields above (0.7.0): all but
#: the four that an integrator leaves out before the target orthography is
#: chosen. The port's test has them too (test/support.js, SHOWN_CODES).
SHOWN_CODES = tuple(
    code for code in lib.checks.CODES if code not in ("invisible", "decomposed", "latin-1995-word", "latin-2026-word")
)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def plain(value):
    """Tuples to lists, recursively, as JSON writes them anyway."""
    if isinstance(value, (list, tuple)):
        return [plain(item) for item in value]
    if isinstance(value, dict):
        return {key: plain(item) for key, item in value.items()}
    return value


def outcome(call):
    """The value of ``call()``, or ``{"error": name}``: an error is an output too."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", FutureWarning)
        try:
            return plain(call())
        except Exception as exc:  # recorded, not raised
            return {"error": type(exc).__name__}


def header(kind: str, inputs: bytes) -> dict:
    return {
        "schema": f"akademtranslit-js-fixture-{kind}/1",
        "library_version": lib.__version__,
        "rules_version": lib.RULES_VERSION,
        "inputs_sha256": sha256(inputs),
        "made_by": "js/tools/make-fixtures.py",
    }


# --- the calls the golden file does not make ---------------------------------------

#: Terms for the Protect calls: an ASCII name, a Cyrillic one and one outside the BMP.
TERMS = ("AslMatn", "Ўзбек", "\U0001d400\U0001d401C", "ToshDU")

#: Terms with i, I, İ and ı, which re.IGNORECASE reads as one letter, and k and s,
#: which match the Kelvin sign and long s (0.5.0, case_insensitive=True). The
#: port's test has them too (test/support.js, DOTTED_TERMS).
DOTTED_TERMS = ("bilim", "Kitob", "ıştır", "SİNOV")


def extra_fields() -> dict:
    """Field name -> function of the text, for the calls the golden file lacks."""
    terms = lib.Protect(terms=TERMS)
    out = {}
    for target in ORTHOGRAPHIES:
        out[f"convert_auto_to_{target}_protect_false"] = (
            lambda text, t=target: lib.convert(text, target=t, protect=False)
        )
    out["convert_terms_to_cyrillic"] = lambda text: lib.convert(text, target="cyrillic", protect=terms)
    out["convert_tags_latin_1995_to_cyrillic"] = lambda text: lib.convert(text, "uz-Latn-1995", "uz-Cyrl")
    out["to_latin_tag_latin_1995"] = lambda text: lib.to_latin(text, variant="uz-Latn-1995")
    out["to_cyrillic_protect_false"] = lambda text: lib.to_cyrillic(text, protect=False)
    out["segments_protect_false"] = lambda text: lib.segments(text, protect=False)
    out["segments_terms"] = lambda text: lib.segments(text, terms)
    # 0.5.0: terms in any case.
    terms_ci = lib.Protect(terms=TERMS, case_insensitive=True)
    dotted = lib.Protect(terms=DOTTED_TERMS, case_insensitive=True)
    out["convert_terms_ci_to_cyrillic"] = lambda text: lib.convert(text, target="cyrillic", protect=terms_ci)
    out["segments_terms_ci"] = lambda text: lib.segments(text, terms_ci)
    out["segments_dotted_terms_ci"] = lambda text: lib.segments(text, dotted)
    out["segments_no_tokens_no_paths"] = lambda text: lib.segments(text, lib.Protect(tokens=False, paths=False))
    out["segments_placeholders_only"] = lambda text: lib.segments(
        text,
        lib.Protect(urls=False, emails=False, dois=False, markup=False, paths=False, tokens=False),
    )
    for orthography in ORTHOGRAPHIES:
        out[f"validate_{orthography}_protect_false"] = (
            lambda text, o=orthography: lib.validate(text, o, protect=False)
        )
    out["validate_tag_cyrillic"] = lambda text: lib.validate(text, "UZ_cyrl")
    out["sort_key_tag_latin_2026"] = lambda text: lib.sort_key(text, "uz-2026")[0]
    out["sort_key_text_latin_1995"] = lambda text: lib.sort_key(text, "latin_1995")[1]
    out["normalize_apostrophes_unicode_strip_both"] = lambda text: lib.normalize_apostrophes(
        text, strip_invisible=True, strip_stress=True
    )
    out["normalize_apostrophes_ascii_strip_invisible"] = lambda text: lib.normalize_apostrophes(
        text, "ascii", strip_invisible=True
    )
    out["normalize_apostrophes_unicode_strip_stress"] = lambda text: lib.normalize_apostrophes(
        text, strip_stress=True
    )
    out["homoglyph_spans"] = lib.homoglyph_spans
    # Without the table of stems (0.4.0): what the port gives by default.
    out["to_cyrillic_lexicon_false"] = lambda text: lib.to_cyrillic(text, lexicon=False)
    out["convert_auto_to_cyrillic_lexicon_false"] = lambda text: lib.convert(text, target="cyrillic", lexicon=False)
    out["convert_latin_2026_to_cyrillic_lexicon_false"] = lambda text: lib.convert(
        text, "latin_2026", "cyrillic", lexicon=False
    )
    out["validate_cyrillic_lexicon_false"] = lambda text: lib.validate(text, "cyrillic", lexicon=False)
    # 0.7.0: the counts, and the findings of some codes only.
    for orthography in ORTHOGRAPHIES:
        out[f"validate_counts_{orthography}"] = lambda text, o=orthography: lib.validate_counts(text, o)
        out[f"validate_{orthography}_codes_shown"] = (
            lambda text, o=orthography: lib.validate(text, o, codes=SHOWN_CODES)
        )
    # 0.9.0: convert_detailed in full (the golden file has it in short), with
    # the defaults and with every option changed; skip_russian.
    for target in ORTHOGRAPHIES:
        out[f"convert_detailed_full_to_{target}"] = lambda text, t=target: full(lib.convert_detailed(text, target=t))
        out[f"convert_detailed_options_to_{target}"] = lambda text, t=target: full(
            lib.convert_detailed(
                text, target=t, protect=False, lexicon=False, fold=True, skip_russian=True, skip_english=True, dates=False
            )
        )
        out[f"convert_skip_russian_to_{target}"] = lambda text, t=target: lib.convert(text, target=t, skip_russian=True)
        # 0.11.0: skip_english (above too), and the passages.
        out[f"convert_skip_english_to_{target}"] = lambda text, t=target: lib.convert(text, target=t, skip_english=True)
    out["to_latin_skip_russian_latin_1995"] = lambda text: lib.to_latin(text, "latin_1995", skip_russian=True)
    out["english_spans"] = lib.english_spans
    # 0.12.0: convert_name from an orthography that is given.
    for source, target in (("latin_1995", "cyrillic"), ("latin_2026", "cyrillic"), ("cyrillic", "latin_2026")):
        out[f"convert_name_{source}_to_{target}"] = lambda text, s=source, t=target: lib.convert_name(text, s, t)
    return out


def full(words: list) -> list:
    """``convert_detailed`` in full but for the sources, which the text gives:
    ``[start, end, result, confidence, reasons, alternatives]`` for each
    record (0.9.0)."""
    return [[w.start, w.end, w.result, w.confidence, list(w.reasons), list(w.alternatives)] for w in words]


# --- traps: inputs the golden file lacks ------------------------------------------------

#: (id, text, what it is for). Characters outside the BMP are written as \U escapes.
TRAPS = [
    ("j001", "\U0001d400\U0001d401 Toshkent shahri", "astral capitals before a digraph (validate indices)"),
    ("j002", "\U00010400\U00010428 o\u02bbzbek \U00010428\U00010400", "Deseret: cased letters outside the BMP"),
    ("j003", "\U0001f600 Toshkent, \U0001f600 O\u02bbzbekiston, \U0001f600 \u0422\u043e\u0448\u043a\u0435\u043d\u0442",
     "emoji before findings in every orthography"),
    ("j004", "\U0001d41a'b o'zbek \U0001d41a'", "an apostrophe between an astral letter and a letter"),
    ("j005", "\u015eAHAR\U0001d400 \u015e\U0001d400 \U0001d400\u015e \u015eavkat \u00c7\U0001d400",
     "to_ascii: Ş and Ç beside an astral capital"),
    ("j006", "Ta\U0001d400sh\U0001d401kent \U0001d41a\U0001d41b", "sort keys of astral letters"),
    ("j007", "\u0422\U0001d400\u0448\u043a\u0435\u043d\u0442 \U0001f600 \u040e\u0437\u0431\u0435\u043a\u0438\u0441\u0442\u043e\u043d",
     "Cyrillic word with an astral letter"),
    ("j008", "\U0001f600 Toshk\u0435nt va T\u043eshkent", "homoglyphs after an emoji (homoglyph_spans indices)"),
    ("j009", "\U0001f600 Tosh\u00adkent \U000e0001x \u200bshahar", "invisible characters after an emoji, one outside the BMP"),
    ("j010", "\U0001f600 O\u0308zbek \U0001d400\u0301 \U0001d165\U0001d16d \u0308abc",
     "combining marks: after an astral base, astral marks, a piece that starts with one"),
    ("j011", "Sayt: Kun.uz, KUN.\u0130NFO, \u017fhahar.uz, HTTP\u017f://x.uz/a, www.\u212aun.uz, \u0130nfo.uz",
     "re.IGNORECASE: \u0130 \u0131 \u017f \u212a in URLs"),
    ("j012", "fayl.Z\u0130P, rasm.PNG, hujjat.doc\u212a? MAILTO:a@b.uz DO\u0130:10.1234/abc doi:10.12345/x.y.",
     "re.IGNORECASE: file names, mailto, doi"),
    ("j013", "Tosh\x85kent\x1cshahar\ufeffuz \x1fqishloq", "Python whitespace: U+0085, U+001C-U+001F; not U+FEFF"),
    ("j014", "\x85 Toshkent \x1f", "strip() and \\s+ with U+0085 and U+001F"),
    ("j015", "{n,\x85plural, one {# kitob} other {# kitob}}", "ICU syntax with U+0085 as space"),
    ("j016", "https://x.uz\x85matn https://y.uz\ufeffmatn", "\\S in URLs: U+0085 ends one, U+FEFF does not"),
    ("j017", "\u216b asr, x\u00b2 va \u00bd qism, \u2163-bob, \u00b2shahar \u2167\u2167",
     "numbers that are letters to re ([^\\W\\d_]): Nl and No"),
    ("j018", "STRASSE Stra\u00dfe \u01c5emal \u0130stanbul \u0149 \u0130SH", "special casing: \u00df, \u01c5, \u0130, \u0149"),
    ("j019", "\u03a3\u0391\u03a3 \u03c3\u03b1\u03c2 \u039f\u0394\u039f\u03a3 \u0391\u03a3.\u0392", "final sigma in lower()"),
    ("j020", "\u01c5amol \u01c4AMOL \u01c6amol", "titlecase letters"),
    ("j021", "\u212aelvin \u212aASR \u212a", "KELVIN SIGN"),
    ("j022", "{n, plural, one {https://x.uz/a} other {sayt https://shahar.uz/b}}",
     "a URL inside an ICU message ends at the message (search with endpos)"),
    ("j023", "{n, select, a {fayl.docx} other {x}} {g, selectordinal, offset:1 one {#chi} other {#-chi}}",
     "select, selectordinal and offset"),
    ("j024", "{a, plural, one {{b, select, x {{c, plural, one {# ta} other {# ta}}} other {y}}} other {z}}",
     "nested ICU arguments"),
    ("j025", "%1$s va %(name)s, 50%dan {{ ism }} <!-- izoh --> <b class=\"x>y\">matn</b> &amp; &#x1F;",
     "printf, double braces, a comment, a tag with > in a quoted value, entities"),
    ("j026", "C:\\Users\\Ali\\hujjat.docx ~/papka/fayl ../a/b \u00ab/c/d\u00bb kirill/lotin",
     "paths"),
    ("j027", "pH 7,4 SpO2 B12 3D iPhone McDonald MChJ AQSh ToshDU ChatGPT PhD AkademID 10ta 2026yil "
     "100mg ToshDUga ChatGPTda", "tokens"),
    ("j028", "AslMatn va \u040e\u0437\u0431\u0435\u043a, \U0001d400\U0001d401C va ToshDUga",
     "terms, one outside the BMP"),
    ("j029", "ShAHAR ToshDU O\u02bbzMU AQShda TerSh MChJ McDonald \U00010400SH",
     "letter units and irregular case"),
    ("j030", "O\u0308ZBEK o\u0308zbek G\u02bbO\u02bbZA", "combining diaeresis in capitals"),
    ("j031", "\ufb01le \ufb00 \u2163 \u00aa \u00ba", "compatibility characters (NFKC)"),
    ("j032", "\uff21\uff22\uff23 Toshkent \uff21\u0431", "fullwidth Latin: not Latin letters by name"),
    ("j033", "1\u00aa 2\u00ba \u0422\u043e\u0448\u043a\u0435\u043d\u0442 \u02b0", "\u00aa \u00ba \u02b0: Script=Latin, not LATIN by name"),
    ("j034", "\u00a0\u2028 Toshkent \u3000", "Python whitespace at both ends"),
    ("j035", "\U0001f600'salom' \U0001f600bog' \U0001f600o\u2019zbek", "marks after an emoji"),
    ("j036", "Isʼhoq va asʼhob, ish, Ishoq \U0001f600 sʼh", "separator words after an emoji (migration_report check)"),
    ("j037", "o\u0301zbek O\u0301ZBEK g\u0303ul \u014fzbek \u1e21ayrat", "look-alikes and stress"),
    ("j038", "\u0130stanbul\u0131 \u0131\u015f\u0131k", "dotted and dotless i"),
    ("j039", "\U0001d400 \U0001d41a \U0001d7ce \U00010400",
     "astral letter, digit (Nd, not a word) and cased letter alone"),
    ("j040", "", "empty text"),
    ("j041", "https://" + chr(0x015E) + chr(0x1D400) + ".uz https://" + chr(0x1D400) + chr(0xC7)
     + "x.uz https://" + chr(0x015E) + "x.uz", "to_ascii: Ş and Ç left in a URL, beside an astral capital"),
    ("j042", "hisobot2.docx v2.pdf www.kun.uz/a <!-- a > b --> 2026yil.pdf",
     "spans that start together: the longer wins (a file name over a token, a comment over a tag)"),
    ("j043", chr(0xFEFF) + "Toshkent" + chr(0xFEFF), "U+FEFF at both ends: not whitespace to strip()"),
    ("j044", chr(0x0438) + chr(0x0306) + " va " + chr(0x0435) + chr(0x0308) + " Toshkent",
     "a Cyrillic letter and a combining mark: the word (without the mark) and the decomposed pair"),
    ("j045", chr(0x015E) + chr(0x00F3) + "h " + chr(0x011F) + chr(0x00F3) + " o" + chr(0x02BB),
     "a 1995 word with a 2026 letter and a look-alike: latin-2026-word comes first"),
    ("j046", "şahar ğalaba oʻrik Ishoq",
     "source auto: as many 2026 words as 1995 and sh/ch words, with an oʻ: read as 1995"),
    # 0.3.2: dates, month names, Roman numerals, a word-final ц.
    ("j047", chr(0x1F600) + "1991-yil " + chr(0x1D400) + "1991-yil " + chr(0x0661) + "1991-yil "
     + chr(0x00B2) + "1991 yil " + chr(0x216B) + "1991-yil",
     "dates: before the number an emoji (So), an astral letter, an Arabic-Indic digit (Nd), "
     "a superscript two (No), a Roman numeral letter (Nl)"),
    ("j048", "1-" + chr(0x0130) + "YUN, 1-" + chr(0x0130) + "yul, 2026-Y" + chr(0x0130) + "L, 1-iyun" + chr(0x0307)
     + ", " + chr(0x0130) + "YUN",
     "dates and month names with İ (lower() gives two code points) and a combining dot"),
    ("j049", "XIX" + chr(0x0301) + " asr, I" + chr(0x1D400) + ". I. " + chr(0xFF38) + chr(0xFF29) + chr(0xFF38)
     + " XIX" + chr(0x1F600) + ". I" + chr(0x1F600) + ".",
     "Roman numerals beside a combining mark, an astral letter, fullwidth letters and an emoji"),
    ("j050", "марганец" + chr(0x0301) + " шприц" + chr(0x1D400) + " ненец" + chr(0x0306) + "лар ц" + chr(0x1F600),
     "word-final ц before a combining mark, an astral letter and an emoji"),
    ("j051", "1991-yil " + chr(0x1F600) + " 1 sentabr" + chr(0x1F600) + " 22" + chr(0x00A0) + chr(0x00A0) + "yil "
     + "1991" + chr(0x2011) + chr(0x2011) + "йил",
     "dates beside emoji; two no-break spaces, two non-breaking hyphens"),
    ("j052", "<b>1991</b>-yil {n}-yil %1$s yil 1991-{yil} https://x.uz/1-sentabr 1-sentabr",
     "dates next to and inside protected spans"),
    # 0.5.0: a suffix after a token or a term, a Roman numeral with a suffix,
    # words with c or w.
    ("j053", "SpO2da SpO2dagi SpO2i WiFi HiFi WiFida iPhoneni mmHgga ChatGPTda HbA1c SpO2'da pHi 3Di "
     "B12da COVID19ga ChatGPTDA PhDga pHda iPhonen" + chr(0x1D400) + " SpO2da" + chr(0x0301),
     "tokens with a suffix: the longest, of one letter, after an apostrophe, a capital, a combining mark"),
    ("j054", "AslMatnning AslMatnda AslMatnx " + chr(0x040E) + "збекнинг " + chr(0x040E) + "збекga "
     + chr(0x040E) + "збекi " + chr(0x1D400) + chr(0x1D401) + "Cda " + chr(0x1D400) + chr(0x1D401) + "Ci "
     + "ToshDUga ToshDUi ToshDUx {AslMatnda} AslMatnda" + chr(0x02BC),
     "terms with a suffix: after a Cyrillic, an astral and an ASCII term; in a message; before a mark"),
    ("j055", "IIIda IVga XXIda XIXasrda Ida I-da IIa IIi XXIDA CDda XCIXda MMXXVIdagi",
     "Roman numerals with a suffix"),
    ("j056", "Facebookda COVID-19ga WHOning Microsoft Chicago show web-sayt Chilonzor choy SCHOOL "
     "Wo'rd o'zbek-web Çicago",
     "words with c or w"),
    ("j057", "ASLMATNda aslmatnning Aslmatnx " + chr(0x045E) + "ЗБЕКга " + chr(0x040E) + "ЗБЕКнинг toshdu TOSHDUni "
     "B" + chr(0x0130) + "L" + chr(0x0130) + "M b" + chr(0x0131) + "l" + chr(0x0131) + "m BILIMlar "
     + chr(0x212A) + "itobga " + chr(0x212A) + "ITOB " + "I" + chr(0x015E) + "TIR " + chr(0x0130) + chr(0x015F) + "tir "
     + chr(0x017F) + "inov sinovda " + chr(0x1D41A) + chr(0x1D41B) + "c",
     "terms in any case (case_insensitive): dotted and dotless i, the Kelvin sign, long s"),
    # 0.5.0, after review: a token is split only after a digit or two capitals.
    ("j058", "eLearning iBanking mBanking eKundalik eTalim eSim YouTubeda GitHubda eGovda AkademTechda "
     "IgGga iOSda 3Dda AkademIDning ChatGPTi SpO2dan mmHgni AslMatn'ning",
     "tokens split only after a digit or two capitals; the rest whole, as 0.4.1"),
    ("j059", "XXXIXda DXXga MXXning MIXda DIVga LIda MDga MMlar LXda XLga XLIda MMXXVIdagi IIIda",
     "a numeral before a suffix only of I, V and X; with L, C, D or M a word, as 0.4.1"),
    ("j060", "Nókis áke úy qońır Nókisda Kóshe Straße " + chr(0x0130) + "stanbul " + chr(0x014E) + "zbekiston "
     "Nókis-shahar " + chr(0x014D) + "zbek To" + chr(0x0219) + "kent " + chr(0x01D2) + "rta No" + chr(0x0301) + "kis",
     "words with a Latin letter Uzbek does not have; the accepted forms of ö and ş; o and a combining acute"),
    # 0.5.1: a term does not start after a letter and a mark.
    ("j061", "bo" + chr(0x02BB) + "AslMatn ta" + chr(0x02BC) + "AslMatnda 2'AslMatn " + chr(0x2018) + "AslMatn"
     + chr(0x2019) + "ga 'AslMatn' " + chr(0x02BB) + chr(0x02BB) + "AslMatn o" + chr(0x02BB) + chr(0x040E) + "збек "
     + chr(0x1D400) + chr(0x02BB) + chr(0x1D400) + chr(0x1D401) + "C x`ToshDU " + chr(0x02BB) + "bilim o"
     + chr(0x02BC) + "B" + chr(0x0130) + "L" + chr(0x0130) + "M",
     "a term after a letter or digit and a mark (an astral letter, a Cyrillic term, in any case): none; after a mark alone"),
    # 0.9.0: russian_spans, skip_russian and convert_detailed in the port.
    ("j062", chr(0x1F600) + " Ҳисобот тайёр. Мы ещё не «закончили» работу. " + chr(0x1D400)
     + " У менга «Как дела у вас, что нового?» деб ёзди.",
     "Russian passages after an emoji and an astral letter (code point offsets)"),
    ("j063", "Мы ещё не" + chr(0x85) + "закончили работу." + chr(0x2028) + "Это не так, и он это знает…!"
     + chr(0x1D7CE) + " Он и она тут.",
     "Russian passages: U+0085 and U+2028 end a line; an astral digit after the end of a sentence"),
    ("j064", chr(0x1D400) + " 'bog" + chr(0x02BB) + " dedi, " + chr(0x2018) + "ma" + chr(0x02BC) + "no" + chr(0x02BB)
     + " " + chr(0x1F600) + "`tog" + chr(0x02BB) + " 'Tsiklog" + chr(0x02BB),
     "closing quotes after astral characters: records, other forms, the mark in Cyrillic"),
    ("j065", "O" + chr(0x0308) + "zbek " + chr(0x0438) + chr(0x0306) + "ўл, Toshk" + chr(0x0435) + "nt "
     + "x" + chr(0x0301) + chr(0x0316) + " Мы ещё " + chr(0x0435) + chr(0x0308) + "лка не нашли.",
     "decomposed letters, a homoglyph, combining marks that do not compose, a Russian passage"),
    # 0.9.0: a quote pairs with its closing mark on its line.
    ("j066", "'Sa" + chr(0x1D400) + "g" + chr(0x02BB) + " bo" + chr(0x02BB) + "ling' dedi " + chr(0x1D400)
     + "'bo" + chr(0x02BB) + "l' " + chr(0x1F600) + "'Yaxshi bo" + chr(0x02BB) + "ling' dedi",
     "quotes paired on a line: an astral letter in the first word, before an opening mark, before a quote"),
    ("j067", "'Sog" + chr(0x02BB) + " bo" + chr(0x02BB) + "ling'\r\n'Bog" + chr(0x02BB) + "' dedi" + chr(0x2028)
     + "'Yaxshi bo" + chr(0x02BB) + "ling" + chr(0x2028) + "dedi' " + chr(0x85) + "'tog" + chr(0x02BB) + " bor'",
     "quotes paired on a line: CR LF, U+2028 and U+0085 do not end a line, LF does"),
    ("j068", chr(0xAB) + "'Sog" + chr(0x02BB) + " bo" + chr(0x02BB) + "ling' dedi" + chr(0xBB) + " " + chr(0x201C)
     + "'Toshkent bog" + chr(0x02BB) + chr(0x201D) + " (" + chr(0x2018) + "Yaxshi bo" + chr(0x02BB) + "ling"
     + chr(0x2019) + ") " + chr(0x02BB) + "Yaxshi bo" + chr(0x02BB) + "ling" + chr(0x02BB) + " dedi",
     "quotes paired on a line: after Pi and Ps; a closing ʻ after the same opening ʻ, several words"),
    # 0.10.0: normalize() folds the letters Uzbek does not have.
    ("j069", "то" + chr(0x0301) + "шкент ли" + chr(0x0301) + "ца е" + chr(0x0300) + " " + chr(0x0130) + "zmir a"
     + chr(0x034F) + "b x" + chr(0x0304) + "y Qur" + chr(0x02BE) + "a" + chr(0x0304) + "n " + chr(0x1E9E) + " "
     + chr(0x0140) + "a " + chr(0x0149) + "a " + chr(0x01FF) + " " + chr(0x1D400) + chr(0x0301) + "b "
     + chr(0x04D8) + "к" + chr(0x0435) + " " + chr(0x0409) + "уб " + chr(0x04E6) + "zbek " + chr(0x046B) + "a "
     + chr(0x04CF) + "a " + chr(0x1F600) + chr(0x0308) + "z",
     "marks that do not compose (stress, the dot of İ, U+034F), letters NFKC writes as two, the fold tables"),
    # 0.11.0: english_spans and skip_english.
    ("j070", chr(0x1F600) + " Annotatsiya. The role of " + chr(0x1D400) + ". Smith in the city" + chr(0x2026)
     + chr(0x1D400) + " " + chr(0xAB) + "How to write (in the city)" + chr(0xBB) + " deb yozdi. " + chr(0x10400)
     + ". The house of the wind.",
     "English passages: an astral letter as an initial, after the end of a sentence, before a passage"),
    ("j071", "The city was" + chr(0x85) + "under the water." + chr(0x2028) + "This is the way" + chr(0x1C)
     + "of the world. " + chr(0x1D7CE) + " It was in the city. Results. " + chr(0xA0) + "They have the ship.",
     "English passages: U+0085, U+2028 and U+001C end a line; an astral digit; a short sentence between two"),
    ("j072", "Мақола The role of water in the city деб номланган, Мы ещё не with the «закончили» of the работу. "
     + "THE HOUSE OF THE QUEEN, " + chr(0x0130) + "T WAS " + chr(0x212A) + "ING OF THE CITY",
     "English passages between Cyrillic words; in capitals, with İ and the Kelvin sign; a Russian passage over one"),
    ("j073", "She said " + chr(0x201C) + "don" + chr(0x2019) + "t go with the o" + chr(0x02BB) + "quvchi" + chr(0x201D)
     + " and he" + chr(0x2019) + "d (O" + chr(0x0308) + "zbek va tojik) been there with \"the king of https://x.uz/a\".",
     "English passages: a quote and brackets with a sign of Uzbek left out, marks in English words, a URL"),
    # 0.12.0: technical abbreviations and names, and to_ascii of letters Uzbek does not have.
    ("j074", chr(0x1F600) + " TCP/IPда, " + chr(0x1D400) + "TCP/IP TCP/" + chr(0x1D400) + " TCP/IP" + chr(0x0301)
     + " MP3/A MP3/AB" + chr(0x0301) + " HTML5/IPга MP4" + chr(0x2010) + "AVI" + chr(0x2011) + "IT Wi" + chr(0x2011)
     + "Fiда Wi-Fi" + chr(0x0301),
     "an abbreviation and the part beside it: astral letters, a mark that does not compose, digits, the three hyphens"),
    ("j075", "Bu PDF" + chr(0x2019) + "ga PDF" + chr(0x0301) + "ga PDFg" + chr(0x0430) + " " + chr(0x0420) + "DFга T"
     + chr(0x0421) + "P/IPнинг GitHubга GitHub" + chr(0x02BC) + "da LinkedInlar GOOGLE Googleda" + chr(0x0301)
     + " IIIда XXIнинг XXIning " + chr(0x2162) + "да SSHning SS" + chr(0x02BC) + "H",
     "the kept part and its suffix: marks, homoglyphs in each, Roman numerals, in every orthography"),
    ("j076", "\\\\SERVER\\Papka\\fayl " + chr(0xAB) + "\\\\a.b-c$\\d" + chr(0xBB) + " \\\\" + chr(0x0131) + "s\\x \\\\"
     + chr(0x1D400) + "\\x \\\\\\a \\\\a b\\c " + chr(0x85) + "\\\\a\\" + chr(0x85) + "b",
     "network paths: signs in the name of a server, letters outside ASCII and the BMP, U+0085"),
    ("j077", "Нөкис ҮРГЕНЧ Љу ЉУ Њ" + chr(0x1D400) + " " + chr(0x1D400) + "Љ ӐБ Ӏ ѷ " + chr(0x01C5) + "a " + chr(0x1E9E)
     + "A " + chr(0xFB01) + "l " + chr(0x65E5) + chr(0x10400) + " " + chr(0x20000) + chr(0x0301) + " Ø" + chr(0x0301)
     + "b " + chr(0x02BE) + "a " + chr(0x00AA) + chr(0x00B2) + chr(0x00BD) + chr(0x2162),
     "to_ascii: letters of the tables by the capitals beside them, letters of no table, numbers"),
    # 0.12.0: convert_name.
    ("j078", chr(0x02BB) * 2 + "Elena" + chr(0x02BB) + " " + chr(0x2018) + "Egorova" + chr(0x2019) + "-ERŞOV"
     + chr(0xA0) + "V. " + chr(0x1D400) + "'Ali " + chr(0x1F600) + "'Olgo' Emelyan" + chr(0x0301) + "ov 3'Ali _'Ali "
     + chr(0x02BC) + " " + chr(0x02BC) + "'Eltsina`, ELISEENKO YEFIM I." + chr(0x02BC) + "O" + chr(0x02BC),
     "a name: marks before a word and quotes around it, after an astral letter, a digit and _, listed Russian names"),
]


def trap_results(fields: dict) -> list:
    out = []
    for case_id, text, about in TRAPS:
        row = {name: outcome(lambda f=func: f(text)) for name, func in fields.items()}
        row["migration_report"] = outcome(lambda: lib.migration_report(text))
        row["migration_report_protect_false"] = outcome(lambda: lib.migration_report(text, protect=False))
        row["str_lower"] = text.lower()
        row["str_upper"] = text.upper()
        out.append({"id": case_id, "about": about, "text": text, "results": row})
    return out


# --- calls that raise ------------------------------------------------------------------
#
# Each is {"call": name, "args": [...], "kwargs": {...}}. A Protect is written
# {"Protect": {keyword arguments}}; the port's test builds the same object.

CALLS = [
    {"call": "convert", "args": ["Toshkent"], "kwargs": {"source": "auto2"}},
    {"call": "convert", "args": ["Toshkent"], "kwargs": {"source": 5}},
    {"call": "convert", "args": ["Toshkent"], "kwargs": {"target": "auto"}},
    {"call": "convert", "args": ["Toshkent"], "kwargs": {"target": "uz-Latn-1996"}},
    {"call": "convert", "args": ["Toshkent"], "kwargs": {"source": "uz-Latn", "target": "uz-Cyrl"}},
    {"call": "convert", "args": ["Toshkent"], "kwargs": {"protect": 1}},
    {"call": "convert", "args": ["Toshkent"], "kwargs": {"protect": None}},
    {"call": "convert", "args": ["https://x.uz Toshkent"], "kwargs": {"target": "cyrillic",
                                                                      "protect": {"Protect": {"urls": False}}}},
    {"call": "convert", "args": [""], "kwargs": {"target": "cyrillic"}},
    {"call": "convert_name", "args": ["Elena", "auto2"], "kwargs": {}},
    {"call": "convert_name", "args": ["Elena"], "kwargs": {"target": "auto"}},
    {"call": "convert_name", "args": ["Elena"], "kwargs": {"target": 5}},
    {"call": "convert_name", "args": ["Elena", "uz-Latn", "uz-Cyrl"], "kwargs": {}},
    {"call": "convert_name", "args": [""], "kwargs": {"target": "cyrillic"}},
    {"call": "convert_name", "args": [5], "kwargs": {}},
    # 0.13.0: syllables and hyphenate.
    {"call": "syllables", "args": [5], "kwargs": {}},
    {"call": "syllables", "args": [None], "kwargs": {}},
    {"call": "syllables", "args": ["maktab"], "kwargs": {}},
    {"call": "hyphenate", "args": [5], "kwargs": {}},
    {"call": "hyphenate", "args": ["maktab", 5], "kwargs": {}},
    {"call": "hyphenate", "args": ["maktab", None], "kwargs": {}},
    {"call": "hyphenate", "args": ["maktab"], "kwargs": {}},
    {"call": "hyphenate", "args": ["maktab", ""], "kwargs": {}},
    {"call": "hyphenate", "args": ["maktab"], "kwargs": {"mark": "=="}},
    {"call": "hyphenate", "args": ["maktab"], "kwargs": {"protect": 1}},
    {"call": "hyphenate", "args": ["", "-"], "kwargs": {"protect": None}},
    {"call": "hyphenate", "args": ["kitob.uz", "-"], "kwargs": {"protect": False}},
    {"call": "hyphenate", "args": ["Maktab AKADEMTECHda", "-"], "kwargs": {"protect": {"Protect": {"terms": ["Maktab"]}}}},
    {"call": "to_latin", "args": ["Тошкент"], "kwargs": {"variant": "cyrillic"}},
    {"call": "to_latin", "args": ["Тошкент"], "kwargs": {"variant": "uz-Cyrl"}},
    {"call": "to_latin", "args": ["Тошкент"], "kwargs": {"variant": "uz-latn-1995"}},
    {"call": "to_latin", "args": ["Тошкент"], "kwargs": {"variant": "auto"}},
    {"call": "to_latin", "args": ["Тошкент"], "kwargs": {"variant": None}},
    {"call": "to_latin", "args": ["https://x.uz"], "kwargs": {"protect": False}},
    {"call": "to_cyrillic", "args": ["https://x.uz"], "kwargs": {"protect": False}},
    {"call": "to_cyrillic", "args": ["Toshkent"], "kwargs": {"protect": "yes"}},
    {"call": "sort_key", "args": ["Toshkent", "auto"], "kwargs": {}},
    {"call": "sort_key", "args": ["Toshkent", "uz"], "kwargs": {}},
    {"call": "sort_key", "args": ["Toshkent", "Latin"], "kwargs": {}},
    {"call": "sort_key", "args": ["Toshkent", None], "kwargs": {}},
    {"call": "validate", "args": ["Toshkent", "auto"], "kwargs": {}},
    {"call": "validate", "args": ["Toshkent", "uz-Latn-2026"], "kwargs": {"protect": 0}},
    {"call": "validate", "args": ["", "latin_2026"], "kwargs": {}},
    {"call": "validate", "args": ["", "nonsense"], "kwargs": {}},
    # 0.7.0: codes, and validate_counts.
    {"call": "validate", "args": ["Toshkent shahri", "latin_2026"], "kwargs": {"codes": ["digraph"]}},
    {"call": "validate", "args": ["Toshkent shahri", "latin_2026"], "kwargs": {"codes": None}},
    {"call": "validate", "args": ["Toshkent shahri", "latin_2026"], "kwargs": {"codes": []}},
    {"call": "validate", "args": ["Toshkent shahri", "latin_2026"], "kwargs": {"codes": "digraph"}},
    {"call": "validate", "args": ["Toshkent shahri", "latin_2026"], "kwargs": {"codes": ""}},
    {"call": "validate", "args": ["Toshkent shahri", "latin_2026"], "kwargs": {"codes": ["foo"]}},
    {"call": "validate", "args": ["Toshkent shahri", "latin_2026"], "kwargs": {"codes": ["round-trip"]}},
    {"call": "validate", "args": ["Toshkent shahri", "latin_2026"], "kwargs": {"codes": [1]}},
    {"call": "validate", "args": ["Toshkent shahri", "latin_2026"], "kwargs": {"codes": ["foo", 1]}},
    {"call": "validate", "args": ["Toshkent shahri", "latin_2026"], "kwargs": {"codes": 5}},
    {"call": "validate", "args": ["Toshkent shahri", "latin_2026"], "kwargs": {"codes": {"digraph": 1}}},
    {"call": "validate", "args": ["", "latin_2026"], "kwargs": {"codes": ["foo"]}},
    {"call": "validate", "args": ["", "latin_2026"], "kwargs": {"codes": "digraph"}},
    {"call": "validate", "args": ["Toshkent", "auto"], "kwargs": {"codes": "digraph"}},
    {"call": "validate_counts", "args": ["Toshkent shahri Oʻzbekiston", "latin_2026"], "kwargs": {}},
    {"call": "validate_counts", "args": ["Toshkent shahri Oʻzbekiston", "latin_2026"],
     "kwargs": {"codes": ["digraph"]}},
    {"call": "validate_counts", "args": ["Toshkent shahri", "latin_2026"], "kwargs": {"codes": None}},
    {"call": "validate_counts", "args": ["Toshkent shahri", "latin_2026"], "kwargs": {"codes": []}},
    {"call": "validate_counts", "args": ["", "latin_2026"], "kwargs": {}},
    {"call": "validate_counts", "args": ["Toshkent", "latin_2026"], "kwargs": {"codes": "digraph"}},
    {"call": "validate_counts", "args": ["Toshkent", "latin_2026"], "kwargs": {"codes": ["foo"]}},
    {"call": "validate_counts", "args": ["", "latin_2026"], "kwargs": {"codes": [None]}},
    {"call": "validate_counts", "args": ["Toshkent", "auto"], "kwargs": {}},
    {"call": "validate_counts", "args": ["Toshkent", None], "kwargs": {}},
    {"call": "migration_report", "args": ["Toshkent"], "kwargs": {"protect": "no"}},
    {"call": "migration_report", "args": [""], "kwargs": {}},
    {"call": "normalize_apostrophes", "args": ["o'zbek", "fancy"], "kwargs": {}},
    {"call": "normalize_apostrophes", "args": ["o'zbek", "ASCII"], "kwargs": {}},
    {"call": "segments", "args": ["https://x.uz", None], "kwargs": {}},
    {"call": "segments", "args": ["https://x.uz", 1], "kwargs": {}},
    {"call": "segments", "args": ["", True], "kwargs": {}},
    {"call": "script_for_tag", "args": [5], "kwargs": {}},
    {"call": "script_for_tag", "args": [None], "kwargs": {}},
    {"call": "script_for_tag", "args": ["uz-Latn-1995-x"], "kwargs": {}},
    {"call": "tag_for_script", "args": ["auto"], "kwargs": {}},
    {"call": "tag_for_script", "args": [None], "kwargs": {}},
    {"call": "Protect", "args": [], "kwargs": {"terms": "AslMatn"}},
    {"call": "Protect", "args": [], "kwargs": {"terms": [""]}},
    {"call": "Protect", "args": [], "kwargs": {"terms": [1]}},
    {"call": "Protect", "args": [], "kwargs": {"terms": None}},
    {"call": "Protect", "args": [], "kwargs": {"terms": ["AslMatn", "AslMatn"], "urls": 0}},
]


def decode(value):
    if isinstance(value, dict) and set(value) == {"Protect"}:
        return lib.Protect(**value["Protect"])
    return value


def protect_repr(value):
    """A Protect as the port's test reads it back: its settings."""
    return {
        "Protect": {
            "urls": value.urls,
            "emails": value.emails,
            "dois": value.dois,
            "placeholders": value.placeholders,
            "markup": value.markup,
            "paths": value.paths,
            "tokens": value.tokens,
            "terms": list(value.terms),
        }
    }


def call_results() -> list:
    out = []
    for call in CALLS:
        func = lib.Protect if call["call"] == "Protect" else getattr(lib, call["call"])
        args = [decode(arg) for arg in call["args"]]
        kwargs = {key: decode(value) for key, value in call["kwargs"].items()}
        result = outcome(lambda: func(*args, **kwargs))
        if isinstance(result, lib.Protect):
            result = protect_repr(result)
        out.append(dict(call, outcome=result))
    return out


# --- tables ------------------------------------------------------------------------------


def jsonable(value):
    if isinstance(value, (frozenset, set)):
        return sorted(value)
    if isinstance(value, dict):
        return {key: jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [jsonable(item) for item in value]
    return value


#: The blocks whose letters letter_keys() takes: Latin-1 Supplement to Spacing
#: Modifier Letters, Cyrillic and Cyrillic Supplement, Latin Extended Additional.
LETTER_BLOCKS = ((0x0080, 0x02FF), (0x0400, 0x052F), (0x1E00, 0x1EFF))


def letter_keys() -> dict:
    """``normalize`` of each letter of LETTER_BLOCKS between two ``x``: what the
    key has for it, and whether it splits the word (0.10.0)."""
    return {
        chr(cp): lib.normalize(f"x{chr(cp)}x")
        for first, last in LETTER_BLOCKS
        for cp in range(first, last + 1)
        if chr(cp).isalpha()
    }


def letter_ascii() -> dict:
    """``to_ascii`` of the same letters, among small letters and among capitals (0.12.0)."""
    return {
        chr(cp): [lib.to_ascii(f"b{chr(cp)}b"), lib.to_ascii(f"B{chr(cp)}B")]
        for first, last in LETTER_BLOCKS
        for cp in range(first, last + 1)
        if chr(cp).isalpha()
    }


def tables() -> dict:
    # By module name: the package's normalize() hides the module of that name.
    module = lambda name: importlib.import_module(f"akademtranslit.{name}")  # noqa: E731
    apostrophes, checks, collation = module("apostrophes"), module("checks"), module("collation")
    detection, normalize, protect = module("detection"), module("normalize"), module("protect")
    rules, t = module("rules"), module("tables")
    detailed, russian, english = module("detailed"), module("russian"), module("english")

    public = {
        name: jsonable(getattr(t, name))
        for name in sorted(dir(t))
        if name.isupper() and not name.startswith("_")
    }
    return {
        "tables": public,
        "rules": {
            "_TS_SUFFIXES": jsonable(rules._TS_SUFFIXES),
            "_TS_FOLLOWERS": jsonable(rules._TS_FOLLOWERS),
            "_CYRILLIC_CONSONANTS": jsonable(rules._CYRILLIC_CONSONANTS),
            "_CYRILLIC_IOTATED": jsonable(rules._CYRILLIC_IOTATED),
            # 0.9.0
            "QUOTE_MARKS": jsonable(rules.QUOTE_MARKS),
            "QUOTE_PAIRS": jsonable(rules.QUOTE_PAIRS),
            "CYRILLIC_CLOSING_MARKS": jsonable(rules.CYRILLIC_CLOSING_MARKS),
            "NOT_LATIN_1995_LETTERS": jsonable(rules.NOT_LATIN_1995_LETTERS),
        },
        # 0.9.0: what the port of russian_spans and convert_detailed reads.
        "russian": {
            "RUSSIAN_FUNCTION_WORDS": jsonable(russian.RUSSIAN_FUNCTION_WORDS),
            "MIN_WORDS": russian.MIN_WORDS,
            "MIN_FUNCTION_WORDS": russian.MIN_FUNCTION_WORDS,
            # 0.16.0
            "UZBEK_WORDS": jsonable(russian.UZBEK_WORDS),
            "UZBEK_ENDINGS": russian.UZBEK_ENDINGS,
            "NOT_UZBEK_ENDINGS": russian.NOT_UZBEK_ENDINGS,
            "_SENTENCE_ENDS": jsonable(russian._SENTENCE_ENDS),
            "_LINE_ENDS": jsonable(russian._LINE_ENDS),
            "_QUOTE_PAIRS": jsonable(russian._QUOTE_PAIRS),
        },
        # 0.11.0: the words and the limits of english_spans.
        "english": {
            name: jsonable(getattr(english, name))
            for name in (
                "STRONG_WORDS", "LINKING_WORDS", "HELPER_WORDS", "UZBEK_WORDS", "MIN_WORDS", "MIN_SIGNS",
                "WORDS_PER_SIGN", "SIGNS_PER_DOUBT", "NAME_WORDS", "STREET_WORDS",
                # 0.18.0: the words of the list
                "LISTED_WORDS", "LISTED_NAMES", "LISTED_ABBREVIATIONS", "ENGLISH_ENDINGS", "NOT_ENGLISH_FORMS",
                "ONLY_IN_PASSAGES", "MIN_LETTERS_BEFORE_SUFFIX",
            )
        },
        "detailed": {
            "REASONS": jsonable(detailed.REASONS),
            "AMBIGUOUS_REASONS": jsonable(detailed.AMBIGUOUS_REASONS),
            "_OTHER_LETTERS": jsonable(detailed._OTHER_LETTERS),
            # 0.18.0: the texts of tests/code_samples.py; 0.19.0: those of tests/kept_samples.py and limit_samples.py
            "texts": [
                [text, target, jsonable(lib.segments(text)), [list(word) for word in jsonable(lib.convert_detailed(text, target=target))]]
                for text in code_samples.texts() + kept_samples.texts() + limit_samples.texts()
                for target in (lib.CYRILLIC, lib.LATIN_1995, lib.LATIN_2026)
            ],
        },
        "normalize": {
            "_CYRILLIC_FOLD": jsonable(normalize._CYRILLIC_FOLD),
            "_LATIN_2026_FOLD": jsonable(normalize._LATIN_2026_FOLD),
            # 0.10.0
            "_CYRILLIC_LETTERS": jsonable(normalize._CYRILLIC_LETTERS),
            "_LATIN_LETTERS": jsonable(normalize._LATIN_LETTERS),
            "_SIGNS": jsonable(normalize._SIGNS),
            "keys": letter_keys(),
            # 0.12.0
            "ascii": letter_ascii(),
        },
        "apostrophes": {"STYLES": jsonable(apostrophes.STYLES)},
        "detection": {
            "_UZBEK_LETTERS": jsonable(detection._UZBEK_LETTERS),
            "_RUSSIAN_LETTERS": jsonable(detection._RUSSIAN_LETTERS),
        },
        "protect": {"KINDS": jsonable(protect.KINDS), "_TRAILING": jsonable(protect._TRAILING)},
        "checks": {
            "CODES": jsonable(checks.CODES),
            "ROUND_TRIP": checks.ROUND_TRIP,
            "SEPARATOR": checks.SEPARATOR,
            "_LOOK_ALIKES": jsonable(checks._LOOK_ALIKES),
        },
        "collation": {"_COMPOUND_UNITS": jsonable(collation._COMPOUND_UNITS)},
        "all": sorted(lib.__all__),
    }


# --- Unicode ----------------------------------------------------------------------------

_RE_W = re.compile(r"\w")
_RE_D = re.compile(r"\d")
_RE_S = re.compile(r"\s")
_RE_LETTER = re.compile(r"[^\W\d_]")


def ranges(predicate) -> list:
    out = []
    for cp in range(0x110000):
        if predicate(chr(cp)):
            if out and out[-1][1] == cp - 1:
                out[-1][1] = cp
            else:
                out.append([cp, cp])
    return out


def unicode_tables() -> dict:
    def latin(ch):
        return ch.isalpha() and unicodedata.name(ch, "").startswith("LATIN ")

    case, nfc, nfkc, nfkd = [], [], [], []
    for cp in range(0x110000):
        ch = chr(cp)
        if 0xD800 <= cp <= 0xDFFF:
            continue  # a lone surrogate cannot be written as UTF-8
        lower, upper = ch.lower(), ch.upper()
        if lower != ch or upper != ch:
            case.append([cp, lower, upper])
        for form, out in (("NFC", nfc), ("NFKC", nfkc), ("NFKD", nfkd)):
            normal = unicodedata.normalize(form, ch)
            if normal != ch:
                out.append([cp, normal])
    return {
        "schema": "akademtranslit-js-fixture-unicode/1",
        # major.minor only: the output depends on unidata_version, which a
        # minor version fixes; any 3.12.x makes the same file.
        "python": "{}.{}".format(*sys.version_info[:2]),
        "unidata_version": unicodedata.unidata_version,
        "made_by": "js/tools/make-fixtures.py",
        "unassigned": ranges(lambda ch: unicodedata.category(ch) == "Cn"),
        "classes": {
            "isalpha": ranges(str.isalpha),
            "isupper": ranges(str.isupper),
            "isspace": ranges(str.isspace),
            "has_case": ranges(lambda ch: ch.lower() != ch.upper()),
            "mark": ranges(lambda ch: unicodedata.category(ch).startswith("M")),
            "re_w": ranges(lambda ch: _RE_W.match(ch) is not None),
            "re_d": ranges(lambda ch: _RE_D.match(ch) is not None),
            "re_s": ranges(lambda ch: _RE_S.match(ch) is not None),
            "re_letter": ranges(lambda ch: _RE_LETTER.match(ch) is not None),
            "latin_letter": ranges(latin),
            # 0.9.0: russian_spans and convert_detailed (nfc_bounds).
            "isalnum": ranges(str.isalnum),
            "combining": ranges(lambda ch: unicodedata.combining(ch) != 0),
        },
        "case": case,
        "nfc": nfc,
        "nfkc": nfkc,
        "nfkd": nfkd,
    }


# --- documents ----------------------------------------------------------------------------


def unpacked_texts(data: bytes) -> dict:
    with zipfile.ZipFile(io.BytesIO(data)) as file:
        return {info.filename: file.read(info).decode("utf-8") for info in file.infolist()}


def some_words(texts: list) -> dict:
    """Two of every three words of ``texts``, with what to write for each:
    letters after it, or others in place of its first. The words are composed
    (NFC), and every second one has the marks that the library writes, so some
    are found in another spelling (0.15.0)."""
    composed = [unicodedata.normalize("NFC", text) for text in texts]
    words = sorted({match.group() for text in composed for match in lib_rules._words(text, closing=True)})
    words = [lib_rules.canonicalize_marks(word) if n % 2 else word for n, word in enumerate(words)]
    return {word: word + "qx" if n % 3 else "xq" + word[1:] for n, word in enumerate(words) if n % 3 < 2}


def read_and_replaced(data: bytes, format=None) -> dict:
    """What document_texts and replace_in_document make of a document (0.14.0)."""
    texts = document_texts(data, format=format)
    words = some_words(texts)
    result = replace_in_document(data, words, format=format)
    changed = result.data.decode("utf-8") if format is not None else changed_parts(result)
    return {"words": words, "texts": texts, "changed": changed, "report": result.report}


def changed_parts(result) -> dict:
    """The parts that changed. The workbook of a chart, a ZIP file: the parts of it."""
    with zipfile.ZipFile(io.BytesIO(result.data)) as file:
        return {
            name: unpacked_texts(file.read(name)) if name.endswith(".xlsx") else file.read(name).decode("utf-8")
            for name in result.report["parts"]
        }


def document_cases() -> list:
    """Each sample of tests/document_samples.py, workbook_samples.py,
    program_workbooks.py, page_samples.py and mend_documents.py (0.18.0), with
    what the library makes of it. A part that is not UTF-8 is ``{"latin1":
    text}``, a character for each byte."""
    out = []
    samples = document_samples.SAMPLES + workbook_samples.SAMPLES + program_workbooks.SAMPLES + page_samples.SAMPLES
    for sample in [*samples, *mend_documents.SAMPLES]:
        case = {
            "id": sample.id,
            "about": sample.about,
            "parts": [
                [name, {"latin1": data.decode("latin-1")} if isinstance(data, bytes) else data]
                for name, data in sample.parts
            ],
            "source": sample.source,
            "target": sample.target,
            "options": sample.options,
        }
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w") as file:
            for name, data in sample.parts:
                file.writestr(name, data)
        try:
            result = convert_document(archive.getvalue(), sample.source, sample.target, **sample.options)
        except DocumentError as error:
            case["error"] = {"code": error.code, "message": str(error)}
        else:
            case["report"] = result.report
            case["changed"] = changed_parts(result)
            case["replaced"] = read_and_replaced(archive.getvalue())
        out.append(case)
    return out


def text_cases() -> list:
    """The files that are texts, converted with ``format`` given; those of
    tests/mend_documents.py (0.18.0) with ``mend=True``, and maybe the terms
    of a ``Protect``."""
    out = []
    given = [(name, "html", target, text) for name, target, text, _ in page_samples.PAGES]
    given += [sample[:4] for sample in text_samples.TEXTS]
    given += [(name, format, "latin_2026", text) for name, format, text, _, _ in text_samples.REFUSED]
    mended = [((name, format, target, text), {"mend": True, **options}) for name, format, target, text, _, _, options in mend_documents.TEXTS]
    for (name, format, target, text), options in [(one, {}) for one in given] + mended:
        case = {"id": name, "format": format, "target": target, "text": text}
        if options:
            case["options"] = options
            if "protect" in options:
                options = dict(options, protect=lib.Protect(terms=options["protect"]))
        try:
            result = convert_document(text.encode("utf-8"), target=target, format=format, **options)
        except DocumentError as error:
            case["error"] = {"code": error.code, "message": str(error)}
        else:
            case.update(converted=result.data.decode("utf-8"), report=result.report)
            case["replaced"] = read_and_replaced(text.encode("utf-8"), format)
        out.append(case)
    return out


def formula_words() -> list:
    """What a formula may have -> in which of its places it is a word to
    convert (0.18.0): a bit for each place, to Cyrillic and then to Latin, and
    once more for a word with a space on both sides."""
    rows = [line.split("\t") for line in gzip.decompress(LEXUZ.read_bytes()).decode("utf-8").split("\n")]
    words = sorted({cells[1] for cells in rows if len(cells) > 3 and cells[2] == "word"})[::120]
    words += [name for functions in lib_parts._FUNCTIONS.split() for name in (functions, functions + "x", functions + "dt", functions + "lar")]
    words += ["".join(some) for some in itertools.product("aghmoU", "abstU", "aehmI")]
    words += [lib.convert(word, "latin_1995", "cyrillic") for word in words] + ["Vтез", "тeзлик", "АВС", "АВСЕ", "МАССА", "и\u0306ўл", "αβγ", "Σмасса", "=", "12"]
    # Two letters, those that look like Latin ones among them; and three of these alone.
    words += ["".join(some) for some in itertools.product("авгмсшўх", "авгмсшўх")] + ["".join(some) for some in itertools.product("асух", repeat=3)]
    words += ["va", "av", "б₁в", "б'в", "см²", "и\u0306у", "и\u0306", "аb", "ш", "сорт"]
    given = dict.fromkeys(form for word in words for form in (word, word.capitalize(), word.upper()))
    return [
        [word, sum(lib_parts._is_formula_word(word, place, target, apart) << (place + 4 * (target != "cyrillic") + 8 * apart)
                   for place in range(4) for target in ("cyrillic", "latin_2026") for apart in (False, True))]
        for word in given
    ]


# --- files --------------------------------------------------------------------------------


def form_cases() -> dict:
    """The grammar of ``akademtranslit.forms`` and what it finds."""
    names = ("BITTA", "CAUSATIVES", "CHANGES", "CHA_LETTERS", "COLLECTIVES", "DE_YE", "DROPPED", "EMOQ", "ENDS", "GI_WORDS",
             "HYPHENATED", "I_WORDS", "KEEPS", "KEEPS_END", "KI_WORDS", "MOQ_NOUNS", "MOQ_NOUNS_END", "MY_PRONOUNS",
             "NOUNS_IN_MOQ", "NUMERALS", "OQ_WORDS", "OUR_PRONOUNS", "PRONOUNS", "QI_WORDS", "SOME_PRONOUNS", "THAT_WORDS",
             "Y_MAVZU", "Y_WORDS")
    samples = form_samples.FORMS + form_samples.DERIVED_FORMS + form_samples.OTHERS
    counts = {}
    for line in gzip.decompress(LEXUZ.read_bytes()).decode("utf-8").split("\n"):
        cells = line.split("\t")
        if len(cells) > 3 and cells[2] == "word":
            counts[cells[1]] = counts.get(cells[1], 0) + int(cells[3])
    # The frequent words, and a verb for each that ends as only a verb does.
    words = {word for word, count in counts.items() if count >= 500}
    words |= {word[: -len(end)] + "moq" for word in words for end in ("adi", "ydi", "moqda") if word.endswith(end)}
    words |= {stem for _, stem in samples}
    asked = sorted(counts)[::40] + [word for word, _ in samples]
    asked += [lib.to_cyrillic(word) for word, _ in samples] + [lib.to_latin(word) for word, _ in samples]
    asked += ["", "-", "ʻ", "sen-chi", "oldi-yu", "YOZDIM-KU", "ilmiy-tadqiqotlar", "a" * 65, chr(0x1D400) + "lar"]
    return {
        "max_word": lib_forms.MAX_WORD,
        "grammar": lib_forms.GRAMMAR,
        "derived": lib_forms.DERIVED,
        "lists": {name: jsonable(getattr(lib_forms, name)) for name in names},
        "pairs": [[a, b, lib.is_form(a, b), lib.is_form(a, b, derived=True)] for a, b in samples],
        "words": sorted(words),
        "results": [[word, lib.stems(word, words), lib.stems(word, words, derived=True)] for word in asked],
        "stems": form_samples.STEMS,
    }


def documents() -> dict:
    inputs = INPUTS.read_bytes()
    cases = json.loads(inputs.decode("utf-8"))["cases"]
    version = lib.__version__
    extras = extra_fields()

    migration = header("migration", inputs)
    migration["results"] = {
        case["id"]: {
            "protect": outcome(lambda c=case: lib.migration_report(c["text"])),
            "no_protect": outcome(lambda c=case: lib.migration_report(c["text"], protect=False)),
        }
        for case in cases
    }

    options = header("options", inputs)
    options["terms"] = list(TERMS)
    options["fields"] = list(OPTION_FIELDS)
    options["results"] = {
        case["id"]: {name: outcome(lambda f=extras[name], c=case: f(c["text"])) for name in OPTION_FIELDS}
        for case in cases
    }

    traps_inputs = json.dumps([[i, t] for i, t, _ in TRAPS], ensure_ascii=False).encode("utf-8")
    traps = header("traps", traps_inputs)
    traps["terms"] = list(TERMS)
    traps["fields"] = sorted(golden.fields()) + sorted(extras)
    traps["cases"] = trap_results({**golden.fields(), **extras})
    traps["calls"] = call_results()

    table_doc = header("tables", inputs)
    table_doc.update(tables())

    # 0.9.0: the evaluation set of the Russian passages.
    sentences = SENTENCES.read_bytes()
    russian = header("russian", sentences)
    russian["results"] = {
        row["id"]: {
            "russian_spans": outcome(lambda r=row: lib.russian_spans(r["text"])),
            "to_latin_skip_russian_latin_1995": outcome(
                lambda r=row: lib.to_latin(r["text"], "latin_1995", skip_russian=True)
            ),
        }
        for row in sentence_rows(sentences)
    }
    # 0.16.0: one Russian word in an Uzbek sentence (every row of one-word.tsv).
    one_word = ONE_WORD.read_bytes()
    russian["one_word_sha256"] = hashlib.sha256(one_word).hexdigest()
    russian["one_word"] = {row["id"]: outcome(lambda r=row: lib.russian_spans(r["text"])) for row in sentence_rows(one_word)}

    # 0.11.0: the evaluation set of the English passages.
    sentences = ENGLISH_SENTENCES.read_bytes()
    english = header("english", sentences)
    english["results"] = {
        row["id"]: {
            "english_spans": outcome(lambda r=row: lib.english_spans(r["text"])),
            "to_cyrillic_skip_english": outcome(lambda r=row: lib.to_cyrillic(r["text"], skip_english=True)),
        }
        for row in sentence_rows(sentences)
    }
    # 0.18.0: single English words, those of the two files and of tests/english_samples.py.
    english["words"] = [
        {
            "text": text,
            "english_spans": lib.english_spans(text),
            "latin_2026": lib.convert(text, target=lib.LATIN_2026, skip_english=True),
            "cyrillic": lib.convert(text, target=lib.CYRILLIC, skip_english=True),
            "detailed": [[w.start, w.end, w.result, list(w.reasons)] for w in lib.convert_detailed(text, skip_english=True)],
            "report": jsonable(lib.migration_report(text, skip_english=True)),
        }
        for text in english_samples.texts()
    ]

    # 0.12.0: the forms of a word.
    found = form_cases()
    word_forms = header("forms", json.dumps([row[0] for row in found["results"]], ensure_ascii=False).encode("utf-8"))
    word_forms.update(found)

    # 0.13.0: the names of people.
    given = name_cases()
    names = header("names", json.dumps(given, ensure_ascii=False).encode("utf-8"))
    names["results"] = [
        [name, *(lib.convert_name(name, source, target) for source, target in NAME_DIRECTIONS)] for name in given
    ]
    names["directions"] = [list(direction) for direction in NAME_DIRECTIONS]

    # 0.13.0: syllables and hyphenation.
    given = hyphenation_cases()
    divided = header("hyphenation", json.dumps(given, ensure_ascii=False).encode("utf-8"))
    divided["results"] = [[text, lib.syllables(text), lib.hyphenate(text, "|")] for text in given]

    # 0.18.0: text copied from a PDF.
    given = mend_texts()
    mended = header("mend", json.dumps(given, ensure_ascii=False).encode("utf-8"))
    mended.update(mend_cases(given))

    # 0.11.0: the documents.
    cases = document_cases()
    given = [[case[key] for key in ("id", "parts", "source", "target", "options")] for case in cases]
    texts = text_cases()
    given += [[case[key] for key in ("id", "format", "target", "text")] for case in texts]
    converted = header("documents", json.dumps(given, ensure_ascii=False).encode("utf-8"))
    converted["cases"] = cases
    converted["texts"] = texts
    converted["formula_words"] = formula_words()

    return {
        f"documents-{version}.json": dump(converted),
        f"hyphenation-{version}.json": dump(divided, compact=True),
        f"mend-{version}.json": dump(mended, compact=True),
        f"migration-{version}.json": dump(migration),
        f"names-{version}.json": dump(names, compact=True),
        f"options-{version}.json": dump(options, compact=True),
        f"traps-{version}.json": dump(traps),
        f"tables-{version}.json": dump(table_doc),
        f"russian-{version}.json": dump(russian),
        f"english-{version}.json": dump(english),
        f"forms-{version}.json": dump(word_forms, compact=True),
        f"unicode-{unicodedata.unidata_version}.json": dump(unicode_tables(), compact=True),
    }


#: The source and target of each result of names-<version>.json.
NAME_DIRECTIONS = (("auto", "cyrillic"), ("latin_1995", "cyrillic"), ("auto", "latin_2026"), ("auto", "latin_1995"))


def name_cases() -> list:
    """The names of tests/name_samples.py, in three cases, with endings, in
    the 2026 alphabet and in Cyrillic (0.13.0)."""
    out = []
    for name, cyrillic in name_samples.PAIRS + name_samples.OTHERS:
        out += [name, name.upper(), name.lower(), lib.to_latin(name, "latin_2026"), cyrillic]
        out += [name + ending for ending in ("a", "ga", "ka", "ning", "ni", "da", "dan", "lar", "larga", "m", "skiy", "ov")]
    return list(dict.fromkeys(out))


def hyphenation_cases() -> list:
    """The words and texts of tests/hyphenation_samples.py, in three cases,
    and every 60th word of evaluation/lexuz-2026-12, in the three
    orthographies (0.13.0)."""
    samples = hyphenation_samples
    given = [text.replace("|", "") for text in samples.SYLLABLES + samples.SYLLABLES_2026 + samples.SYLLABLES_CYRILLIC]
    given += samples.NO_ANSWER + [text.replace("|", "") for text in samples.HYPHENATED]
    out = [form for text in given for form in (text, text.upper(), text.capitalize())]
    rows = [line.split("\t") for line in gzip.decompress(LEXUZ.read_bytes()).decode("utf-8").split("\n")]
    words = sorted({cells[1] for cells in rows if len(cells) > 3 and cells[2] == "word"})[::60]
    out += [lib.convert(word, "latin_1995", target) for target in ORTHOGRAPHIES for word in words]
    return list(dict.fromkeys(out))


def mend_texts() -> list:
    """The texts of tests/mend_samples.py and of evaluation/mend-2026-12, each
    also in Cyrillic, and random ones (0.18.0)."""
    samples = mend_samples
    given = [text for text, _, _ in samples.damaged() + samples.pairs() + samples.with_known()] + samples.untouched() + samples.KEPT
    given += [text for text, _ in samples.MARKS + samples.CHARACTERS + samples.at_lines() + samples.LINES + samples.WITH_WORDS]
    given += [lib.convert(text, "latin_1995", "cyrillic") for text in given]
    return list(dict.fromkeys(given + samples.random_texts(900, seed=1800)))


#: The closed classes of akademtranslit.mend that the port has too, and those
#: of its patterns that are made of words.
MEND_LISTS = ("AFTER_HANGING", "AFTER_LETTERS", "ALSO_WORDS", "BEFORE_TUTUQ", "BEFORE_VA", "CLASSES", "CLOSINGS", "ENDS_IN_TUTUQ",
              "FIRST_PARTS", "FIRST_WORDS", "GREETINGS", "IMPERATIVES", "NAMES_LETTERS", "NOT_FIRST", "NOT_TWICE", "NOT_VERBS",
              "PAIRS", "PREFIXES", "SHORT_ADJECTIVES", "TWICE", "VERBS_BEFORE")
MEND_PATTERNS = ("AFTER_WORDS", "ALIKE", "BEFORE_O", "ENDS_IN_G", "IK_IY", "INTENSIVE", "SECOND_PARTS", "SUFFIXES",
                 "SUFFIXES_AFTER_VOWEL", "SURNAME", "VERBAL_NOUN")


def mend_cases(given: list) -> dict:
    """What mend_detailed changes in each of ``given``: ``[text, without
    options, with lines, with words, with both]`` (0.18.0)."""
    module = importlib.import_module("akademtranslit.mend")  # the package's mend() hides it
    lists = {name.lower(): getattr(module, name, None) or getattr(module, f"_{name}") for name in MEND_LISTS}
    words = sorted({*mend_samples.WORDS, *mend_samples.right_words()})
    known = frozenset(words)
    options = ({}, {"lines": True}, {"words": known}, {"lines": True, "words": known})
    changes = lambda text, some: [[c.start, c.end, c.old, c.new, c.kind] for c in lib.mend_detailed(text, **some)]  # noqa: E731
    return {
        "kinds": list(module.KINDS),
        "lists": jsonable(lists),
        "patterns": {name.lower(): getattr(module, f"_{name}_RE").pattern for name in MEND_PATTERNS},
        "words": words,
        "results": [[text, *(changes(text, some) for some in options)] for text in given],
    }


def sentence_rows(data: bytes) -> list:
    """The rows of a sentences.tsv of evaluation/, as dicts by the header,
    without the ``#`` lines."""
    header = None
    rows = []
    for line in data.decode("utf-8").split("\n"):
        if not line or line.startswith("#"):
            continue
        fields = line.split("\t")
        if header is None:
            header = fields
            continue
        rows.append(dict(zip(header, fields)))
    return rows


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="exit 1 unless every fixture matches")
    args = parser.parse_args(argv)
    docs = documents()
    if args.check:
        ok = True
        for name, data in docs.items():
            path = FIXTURES / name
            if not path.exists() or path.read_bytes() != data:
                print(f"differs: js/test/fixtures/{name}")
                ok = False
        if ok:
            print(f"ok: {len(docs)} fixtures match")
        return 0 if ok else 1
    FIXTURES.mkdir(parents=True, exist_ok=True)
    for name, data in docs.items():
        (FIXTURES / name).write_bytes(data)
        print(f"wrote js/test/fixtures/{name} ({len(data):,} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
