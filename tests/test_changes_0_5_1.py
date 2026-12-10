"""Changes in 0.5.1: two fixes to ``Protect(terms=...)``.

* A: a term does not start after a letter or digit and a mark (``ʻ``, ``ʼ``
  and the other forms of ``APOSTROPHE_VARIANTS``). Before, the place after
  ``oʻ`` or a tutuq inside a word was taken for the start of a word:
  ``boʻsh`` with the term ``sh`` -> бўsh. A mark after no letter (an
  opening quote) does not stop a term.
* B: with ``case_insensitive=True`` a term in any case is a term only as a
  whole word; a suffix follows it only where it is written as it is given:
  ``parda`` with the term ``PAR`` -> парда (0.5.0: parда), ``PARda`` ->
  PARда.

The conversion rules are those of 0.5.0 (``RULES_VERSION`` is unchanged).
``js/test/changes-0.5.1.test.js`` has the same tables for the JavaScript port.
"""

from __future__ import annotations

import pytest

from akademtranslit import APOSTROPHE_VARIANTS, Protect, segments, to_cyrillic

# --- A: a term does not start after a letter and a mark --------------------------------

# (input, terms, output): the words of the fix, and two that stay as in 0.5.0.
TERM_AFTER_A_MARK = [
    ("boʻsh", ("sh",), "бўш"),  # 0.4.1 and 0.5.0: бўsh
    ("qoʻshing", ("sh",), "қўшинг"),  # 0.5.0: қўshинг
    ("boʻshlar", ("sh",), "бўшлар"),  # 0.5.0: бўshлар
    ("Oʻzbekiston", ("zbekiston",), "Ўзбекистон"),  # 0.4.1 and 0.5.0: Ўzbekiston
    ("taʼsh", ("sh",), "таъш"),  # 0.4.1 and 0.5.0: таъsh
    # A mark after no letter does not stop a term: as in 0.5.0.
    ("‘AslMatn’ga", ("AslMatn",), "‘AslMatn’ga"),
    ("'AslMatn'", ("AslMatn",), "'AslMatn'"),
]


@pytest.mark.parametrize("text, terms, expected", TERM_AFTER_A_MARK)
def test_a_term_does_not_start_after_a_letter_and_a_mark(text, terms, expected):
    assert to_cyrillic(text, protect=Protect(terms=terms)) == expected


@pytest.mark.parametrize("mark", APOSTROPHE_VARIANTS)
def test_every_mark(mark):
    # After a letter and any form of the mark, not a term; after the mark alone, a term.
    assert segments(f"bo{mark}sh", Protect(tokens=False, terms=("sh",))) == [(f"bo{mark}sh", None)]
    assert segments(f"{mark}sh", Protect(tokens=False, terms=("sh",))) == [(mark, None), ("sh", "term")]
    assert segments(f"x {mark}AslMatn", Protect(terms=("AslMatn",))) == [(f"x {mark}", None), ("AslMatn", "term")]


def test_the_place_after_a_letter_and_a_mark():
    no_tokens = Protect(tokens=False, terms=("sh",))
    # A term still starts at the start of a word, after a space or a mark alone.
    assert segments("sh boʻsh", no_tokens) == [("sh", "term"), (" boʻsh", None)]
    assert segments("boʻ sh", no_tokens) == [("boʻ ", None), ("sh", "term")]
    assert segments("ʻʻsh", no_tokens) == [("ʻʻ", None), ("sh", "term")]
    # A digit counts as a letter, as everywhere in Protect; so does a letter outside the BMP.
    assert segments("2ʻsh", no_tokens) == [("2ʻsh", None)]
    assert segments("\U0001d400ʻsh", no_tokens) == [("\U0001d400ʻsh", None)]
    # A Cyrillic term too, and in any case.
    assert segments("oʻЎзбек", Protect(terms=("Ўзбек",))) == [("oʻЎзбек", None)]
    assert to_cyrillic("taʼsh", protect=Protect(terms=("SH",), case_insensitive=True)) == "таъш"
    # «...» and (...) are not marks.
    assert to_cyrillic("«AslMatn»ga (AslMatn)", protect=Protect(terms=("AslMatn",))) == "«AslMatn»га (AslMatn)"


def test_the_end_of_a_term_is_as_before():
    # A suffix after an apostrophe is still not one.
    assert to_cyrillic("AslMatn'ning", protect=Protect(terms=("AslMatn",))) == "AslMatn'ning"
    assert to_cyrillic("AslMatnning", protect=Protect(terms=("AslMatn",))) == "AslMatnнинг"


# --- B: case_insensitive: a suffix only in the term's own case -----------------------

PAR_PORT_START = ("PAR", "PORT", "START")

# (input, terms, output), all with case_insensitive=True.
IN_ANY_CASE = [
    ("parda", PAR_PORT_START, "парда"),  # 0.5.0: parда
    ("portda", PAR_PORT_START, "портда"),  # 0.5.0: portда
    ("startdan", PAR_PORT_START, "стартдан"),  # 0.5.0: startдан
    ("PARda", PAR_PORT_START, "PARда"),
    ("PORTga", PAR_PORT_START, "PORTга"),
    ("par", PAR_PORT_START, "par"),  # a whole word, as 0.5.0
    ("Port", PAR_PORT_START, "Port"),
    ("nihss", ("NIHSS",), "nihss"),
    ("NIHSSga", ("NIHSS",), "NIHSSга"),
    ("Nihssga", ("NIHSS",), "Ниҳссга"),  # 0.5.0: Nihssга
]


@pytest.mark.parametrize("text, terms, expected", IN_ANY_CASE)
def test_a_term_in_any_case_takes_a_suffix_only_in_its_own_case(text, terms, expected):
    assert to_cyrillic(text, protect=Protect(terms=terms, case_insensitive=True)) == expected


# The same inputs with case_insensitive=False, the default: as in 0.5.0.
IN_ITS_OWN_CASE = [
    ("parda", PAR_PORT_START, "парда"),
    ("portda", PAR_PORT_START, "портда"),
    ("startdan", PAR_PORT_START, "стартдан"),
    ("PARda", PAR_PORT_START, "PARда"),
    ("PORTga", PAR_PORT_START, "PORTга"),
    ("par", PAR_PORT_START, "пар"),
    ("Port", PAR_PORT_START, "Порт"),
    ("nihss", ("NIHSS",), "ниҳсс"),
    ("NIHSSga", ("NIHSS",), "NIHSSга"),
    ("Nihssga", ("NIHSS",), "Ниҳссга"),
]


@pytest.mark.parametrize("text, terms, expected", IN_ITS_OWN_CASE)
def test_case_insensitive_false_is_as_before(text, terms, expected):
    assert to_cyrillic(text, protect=Protect(terms=terms)) == expected


def test_case_insensitive_segments():
    any_case = Protect(terms=PAR_PORT_START, case_insensitive=True)
    assert segments("parda", any_case) == [("parda", None)]
    assert segments("PARda", any_case) == [("PAR", "term"), ("da", None)]
    assert segments("par Port", any_case) == [("par", "term"), (" ", None), ("Port", "term")]
    text = "PARda par Par parda PORTni portni"
    assert to_cyrillic(text, protect=any_case) == "PARда par Par парда PORTни портни"
    # Of two terms that differ only in case, the one written as in the text takes the suffix.
    both = Protect(terms=("PAR", "Par"), case_insensitive=True)
    assert to_cyrillic("PARda Parda parda", protect=both) == "PARда Parда парда"
    # A suffix of one letter, too.
    assert to_cyrillic("NIHSSi Nihssi", protect=Protect(terms=("NIHSS",), case_insensitive=True)) == "NIHSSи Ниҳсси"
