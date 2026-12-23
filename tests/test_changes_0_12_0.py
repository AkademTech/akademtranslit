"""Changes in 0.12.0.

B. Technical abbreviations: conversion from Latin to Cyrillic keeps those of
   a closed list (``tables.TECHNICAL_ABBREVIATIONS``: ``PDF``, ``HTML``,
   ``USB``), in capitals, and converts the suffix after one (``PDFga`` ->
   ``PDFга``). No other direction changes. ``english_spans`` finds names with
   no function word, by a closed list of words of names
   (``english.NAME_WORDS``).

The word forms of 0.12.0 (``stems``, ``is_form``) and the documents have test
files of their own, ``tests/test_forms.py`` and ``tests/test_documents*.py``.

``js/test/changes-0.12.0.test.js`` has the same tables for the JavaScript
port.
"""

from __future__ import annotations

import gzip
import importlib.util
import json
from pathlib import Path

import pytest

from akademtranslit import (
    CYRILLIC,
    LATIN_1995,
    LATIN_2026,
    SCRIPTS,
    convert,
    convert_detailed,
    english_spans,
    normalize,
    to_cyrillic,
    to_latin,
)
from akademtranslit import english, rules
from akademtranslit.tables import TECHNICAL_ABBREVIATIONS

REPO = Path(__file__).resolve().parent.parent

# --- B: technical abbreviations ---------------------------------------------------------------

#: The list as it was decided: a change to it changes the output, and RULES_VERSION.
LIST = (
    "PDF DOC DOCX XLS XLSX PPT PPTX ODT ODS ODP RTF CSV XML HTML XHTML CSS JSON YAML SQL PHP HTTP HTTPS FTP SFTP SSH "
    "SSL TLS TCP UDP DNS URL URI API SDK USB HDMI VGA CPU GPU RAM ROM SSD HDD BIOS PNG JPG JPEG GIF SVG TIFF BMP WEBP "
    "AVI MKV WAV MP3 MP4 ZIP RAR EPUB ISBN ISSN DOI ORCID GPS GSM LTE VPN NFC RFID IMEI IBAN SWIFT"
).split()

# (Latin, Cyrillic), read from latin_1995, latin_2026 and "auto".
ABBREVIATIONS = [
    ("PDF", "PDF"),
    ("PDFga", "PDFга"),
    ("PDF-fayl", "PDF-файл"),
    ("USB-kabel", "USB-кабель"),
    ("Bu PDF fayli.", "Бу PDF файли."),
    ("(PDF, HTML/CSS)", "(PDF, HTML/CSS)"),
    ("HTMLlarning, URLdagi, APIsiz, GPSni", "HTMLларнинг, URLдаги, APIсиз, GPSни"),
    # A word with c or w stayed whole before; now its suffix is converted.
    ("DOCXga, CSVda, WEBPni", "DOCXга, CSVда, WEBPни"),
    # The longest one: DOCX, not DOC and X.
    ("DOCda, XLSXda, PPTXda, HTTPSda, XHTMLda", "DOCда, XLSXда, PPTXда, HTTPSда, XHTMLда"),
    # The suffix is any letters in lowercase, but for the English plural.
    ("PDFlashtirish, APIchi", "PDFлаштириш, APIчи"),
    ("APIs, URLs", "APIs, URLs"),
    ("PDFé, PDFcalc", "PDFé, PDFcalc"),
    # In capitals, Uzbek suffixes only.
    ("PDFLARGA, USBDA", "PDFЛАРГА, USBДА"),
    ("PDFFAYL, PDFFayl", "ПДФФАЙЛ, ПДФФайл"),
    # ... and not after ROM and RAM, which are Uzbek words then.
    ("ROMLAR, RAMI, RAMAZON", "РОМЛАР, РАМИ, РАМАЗОН"),
    ("ROMda, RAMning", "ROMда, RAMнинг"),
    # A mark before the suffix stays, as the library writes it in Latin.
    ("PDF'ga, PNG’ga, DOCXʼni", "PDFʼга, PNGʻга, DOCXʼни"),
    ("«PDF», 'PNG', ‘JPG’", "«PDF», 'PNG', ‘JPG’"),
    # MP3 and MP4: protected as tokens, and by the list.
    ("MP3ga, MP4-fayl", "MP3га, MP4-файл"),
    ("HTML5da", "HTML5да"),
    # In capitals only.
    ("pdf, Pdf, Html, usbga", "пдф, Пдф, Ҳтмл, усбга"),
    # Abbreviations that are not in the list, and Uzbek ones.
    ("SMS SIM ATM POS ISO LED QR IP IT TV ID PIN", "СМС СИМ АТМ ПОС ИСО ЛЕД ҚР ИП ИТ ТВ ИД ПИН"),
    ("MCHJ, BMT, OTMda", "МЧЖ, БМТ, ОТМда"),
    ("XPDF, PDFX", "ХПДФ, ПДФХ"),
]


def test_the_list():
    assert sorted(TECHNICAL_ABBREVIATIONS) == sorted(LIST)
    assert len(set(LIST)) == len(LIST) == 73


@pytest.mark.parametrize("latin, cyrillic", ABBREVIATIONS)
def test_an_abbreviation_stays_in_cyrillic(latin, cyrillic):
    assert to_cyrillic(latin) == cyrillic
    assert convert(latin, LATIN_1995, CYRILLIC) == cyrillic
    if "ch" not in latin and "sh" not in latin:
        assert convert(latin, LATIN_2026, CYRILLIC) == cyrillic
    # What comes out is read back, and has the key of the Latin.
    assert to_cyrillic(cyrillic) == cyrillic
    assert normalize(cyrillic) == normalize(latin)


@pytest.mark.parametrize("name", LIST)
def test_each_abbreviation(name):
    for source in (LATIN_1995, LATIN_2026, "auto"):
        for protect in (True, False):
            assert convert(name, source, CYRILLIC, protect=protect) == name
            assert convert(f"{name}ga", source, CYRILLIC, protect=protect) == f"{name}га"
            assert convert(f"{name}-fayl", source, CYRILLIC, protect=protect) == f"{name}-файл"
            assert convert(f"{name}ga", source, CYRILLIC, protect=protect, lexicon=False) == f"{name}га"
    assert to_latin(f"{name}га", variant=LATIN_1995) == f"{name}ga"


def test_the_2026_suffix():
    assert convert("PDFgaça, PDFÇI", LATIN_2026, CYRILLIC) == "PDFгача, PDFЧИ"


def test_no_other_direction_reads_the_list(monkeypatch):
    texts = [latin for latin, _ in ABBREVIATIONS] + [cyrillic for _, cyrillic in ABBREVIATIONS] + LIST
    pairs = [(s, t) for s in SCRIPTS for t in SCRIPTS if t != CYRILLIC or s == CYRILLIC]

    def everything():
        return [convert(text, source, target) for text in texts for source, target in pairs]

    now = everything()
    import akademtranslit

    monkeypatch.setattr(akademtranslit, "technical_abbreviation", lambda *args: None)
    assert everything() == now
    assert to_cyrillic("PDF") == "ПДФ"


def test_ssh_has_the_letters_of_sh():
    """Between the two Latin orthographies nothing is kept: SH is Ş there."""
    assert convert("SSH", LATIN_1995, LATIN_2026) == "SŞ"
    assert to_cyrillic("SSHga") == "SSHга"


def test_the_record_of_an_abbreviation():
    words = convert_detailed("PDFga yuklang", target=CYRILLIC)
    assert (words[0].source, words[0].result, words[0].confidence, words[0].reasons, words[0].alternatives) == (
        "PDFga", "PDFга", "certain", (), ()
    )


def test_technical_abbreviation():
    read = rules.technical_abbreviation
    assert read("PDF", LATIN_1995) == ("PDF", "")
    assert read("PDF'ga", LATIN_1995) == ("PDFʼ", "ga")
    assert read("PNG'ga", LATIN_1995) == ("PNGʻ", "ga")
    assert read("URLs", LATIN_1995) == ("URLs", "")
    assert read("MP", LATIN_1995, "MP3", 2) == ("MP", "") == read("MP", LATIN_1995, "MP4ga", 2)
    for word, text in (("MP", "MP5"), ("MP", "MP34"), ("MP", "MP"), ("aMP", "aMP3"), ("PDFX", ""), ("pdf", ""), ("ROMI", "")):
        assert read(word, LATIN_1995, text, len(word)) is None, word


def test_golden_0_12_0_changes_only_cyrillic_from_latin():
    """The old inputs, and the fields that hold conversion to Cyrillic."""
    old, new = (json.loads((REPO / "golden" / f"golden-{version}.json").read_bytes().decode("utf-8"))
                for version in ("0.11.0", "0.12.0"))
    assert (old["rules_version"], new["rules_version"]) == (
        "uz-2026-alphabet+project-2026.12.6", "uz-2026-alphabet+project-2026.12.7"
    )
    cases = json.loads((REPO / "golden" / "inputs.json").read_bytes().decode("utf-8"))["cases"]
    changed = {}
    for case in cases:
        a, b = old["results"][case["id"]], new["results"][case["id"]]
        fields = {field for field in b if a[field] != b[field]}
        if fields:
            changed[case["id"]] = fields
    assert {case_id for case_id in changed if case_id <= "c1374"} == {"c1032", "c1066"}
    assert set().union(*changed.values()) == {
        "to_cyrillic", "convert_from_latin_1995_to_cyrillic", "convert_from_latin_2026_to_cyrillic",
        "convert_fold_to_cyrillic", "convert_nodates_to_cyrillic", "convert_detailed_to_cyrillic", "validate_cyrillic",
    }
    added = [case for case in cases if "technical-abbreviations" in case["tags"]]
    assert [case["id"] for case in added] == [f"c{n}" for n in range(1375, 1397)]


# --- B: names in english_spans ------------------------------------------------------------------

# (text, the passages found).
NAMES = [
    ("Limited Liability Company", ["Limited Liability Company"]),
    ("LIMITED LIABILITY COMPANY", ["LIMITED LIABILITY COMPANY"]),
    ("Union of Teachers", ["Union of Teachers"]),
    ("Tashkent State University", ["Tashkent State University"]),
    ("World Trade Organization", ["World Trade Organization"]),
    ("Ministry of Culture. Tashkent State University.", ["Ministry of Culture.", "Tashkent State University."]),
    # Two words: both signs, one of the list; a sentence of its own.
    ("Annual report", ["Annual report"]),
    ("Contract No. 12", ["Contract No. 12"]),
    ("Annual meeting", []),
    ("World Bank", []),
    ("Microsoft Office 2019", []),
    ("Jahon banki (Annual report) kredit ajratdi.", []),
    # An address: a word for a street and a number.
    ("12 Garden Street", ["12 Garden Street"]),
    ("Garden Street", []),
    ("Bobur Street, 12, Andijon", ["Bobur Street, 12, Andijon"]),
    ("P.O. Box 77, Hill Town, New Province", ["P.O. Box 77, Hill Town, New Province"]),
    ("Office 14, 3rd floor, Hill Building", ["Office 14, 3rd floor, Hill Building"]),
    # A word in lowercase that is no sign: not the last, one in four at most.
    ("Agreement on mutual cooperation", ["Agreement on mutual cooperation"]),
    ("International Trade Center ochiq", []),
    ("International katta zamonaviy Trade Center", []),
    # A word that looks Uzbek, a capitalized one too.
    ("Yangi Trade Center", []),
    ("Samarqand Trade Center", []),
    ("Trade Center binosi", []),
    ("TRADE CENTER BINOSI", []),
    ("Trade Center va Business Center", []),
    # In quotes and brackets, three words or more.
    ("Kompaniya nomi [Limited Liability Company] toʻliq yozilsin.", ["Limited Liability Company"]),
    ("Компания номи «Limited Liability Company» тўлиқ ёзилсин.", ["Limited Liability Company"]),
    ("Xat (12 Garden Street) manziliga yuborildi.", ["12 Garden Street"]),
    ('Limited Liability Company "Bahor"', ['Limited Liability Company "Bahor"']),
    ("Limited Liability Company «Yoz yogʻdusi»", ["Limited Liability Company «"]),
    # Not between Cyrillic words, and not in an Uzbek sentence.
    ("Биз Limited Liability Company билан ишладик.", []),
    ("Biz Limited Liability Company bilan ishladik.", []),
    # A short sentence is English between two English sentences, not between names.
    ("This was in the city. Annual report. Results. They were in the house.",
     ["This was in the city.", "Annual report.", "Results.", "They were in the house."]),
    ("Annual report. Toshkent. Annual report.", ["Annual report.", "Annual report."]),
]


def found(text):
    return [text[a:b] for a, b in english_spans(text)]


@pytest.mark.parametrize("text, expected", NAMES)
def test_names(text, expected):
    assert found(text) == expected


def test_the_words_of_names():
    """At most 150, and none an Uzbek word: the eight that lexuz-2026-12 has
    are there in English names (Trade Development, Limited)."""
    names = english.NAME_WORDS
    assert len(names) == 150 and english.STREET_WORDS < names
    functions = english.STRONG_WORDS | english.LINKING_WORDS | english.HELPER_WORDS | english.UZBEK_WORDS
    assert not names & functions
    data = gzip.decompress((REPO / "evaluation/lexuz-2026-12/lexuz-core-2026-12-06.tsv.gz").read_bytes()).decode("utf-8")
    forms = {part for line in data.split("\n") if line and not line.startswith(("#", "cyrl\t"))
             for part in line.split("\t")[1].lower().replace("-", " ").split()}
    assert names & forms == {"building", "business", "development", "institute", "limited", "road", "tashkent", "trade"}


def test_skip_english_keeps_a_name():
    assert to_cyrillic("Limited Liability Company\nMasʼuliyati cheklangan jamiyat", skip_english=True) == (
        "Limited Liability Company\nМасъулияти чекланган жамият"
    )


LONG = {
    "names": "Limited Liability Company. ",
    "one name": "Trade Center, ",
    "an address": "12 Garden Street, ",
    "quotes": "«Limited Liability Company» deb ",
    "initials": "P.O. ",
}


@pytest.mark.parametrize("name", LONG)
def test_names_are_linear(name):
    import time

    def seconds(size):
        text = (LONG[name] * (size // len(LONG[name]) + 1))[:size]
        best = 1e9
        for _ in range(3):
            start = time.perf_counter()
            english_spans(text)
            best = min(best, time.perf_counter() - start)
        return best

    assert seconds(160_000) < 40 * max(seconds(20_000), 0.0005)


def test_the_closed_set():
    """The numbers of evaluation/english-2026-12/README.md and of README."""
    assert _evaluate_english().measure_holdout() == {"en": 50, "found": 41, "whole": 38, "uz": 30, "false": 0}
    text = (REPO / "evaluation/english-2026-12/README.md").read_text(encoding="utf-8")
    assert "| English texts found | 41 of 50 (82 %) |" in text and "| — whole | 38 of 50 (76 %) |" in text


def _evaluate_english():
    spec = importlib.util.spec_from_file_location("evaluate_english", REPO / "tools" / "evaluate_english.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    import akademtranslit

    module.lib = akademtranslit
    return module
