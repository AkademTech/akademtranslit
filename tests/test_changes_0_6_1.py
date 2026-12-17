"""Changes in 0.6.1: ``ʼ`` and ``ʻ`` before a word are quotes, not letters.

``ʼ`` (U+02BC) and ``ʻ`` (U+02BB) are letters to Unicode (category Lm), so a
run of letters took them in at the start and at the end of a word. Where they
stand for quotes -- typed so, or written so by a normalizer that turns ``'``
into ``ʼ`` -- the word was misread: ``ʼЕрʼ`` gave ``ʼerʼ`` and ``ʼYerʼ dedi``
gave ``Ъеръ деди``. ASCII ``'``, ``‘’`` and ````` were never letters.

1. The marks before the first letter of a word (any of
   ``APOSTROPHE_VARIANTS``) are not part of it, and stay as they are: an
   Uzbek word does not begin with the tutuq belgisi or ``ʻ``.
2. A mark after the last letter is part of the word (``jamʼ``, ``boʻ``),
   except that where ``k`` marks open it, as many as ``k`` marks at the end
   close it, each the same character as the one that opens it, outermost
   first: ``ʼjamʼʼ`` is ``ʼ`` + ``jamʼ`` + ``ʼ``.
3. With an initial capital, the first character of the result that has case
   is made a capital, not the first character.

4. After ``o`` or ``g``, two marks before a letter are the turned comma and
   the tutuq belgisi, in one word: ``mo''jiza`` and ``mo‘’jiza`` are
   ``moʻʼjiza`` (0.6.0 cut them after the first mark: ``moʻ'jiza``).

A mark with no letter after it is read as before: ``ʼ`` on its own is the
tutuq belgisi (golden input c0271), and so is one beside a number. Every
function that splits text into words follows the rule -- ``convert`` in all
directions, ``source="auto"``, ``validate``, ``migration_report``,
``script_spans``, ``normalize_apostrophes``, ``sort_key`` (the quotes are
not counted) -- except ``normalize``, whose output does not change in a
patch release. ``js/test/changes-0.6.1.test.js`` has the same tables for the
JavaScript port.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from akademtranslit import (
    APOSTROPHE_VARIANTS,
    CYRILLIC,
    LATIN_1995,
    LATIN_2026,
    Protect,
    WordList,
    apply_spelling,
    convert,
    migration_report,
    normalize,
    normalize_apostrophes,
    script_spans,
    sort_key,
    suggest_spelling,
    to_cyrillic,
    to_latin,
    validate,
)
from akademtranslit import rules

C, L95, L26 = CYRILLIC, LATIN_1995, LATIN_2026

# --- the rows of the report -----------------------------------------------------------

# (text, source, target, 0.6.1); the comment is what 0.6.0 gave.
FIXED = [
    ("ʼЕрʼ", C, L95, "ʼYerʼ"),  # ʼerʼ
    ("ʼМоскваʼ", C, L95, "ʼMoskvaʼ"),  # ʼmoskvaʼ
    ("ʻТошкентʻ", C, L95, "ʻToshkentʻ"),  # ʼtoshkentʼ
    ("ʼYerʼ", C, L95, "ʼYerʼ"),  # ʼyerʼ (Latin text read as Cyrillic)
    ("ʼYerʼ dedi", L95, C, "ʼЕрʼ деди"),  # Ъеръ деди
    ("ʻYerʻ dedi", L95, C, "ʻЕрʻ деди"),  # Ъеръ деди
    ("ʼYerʼ dedi", L95, L26, "ʼYerʼ dedi"),  # ʼyerʼ dedi
    ("ʼjamʼʼ", L95, C, "ʼжамъʼ"),  # ъжамъъ
    ("ʼжамъʼ", C, L95, "ʼjamʼʼ"),  # as 0.6.0
]

# As in 0.6.0.
SAME = [
    ("'Yer' dedi", L95, C, "'Ер' деди"),
    ("‘Oʻzbekiston’", L95, C, "‘Ўзбекистон’"),
    ("jamʼ", L95, C, "жамъ"),
    ("shamʼ", L95, C, "шамъ"),
    ("manʼ etildi", L95, C, "манъ этилди"),
    ("mamnuʼ", L95, C, "мамнуъ"),
    ("«jamʼ»", L95, C, "«жамъ»"),
    ("maʼno", L95, C, "маъно"),
    ("Oʻzbekiston", L95, C, "Ўзбекистон"),
    ("OʻZBEKISTON", L95, C, "ЎЗБЕКИСТОН"),
    ("MChJ", L95, C, "МЧЖ"),
    ("ToshDU", L95, C, "ТошДУ"),
    ("AQShda", L95, C, "АҚШда"),
    ("maʼno", L95, L26, "maʼno"),
    ("Oʻzbekiston", L95, L26, "Özbekiston"),
    ("OʻZBEKISTON", L95, L26, "ÖZBEKISTON"),
    ("MChJ", L95, L26, "MÇJ"),
    ("ToshDU", L95, L26, "ToşDU"),
    ("AQShda", L95, L26, "AQŞda"),
]


@pytest.mark.parametrize("text, source, target, expected", FIXED + SAME)
def test_the_rows(text, source, target, expected):
    assert convert(text, source, target) == expected


# --- the edges ------------------------------------------------------------------------

EDGES = [
    ("ʼʼЕрʼʼ", C, L95, "ʼʼYerʼʼ"),  # two at each end
    ("ʼЕр", C, L95, "ʼYer"),  # at the start only
    ("Ерʼ", C, L95, "Yerʼ"),  # at the end only: part of the word, as in 0.6.0
    ("ʼЕрʻ", C, L95, "ʼYerʼ"),  # another mark at the end: part of the word
    ("ʼʻЕрʻʼ", C, L95, "ʼʻYerʻʼ"),  # two marks, closed outermost first
    ("ʼʻЕрʼʻ", C, L95, "ʼʻYerʼʼ"),  # not in that order: part of the word
    ("ʼЕрʼʼ", C, L95, "ʼYerʼʼ"),  # one opens, one closes, one is the word's
    ("ʹЕрʹ", C, L95, "ʹYerʹ"),  # the prime, the third mark that is a letter
    ("(ʼЕрʼ)", C, L95, "(ʼYerʼ)"),  # beside punctuation
    ("ʼЎЗБЕКИСТОНʼ", C, L95, "ʼOʻZBEKISTONʼ"),  # all caps
    ("ʼЕрʼ ва ʻҚумʻ", C, L26, "ʼYerʼ va ʻQumʻ"),
    ("ʼbogʼ", L95, C, "ʼбогʼ"),  # the same mark closes it, after g too
    ("ʻbogʻʻ", L95, C, "ʻбоғʻ"),
    ("ʼXIXʼ asr", L95, C, "ʼXIXʼ аср"),  # a Roman numeral in quotes
    ("2026 ʼyilʼ", L95, C, "2026 ʼйилʼ"),  # a quoted word is not a date's, as before
    ("ʼYerʼ dedi", "auto", C, "ʼЕрʼ деди"),
    ("ʼЕрʼ деди", "auto", L26, "ʼYerʼ dedi"),
]


@pytest.mark.parametrize("text, source, target, expected", EDGES)
def test_the_edges(text, source, target, expected):
    assert convert(text, source, target) == expected


@pytest.mark.parametrize(
    "text, source, target, expected",
    [
        ("ʼ", L95, C, "ъ"),  # golden c0271: the tutuq belgisi on its own
        ("ʻ", L95, C, "ъ"),  # golden c0339
        ("a ʼ b", L95, C, "а ъ б"),
        ("ʼ2026ʼ", L95, C, "ъ2026ъ"),
        ("ʼ2026ʼ", C, L95, "ʼ2026ʼ"),
    ],
)
def test_a_mark_with_no_letter_after_it_is_read_as_before(text, source, target, expected):
    assert convert(text, source, target) == expected


def test_a_protected_url_stays_as_it_is():
    url = "https://example.com/ʼЕрʼ"
    assert convert(url, C, L95) == url
    assert convert("ʼЕрʼ " + url, C, L95) == "ʼYerʼ " + url
    assert convert("ʼЕрʼ " + url, C, L95, protect=False) == "ʼYerʼ https://example.com/ʼYerʼ"


@pytest.mark.parametrize("mark", APOSTROPHE_VARIANTS)
def test_every_mark_before_a_word(mark):
    # The five that are not letters were never part of the word; the three
    # that are, are not now. Each stays as it was typed.
    assert convert(mark + "Ер", C, L95) == mark + "Yer"
    assert convert(mark + "Yer dedi", L95, C) == mark + "Ер деди"


# --- two marks after o or g -------------------------------------------------------------

# (text, source, target, 0.6.1); the comment is what 0.6.0 gave.
TWO_MARKS = [
    ("mo''jiza", L95, L95, "moʻʼjiza"),  # moʻ'jiza
    ("mo''jiza", L95, C, "мўъжиза"),  # мў'жиза
    ("mo''jiza", L95, L26, "möʼjiza"),  # mö'jiza
    ("mo‘’jiza", L95, C, "мўъжиза"),  # мў’жиза
    ("mo’’jiza", L95, C, "мўъжиза"),
    ("mo``jiza", L95, C, "мўъжиза"),
    ("Mo''tabar", L95, C, "Мўътабар"),
    ("Mo''tabar", L95, L26, "Möʼtabar"),
    ("mo''tadil", L95, C, "мўътадил"),
    ("MO''JIZA", L95, C, "МЎЪЖИЗА"),
    ("go''zal", L95, L95, "goʻʼzal"),
    ("ʼmo''jizaʼ", L95, C, "ʼмўъжизаʼ"),
    # as in 0.6.0
    ("moʻʼjiza", L95, L26, "möʼjiza"),
    ("moʻʼjiza", L95, C, "мўъжиза"),
    ("мўъжиза", C, L95, "moʻjiza"),
    ("mo'ʼjiza", L95, L95, "moʻʼjiza"),
    ("moʻ'jiza", L95, L95, "moʻʼjiza"),
    ("ma'no", L95, L95, "maʼno"),
    ("o'zbek", L95, L95, "oʻzbek"),
    ("sun'iy", L95, L95, "sunʼiy"),
    ("bo'", L95, L95, "boʻ"),  # one mark at the end
    ("bo''", L95, L95, "boʻ'"),  # two at the end: no letter after them
    ("ma''no", L95, L95, "ma''no"),  # not after o or g
    ("mo'''jiza", L95, L95, "moʻ''jiza"),  # three
]


@pytest.mark.parametrize("text, source, target, expected", TWO_MARKS)
def test_two_marks_after_o_or_g(text, source, target, expected):
    assert convert(text, source, target) == expected


def test_two_marks_after_o_or_g_are_one_word():
    assert validate("mo''jiza", L95) == [(0, 8, "mark-form", "moʻʼjiza")]  # 0.6.0: (0, 3, ..., "moʻ")
    assert validate("mo‘’jiza", L95) == [(0, 8, "mark-form", "moʻʼjiza")]
    assert validate("moʻʼjiza", L95) == []
    assert script_spans("mo''jiza") == [("mo''jiza", "latin_1995")]
    report = migration_report("mo''jiza")
    assert (report["words"], report["round_trip"], report["result"]) == (1, True, "möʼjiza")
    for text in ("mo''jiza", "mo‘’jiza", "moʻʼjiza"):
        assert normalize_apostrophes(text) == "moʻʼjiza"
        # 0.6.0 left the marks of moʻʼjiza as they were in "ascii"; both are
        # marks of the word, so both are ' now.
        assert normalize_apostrophes(text, "ascii") == "mo''jiza"
        for style in ("unicode", "ascii"):
            once = normalize_apostrophes(text, style)
            assert normalize_apostrophes(once, style) == once
            assert normalize_apostrophes(once) == "moʻʼjiza"
        assert sort_key(text, L95)[0] ==sort_key("moʻʼjiza", L95)[0] == (22, 35, 39, 19, 18, 34, 11)
        assert normalize(text) == "mojiza"


# --- out of scope, as in 0.6.0 ----------------------------------------------------------


@pytest.mark.parametrize(
    "text, source, target, expected",
    [
        ("IgЕ", C, L95, "IgYe"),  # a Latin word with a Cyrillic Е
        ("Оʼзбек", C, L95, "Oʼzbek"),  # a Cyrillic О and the tutuq belgisi
        ("'ma'no'", L95, C, "'маъно'"),  # an ASCII closing quote after o: 'маънў until 0.8.0
        ("Botsvana", L95, C, "Ботсвана"),  # Боцвана until 0.8.0, the table of official names
        ("Prinsipi", L95, C, "Принципи"),  # alone, not the name San-Tome va Prinsipi
    ],
)
def test_out_of_scope_rows_are_as_they_were(text, source, target, expected):
    assert convert(text, source, target) == expected


# The rule looks at one word: a quote around two or more keeps its closing mark
# in the last word, and a mark beside a protected span has no word to open.
@pytest.mark.parametrize(
    "text, protect, expected",
    [
        ("ʼV asrʼ", True, "ʼV асръ"),  # 0.6.0: Ъв асръ
        ("ʼe-ilovaʼ", True, "ʼе-иловаъ"),  # 0.6.0: ъе-иловаъ
        ("ʼToshkent shahriʼ", True, "ʼТошкент шаҳриъ"),  # 0.6.0: Ътошкент шаҳриъ
        ("ʼAslMatnʼ", Protect(terms=("AslMatn",)), "ъAslMatnъ"),  # as in 0.6.0
        ("ʼSpO2ʼ", True, "ъSpO2ъ"),  # as in 0.6.0
    ],
)
def test_the_rule_looks_at_one_word(text, protect, expected):
    assert convert(text, L95, C, protect=protect) == expected


def test_spelling_sees_the_word():
    words = WordList(["patsiyent", "taʼqib", "kitob"])
    found = suggest_spelling("ʼPatsientgaʼ taqib", words)
    assert [(s.start, s.end, s.word, s.suggestions) for s in found] == [
        (1, 11, "Patsientga", ("Patsiyentga",)),
        (13, 18, "taqib", ("taʼqib",)),
    ]
    assert apply_spelling("ʼPatsientgaʼ taqib", words)[0] == "ʼPatsiyentgaʼ taʼqib"


# --- the other functions that split words -----------------------------------------------


def test_case_starts_at_the_first_letter_with_case():
    assert rules.apply_case("Ер", "ʼyer") == "ʼYer"
    assert rules.apply_case("𝐀Ş", "𝐀ş") == "𝐀Ş"  # 𝐀 is a letter without case
    assert rules.apply_case("Ер", "yer") == "Yer"


def test_word_span():
    spans = {
        "ʼЕрʼ": (1, 3),
        "ʼjamʼʼ": (1, 5),
        "ʼʼЕрʼʼ": (2, 4),
        "ʼЕр": (1, 3),
        "Ерʼ": (0, 3),
        "ʼЕрʻ": (1, 4),
        "ʼʻЕрʻʼ": (2, 4),
        "ʼʻЕрʼʻ": (2, 6),
        "ʼ": (0, 1),
        "ʼʼ": (0, 2),
    }
    assert {run: rules._word_span(run) for run in spans} == spans


def test_map_words_keeps_the_quotes():
    assert rules.map_words("ʼЕрʼ ва ʼjamʼʼ", str.upper) == "ʼЕРʼ ВА ʼJAMʼʼ"


def test_validate_and_script_spans_see_the_word():
    assert validate("ʼЕрʼ", L95) == [(1, 3, "cyrillic-word", "Yer")]
    assert validate("ʼYerʼ dedi", C) == validate("Yer dedi", C) == []
    assert script_spans("ʼЕрʼ") == [("ʼ", None), ("Ер", "cyrillic"), ("ʼ", None)]
    report = migration_report("ʼYerʼ dedi")
    assert (report["words"], report["check"], report["result"]) == (2, [], "ʼYerʼ dedi")


@pytest.mark.parametrize("style", ["unicode", "ascii"])
def test_normalize_apostrophes_leaves_the_quotes(style):
    # 0.6.0 read the closing ʼ after o or g as the turned comma: ʼRadioʻ.
    assert normalize_apostrophes("ʼRadioʼ va ʼbogʼ", style) == "ʼRadioʼ va ʼbogʼ"


@pytest.mark.parametrize("orthography", [LATIN_1995, LATIN_2026])
def test_sort_key_does_not_count_the_quotes(orthography):
    def primary(text):
        return sort_key(text, orthography)[0]

    assert primary("ʼmanoʼ") == primary("ʻmanoʻ") == primary("ʼmano") == primary("mano")
    assert primary("ʼjamʼʼ") == primary("jamʼ")
    assert primary("ʼ") == (39,)  # the tutuq belgisi on its own, as in 0.6.0
    assert primary("a ʼ b") == (11, 0, 39, 0, 12)


# --- the golden inputs of 0.6.1 ----------------------------------------------------------

GOLDEN_INPUTS = Path(__file__).resolve().parent.parent / "golden" / "inputs.json"

# id -> (text, tags, (to_cyrillic, to_latin_1995, to_latin_2026)).
NEW_INPUTS = {
    "c1257": ("ʼЕрʼ", ["quotes-0.6.1", "consumer-report", "cyrillic"], ("ʼЕрʼ", "ʼYerʼ", "ʼYerʼ")),
    "c1258": ("ʼМоскваʼ", ["quotes-0.6.1", "consumer-report", "cyrillic"], ("ʼМоскваʼ", "ʼMoskvaʼ", "ʼMoskvaʼ")),
    "c1259": ("ʻТошкентʻ", ["quotes-0.6.1", "consumer-report", "cyrillic"],
              ("ʻТошкентʻ", "ʻToshkentʻ", "ʻToşkentʻ")),
    "c1260": ("ʼYerʼ", ["quotes-0.6.1", "consumer-report", "latin_1995"], ("ʼЕрʼ", "ʼYerʼ", "ʼYerʼ")),
    "c1261": ("ʼYerʼ dedi", ["quotes-0.6.1", "consumer-report", "latin_1995"],
              ("ʼЕрʼ деди", "ʼYerʼ dedi", "ʼYerʼ dedi")),
    "c1262": ("ʻYerʻ dedi", ["quotes-0.6.1", "consumer-report", "latin_1995"],
              ("ʻЕрʻ деди", "ʻYerʻ dedi", "ʻYerʻ dedi")),
    "c1263": ("ʼjamʼʼ", ["quotes-0.6.1", "consumer-report", "latin_1995"], ("ʼжамъʼ", "ʼjamʼʼ", "ʼjamʼʼ")),
    "c1264": ("ʼжамъʼ", ["quotes-0.6.1", "consumer-report", "cyrillic"], ("ʼжамъʼ", "ʼjamʼʼ", "ʼjamʼʼ")),
    "c1265": ("ʼʼЕрʼʼ", ["quotes-0.6.1", "cyrillic"], ("ʼʼЕрʼʼ", "ʼʼYerʼʼ", "ʼʼYerʼʼ")),
    "c1266": ("ʼЕр", ["quotes-0.6.1", "cyrillic"], ("ʼЕр", "ʼYer", "ʼYer")),
    "c1267": ("Ерʼ", ["quotes-0.6.1", "cyrillic"], ("Ерʼ", "Yerʼ", "Yerʼ")),
    "c1268": ("ʼЕрʻ", ["quotes-0.6.1", "cyrillic"], ("ʼЕрʼ", "ʼYerʼ", "ʼYerʼ")),
    "c1269": ("(ʼЕрʼ)", ["quotes-0.6.1", "cyrillic"], ("(ʼЕрʼ)", "(ʼYerʼ)", "(ʼYerʼ)")),
    "c1270": ("ʼ2026ʼ", ["quotes-0.6.1", "latin_1995"], ("ъ2026ъ", "ʼ2026ʼ", "ʼ2026ʼ")),
    "c1271": ("ʼЎЗБЕКИСТОНʼ", ["quotes-0.6.1", "cyrillic"],
              ("ʼЎЗБЕКИСТОНʼ", "ʼOʻZBEKISTONʼ", "ʼÖZBEKISTONʼ")),
    "c1272": ("ʼЕрʼ https://example.com/ʼЕрʼ", ["quotes-0.6.1", "url", "cyrillic"],
              ("ʼЕрʼ https://example.com/ʼЕрʼ", "ʼYerʼ https://example.com/ʼЕрʼ",
               "ʼYerʼ https://example.com/ʼЕрʼ")),
    "c1273": ("mo''jiza", ["two-marks-0.6.1", "latin_1995"], ("мўъжиза", "moʻʼjiza", "möʼjiza")),
    "c1274": ("mo‘’jiza", ["two-marks-0.6.1", "latin_1995"], ("мўъжиза", "moʻʼjiza", "möʼjiza")),
    "c1275": ("Mo''tabar", ["two-marks-0.6.1", "latin_1995"], ("Мўътабар", "Moʻʼtabar", "Möʼtabar")),
    "c1276": ("mo''tadil", ["two-marks-0.6.1", "latin_1995"], ("мўътадил", "moʻʼtadil", "möʼtadil")),
}


def test_the_new_inputs_are_golden_inputs():
    doc = json.loads(GOLDEN_INPUTS.read_bytes().decode("utf-8"))
    cases = {case["id"]: case for case in doc["cases"]}
    ids = [case["id"] for case in doc["cases"]]
    start = ids.index(next(iter(NEW_INPUTS)))  # in a row; 0.8.0 adds more after them
    assert ids[start:start + len(NEW_INPUTS)] == list(NEW_INPUTS)
    assert {i: (cases[i]["text"], cases[i]["tags"]) for i in NEW_INPUTS} == {
        i: (text, tags) for i, (text, tags, _) in NEW_INPUTS.items()
    }


@pytest.mark.parametrize("case_id", sorted(NEW_INPUTS))
def test_the_new_inputs_convert(case_id):
    text, _, expected = NEW_INPUTS[case_id]
    assert (to_cyrillic(text), to_latin(text, LATIN_1995), to_latin(text)) == expected


def test_normalize_is_as_in_0_6_0():
    # Its output does not change in a patch release: the quotes are still
    # read as 0.6.0 read them.
    assert normalize("ʼЕрʼ") == "er"
    assert normalize("Ерʼ") == normalize("ʼYerʼ") == "yer"
    assert normalize("ʻТошкентʻ") == "toshkent"
