"""Changes in 0.19.0, in the conversion of words and in their forms.

A. ``email``, ``e-mail``, ``online``, ``offline`` and the abbreviations ``ID IP
   QR HR AI EU USA GPT SEO LED`` stay in Latin in Cyrillic text, and only the
   suffix is converted: ``IDsi`` IDси. So it is after any two capitals or more
   that stay for a letter Uzbek does not have (``CRMga`` CRMга) and after the
   names of a list with a capital inside (``iPhoneni`` iPhoneни).
   A unit of measurement is written by a table, both ways: ``50 Hz`` 50 Гц,
   ``Quvvati, kVt`` Қуввати, кВт. ``altmetrika`` is альтметрика.
B. ``stems`` and ``is_form`` read ``-ng`` and ``-ngiz`` after a word that ends in
   ``-ni``: ``qoʻshningiz`` is a form of ``qoʻshni``.
D. Known limits that are no more: ``I–IIIda`` I–IIIда, ``MIX`` МИХ,
   ``TermizDU`` ТермизДУ, ``GOOGLE``, ``Botsvanaʼga`` Ботсванага, and
   ``1000 йиллик`` 1000 yillik, a number of years.

``js/test/changes-0.19.0.test.js`` has the same for the JavaScript port;
``tests/kept_samples.py`` and ``tests/limit_samples.py`` have the texts.
"""

from __future__ import annotations

import pytest

import form_samples
import kept_samples
import limit_samples
from akademtranslit import (
    CYRILLIC,
    LATIN_1995,
    LATIN_2026,
    Protect,
    convert,
    convert_detailed,
    convert_name,
    fold_homoglyphs,
    is_form,
    migration_report,
    normalize,
    rules,
    segments,
    stems,
    to_ascii,
    to_cyrillic,
    to_latin,
    validate,
)
from akademtranslit.documents import convert_document
from akademtranslit.tables import (
    KEPT_ABBREVIATIONS,
    KEPT_WORDS,
    MIXED_CASE_NAMES,
    TECHNICAL_ABBREVIATIONS,
    UNITS,
    UNITS_BESIDE_A_NUMBER,
)
from timing import linear

# --- A: what stays in Latin, and units ------------------------------------------------------------


@pytest.mark.parametrize("latin, cyrillic", kept_samples.PAIRS)
def test_pairs(latin, cyrillic):
    in_2026 = convert(latin, LATIN_1995, LATIN_2026)
    for source, text in ((LATIN_1995, latin), ("auto", latin), (LATIN_2026, in_2026), ("auto", in_2026)):
        assert convert(text, source, CYRILLIC) == cyrillic
        assert convert(text, source, CYRILLIC, lexicon=False) == cyrillic.replace("льт", "лт").replace("ЛЬТ", "ЛТ")
    for source in (CYRILLIC, "auto"):
        assert convert(cyrillic, source, LATIN_1995) == latin
        assert convert(cyrillic, source, LATIN_2026) == in_2026
    assert convert(in_2026, LATIN_2026, LATIN_1995) == latin


@pytest.mark.parametrize("latin, cyrillic", kept_samples.TO_CYRILLIC)
def test_to_cyrillic(latin, cyrillic):
    assert to_cyrillic(latin) == cyrillic == convert(convert(latin, LATIN_1995, LATIN_2026), LATIN_2026, CYRILLIC)


@pytest.mark.parametrize("cyrillic, latin", kept_samples.TO_LATIN)
def test_to_latin(cyrillic, latin):
    assert to_latin(cyrillic, LATIN_1995) == latin == convert(cyrillic, CYRILLIC, LATIN_1995)


@pytest.mark.parametrize("latin, cyrillic", kept_samples.ROWS)
def test_the_suffix_of_a_name(latin, cyrillic):
    in_2026 = convert(latin, LATIN_1995, LATIN_2026)
    for source, text in ((LATIN_1995, latin), ("auto", latin), (LATIN_2026, in_2026), ("auto", in_2026)):
        assert convert(text, source, CYRILLIC) == cyrillic
    assert "".join(word.result for word in convert_detailed(latin, target=CYRILLIC)) == cyrillic
    assert convert(cyrillic, CYRILLIC, LATIN_2026) == in_2026.replace("ʼ", "")
    assert to_cyrillic(cyrillic) == cyrillic and validate(cyrillic, CYRILLIC) == [] and fold_homoglyphs(cyrillic) == cyrillic


def test_the_tables():
    assert KEPT_ABBREVIATIONS == ("ID", "IP", "QR", "HR", "AI", "EU", "USA", "GPT", "SEO", "LED")
    assert KEPT_WORDS == ("email", "e-mail", "online", "offline")
    assert not set(KEPT_ABBREVIATIONS) & set(TECHNICAL_ABBREVIATIONS)
    names = "iPhone iPad iOS MacBook YouTube WhatsApp TikTok LinkedIn ChatGPT GitHub PayPal PowerPoint JavaScript TypeScript WordPress OpenAI DeepSeek PhD Windows"
    assert list(MIXED_CASE_NAMES) == names.split()
    assert UNITS_BESIDE_A_NUMBER == ("Hz", "Vt", "Om", "Pa")
    latin, cyrillic = zip(*UNITS)
    assert len(set(latin)) == len(set(cyrillic)) == len(UNITS) == 23
    for unit, other in UNITS:
        for text, target, expected in ((f"5 {unit}", CYRILLIC, f"5 {other}"), (f"5 {other}", LATIN_2026, f"5 {unit}"),
                                       (f"5{unit}", CYRILLIC, f"5{other}"), (f"5{other}", LATIN_1995, f"5{unit}")):
            assert convert(text, target=target) == expected
            assert convert(text, target=target, protect=False) == expected
        for before, after in (("", ""), ("narxi, ", ""), ("(", ")"), ("narxi ", " va"), ("", "-soat")):
            written = unit not in UNITS_BESIDE_A_NUMBER or before in ("narxi, ", "(")
            assert (convert(before + unit + after, target=CYRILLIC) == convert(before, target=CYRILLIC) + other + convert(after, target=CYRILLIC)) == (
                written or unit != "Hz"  # Вт, Ом and Па are written so by their letters too
            )
            assert (convert(before + other + after, target=LATIN_1995) == before + unit + after) == (written or unit != "Hz")
        if unit != "Hz" and not unit.endswith("Hz"):
            # The letters of these are those of their Cyrillic: the table is for the token and for the case.
            assert convert(unit, LATIN_1995, CYRILLIC, protect=False, lexicon=False) == other
            assert convert(other, CYRILLIC, LATIN_1995) == unit


def test_the_rules_themselves():
    kept = rules.technical_abbreviation
    assert kept("ID", LATIN_1995) == ("ID", "") == kept("ID", CYRILLIC)
    assert kept("IDsi", LATIN_1995) == ("ID", "si") and kept("IDси", CYRILLIC) == ("ID", "си")
    assert kept("IDNI", LATIN_1995) == ("ID", "NI") and kept("IPNI", LATIN_1995) is None
    assert kept("e", LATIN_1995, "e-mail", 1) == ("e", "") and kept("e", LATIN_1995, "e-mailov", 1) is None
    assert kept("mail", LATIN_1995, "e-mail", 6) == ("mail", "") == kept("mail", LATIN_1995, "mail", 4, "e-")
    assert kept("mail", LATIN_1995, "the-mail", 8) is None and kept("mail", LATIN_1995) is None
    unit = rules.unit_of_measurement
    assert unit("Hz", LATIN_1995, CYRILLIC, "50 Hz", 3) == ("Гц", "") == unit("Hz", LATIN_2026, CYRILLIC, "Hz", 0, "50 ")
    assert unit("Гцда", CYRILLIC, LATIN_2026, "50Гцда", 2) == ("Hz", "да")
    assert unit("Hz", LATIN_1995, CYRILLIC, "Hz", 0) is None and unit("Hz", LATIN_1995, LATIN_2026, "50 Hz", 3) is None
    assert unit("kVt", LATIN_1995, CYRILLIC, "kVt", 0) == ("кВт", "")
    assert unit("Hz", LATIN_1995, CYRILLIC, "a, Hz", 3) == ("Гц", "") == unit("Hz", LATIN_1995, CYRILLIC, "(Hz)", 1)


def test_an_ending_that_is_no_suffix_keeps_the_word():
    kept = rules.technical_abbreviation
    assert kept("CRMga", LATIN_1995) == ("CRM", "ga") and kept("CVss", LATIN_1995) is None
    assert kept("HTTPda", LATIN_1995) == ("HTTP", "da") and kept("HTTPd", LATIN_1995) == ("HTTPd", "")
    assert kept("iPhoneni", LATIN_1995) == ("iPhone", "ni") and kept("iPhonex", LATIN_1995) is None
    # An ending in the spelling of 1995 is one in 2026 text too, where validate finds it.
    assert convert("PDFlashtirish", LATIN_2026, CYRILLIC) == "PDFласҳтирисҳ"
    assert validate("PDFlashtirish", LATIN_2026) == [(0, 13, "digraph", "PDFlaştiriş")]
    for word in ("CVss", "HTTPd", "HTTPdd", "CRMx", "GPTs"):
        for source in (LATIN_1995, LATIN_2026, "auto"):
            assert convert(word, source, CYRILLIC) == word == convert(word, source, LATIN_2026)


def test_segments_of_units():
    assert segments("5 kVt, kVt, 50Hz, 5 kVtli, (Hz)") == [("5 kVt, kVt, 50Hz, 5 kVtli, (Hz)", None)]
    assert segments("5 kVtmetr, mPa") == [("5 ", None), ("kVtmetr", "token"), (", ", None), ("mPa", "token")]
    assert segments("iPhoneni, iPhone'ga, iPhonex") == [
        ("iPhone", "token"), ("ni, iPhone'ga, ", None), ("iPhonex", "token"),
    ]
    assert segments("5 kVt", Protect(terms=["kVt"])) == [("5 ", None), ("kVt", "term")]
    assert to_cyrillic("5 kVt", protect=Protect(terms=["kVt"])) == "5 kVt"
    assert to_cyrillic("iPhoneni, CRMga", protect=Protect(terms=["iPhone", "CRMga"])) == "iPhoneни, CRMga"


def test_search_keys_are_as_they_were():
    for text, key in (("50 Гц", "50 gs"), ("50 Hz", "50 hz"), ("email, ID", "email id"), ("5 кВт", "5 kvt"), ("альтметрика", "altmetrika"),
                      ("iPhoneni", "iphoneni"), ("CRMga", "crmga"), ("Quvvati, kVt", "quvvati kvt"), ("Частота, Гц", "chastota gs"), ("online", "online")):
        assert normalize(text) == key


def test_what_else_reads_the_lists():
    text = "IDси, emailга, e-mail, 50 Гц"
    assert validate(text, CYRILLIC) == [] and fold_homoglyphs(text) == text
    assert validate("50 Гц ва Гц", LATIN_2026) == [(3, 5, "cyrillic-word", "Hz"), (6, 8, "cyrillic-word", "va"), (9, 11, "cyrillic-word", "Gs")]
    assert validate("IDси", LATIN_1995) == [(0, 4, "cyrillic-word", "IDsi")]
    assert validate("IDsi, 50 Hz, e-mail", LATIN_2026) == []
    assert to_ascii("50 Гц, IDси") == "50 Hz, IDsi"
    report = migration_report("5 kVt, IDsi, e-mailga")
    assert (report["words"], report["changed"], report["protected"], report["check"]) == (4, 0, 0, [])
    words = [(w.source, w.result, w.confidence) for w in convert_detailed("IDsi 50 Hz", target=CYRILLIC)]
    assert words == [("IDsi", "IDси", "certain"), (" 50 ", " 50 ", "certain"), ("Hz", "Гц", "certain")]
    words = [(w.source, w.result, w.confidence, w.reasons) for w in convert_detailed("iPhoneni CRMga kVt", target=CYRILLIC) if w.source.strip()]
    assert words == [
        ("iPhone", "iPhone", "certain", ("protected",)), ("ni", "ни", "certain", ()),
        ("CRMga", "CRMга", "ambiguous", ("foreign-letter-c-w",)), ("kVt", "кВт", "certain", ()),
    ]
    # A name and its suffix in two alphabets are no mistake of typing, and keep their letters.
    for text, latin in (("CRMга", "CRMga"), ("iPhoneга", "iPhonega"), ("CEOнинг", "CEOning"), ("SEOнинг", "SEOning")):
        assert validate(text, CYRILLIC) == [] and validate(text, LATIN_1995) == [(0, len(text), "cyrillic-word", latin)]
        assert fold_homoglyphs(text) == text and to_latin(text, fold=True) == latin
    # From Latin to Latin the mark is written as after any word.
    for target in (LATIN_1995, LATIN_2026):
        assert convert("iPhone'da, CRM’da, WhatsAppʻda, PDF'da", LATIN_1995, target) == "iPhoneʼda, CRMʼda, WhatsAppʼda, PDFʼda"
    assert to_cyrillic("iPhone, iPhoneni, CRMga", protect=False) == "iPhone, iPhoneни, CRMга"
    # A name is not read with the lists: initials in capitals are letters.
    assert convert_name("AI Karimov", target=CYRILLIC) == "АИ Каримов"


def test_across_the_runs_of_a_document():
    page = "<p>Chastotasi <b>50</b> <i>Hz</i>, e-<b>mail</b>ga, I<b>D</b>si, 5 <b>kVt</b>·soat</p>"
    result = convert_document(page.encode(), target=CYRILLIC, format="html")
    assert result.data.decode() =="<p>Частотаси <b>50</b> <i>Гц</i>, e-<b>mail</b>га, I<b>D</b>си, 5 <b>кВт</b>·соат</p>"
    # A name in two runs with its suffix, and the heading of a column.
    page = "<table><tr><th>Quvvati, <i>k</i>Vt</th><th>Chastotasi (<b>Hz</b>)</th></tr><tr><td><b>iPh</b>one<i>ni</i></td><td>CR<b>M</b>ga, Win<b>dows</b>ʼda</td></tr></table>"
    result = convert_document(page.encode(), target=CYRILLIC, format="html")
    assert result.data.decode() == (
        "<table><tr><th>Қуввати, <i>к</i>Вт</th><th>Частотаси (<b>Гц</b>)</th></tr><tr><td><b>iPh</b>one<i>ни</i></td><td>CR<b>M</b>га, Win<b>dows</b>да</td></tr></table>"
    )


def test_the_rows_in_a_document():
    page = "".join(f"<p>{latin}</p>\n" for latin, _ in kept_samples.ROWS)
    result = convert_document(page.encode(), target=CYRILLIC, format="html")
    assert result.data.decode() == "".join(f"<p>{cyrillic}</p>\n" for _, cyrillic in kept_samples.ROWS)


@pytest.mark.parametrize("piece", ["5 kVt ", "kVt", "e-mail", "e-", "IDni", "5 mlrd. ", "kVt/", "ID'", "Hz5",
                                   "iPhone", "iPhoneʼ", "iPhoneni ", "CRMga", "CRM'", "CRM", "(Hz) ", ", Hz", "onlineda ", "CVdagi"])
def test_linear_time(piece):
    linear(lambda n: (piece * n)[:n], to_cyrillic, 20_000)


# --- B: the forms of a word whose end is that of a suffix -----------------------------------------


@pytest.mark.parametrize("stem", form_samples.STEMS)
def test_each_form_gives_its_stem_back(stem):
    forms = form_samples.paradigm(stem)
    assert len(forms) == 72 and forms[0] == stem
    assert [form for form in forms if not is_form(form, stem)] == []
    everything = set(form_samples.STEMS)
    assert [form for form in forms if stem not in stems(form, everything)] == []


def test_a_word_in_ni_before_ng():
    words = {"qoʻshni", "qoʻsh", "kitob", "kitobni", "kun", "kuni"}
    # -ngiz, and a case after -ng, do not follow an accusative: the word is the one in -ni.
    for form in ("qoʻshningiz", "qoʻshningizdan", "qoʻshningni", "qoʻshningga", "Қўшнингизга", "qoʻshningiz-chi"):
        assert stems(form, words) == ["qoʻshni"], form
    # The same letters are -ning or -ing after a shorter word, if the list has it.
    assert stems("qoʻshning", words) == ["qoʻsh"] and stems("qoʻshning", {"qoʻshni"}) == ["qoʻshni"]
    assert stems("kitobning", words) == stems("kitobningdir", words) == ["kitob"]
    assert stems("kuningiz", words) == stems("kuningda", words) == ["kun"]
    # A word of the list: itself, and the word in -ni where the letters cannot be -ning.
    assert stems("qoʻshning", {"qoʻshning", "qoʻshni"}) == ["qoʻshning"]
    assert stems("qoʻshningiz", {"qoʻshningiz", "qoʻshni"}) == ["qoʻshningiz", "qoʻshni"]
    assert stems("trening", {"trening", "treni"}) == ["trening"]
    assert stems("NIngiz", {"ni"}) == ["ni"]  # an abbreviation of two letters
    linear(lambda n: ("qoʻsh" + "ning" * n)[:n], lambda text: stems(text, words), 20_000)


# --- D: known limits that are no more --------------------------------------------------------------


@pytest.mark.parametrize("latin, cyrillic", limit_samples.TO_CYRILLIC)
def test_limits_to_cyrillic(latin, cyrillic):
    assert to_cyrillic(latin) == convert(latin, LATIN_1995, CYRILLIC) == cyrillic
    assert "".join(word.result for word in convert_detailed(latin, target=CYRILLIC)) == cyrillic
    assert to_cyrillic(cyrillic) == cyrillic


@pytest.mark.parametrize("cyrillic, latin_1995, latin_2026", limit_samples.TO_LATIN)
def test_limits_to_latin(cyrillic, latin_1995, latin_2026):
    assert to_latin(cyrillic, LATIN_1995) == latin_1995
    assert to_latin(cyrillic) == latin_2026
    # Back to Cyrillic, both a date and a number of years have a space.
    assert to_cyrillic(latin_1995) == to_cyrillic(latin_2026) == cyrillic
    # Without dates the separator is the author's.
    assert to_latin(cyrillic, dates=False) == latin_2026.replace("-", " ")


def test_the_rules_of_the_limits():
    assert rules.technical_abbreviation("GOOGLEDA", LATIN_1995) == ("GOOGLE", "DA")
    assert rules.technical_abbreviation("GOOGLEX", LATIN_1995) is None
    assert rules.technical_abbreviation("FI", LATIN_1995, "WI-FI", 5) == ("FI", "")
    assert rules.technical_abbreviation("FI", LATIN_1995, "Wi-FI", 5) is None
    assert rules.numeral_abbreviation("MIX") and not rules.numeral_abbreviation("MIX", "Yillar")
    assert rules.is_roman_numeral("MIX") and not rules.numeral_abbreviation("MXI")
    assert to_cyrillic("DXX йил, DXX") == "DXX йил, ДХХ"  # ДХХ йил until 0.19.0
    assert segments("TermizDUda, 5 kVt") == [("TermizDUda, 5 kVt", None)]
    # Only a name of the table loses the mark: Toshkentʼga keeps it.
    assert to_cyrillic("Botsvanaʼga", lexicon=False) == "Боцванаъга"


@pytest.mark.parametrize("piece", ["I–", "I va ", "V, ", "IIda–", "TermizDU", "Botsvana'", "GOOGLE", "WI-"])
def test_limits_in_linear_time(piece):
    linear(lambda n: (piece * n)[:n], to_cyrillic, 20_000)


def test_a_number_of_years_in_linear_time():
    linear(lambda n: ("2000 йил аввал " * n)[:n], to_latin, 20_000)
