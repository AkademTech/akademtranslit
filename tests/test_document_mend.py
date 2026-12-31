"""Documents whose text was copied from a PDF: ``convert_document(..., mend=True)`` (0.18.0)."""

from __future__ import annotations

import random
import re
import zipfile
from io import BytesIO
from xml.etree import ElementTree

import pytest

import document_samples
import mend_samples
import page_samples
import text_samples
import workbook_samples
from akademtranslit import Protect, convert, mend, mend_detailed
from akademtranslit.documents import convert_document, document_texts
from document_samples import docx, p
from mend_documents import SAMPLES, TEXTS
from test_documents import GOOD, converted, packed, paragraphs, part, texts, unpacked
from timing import linear

BY_ID = {sample.id: sample for sample in SAMPLES}
SPACE = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def made(name: str) -> list:
    """The texts of the runs of each paragraph of the sample ``name``, converted."""
    return paragraphs(part(converted(BY_ID[name])))


# --- marks and characters ---------------------------------------------------------------------------


def test_marks_over_runs():
    """Each letter stays in the run it was in, and the letter that two make is in the run of the first."""
    assert made("mend-docx-runs") == [
        ["Ўзбекистон бўйича маълумот"],
        ["Ў", "збекистон ", "бў", "йича", " ма", "", "ълумот, ў", "рганиш сў", "", "знинг"],
        ["Ў", "", "ЗБЕКИСТОН, ", "маъ", "лумот"],
        ["Узоқ ўтмишдан бери маълум: ‘янги’ сўз, Тоғ йўли, ў", "збек"],
    ]
    assert "<dc:title>Бўлим</dc:title>" in part(converted(BY_ID["mend-docx-runs"]), "docProps/core.xml")
    assert made("mend-docx-same")[0] == ["O", "ʻzbekiston bo", "ʻyicha"]
    assert made("mend-docx-2026") == [["исҳлаб чиқарисҳ шаҳри бў", "йича тоғ", "лар, Ў", "ЗБЕК"]]


def test_what_is_not_mended():
    assert made("mend-docx-kept") == [
        ["https://example.com/o ‘қув матни"],
        ["The study was done at the end of the well-", "known period and the rock 'n roll of the time"],
        ["Марфа ўқув уйи, бу ўқув иши"],
    ]
    # A picture, the mark of a note and a formula are not taken for a space.
    assert texts(part(converted(BY_ID["mend-docx-objects"]))) == ["бо", "‘йича о", "‘қув", "маса", "лани", "Бўлим", "ўқув", "ўрганди"]


# --- line breaks -------------------------------------------------------------------------------------


def lined(xml: str) -> list:
    """The text of each paragraph, with a line end for each line break."""
    return [re.sub("<[^>]*>", "", re.sub("<w:(?:br|cr)[^>]*>", "\n", one)) for one in re.findall(r"<w:p>.*?</w:p>", xml, re.S)]


def test_a_word_divided_at_a_line_break():
    """The break goes with the hyphen; the others stay, and so does the end of a page."""
    assert lined(part(converted(BY_ID["mend-docx-lines"]))) == [
        "Олимлар бу масалани узоқ ўрганди ва янги\nкитоблар ёзди.",
        "Сув кеча-кундуз оқди, 2020 йилда ишлар битди.",
        "Бу маса-\nлани ва китоб-\nлар",
        "Илмий-\nва ўқув ишлари",
    ]
    xml = part(converted(BY_ID["mend-docx-lines"]))
    assert xml.count('<w:br w:type="page"/>') == xml.count('<w:br w:type="column"/>') == 1
    assert "<w:r></w:r><w:r><w:rPr><w:b/></w:rPr><w:t>лар ёзди." in xml


def test_a_line_break_with_a_language():
    xml = part(converted(BY_ID["mend-pptx"]), "ppt/slides/slide1.xml")
    assert texts(xml, "a:t") == ["Ў", "збекистон бў", "йича", "Бу маса", "лани", "ечдик"]
    assert xml.count("<a:br>") == 1 and "uz-Latn" not in xml
    assert 'descr="Бўлим расми"' in xml


def test_odf():
    xml = part(converted(BY_ID["mend-odt"]), "content.xml")
    assert '<text:p>Ў<text:span text:style-name="T1">збекистон</text:span> бўйича</text:p>' in xml
    assert "<text:p>Бу масалани<text:line-break/>ечдик, китоб<text:span>лар</text:span></text:p>" in xml
    assert "Ўзбек</text:p></text:note-body></text:note>‘йича" in xml


# --- workbooks -----------------------------------------------------------------------------------------


def test_a_workbook_has_one_result_for_one_text():
    result = converted(BY_ID["mend-xlsx"])
    strings = part(result, "xl/sharedStrings.xml")
    assert texts(strings, "t") == ["Ўзбекистон", "Ў", "збекистон", "Бу масалани\nечдик"]
    assert '<f>COUNTIF(A1:A3,"Ўзбекистон")</f>' in part(result, "xl/worksheets/sheet1.xml")
    assert (result.report["words"], result.report["changed"], result.report["mended"]) == (4, 4, 2)  # each text once


def test_the_lines_of_a_cell_of_ods():
    xml = part(converted(BY_ID["mend-ods"]), "content.xml")
    assert 'office:string-value="Бу масалани&#10;ечдик"><text:p>Бу маса<text:span>лани</text:span></text:p><text:p>ечдик</text:p>' in xml
    assert "<text:p>китоблар</text:p>" in xml and "&quot;Ўзбекистон&quot;" in xml
    assert "<text:p>маса-</text:p><text:h>лани</text:h>" in xml  # two elements that cannot be one


def test_names_that_must_differ_stay():
    """A text that stays is not in the counts of what was mended."""
    report = converted(BY_ID["mend-xlsx-names"]).report
    assert (report["words"], report["changed"], report["mended"]) == (4, 2, 1)
    assert report["warnings"][-1] == {"code": "kept-text", "part": "xl/tables/table1.xml", "texts": ["O ‘lcham", "O‘lcham"]}


# --- text files ------------------------------------------------------------------------------------------


def options_of(options: dict) -> dict:
    return {**options, **({"protect": Protect(terms=options["protect"])} if "protect" in options else {})}


@pytest.mark.parametrize("name, format, target, text, expected, places, options", TEXTS, ids=[one[0] for one in TEXTS])
def test_a_text_file(name, format, target, text, expected, places, options):
    result = convert_document(text.encode("utf-8"), target=target, format=format, mend=True, **options_of(options))
    assert result.data.decode("utf-8") == expected
    assert result.report["mended"] == places


# --- any text --------------------------------------------------------------------------------------------


PAIRS = mend_samples.MARKS + mend_samples.CHARACTERS + mend_samples.at_lines()
DAMAGED = (
    [text for text, _ in PAIRS] + mend_samples.KEPT + mend_samples.untouched() + [text for text, _, _ in mend_samples.damaged()]
    + mend_samples.random_texts(900, 18)
)
# What a run of Word can hold as it is.
PLAIN = [text for text in DAMAGED if text and not re.search("[\x00-\x09\x0b-\x1f\x7f-\x9f\ufffe\uffff\u2028]", text)]


def escaped(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def cut(text: str, rng: random.Random) -> tuple:
    """``(its runs, their XML)``: ``text`` cut at random, with a line break for
    each line end, in a run or in one of its own."""
    places = sorted(rng.sample(range(1, len(text)), min(len(text) - 1, rng.choice((0, 1, 3, 8, len(text))))))
    pieces = [text[a:b] for a, b in zip([0] + places, places + [len(text)])]
    body = "".join(
        f"<w:r>{'<w:rPr><w:b/></w:rPr>' if n % 2 else ''}" + "<w:br/>".join(
            f'<w:t xml:space="preserve">{escaped(line)}</w:t>' if line else "" for line in piece.split("\n")) + "</w:r>"
        for n, piece in enumerate(pieces)
    )
    return pieces, f"<w:p>{body}</w:p>"


def read(xml: str) -> list:
    """The texts of the runs of each paragraph, a line end for each line break."""
    return [
        ["".join("\n" if e.tag == SPACE + "br" else e.text or "" for e in run if e.tag != SPACE + "rPr") for run in one.iter(SPACE + "r")]
        for one in ElementTree.fromstring(xml).iter(SPACE + "p")
    ]


@pytest.mark.parametrize("source, target", (
    ("auto", "cyrillic"), ("auto", "latin_2026"), ("latin_1995", "latin_1995"), ("cyrillic", "latin_1995"),
))
def test_a_paragraph_is_converted_as_it_is_mended(source, target):
    """However it is cut into runs: the runs join to convert(mend(text)), and
    ``mended`` counts the records of mend_detailed."""
    rng = random.Random(f"{source} {target}")
    assert len(PLAIN) > 900
    given = [cut(text, rng) for text in PLAIN]
    result = convert_document(packed(docx("".join(xml for _, xml in given))), source, target, mend=True)
    places = 0
    for text, (pieces, _), after in zip(PLAIN, given, read(part(result))):
        assert len(after) == len(pieces)
        assert "".join(after) == convert(mend(text), source, target, skip_english=True), pieces
        places += len(mend_detailed(text))
    assert result.report["mended"] == places > 1000


def test_a_letter_stays_in_its_run():
    """With nothing to convert, no letter and no mark goes from one format to another."""
    marks = "['‘’`´ʹʻʼ]"
    rng = random.Random(18)
    given = [cut(text, rng) for text in PLAIN if not re.search("[\ufb00-\ufb04öğÖĞ]", text + mend(text))]
    result = convert_document(packed(docx("".join(xml for _, xml in given))), "latin_1995", "latin_1995", mend=True)
    for (pieces, _), after in zip(given, read(part(result))):
        for before, now in zip(pieces, after):
            # A mark may be written another way, ‘ as ʻ.
            before, now = (re.sub("[^'\\w]", "", re.sub(marks, "'", one)) for one in (before, now))
            assert before == now, pieces


def everything():
    """All documents of the tests, as ``(name, data, arguments)``."""
    for sample in GOOD + workbook_samples.SAMPLES + [one for one in page_samples.SAMPLES if one.id not in page_samples.REFUSED]:
        yield sample.id, packed(sample.parts), sample.source, sample.target, sample.options
    for name, target, text, _ in page_samples.PAGES:
        yield name, text.encode("utf-8"), "auto", target, {"format": "html"}
    for name, format, target, text, *_ in text_samples.TEXTS:
        yield name, text.encode("utf-8"), "auto", target, {"format": format}


def test_a_document_with_nothing_to_mend_is_the_same():
    whole = 0
    for name, data, source, target, options in everything():
        reading = {key: value for key, value in options.items() if key in ("format", "max_unpacked")}
        if any(mend_detailed(text) for text in document_texts(data, **reading)):
            continue
        plain = convert_document(data, source, target, **options)
        mended = convert_document(data, source, target, mend=True, **options)
        assert mended.data == plain.data, name
        assert mended.report == {**plain.report, "mended": 0}, name
        whole += 1
    assert whole > 110


@pytest.mark.parametrize("sample", SAMPLES, ids=lambda sample: sample.id)
def test_only_the_texts_and_the_line_breaks_change(sample):
    """The elements are the same, in their order, but for line breaks that are taken away."""
    before, after = unpacked(packed(sample.parts)), unpacked(converted(sample).data)
    assert list(before) == list(after)
    for name in before:
        if name.endswith(".xml"):
            one, other = ([e.tag.rpartition("}")[2] for e in ElementTree.fromstring(x[name]).iter()] for x in (before, after))
            gone = len(one) - len(other)
            rest = iter(one)
            assert gone >= 0 and all(tag in rest for tag in other), name
            lost = sorted(set(one)) if gone else []
            for tag in lost:
                if one.count(tag) != other.count(tag):
                    assert tag in ("br", "cr", "line-break", "rPr", "p"), name


def test_a_second_time_changes_nothing():
    for sample in SAMPLES:
        if sample.source != sample.target:
            continue
        first = converted(sample).data
        again = convert_document(first, sample.source, sample.target, mend=True)
        assert again.data == first and again.report["mended"] == 0


# --- the argument and the report ---------------------------------------------------------------------------


def test_the_report():
    data = packed(docx(p("Bo", " ‘lim o ‘zi")))
    assert list(convert_document(data).report) == ["format", "parts", "paragraphs", "words", "changed", "ambiguous", "warnings"]
    report = convert_document(data, target="cyrillic", mend=True).report
    assert list(report) == ["format", "parts", "paragraphs", "words", "changed", "mended", "ambiguous", "warnings"]
    assert (report["words"], report["changed"], report["mended"]) == (2, 2, 2)
    # Mended, and right as it is: no word was converted.
    report = convert_document(data, "latin_1995", "latin_1995", mend=True).report
    assert (report["words"], report["changed"], report["mended"], report["parts"]) == (2, 0, 2, ["word/document.xml"])


@pytest.mark.parametrize("value", (1, 0, None, "yes", mend))
def test_the_argument(value):
    with pytest.raises(TypeError, match="mend must be True or False"):
        convert_document(packed(docx(p("Matn"))), mend=value)


def test_a_text_box_is_mended_twice_and_counted_once():
    box = document_samples.TEXT_BOX.replace(p("Қути", "даги матн"), p("Bo", " ‘lim"))
    report = convert_document(packed(docx(f"<w:p>{box}</w:p>", namespaces=" ".join((
        document_samples.MC, document_samples.WP, document_samples.WPS, document_samples.V)))), target="cyrillic", mend=True).report
    assert report["mended"] == 1


# --- time ----------------------------------------------------------------------------------------------------

LONG = {
    "marks over runs": lambda n: docx("<w:p>" + "<w:r><w:t>bo </w:t></w:r><w:r><w:t>‘yicha </w:t></w:r>" * (n // 50) + "</w:p>"),
    "words over line breaks": lambda n: docx("<w:p><w:r>" + "<w:t>lar masa-</w:t><w:br/>" * (n // 25) + "</w:r></w:p>"),
    "line breaks and nothing else": lambda n: docx("<w:p><w:r><w:t>a-</w:t>" + "<w:br/>" * (n // 7) + "</w:r></w:p>"),
    "pictures in words": lambda n: docx("<w:p><w:r>" + "<w:t>bo</w:t><w:drawing/><w:t>‘yicha o ‘zi</w:t>" * (n // 50) + "</w:r></w:p>"),
    "characters that do not show": lambda n: docx(p("a" + "\u200b" * n + "b")),
    "paragraphs of a cell": lambda n: workbook_samples.ods(
        '<table:table><table:table-row><table:table-cell office:value-type="string">' + "<text:p>masa-</text:p><text:p>lani</text:p>" * (n // 50)
        + "</table:table-cell></table:table-row></table:table>"),
    "empty paragraphs of a cell": lambda n: workbook_samples.ods(
        '<table:table><table:table-row><table:table-cell office:value-type="string"><text:p>a</text:p>' + "<text:p/>" * (n // 9)
        + "</table:table-cell></table:table-row></table:table>"),
}


@pytest.mark.parametrize("name", LONG)
def test_the_time_is_linear(name):
    linear(lambda n: packed(LONG[name](n), zipfile.ZIP_STORED), lambda data: convert_document(data, target="cyrillic", mend=True), 60_000)


@pytest.mark.parametrize("text", ("masa-<br>\n lani ", "<br>\n", "\n ", "<\u200b"))
def test_the_time_is_linear_in_a_page(text):
    linear(
        lambda n: f"<p>a{text * (n // len(text))}b</p>".encode("utf-8"),
        lambda data: convert_document(data, target="cyrillic", mend=True, format="html"), 60_000,
    )


def test_the_file_is_a_zip():
    for sample in SAMPLES:
        with zipfile.ZipFile(BytesIO(converted(sample).data)) as file:
            assert file.testzip() is None
