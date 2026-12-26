"""to_ascii: ASCII for names and logins, by a frozen project scheme."""

from __future__ import annotations

import importlib
import json
import random
import unicodedata
from pathlib import Path

import pytest

from akademtranslit import normalize, to_ascii
from akademtranslit.tables import APOSTROPHE_VARIANTS, ASCII_CAPITALS, ASCII_SCHEME

REPO = Path(__file__).resolve().parent.parent
GOLDEN_INPUTS = REPO / "golden" / "inputs.json"

SOFT_HYPHEN = chr(0x00AD)

# The package has a function of the same name.
normalize_module = importlib.import_module("akademtranslit.normalize")


def golden_texts():
    doc = json.loads(GOLDEN_INPUTS.read_bytes().decode("utf-8"))
    return [case["text"] for case in doc["cases"]]


@pytest.mark.parametrize(
    "text,expected",
    [
        ("Шавкат", "Shavkat"),
        ("Şavkat", "Shavkat"),
        ("Oʻktam", "Oktam"),
        ("Gʻafur Gʻulom", "Gafur Gulom"),
        ("Isʼhoq", "Ishoq"),
        ("Исҳоқ", "Ishoq"),
        ("Ёқуб", "Yoqub"),
        ("Çölpon", "Cholpon"),
        ("José", "Jose"),
        ("ŞOŞIMOVA", "SHOSHIMOVA"),
        ("Ўзбекистон", "Ozbekiston"),
        ("McDonald", "McDonald"),
    ],
)
def test_to_ascii(text, expected):
    assert to_ascii(text) == expected


@pytest.mark.parametrize("mark", APOSTROPHE_VARIANTS)
def test_every_apostrophe_mark_is_removed(mark):
    assert to_ascii(f"O{mark}zbek ma{mark}no") == "Ozbek mano"


def test_2026_letters_the_conversion_leaves_are_written_by_the_table():
    """A Latin word in Cyrillic text, and a protected span, keep their letters
    through to_latin; the table turns them into ASCII."""
    assert to_ascii("Тошкент Çölpon") == "Toshkent Cholpon"
    assert to_ascii("Тошкент şahar, ğoz") == "Toshkent shahar, goz"
    assert to_ascii("https://çölpon.uz") == "https://cholpon.uz"


def test_case_spaces_digits_and_ascii_punctuation_stay():
    assert to_ascii("OʻZBEKISTON Respublikasi, 2026-yil (rasmiy)!") == "OZBEKISTON Respublikasi, 2026-yil (rasmiy)!"
    assert to_ascii("pH va SpO2") == "pH va SpO2"


def test_accents_go_and_anything_else_not_ascii_is_removed():
    assert to_ascii("Ñandú, Zoë, Ångström") == "Nandu, Zoe, Angstrom"
    assert to_ascii("«Oʻzbekiston» — 2026") == "Ozbekiston  2026"
    assert to_ascii("Tosh" + SOFT_HYPHEN + "kent") == "Toshkent"


def test_empty():
    assert to_ascii("") == ""


# --- letters that Uzbek does not have (0.12.0) ----------------------------------------


@pytest.mark.parametrize(
    "text,expected",
    [
        # Before, the letters were removed: Nkis, rgench, jiniyaz.
        ("Нөкис", "Nokis"),
        ("Үргенч", "Urgench"),
        ("ҮРГЕНЧ", "URGENCH"),
        ("Әжинияз, Жаңалық", "Ajiniyaz, Janaliq"),
        ("Чӑваш, Соьлжа-ГӀала", "Chavash, Solja-Gala"),
        ("Łódź, Straße, Ağrı, Ørsted", "Lodz, Strasse, Agri, Orsted"),
        # A letter that becomes two, by the capitals beside it, as Ş and Ç are.
        ("Љубљана, ЉУБЉАНА, Њ", "Ljubljana, LJUBLJANA, Nj"),
        ("Æsir, ÆSIR, ǼSIR, ẞ", "Aesir, AESIR, AESIR, Ss"),
        # In a protected span too.
        ("https://kun.uz/янгилик", "https://kun.uz/yangilik"),
        # A sign is no letter; a letter of no table is seen to be lost.
        ("Qurʾān, ʿAlī, Qurʔān", "Quran, Ali, Quran"),
        ("Ѣ, Ελλάδα, 日本, ǀ", "?, ??????, ??, ?"),
        ("«№ 5» — 2026 °C ☎", "No 5  2026 C "),
    ],
)
def test_a_letter_uzbek_does_not_have(text, expected):
    assert to_ascii(text) == expected
    assert to_ascii(expected) == expected


def test_each_letter_of_the_tables_of_normalize():
    """A letter is what ``normalize`` writes for it, in its own case."""
    letters = {**normalize_module._CYRILLIC_LETTERS, **normalize_module._cyrillic_bases(), **normalize_module._LATIN_LETTERS}
    assert len(letters) > 140
    assert normalize("ѷ") == "" and to_ascii("ѷ") == "?"  # a mark on ѵ, a historic letter
    for ch in letters.keys() - {"ѷ"}:
        assert to_ascii(ch) == normalize(ch) != "", ch
        assert to_ascii(f"b{ch}b") == normalize(f"b{ch}b"), ch
        capital = ch.upper()
        if len(capital) == 1 and capital != ch:
            assert to_ascii(capital).lower() == normalize(ch) and to_ascii(capital)[0].isupper(), ch
            assert to_ascii(f"B{capital}B") == normalize(ch).join("bb").upper(), ch


def test_no_letter_is_lost_unseen():
    """Of any script: what comes out is ASCII, and a letter leaves something."""
    signs = {chr(code) for code in range(0x110000) if unicodedata.category(chr(code)) in ("Lm", "Lo", "Lu", "Ll")
             and to_ascii(chr(code)) == ""}
    # The apostrophes, ъ and ь, the signs of romanization, and the palochka and
    # ҍ; and four that Unicode takes apart into one of those or a mark: U+0374,
    # U+02E4, and the halfwidth marks U+FF9E and U+FF9F.
    assert signs == set("ъьЪЬӀӏҌҍ") | {chr(0x0374), chr(0x02E4), chr(0xFF9E), chr(0xFF9F)} | {
        ch for ch in set(APOSTROPHE_VARIANTS) | normalize_module._SIGNS if unicodedata.category(ch).startswith("L")
    }
    rng = random.Random(9)
    for _ in range(2000):
        text = "".join(chr(rng.choice((rng.randrange(0x20, 0x530), rng.randrange(0x20, 0x3000)))) for _ in range(12))
        once = to_ascii(text)
        assert once.isascii() and to_ascii(once) == once, text


def test_the_result_is_ascii_on_every_golden_input():
    assert [text for text in golden_texts() if not to_ascii(text).isascii()] == []


def test_idempotent_on_the_golden_inputs():
    assert [text for text in golden_texts() if to_ascii(to_ascii(text)) != to_ascii(text)] == []


def test_the_scheme_is_pairs_of_a_letter_and_its_ascii():
    assert all(len(pair) == 2 and pair[1].isascii() and not pair[0].isascii() for pair in ASCII_SCHEME)
    assert {source for source, _ in ASCII_SCHEME} == {
        "oʻ", "Oʻ", "gʻ", "Gʻ", "ş", "ç", "ğ", "Ğ", "ö", "Ö",
    }


def test_capital_s_and_c_cedilla_have_two_forms():
    assert ASCII_CAPITALS == (("Ş", "SH", "Sh"), ("Ç", "CH", "Ch"))


# --- capital Ş and Ç: by their neighbours -----------------------------------------
#
# Capital Ş and Ç are SH and CH when the character before or after is a
# capital, Sh and Ch otherwise -- the way latin_2026 -> latin_1995 writes them.
# They reach the scheme only from a Latin word in Cyrillic text or a protected
# span; an all-caps word came out as ShAHAR and was not idempotent.


@pytest.mark.parametrize(
    "text,expected",
    [
        ("Тошкент ŞAHAR", "Toshkent SHAHAR"),
        ("MÇJ va AQŞ", "MChJ va AQSH"),  # to_latin writes these itself (MChJ since 0.16.0)
        ("Şavkat", "Shavkat"),
        ("Тошкент Şahar", "Toshkent Shahar"),
        ("Тошкент ÇÖLPON, Çölpon", "Toshkent CHOLPON, Cholpon"),
        ("Тошкент AŞ", "Toshkent ASH"),  # the character before is a capital
        ("Тошкент Ş", "Toshkent Sh"),
        ("https://ŞAHAR.uz", "https://SHAHAR.uz"),
    ],
)
def test_capital_s_and_c_cedilla_by_their_neighbours(text, expected):
    assert to_ascii(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        # the inputs added for case units, number suffixes and abbreviations
        "10ta kitob, 2026yil, 100mg",
        "ToshDU va SamDU",
        "ТошДУ ва ЎзМУ",
        "OʻzMU talabasi",
        "ChatGPT, PhD, AkademID",
        "MÇJ va AQŞ",
        "Тошкент ŞAHAR",
        "ShAHAR",
        # were not idempotent: ShAHAR -> Shahar, OZBEKISTONga -> Ozbekistonga
        "ТОШКЕНТ ŞAHAR",
        "«ЎЗБЕКИСТОН»га",
    ],
)
def test_idempotent_on_case_units(text):
    once = to_ascii(text)
    assert to_ascii(once) == once
