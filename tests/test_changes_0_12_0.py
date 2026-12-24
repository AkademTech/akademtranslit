"""Changes in 0.12.0.

B. Technical abbreviations: conversion keeps those of a closed list
   (``tables.TECHNICAL_ABBREVIATIONS``: ``PDF``, ``HTML``, ``USB``), in
   capitals, and converts the suffix after one (``PDFga`` -> ``PDFга``), in
   every direction; so with a few names (``tables.TECHNICAL_NAMES``:
   ``Google``, ``Wi-Fi``), and a part beside an abbreviation (``TCP/IP``).
   ``fold_homoglyphs`` and ``validate`` read the two parts of such a word.
   ``english_spans`` finds names with no function word, by a closed list of
   words of names (``english.NAME_WORDS``).

The word forms of 0.12.0 (``stems``, ``is_form``) and the documents have test
files of their own, ``tests/test_forms.py`` and ``tests/test_documents*.py``.

``js/test/changes-0.12.0.test.js`` has the same tables for the JavaScript
port.
"""

from __future__ import annotations

import gzip
import importlib.util
import json
import random
import time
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
    fold_homoglyphs,
    homoglyph_spans,
    migration_report,
    normalize,
    to_cyrillic,
    to_latin,
    validate,
)
from akademtranslit import english, rules
from akademtranslit.tables import TECHNICAL_ABBREVIATIONS, TECHNICAL_NAMES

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


# The names, in this spelling only. Telegram and Instagram are not in the list.
KEPT_NAMES = "Wi-Fi WiFi Bluetooth Google Gmail Yahoo Skype Zoom GitHub LinkedIn Apple Adobe Bing".split()

# (Latin, Cyrillic): names, and parts beside an abbreviation. The Latin is the
# same in both Latin orthographies.
NAMES_AND_PARTS = [
    ("Wi-Fi, Wi-Fida, Wi‑Fi", "Wi-Fi, Wi-Fiда, Wi‑Fi"),
    ("WiFining, GitHubga, LinkedInda", "WiFiнинг, GitHubга, LinkedInда"),
    ("Googleda, Google’ning, Google-disk", "Googleда, Googleʼнинг, Google-диск"),
    ("Zoomlardagi, Skypeni", "Zoomлардаги, Skypeни"),
    # Another spelling, and another word that begins with the name.
    ("google, GOOGLE, wi-fi, WI-FI, Fi, Fi-fi", "гоогле, ГООГЛЕ, wi-фи, WI-ФИ, Фи, Фи-фи"),
    ("Bingo, Zoomer, Applet, Adobes", "Бинго, Зоомер, Апплет, Адобес"),
    ("Telegram, Instagram, Telegramda", "Телеграм, Инстаграм, Телеграмда"),
    # After / or a hyphen: up to four capitals, and two to four before a suffix.
    ("TCP/IP, PDF/A, PDF/X, USB-A", "TCP/IP, PDF/A, PDF/X, USB-A"),
    ("TCP/IPda, TCP/IP’ning, TCP/IP-manzil", "TCP/IPда, TCP/IPʼнинг, TCP/IP-манзил"),
    ("TCP‐IP, TCP‑IP", "TCP‐IP, TCP‑IP"),
    ("PDF-fayl, PDF-Ali, PDF/a, PDF/Ada", "PDF-файл, PDF-Али, PDF/а, PDF/Ада"),
    ("GPS/GLONASS, HTML/IT-PARK", "GPS/ГЛОНАСС, HTML/IT-ПАРК"),
    # The one part after a whole abbreviation, and nothing else beside it.
    ("TCP/IP/IT, HTML/PDF/IT", "TCP/IP/ИТ, HTML/PDF/IT"),
    ("ISO/IP, XPDF/A, PDFga/IP, 5PDF/A", "ИСО/ИП, ХПДФ/А, PDFга/ИП, 5PDF/А"),
    ("PDF / A, PDF — A, PDF.A, PDF_A", "PDF / А, PDF — А, PDF.А, PDF_А"),
    ("MP3/AVA, MP4-AVAda", "MP3/AVA, MP4-AVAда"),
    # Known limits: an Uzbek word of four capitals, and a part with a digit.
    ("PDF-FAYL, PDF-FAYLLAR", "PDF-FAYL, PDF-ФАЙЛЛАР"),
]


def test_the_list_of_names():
    assert list(TECHNICAL_NAMES) == KEPT_NAMES


@pytest.mark.parametrize("latin, cyrillic", NAMES_AND_PARTS)
def test_names_and_parts(latin, cyrillic):
    canonical = latin.replace("’", "ʼ")
    for protect in (True, False):
        assert to_cyrillic(latin, protect=protect) == cyrillic
        assert to_cyrillic(cyrillic, protect=protect) == cyrillic
        for source in (LATIN_1995, LATIN_2026):
            assert convert(latin, source, CYRILLIC, protect=protect) == cyrillic
            for target in (LATIN_1995, LATIN_2026):
                assert convert(latin, source, target, protect=protect) == canonical
        for variant in (LATIN_1995, LATIN_2026):
            assert to_latin(cyrillic, variant=variant, protect=protect) == canonical


@pytest.mark.parametrize("name", LIST + KEPT_NAMES)
def test_every_direction_keeps_a_name(name):
    """Alone and with a suffix, in every direction, folded or not; and what
    comes out is what ``validate`` and ``migration_report`` expect."""
    for latin, cyrillic in (("", ""), ("da", "да"), ("ning", "нинг"), ("larimiz", "ларимиз"), ("ni", "ни")):
        latin, cyrillic = name + latin, name + cyrillic
        for protect in (True, False):
            for fold in (True, False):
                for source, text in ((LATIN_1995, latin), (LATIN_2026, latin), (CYRILLIC, cyrillic), ("auto", latin),
                                     ("auto", cyrillic)):
                    for target, expected in ((LATIN_1995, latin), (LATIN_2026, latin), (CYRILLIC, cyrillic)):
                        assert convert(text, source, target, protect=protect, fold=fold) == expected
            assert validate(latin, LATIN_1995, protect=protect) == [] == validate(latin, LATIN_2026, protect=protect)
            assert validate(cyrillic, CYRILLIC, protect=protect) == []
            report = migration_report(latin, protect=protect)
            assert (report["result"], report["changed"], report["round_trip"], report["check"]) == (latin, 0, True, [])
        assert fold_homoglyphs(cyrillic) == cyrillic and fold_homoglyphs(latin) == latin


def test_ssh():
    """The one of the list that has the letters of a digraph."""
    assert convert("SSH orqali ulanish", LATIN_1995, LATIN_2026) == "SSH orqali ulaniş"
    assert convert("SSH orqali ulaniş", LATIN_2026, LATIN_1995) == "SSH orqali ulanish"
    assert to_latin("SSHНИНГ, SSHдаги") == "SSHNING, SSHdagi"
    assert to_cyrillic("SSHga") == "SSHга"
    assert validate("SSH va SSHNING", LATIN_2026) == []
    assert validate("SHH", LATIN_2026) == [(0, 3, "digraph", "ŞH")]
    # Only the suffix is read by the rules.
    assert convert("SSHchi, PDFgʻa", LATIN_1995, LATIN_2026) == "SSHçi, PDFğa"
    assert convert("PNG'ga", LATIN_1995, LATIN_2026) == "PNGʼga"


FOLDED = [
    # Conversion writes these: they are no slip.
    ("PPTнинг, CSSга, PHPда, TCPни, APIлар, BMPдан, SSHНИНГ", None),
    ("Googleнинг, Wi-Fiда, TCP/IPнинг, MP3да", None),
    ("XXнинг, IIIда, XIXдаги", None),
    # A slip in the suffix, or in the abbreviation: а U+0430, a, Р U+0420.
    ("PDFl" + chr(0x0430) + "r", "PDFlar"),
    ("PDFg" + chr(0x0430), "PDFga"),
    ("PDFларг" + chr(0x0061), "PDFларга"),
    (chr(0x0420) + "DF", "PDF"),
    # The part before is read as it is after the change: С U+0421, and a.
    ("T" + chr(0x0421) + "P/IPларг" + chr(0x0061), "TCP/IPларга"),
    # Not of the list: as before.
    ("ACМЕ", None),
    ("XМда", "ХМда"),
]


@pytest.mark.parametrize("text, expected", FOLDED)
def test_folding_reads_the_two_parts(text, expected):
    expected = text if expected is None else expected
    assert fold_homoglyphs(text) == expected
    assert fold_homoglyphs(expected) == expected
    changed = [word for _, _, word in homoglyph_spans(text)]
    assert (changed == []) == (text == expected)


def test_folding_beside_a_protected_abbreviation():
    assert convert("MP3/ABнинг", target=LATIN_1995, fold=True) == "MP3/ABning"


VALIDATED = [
    ("PDFга", CYRILLIC, []),
    ("PDFга", LATIN_1995, [(0, 5, "cyrillic-word", "PDFga")]),
    ("PDFга", LATIN_2026, [(0, 5, "cyrillic-word", "PDFga")]),
    ("PPTнинг", LATIN_2026, [(0, 7, "cyrillic-word", "PPTning")]),
    ("XXIда, Googleга, TCP/IPнинг", CYRILLIC, []),
    ("XXIда", LATIN_2026, [(0, 5, "cyrillic-word", "XXIda")]),
    ("TCP/IPнинг", LATIN_1995, [(4, 10, "cyrillic-word", "IPning")]),
    ("PDFgʻa", CYRILLIC, [(0, 6, "latin-1995-word", "PDFға")]),
    ("PDFğa", LATIN_1995, [(0, 5, "latin-2026-word", "PDFgʻa")]),
    ("PDFchi", LATIN_2026, [(0, 6, "digraph", "PDFçi")]),
    ("PDF'ga", LATIN_1995, [(0, 6, "mark-form", "PDFʼga")]),
    ("PNGʻga", LATIN_1995, []),
    ("PNGʻga", LATIN_2026, [(0, 6, "wrong-mark", "PNGʼga")]),
    ("PNGʼга", CYRILLIC, []),
    # A slip is still one, and an ordinary word of both alphabets too.
    ("PDFg" + chr(0x0430), CYRILLIC, [(0, 5, "mixed-script", "PDFga")]),
    ("PDFлаp", CYRILLIC, [(0, 6, "mixed-script", "PDFлар")]),
    ("PDFларGa", CYRILLIC, [(0, 8, "mixed-script", None)]),
    ("ACМЕ", CYRILLIC, [(0, 4, "mixed-script", None)]),
]


@pytest.mark.parametrize("text, orthography, findings", VALIDATED)
def test_validate_checks_only_the_suffix(text, orthography, findings):
    assert validate(text, orthography) == findings


def test_what_conversion_writes_is_valid():
    """Texts of abbreviations, names, numerals, parts and Uzbek words: the
    output of ``convert`` has no finding in its own orthography, is not
    changed by ``fold``, and goes back."""
    rng = random.Random(120)
    words = LIST + KEPT_NAMES + ["XXI", "III", "kitob", "Toshkent", "gʻoya", "maʼno", "oʻquvchi", "SMS", "IT", "Bingo"]
    suffixes = ["", "", "ga", "ning", "dagi", "larni", "gacha", "siz"]
    for _ in range(3000):
        text = "".join(
            rng.choice(words) + rng.choice(suffixes) + rng.choice([" ", ", ", "/", "-", "\n"])
            for _ in range(rng.randrange(1, 6))
        )
        for target in SCRIPTS:
            out = convert(text, LATIN_1995, target)
            assert validate(out, target) == [], (text, target)
            assert convert(out, target, target) == out, (text, target)
            assert fold_homoglyphs(out) == out, (text, target)
        cyrillic = convert(text, LATIN_1995, CYRILLIC)
        assert convert(cyrillic, "auto", LATIN_1995) == convert(text, LATIN_1995, LATIN_1995), text
        assert migration_report(text)["check"] == [], text


def test_a_run_of_suffixes_takes_linear_time():
    """``chilik`` was read as itself and as ``chi`` + ``lik``: a run of n of
    them in 2**n ways, before the match failed."""
    tail = "chilik" * 2_000 + "x"
    start = time.perf_counter()
    for word in ("XXI", "SpO2", "Google", "TCP/IP", "obyekt", "PDF"):
        to_cyrillic(word + tail)
        validate(word + tail, CYRILLIC)
    assert rules.STEM_SUFFIXES.fullmatch("chilikchilik") and not rules.STEM_SUFFIXES.fullmatch("chilikchil")
    assert time.perf_counter() - start < 5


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
    # What comes before the word, in the text and before it.
    assert read("IP", LATIN_1995, "TCP/IP", 6) == ("IP", "") == read("IP", LATIN_1995, "IP", 2, "TCP/")
    assert read("IP", LATIN_1995, "/IP", 3, "TCP") == ("IP", "")
    assert read("IP", LATIN_1995, "XTCP/IP", 7) is None and read("IP", LATIN_1995, "P/IP", 4, "XTC") is None
    assert read("Fida", LATIN_1995, "Wi-Fida", 7) == ("Fi", "da") and read("Fida", LATIN_1995, "Fida", 4) is None
    kept = rules.kept_and_suffix
    assert kept("IIIда", LATIN_1995) == ("III", "да") and kept("PDFга", LATIN_1995) == ("PDF", "га")
    assert kept("IIIda", LATIN_1995) is None and kept("IIIба", LATIN_1995) is None and kept("IIIIда", LATIN_1995) is None


def test_golden_0_12_0_changes_only_the_words_of_the_lists():
    """Of the old inputs, three with a word of the lists change, all in
    conversion to Cyrillic; and ``to_ascii`` where it lost a letter."""
    old, new = (json.loads((REPO / "golden" / f"golden-{version}.json").read_bytes().decode("utf-8"))
                for version in ("0.11.0", "0.12.0"))
    assert (old["rules_version"], new["rules_version"]) == (
        "uz-2026-alphabet+project-2026.12.6", "uz-2026-alphabet+project-2026.12.7"
    )
    cases = json.loads((REPO / "golden" / "inputs.json").read_bytes().decode("utf-8"))["cases"]
    changed, ascii_changed = {}, []
    for case in cases:
        a, b = old["results"][case["id"]], new["results"][case["id"]]
        assert b.keys() - a.keys() == {f"convert_name_to_{target}" for target in SCRIPTS}  # a new function
        fields = {field for field in a if a[field] != b[field]}
        if "to_ascii" in fields:
            fields.remove("to_ascii")
            ascii_changed.append(case["id"])
            # The old result with letters put in, and nothing else.
            letters = iter(b["to_ascii"])
            assert all(ch in letters for ch in a["to_ascii"]) and len(b["to_ascii"]) > len(a["to_ascii"]), case["text"]
        if fields and case["id"] <= "c1374":
            changed[case["id"]] = fields
    to_cyrillic_fields = {"convert_from_latin_1995_to_cyrillic", "convert_from_latin_2026_to_cyrillic"}
    assert changed.keys() == {"c1032", "c1066", "c1183"} and changed["c1183"] == to_cyrillic_fields
    assert set().union(*changed.values()) == to_cyrillic_fields | {
        "to_cyrillic", "convert_fold_to_cyrillic", "convert_nodates_to_cyrillic", "convert_detailed_to_cyrillic",
    }
    assert len(ascii_changed) == 46 and max(ascii_changed) <= "c1374"
    added = [case for case in cases if "technical-abbreviations" in case["tags"]]
    assert [case["id"] for case in added] == [f"c{n}" for n in range(1375, 1411)]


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
