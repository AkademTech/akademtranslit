"""The words of the formulas of Word and PowerPoint (``m:oMath``) converted (0.18.0)."""

from __future__ import annotations

import random
import re
import zipfile

import pytest

import document_samples
import workbook_samples
from akademtranslit import convert
from akademtranslit.documents import convert_document, document_texts, replace_in_document
from akademtranslit.parts import _INDEX, _NAME, _is_formula_word
from document_samples import NOR, M, docx, formulas, fraction, mr, p, sub
from test_documents import converted, packed, part
from timing import linear

BY_ID = {sample.id: sample for sample in document_samples.SAMPLES + workbook_samples.SAMPLES}

#: Text of letters -> whether it is a word to convert: alone, in an index, in the name of a function.
WORDS = {
    # Cyrillic: a word of two small letters or more, one of which looks like no Latin letter.
    "тезлик": (True, True, True), "агар": (True, True, True), "ўрта": (True, True, True), "макс": (True, True, True),
    "йўл": (True, True, True), "ўрт": (True, True, True), "мин": (True, True, True), "ум": (True, True, True),
    "ва": (True, True, True), "кг": (True, True, True), "см²": (True, True, True), "аб": (True, True, True),
    # All look like Latin ones: a word of three letters, four in an index.
    "ас": (False,) * 3, "ху": (False,) * 3, "сор": (True, False, True), "рост": (True, True, True),
    # With a capital, three letters, four in an index.
    "кВт": (True, False, True), "ЯИМ": (True, False, True), "МАССА": (True, True, True), "ЭКУБ": (True, True, True),
    "Ва": (False,) * 3, "СМ": (False,) * 3, "Ў": (False,) * 3, "ж": (False,) * 3, "х": (False,) * 3,
    # Variables with a sign between them.
    "б₁в": (False,) * 3, "б'в": (False,) * 3,
    # The points of a figure, typed with a Cyrillic keyboard.
    "АВС": (False,) * 3, "АОВ": (False,) * 3, "АВСЕ": (False,) * 3,
    # й as two characters is one letter.
    "и\u0306у": (True, True, True), "и\u0306ўл": (True, True, True), "и\u0306": (False,) * 3,
    # Latin.
    "tezlik": (True, True, False), "agar": (True, True, False), "bo‘lsa": (True, True, False), "Tezlik": (True, True, False),
    "KATTA": (True, True, False), "örtacha": (True, True, False), "şart": (True, True, False), "EKUB": (True, True, False),
    "yo‘l": (True, False, False), "kuch": (True, False, False), "esa": (True, False, False), "aql": (True, False, False),
    # sh and ch are one letter, as in Cyrillic.
    "ish": (False,) * 3, "uch": (False,) * 3, "va": (False,) * 3, "x": (False,) * 3,
    # Functions, and one with its argument.
    "sin": (False,) * 3, "cos": (False,) * 3, "tg": (False,) * 3, "ctg": (False,) * 3, "lim": (False,) * 3, "max": (False,) * 3,
    "min": (False,) * 3, "log": (False,) * 3, "arcsin": (False,) * 3, "Max": (False,) * 3, "sinx": (False,) * 3, "tgxdx": (False,) * 3,
    # Words that begin with the name of one.
    "sinf": (True, True, False), "mina": (True, True, False), "limit": (True, True, False), "model": (True, True, False),
    "modda": (True, True, False), "tana": (True, True, False), "signal": (True, True, False),
    # Variables, multiplied.
    "mgh": (False,) * 3, "abh": (False,) * 3, "mga": (False,) * 3, "UIt": (False,) * 3, "BIl": (False,) * 3, "nRT": (False,) * 3,
    "AOB": (False,) * 3, "ABEF": (False,) * 3,
}


@pytest.mark.parametrize("word", WORDS)
def test_what_is_a_word(word):
    for place, expected in zip((0, _INDEX, _NAME), WORDS[word]):
        assert _is_formula_word(word, place, "cyrillic" if word.isascii() else "latin_2026") is expected, place
    assert _is_formula_word(word, _INDEX | _NAME, "cyrillic") is (WORDS[word][1] and WORDS[word][2])


def test_va_is_a_word_between_spaces():
    """``va`` may be v·a: only with a space on both sides it is a word, and never in an index."""
    assert _is_formula_word("va", 0, "cyrillic", True) and _is_formula_word("va", 0, "latin_2026", True)
    assert not any(_is_formula_word(word, place, "cyrillic", True) for word, place in (("va", _INDEX), ("va", _NAME), ("VA", 0), ("Va", 0), ("av", 0), ("sm", 0)))


#: The text of a formula, where it is, the target, what it becomes.
TEXTS = [
    ("агар x>0 ва y<0 бўлса", "", "latin_2026", "agar x>0 va y<0 bölsa"),
    ("agar x>0 va y<0 boʻlsa", "", "cyrillic", "агар x>0 ва y<0 бўлса"),
    ("F=va", "", "cyrillic", "F=va"), ("x va-y", "", "cyrillic", "x va-y"), ("va", "", "cyrillic", "va"), ("x\u2003va\u00a0y", "", "cyrillic", "x\u2003ва\u00a0y"),
    ("va x", "", "cyrillic", "va x"), ("x va", "", "cyrillic", "x va"), ("x va y va z", "", "cyrillic", "x ва y ва z"),
    ("5 см", "", "latin_2026", "5 sm"), ("5 см²", "", "latin_1995", "5 sm²"), ("ш кг/м", "", "latin_1995", "ш kg/м"),
    ("х", "", "latin_2026", "х"), ("АВС", "", "latin_2026", "АВС"), ("а-б", "", "latin_2026", "а-б"), ("ва-ва", "", "latin_2026", "va-va"),
    ("ўрт", "sub", "latin_2026", "ört"), ("ум", "sub", "latin_2026", "um"), ("ишқ", "sup", "latin_2026", "işq"), ("мин", "sub", "latin_2026", "min"),
    ("ж", "sub", "latin_2026", "ж"), ("а", "sub", "latin_2026", "а"), ("ас", "sub", "latin_2026", "ас"), ("oʻrt", "sub", "cyrillic", "oʻrt"),
    ("min", "sub", "cyrillic", "min"), ("max", "sub", "cyrillic", "max"), ("x va y", "sub", "cyrillic", "x va y"),
]


@pytest.mark.parametrize("text, where, target, expected", TEXTS)
def test_a_text_of_a_formula(text, where, target, expected):
    run = mr(text.replace("<", "&lt;").replace(">", "&gt;"))
    formula = f"<m:sSub><m:e>{mr('v')}</m:e><m:{where}>{run}</m:{where}></m:sSub>" if where else run
    xml = part(convert_document(packed(docx(formulas(formula), namespaces=M)), target=target))
    found = re.findall("<m:t(?: [^>]*)?>([^<]*)<", xml)[-1]
    assert found.replace("&lt;", "<").replace("&gt;", ">") == expected


def test_a_word_of_both_alphabets():
    """To Cyrillic a Latin letter in it would change, and it may be a variable."""
    assert _is_formula_word("Vтез", 0, "latin_2026") and _is_formula_word("Vтез", 0, "latin_1995")
    assert not _is_formula_word("Vтез", 0, "cyrillic")


def made(name: str, where: str = "word/document.xml") -> list:
    """The texts of the runs of each formula of the sample ``name``, converted."""
    xml = part(converted(BY_ID[name]), where)
    return [re.findall(r"<[mw]:t(?: [^>]*)?>([^<]*)<", one) for one in re.findall("<m:oMath>.*?</m:oMath>", xml)]


def test_formulas_of_word():
    assert made("docx-formulas") == [
        ["Ў=tez", "lik", "=v,  м/с"],
        ["v", "ört", "=", "bosib ötilgan yöl", "vaqt"],
        ["v", "örtaça", "+", "tezlik", "ört", "yöl", "masofa"],
        ["agar x &gt; 0 va y &lt; 0 bölsa"],
        ["v", "tezlik", "t", "vaqt"],
        ["lim", "vaqt→∞", "massa"],
        ["i=1", "soni", "sinx+cos2α+max(а,б)"],
        # No hyphen is written before the word of a year: it would be a minus.
        ["22 sentabr 1991 yil, örta-arifmetik kVt·soat"],
        ["∠АВС=∠АОВ, АВСЕ, EKUB(а,b)"],
        ["kuçi", "kuç", "+iş", "bosim"],
        ["Vtez", "Σmassa", "daraja", "ildiz"],
        ["Matn"], ["bir"], ["ikki &amp; uç"],
        # In a field whose result stays.
        ["декабрь"],
    ]
    xml = part(converted(BY_ID["docx-formulas"]))
    assert xml.endswith("<m:t>Бегона</m:t></w:body></w:document>")  # in no formula


def test_formulas_to_cyrillic():
    assert made("docx-formulas-latin") == [
        ["тезлик=йўл/вақт, F=mgh+abh, Q=UIt"], ["агар sinx&gt;0 ва tgx&lt;0 бўлса"], ["∠AOB=90°, ЭКУБ(a,b), ish, куч"],
        ["v", "o‘rt", "v", "ўртача"], ["ord", "сон"], ["Vтез"], ["ш", "аҳар"],
    ]


def test_a_formula_of_a_slide():
    assert made("pptx-formulas", "ppt/slides/slide1.xml") == [["tezlik=", "yö", "l/t"]]


def test_formulas_in_the_shapes_of_a_workbook():
    """Counted once, as the other texts of a workbook; the formulas of cells are not of this kind."""
    result = converted(BY_ID["xlsx-equations"])
    for n in (1, 2):
        assert "<m:t>v=tezlik</m:t>" in part(result, f"xl/drawings/drawing{n}.xml")
    assert [result.report[key] for key in ("paragraphs", "words", "changed")] == [3, 4, 4]


def test_only_the_texts_change():
    """The formula is the same, byte for byte, but for what its texts have."""
    for name, where in (("docx-formulas", "word/document.xml"), ("docx-formulas-latin", "word/document.xml"), ("pptx-formulas", "ppt/slides/slide1.xml")):
        sample = BY_ID[name]
        before, after = dict(sample.parts)[where], part(converted(sample), where)
        assert before != after
        split = re.compile(r"(<(?:m|w|a):t(?: [^>]*)?>)[^<]*")
        assert split.sub(r"\1", before).replace("uz-Cyrl", "uz-Latn") == split.sub(r"\1", after).replace("uz-Cyrl", "uz-Latn")


def test_the_report():
    """The words of a formula that may change are counted, but it is no paragraph."""
    data = packed(docx(formulas(mr("v=тезлик")) + "<w:p><m:oMath>" + mr("вақт") + "</m:oMath></w:p>", namespaces=M))
    report = convert_document(data).report
    assert [report[key] for key in ("paragraphs", "words", "changed")] == [1, 4, 4]
    report = convert_document(packed(docx(formulas(mr("v=sinx")), namespaces=M))).report
    assert [report[key] for key in ("paragraphs", "words", "changed")] == [1, 2, 2]


def test_reading_and_replacing_leave_formulas():
    """document_texts and replace_in_document are as they were."""
    data = packed(docx(formulas(mr("тезлик")), namespaces=M))
    assert document_texts(data) == ["Бунда   бўлади"]
    result = replace_in_document(data, {"тезлик": "куч", "Бунда": "Шунда"})
    assert "<m:t>тезлик</m:t>" in part(result) and "Шунда" in part(result) and result.report["changed"] == 1


def test_a_formula_is_not_mended():
    data = packed(docx(formulas(mr("o ‘rtacha tezlik")), namespaces=M))
    result = convert_document(data, target="cyrillic", mend=True)
    assert "<m:t>o ‘ртача тезлик</m:t>" in part(result) and result.report["mended"] == 0


def test_the_options_hold_in_a_formula():
    data = packed(docx(formulas(mr("тезлик obyekt")), namespaces=M))
    assert "tezlik obyekt" in part(convert_document(data, "cyrillic", "latin_1995"))
    english = "the velocity of the body is given by the sum of all the forces"
    data = packed(docx(formulas(mr(english, NOR)), namespaces=M))
    assert english in part(convert_document(data, target="cyrillic"))


def test_words_over_runs():
    """However a word is cut, its runs join to what convert() gives for it."""
    rng = random.Random(180)
    words = "тезлик масофа ўртача бўлса маъно шартли ҳажми сентябрь юқори ёруғлик объект цирк".split()
    given = [rng.sample(words, 3) for _ in range(150)]
    xml = ""
    for some in given:
        text = "+".join(some)
        cuts = sorted(rng.sample(range(1, len(text)), rng.randint(0, 6)))
        xml += formulas("".join(mr(text[a:b]) for a, b in zip([0, *cuts], [*cuts, len(text)])))
    for target in ("latin_2026", "latin_1995"):
        after = part(convert_document(packed(docx(xml, namespaces=M)), target=target))
        joined = ["".join(re.findall("<m:t>([^<]*)<", one)) for one in re.findall("<m:oMath>.*?</m:oMath>", after)]
        assert joined == ["+".join(convert(word, target=target) for word in some) for some in given]


# --- time ----------------------------------------------------------------------------------------------------

LONG = {
    "runs": lambda n: mr("тез") * (n // 100),
    "styles": lambda n: (mr("тез", NOR) + mr("v")) * (n // 200),
    "one long word": lambda n: mr("т" * n),
    "a function and arguments": lambda n: mr("sin" + "dx" * (n // 2)),
    "words": lambda n: mr("тезлик ва вақт, " * (n // 16)),
    "fractions": lambda n: fraction(mr("йўл"), mr("вақт")) * (n // 250),
    "indexes in one another": lambda n: "<m:sub>" * (n // 40) + mr("тезлик") + "</m:sub>" * (n // 40),
    "bases in one another": lambda n: ("<m:e>" + mr("тезлик")) * (n // 100) + "</m:e>" * (n // 100),
    "deleted": lambda n: ("<w:del>" + mr("тезлик") + "</w:del>" + mr("вақт")) * (n // 200),
}


@pytest.mark.parametrize("name", LONG)
def test_the_time_is_linear(name):
    linear(lambda n: packed(docx(f"<w:p><m:oMath>{LONG[name](n)}</m:oMath></w:p>", namespaces=M), zipfile.ZIP_STORED), convert_document, 60_000)


def test_a_formula_that_is_not_closed_rightly_is_damaged():
    with pytest.raises(ValueError, match="damaged|does not match|no end"):
        convert_document(packed(docx(p("Матн") + "<m:oMath><m:e></m:oMath></m:e>", namespaces=M)))
    # Parts of a formula outside of one are nothing.
    data = packed(docx("<m:e>" + mr("тезлик") + "</m:e>" + sub(mr("тезлик"), mr("вақт")), namespaces=M))
    assert convert_document(data).data == data
