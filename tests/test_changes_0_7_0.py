"""Changes in 0.7.0: ``validate(..., codes=...)`` and ``validate_counts``.

An integrator shows the findings of ``validate`` to users as a list of
mistakes, but not every code: not ``invisible`` and ``decomposed``, and not
``latin-1995-word`` and ``latin-2026-word`` before the target orthography is
chosen. They asked for two things:

1. ``codes``: ``None`` (the default) returns every finding, as 0.6.1 does; a
   list, tuple, set or frozenset of codes of ``CODES`` returns the findings
   with one of them only, in the same order; an empty one returns ``[]``. An
   unknown code is a ValueError; one ``str``, another kind of collection or
   a code that is not a ``str`` is a TypeError.
2. The findings are made first and picked after, so the rule of at most one
   finding per word holds: a word whose finding is left out gets none in its
   place (``o'zbеk`` with a Cyrillic ``е`` is ``mixed-script``, never
   ``mark-form``).
3. ``validate_counts``: code -> number, the codes with a finding only, in
   the order of ``CODES``; the arguments and the errors of ``validate``.

The command line (``validate --codes``, ``--counts``) is in test_cli.py.
``js/test/changes-0.7.0.test.js`` has the same tables for the JavaScript
port; tools/make-fixtures.py records the same calls on every golden input
and the errors, for js/test/traps.test.js and js/test/api.test.js.
"""

from __future__ import annotations

import json
import warnings
from collections import Counter
from pathlib import Path

import pytest

import akademtranslit
from akademtranslit import CYRILLIC, LATIN_1995, LATIN_2026, SCRIPTS, validate, validate_counts
from akademtranslit.checks import CODES

GOLDEN = Path(__file__).resolve().parent.parent / "golden"

# The codes the integrator leaves out before the target orthography is chosen.
HIDDEN = ("invisible", "decomposed", "latin-1995-word", "latin-2026-word")
SHOWN = tuple(code for code in CODES if code not in HIDDEN)

# --- three texts, every code -------------------------------------------------------------

# (text, orthography, every finding): between them, all 11 codes.
TEXTS = [
    (
        "Tosh­kent Özbek Toshkеnt Тошкент Oʻzbekiston Ŏzbek Ōzbek",
        LATIN_2026,
        [
            (0, 4, "digraph", "Toş"),
            (4, 5, "invisible", ""),
            (10, 12, "decomposed", "Ö"),
            (17, 25, "mixed-script", "Toshkent"),
            (26, 33, "cyrillic-word", "Toşkent"),
            (34, 45, "latin-1995-word", "Özbekiston"),
            (46, 51, "look-alike", "Özbek"),
            (52, 57, "letter-form", "Özbek"),
        ],
    ),
    (
        "Özbekiston oʼzbek o'zbek o'zbеk Ŏzbek",
        LATIN_1995,
        [
            (0, 10, "latin-2026-word", "Oʻzbekiston"),
            (11, 17, "wrong-mark", "oʻzbek"),
            (18, 24, "mark-form", "oʻzbek"),
            (25, 31, "mixed-script", "o'zbek"),
            (32, 37, "look-alike", "Oʻzbek"),
        ],
    ),
    (
        "Тошкент oʻrdak, şahar, Тошкeнт, Google",  # a Latin e
        CYRILLIC,
        [
            (8, 14, "latin-1995-word", "ўрдак"),
            (16, 21, "latin-2026-word", "шаҳар"),
            (23, 30, "mixed-script", "Тошкент"),
        ],
    ),
]

# The same counts, in the order of CODES.
COUNTS = [
    {
        "invisible": 1,
        "decomposed": 1,
        "mixed-script": 1,
        "cyrillic-word": 1,
        "latin-1995-word": 1,
        "look-alike": 1,
        "letter-form": 1,
        "digraph": 1,
    },
    {"mixed-script": 1, "latin-2026-word": 1, "look-alike": 1, "wrong-mark": 1, "mark-form": 1},
    {"mixed-script": 1, "latin-1995-word": 1, "latin-2026-word": 1},
]

IDS = ["latin_2026", "latin_1995", "cyrillic"]


def picked(found, codes):
    return [finding for finding in found if finding[2] in codes]


def test_the_texts_have_every_code():
    assert {f[2] for _, _, found in TEXTS for f in found} == set(CODES)


@pytest.mark.parametrize("text,orthography,found", TEXTS, ids=IDS)
def test_without_codes_every_finding(text, orthography, found):
    assert validate(text, orthography) == found
    assert validate(text, orthography, codes=None) == found
    assert validate(text, orthography, codes=CODES) == found
    assert validate(text, orthography, codes=list(CODES)) == found


@pytest.mark.parametrize("code", CODES)
def test_each_code_alone(code):
    hits = 0
    for text, orthography, found in TEXTS:
        result = validate(text, orthography, codes=[code])
        assert result == picked(found, {code})
        hits += len(result)
    assert hits >= 1


@pytest.mark.parametrize("kind", [list, tuple, set, frozenset])
@pytest.mark.parametrize(
    "codes",
    [
        ("digraph", "invisible"),
        ("mark-form", "wrong-mark", "latin-2026-word"),
        ("mixed-script", "cyrillic-word", "latin-1995-word", "latin-2026-word"),
        ("digraph", "digraph", "letter-form"),
        SHOWN,
        HIDDEN,
    ],
)
def test_several_codes_keep_the_order(kind, codes):
    for text, orthography, found in TEXTS:
        assert validate(text, orthography, codes=kind(codes)) == picked(found, set(codes))


@pytest.mark.parametrize("empty", [[], (), set(), frozenset()])
def test_no_code_no_finding(empty):
    for text, orthography, _ in TEXTS:
        assert validate(text, orthography, codes=empty) == []
        assert validate_counts(text, orthography, codes=empty) == {}


def test_what_the_integrator_shows():
    text, orthography, found = TEXTS[0]
    assert validate(text, orthography, codes=SHOWN) == [
        (0, 4, "digraph", "Toş"),
        (17, 25, "mixed-script", "Toshkent"),
        (26, 33, "cyrillic-word", "Toşkent"),
        (46, 51, "look-alike", "Özbek"),
        (52, 57, "letter-form", "Özbek"),
    ]
    assert validate_counts(text, orthography, codes=SHOWN) == {
        "mixed-script": 1,
        "cyrillic-word": 1,
        "look-alike": 1,
        "letter-form": 1,
        "digraph": 1,
    }


# --- one finding per word, after the filter too -----------------------------------------


def test_a_word_left_out_gets_no_other_finding():
    # o'zbеk, with a Cyrillic е: mixed-script comes first. Its ' would be a
    # mark-form in a word of Latin letters only.
    word = "o'zbеk"
    assert validate(word, LATIN_1995) == [(0, 6, "mixed-script", "o'zbek")]
    assert validate("o'zbek", LATIN_1995) == [(0, 6, "mark-form", "oʻzbek")]
    assert validate(word, LATIN_1995, codes=["mark-form"]) == []
    assert validate(word, LATIN_1995, codes=[c for c in CODES if c != "mixed-script"]) == []
    assert validate_counts(word, LATIN_1995, codes=["mark-form"]) == {}
    # Toshkеnt, with a Cyrillic е, would be a digraph in Latin letters only.
    text = "Toshkеnt shahri"
    assert validate(text, LATIN_2026) == [(0, 8, "mixed-script", "Toshkent"), (9, 15, "digraph", "şahri")]
    assert validate(text, LATIN_2026, codes={"digraph"}) == [(9, 15, "digraph", "şahri")]
    assert validate_counts(text, LATIN_2026, codes={"digraph"}) == {"digraph": 1}


def test_a_character_finding_and_a_word_finding_are_picked_apart():
    # invisible and decomposed are findings of characters, besides the
    # finding of the word they are in.
    text = "Tosh­kent Özbek"
    assert validate(text, LATIN_2026) == [
        (0, 4, "digraph", "Toş"),
        (4, 5, "invisible", ""),
        (10, 12, "decomposed", "Ö"),
    ]
    assert validate(text, LATIN_2026, codes=["invisible", "decomposed"]) == [
        (4, 5, "invisible", ""),
        (10, 12, "decomposed", "Ö"),
    ]
    assert validate(text, LATIN_2026, codes=["digraph"]) == [(0, 4, "digraph", "Toş")]


# --- the golden inputs: None is 0.6.1, and the codes only pick ----------------------------


def golden_cases():
    """The 1276 golden inputs of 0.7.0 (c0001-c1276): the ones added after
    may have findings that a later release changes (0.8.0, a closing quote).
    Three suggestions changed since: пицца is pitsa (0.15.0), and MÇJ and
    МЧЖнинг are MChJ and MChJning (0.16.0)."""
    cases = json.loads((GOLDEN / "inputs.json").read_text(encoding="utf-8"))["cases"]
    golden = (GOLDEN / "golden-0.6.1.json").read_text(encoding="utf-8")
    for old, new in (("pitssa", "pitsa"), ("MCHJ", "MChJ"), ("MCHJning", "MChJning")):
        golden = golden.replace(f'"{old}"', f'"{new}"')
    results = json.loads(golden)["results"]
    return [(case["id"], case["text"], results[case["id"]]) for case in cases if int(case["id"][1:]) <= 1276]


GOLDEN_CASES = golden_cases()


def test_without_codes_validate_is_0_6_1_on_every_golden_input():
    assert len(GOLDEN_CASES) == 1276
    for case_id, text, row in GOLDEN_CASES:
        for orthography in SCRIPTS:
            expected = row["validate_" + orthography]
            assert [list(f) for f in validate(text, orthography)] == expected, case_id
            assert [list(f) for f in validate(text, orthography, codes=None)] == expected, case_id


@pytest.mark.parametrize("codes", [(code,) for code in CODES] + [SHOWN, HIDDEN], ids=lambda c: ",".join(c))
def test_codes_pick_from_the_findings_of_every_golden_input(codes):
    for case_id, text, row in GOLDEN_CASES:
        for orthography in SCRIPTS:
            expected = [f for f in row["validate_" + orthography] if f[2] in codes]
            assert [list(f) for f in validate(text, orthography, codes=codes)] == expected, case_id


def test_validate_counts_on_every_golden_input():
    for case_id, text, row in GOLDEN_CASES:
        for orthography in SCRIPTS:
            counts = Counter(f[2] for f in row["validate_" + orthography])
            expected = {code: counts[code] for code in CODES if counts[code]}
            result = validate_counts(text, orthography)
            assert result == expected, case_id
            assert list(result) == list(expected), case_id


# --- validate_counts ----------------------------------------------------------------------


@pytest.mark.parametrize("text,orthography,found", TEXTS, ids=IDS)
def test_validate_counts(text, orthography, found):
    counts = COUNTS[[t for t, _, _ in TEXTS].index(text)]
    assert validate_counts(text, orthography) == counts
    # The keys in the order of CODES, not of the text.
    assert list(validate_counts(text, orthography)) == list(counts) == [c for c in CODES if c in counts]
    assert sum(counts.values()) == len(found)
    assert validate_counts(text, orthography, codes=["mixed-script", "look-alike"]) == {
        code: n for code, n in counts.items() if code in ("mixed-script", "look-alike")
    }


def test_validate_counts_keys_follow_codes_not_the_text():
    # digraph comes first in the text, latin-1995-word first in CODES.
    counts = validate_counts("Toshkent shahri Oʻzbekiston", LATIN_2026)
    assert list(counts.items()) == [("latin-1995-word", 1), ("digraph", 2)]


def test_validate_counts_of_empty_text():
    for orthography in SCRIPTS:
        assert validate_counts("", orthography) == {}
        assert validate_counts("", orthography, codes=["digraph"]) == {}
    assert validate_counts("Toshkent", LATIN_1995) == {}
    assert type(validate_counts("Toshkent", LATIN_2026)) is dict


def test_validate_counts_takes_the_arguments_of_validate():
    assert validate_counts("Тошкент obyektgoʻshti", "uz-Cyrl", lexicon=False) == {"latin-1995-word": 1}
    text = "Toshkent https://shahar.uz"
    assert validate_counts(text, "uz-Latn-2026") == {"digraph": 1}
    assert validate_counts(text, LATIN_2026, protect=False) == {"digraph": 2}
    assert validate_counts(text, LATIN_2026, protect=False, codes=("mixed-script",)) == {}


def test_validate_counts_is_public():
    assert "validate_counts" in akademtranslit.__all__
    assert akademtranslit.validate_counts is validate_counts


# --- errors ---------------------------------------------------------------------------------

BAD = [
    ("digraph", TypeError, "not one str"),
    ("", TypeError, "not one str"),
    (5, TypeError, "not int"),
    ({"digraph": 1}, TypeError, "not dict"),
    ((code for code in CODES), TypeError, "not generator"),
    (b"digraph", TypeError, "not bytes"),
    ([1], TypeError, "a code must be a str, not int"),
    (["digraph", None], TypeError, "a code must be a str, not NoneType"),
    (["foo"], ValueError, "unknown code: 'foo'"),
    (["digraph", "Digraph"], ValueError, "unknown code: 'Digraph'"),
    (("round-trip",), ValueError, "unknown code: 'round-trip'"),
    ({"separator"}, ValueError, "unknown code: 'separator'"),
    # Every element is checked for its type before any for its value.
    ([1, "foo"], TypeError, "a code must be a str"),
    (["foo", 1], TypeError, "a code must be a str"),
]


@pytest.mark.parametrize("function", [validate, validate_counts])
@pytest.mark.parametrize("codes,error,message", BAD)
def test_bad_codes(function, codes, error, message):
    # Before the text is read: empty text raises too.
    for text in ("Toshkent", ""):
        with pytest.raises(error, match=message):
            function(text, LATIN_2026, codes=codes)


def test_an_unknown_code_lists_the_codes():
    with pytest.raises(ValueError) as caught:
        validate("Toshkent", LATIN_2026, codes=["foo"])
    assert str(caught.value).endswith("expected one of " + ", ".join(CODES))


def test_a_set_names_the_same_unknown_code_every_time():
    with pytest.raises(ValueError, match="unknown code: 'bar'"):
        validate("x", LATIN_2026, codes={"foo", "bar", "digraph"})


@pytest.mark.parametrize("function", [validate, validate_counts])
def test_the_orthography_is_checked_first(function):
    with pytest.raises(ValueError, match="unknown orthography"):
        function("x", "auto", codes="digraph")
    with pytest.raises(TypeError):
        function("x")


@pytest.mark.parametrize("function", [validate, validate_counts])
def test_the_warning_points_at_the_caller(function):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        function("Toshkent", "uz", codes=["digraph"])
    assert [Path(w.filename).name for w in caught] == [Path(__file__).name]


def test_migration_report_is_as_before():
    report = akademtranslit.migration_report("Isʼhoq va asʼhob, ma'no")
    assert report["check"] == [
        (0, 6, "separator", "Ishoq"),
        (10, 16, "separator", "ashob"),
        (18, 23, "mark-form", "maʼno"),
    ]
    with pytest.raises(TypeError):
        akademtranslit.migration_report("x", codes=["digraph"])
