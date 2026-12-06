"""Changes in 0.4.0: two rules from the official spelling dictionary.

* ``е-`` (electronic): a lone ``е`` before a hyphen and a letter is ``e`` in
  both directions (е-илова <-> e-ilova).
* ``мавқе`` with the third-person possessive is ``mavqeyi`` (мавқеи <->
  mavqeyi).

Each rule has the examples it was made for, its boundaries, both Latin
orthographies, ``source="auto"`` and a protected span.
``js/test/changes-0.4.0.test.js`` has the same tables for the JavaScript port.
"""

from __future__ import annotations

import pytest

from akademtranslit import CYRILLIC, LATIN_1995, LATIN_2026, convert, normalize, to_cyrillic, to_latin
from akademtranslit.rules import convert_cyrillic_word, cyrillic_word_to_latin_1995, e_prefix

LATIN = (LATIN_1995, LATIN_2026)
NB_HYPHEN = "\N{NON-BREAKING HYPHEN}"


# --- е- (electronic) ----------------------------------------------------------------

# The same in latin_1995 and latin_2026: none of these words has sh, ch, oʻ or gʻ.
E_PREFIX_PAIRS = [
    ("е-имзо", "e-imzo"),
    ("е-мейл", "e-meyl"),
    ("е-хат", "e-xat"),
    ("е-илова", "e-ilova"),
    ("е-ижара", "e-ijara"),
    ("Е-имзо", "E-imzo"),
    ("Е-ИМЗО", "E-IMZO"),
    ("е-иловаларга", "e-ilovalarga"),
    (f"е{NB_HYPHEN}илова", f"e{NB_HYPHEN}ilova"),
    ("е\N{HYPHEN}илова", "e\N{HYPHEN}ilova"),
    ("Хат е-хат орқали", "Xat e-xat orqali"),
]


@pytest.mark.parametrize("cyrillic, latin", E_PREFIX_PAIRS)
@pytest.mark.parametrize("variant", LATIN)
def test_e_prefix_to_latin(cyrillic, latin, variant):
    assert to_latin(cyrillic, variant=variant) == latin
    assert convert(cyrillic, source=CYRILLIC, target=variant) == latin


@pytest.mark.parametrize("cyrillic, latin", E_PREFIX_PAIRS)
@pytest.mark.parametrize("source", LATIN)
def test_e_prefix_to_cyrillic(cyrillic, latin, source):
    assert to_cyrillic(latin) == cyrillic
    assert convert(latin, source=source, target=CYRILLIC) == cyrillic


def test_e_prefix_before_a_word_with_a_table_word():
    # Only the e is the rule's: the word after the hyphen is converted as ever.
    assert to_cyrillic("e-auksion").startswith("е-")
    assert to_latin("е-аукцион", variant=LATIN_1995) == "e-auksion"


# What stays: an e with no hyphen and a letter after it, ye-, and an е that is
# not alone.
E_PREFIX_NOT_CYRILLIC = [
    ("е", "ye"),
    ("Е", "Ye"),
    ("е, илова", "ye, ilova"),
    ("е -илова", "ye -ilova"),
    ("е–илова", "ye–ilova"),  # a dash is not a hyphen
    ("е-5", "ye-5"),
    ("е-", "ye-"),
    ("ее-илова", "yeye-ilova"),
    ("эга", "ega"),
    ("э-транзит", "e-tranzit"),
]

E_PREFIX_NOT_LATIN = [
    ("e", "э"),
    ("ega", "эга"),
    ("eʼlon", "эълон"),
    ("e -imzo", "э -имзо"),
    ("e–imzo", "э–имзо"),
    ("e-5", "э-5"),
    ("e-", "э-"),
    ("ye-ilova", "е-илова"),  # ye is е whatever follows
    ("ee-imzo", "ээ-имзо"),
]


@pytest.mark.parametrize("cyrillic, latin", E_PREFIX_NOT_CYRILLIC)
def test_e_prefix_boundaries_to_latin(cyrillic, latin):
    assert to_latin(cyrillic, variant=LATIN_1995) == latin


@pytest.mark.parametrize("latin, cyrillic", E_PREFIX_NOT_LATIN)
def test_e_prefix_boundaries_to_cyrillic(latin, cyrillic):
    assert to_cyrillic(latin) == cyrillic


def test_e_prefix_reads_the_letter_in_its_own_script():
    # A Latin e read as Cyrillic, and a Cyrillic е read as Latin, are copied
    # through as the letter rules do: the rule is for the other script's letter.
    assert convert("e-ilova", source=CYRILLIC, target=LATIN_1995) == "e-ilova"
    assert convert("е-илова", source=LATIN_1995, target=CYRILLIC) == "е-илова"
    # Within one script nothing changes.
    assert convert("е-илова", source=CYRILLIC, target=CYRILLIC) == "е-илова"
    assert convert("e-ilova", source=LATIN_1995, target=LATIN_2026) == "e-ilova"


def test_e_prefix_function():
    assert e_prefix("е-илова", 1) and e_prefix("e-x", 1) and e_prefix("e\N{NON-BREAKING HYPHEN}x", 1)
    assert not e_prefix("e-", 1) and not e_prefix("e-5", 1) and not e_prefix("e–x", 1) and not e_prefix("e", 1)
    assert e_prefix("e-\U0001d400", 1)  # a letter outside the BMP


def test_e_prefix_round_trip():
    for cyrillic, latin in E_PREFIX_PAIRS:
        assert to_cyrillic(to_latin(cyrillic, variant=LATIN_1995)) == cyrillic
        assert to_latin(to_cyrillic(latin), variant=LATIN_1995) == latin


def test_e_prefix_protected_span():
    text = "https://e-ilova.uz, e-ilova"
    assert to_cyrillic(text) == "https://e-ilova.uz, е-илова"


def test_e_prefix_leaves_normalize():
    # normalize keeps its key: a search key changes only with a major release.
    assert normalize("е-илова") == "ye ilova"
    assert normalize("e-ilova") == "e ilova"


# --- мавқе with the third-person possessive --------------------------------------------

MAVQE_PAIRS = [
    ("мавқеи", "mavqeyi"),
    ("мавқеини", "mavqeyini"),
    ("мавқеига", "mavqeyiga"),
    ("мавқеидан", "mavqeyidan"),
    ("мавқеида", "mavqeyida"),
    ("Мавқеи", "Mavqeyi"),
    ("МАВҚЕИ", "MAVQEYI"),
    ("Халқаро мавқеини", "Xalqaro mavqeyini"),
]

# No possessive: the stem alone, the accusative -ни, and the other endings.
MAVQE_UNCHANGED = [
    ("мавқе", "mavqe"),
    ("мавқени", "mavqeni"),
    ("мавқега", "mavqega"),
    ("мавқели", "mavqeli"),
    ("мавқенинг", "mavqening"),
]


@pytest.mark.parametrize("cyrillic, latin", MAVQE_PAIRS)
@pytest.mark.parametrize("variant", LATIN)
def test_mavqe_possessive_to_latin(cyrillic, latin, variant):
    assert to_latin(cyrillic, variant=variant) == latin


@pytest.mark.parametrize("cyrillic, latin", MAVQE_PAIRS)
@pytest.mark.parametrize("source", LATIN)
def test_mavqe_possessive_to_cyrillic(cyrillic, latin, source):
    assert to_cyrillic(latin) == cyrillic
    assert convert(latin, source=source, target=CYRILLIC) == cyrillic


@pytest.mark.parametrize("cyrillic, latin", MAVQE_UNCHANGED)
def test_mavqe_without_possessive(cyrillic, latin):
    assert to_latin(cyrillic, variant=LATIN_1995) == latin
    assert to_cyrillic(latin) == cyrillic


def test_mavqe_written_with_y_in_cyrillic():
    # мавқейи, which lex.uz has three times, is mavqeyi as before; back it is
    # the spelling of the rule.
    assert to_latin("мавқейи", variant=LATIN_1995) == "mavqeyi"
    assert to_cyrillic("mavqeyi") == "мавқеи"


@pytest.mark.parametrize("cyrillic, latin", [
    ("парвойи", "parvoyi"),
    ("авзойи", "avzoyi"),
    ("обрўйи", "obroʻyi"),
])
def test_other_words_with_yi_need_no_rule(cyrillic, latin):
    # Cyrillic writes their possessive with й, which the letters read as y.
    assert to_latin(cyrillic, variant=LATIN_1995) == latin
    assert to_cyrillic(latin) == cyrillic


def test_mavqe_is_a_whole_word_rule():
    assert convert_cyrillic_word("мавқеи") == "mavqeyi"
    # cyrillic_word_to_latin_1995 and normalize keep their output.
    assert cyrillic_word_to_latin_1995("мавқеи") == "mavqei"
    assert normalize("мавқеи") == "mavqei"


def test_mavqe_auto_and_protected():
    assert to_latin("мавқеи mavqeyi", variant=LATIN_1995) == "mavqeyi mavqeyi"
    assert to_cyrillic("mavqeyi https://mavqeyi.uz") == "мавқеи https://mavqeyi.uz"
