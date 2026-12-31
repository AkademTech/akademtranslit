"""akademtranslit.documents: what the formulas of a workbook give, and the texts
in the formats of numbers (0.18.0).

The tables are in ``workbook_samples.py``: ``RESULTS`` and ``FORMATS``. The
JavaScript port has the same samples in its fixtures.
"""

from __future__ import annotations

import io
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree

import pytest

from akademtranslit import convert
from akademtranslit.documents import convert_document, document_texts, replace_in_document
from akademtranslit.spreadsheets import _given

sys.path.insert(0, str(Path(__file__).resolve().parent))

from timing import linear  # noqa: E402
from workbook_samples import (  # noqa: E402
    FORMATS,
    RESULTS,
    SAMPLES,
    X,
    cells,
    formula,
    ods,
    ods_cell,
    open_formula,
    quoted,
    result_book,
    result_ods,
    shared,
    sheet,
    workbook,
    xlsx,
    zipped,
)

BY_ID = {sample.id: sample for sample in SAMPLES}
MAIN = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
TABLE = "{urn:oasis:names:tc:opendocument:xmlns:table:1.0}"
SHEET = "xl/worksheets/sheet1.xml"


def parts(data: bytes) -> dict:
    with zipfile.ZipFile(io.BytesIO(data)) as file:
        return {name: file.read(name).decode("utf-8") for name in file.namelist()}


def formulas(data: bytes) -> list:
    """The formulas of the cells of a workbook, read by ElementTree."""
    found = parts(data)
    if "content.xml" in found:
        return [cell.get(TABLE + "formula") for cell in ElementTree.fromstring(found["content.xml"]).iter() if cell.get(TABLE + "formula")]
    return [one.text for one in ElementTree.fromstring(found[SHEET]).iter(MAIN + "f")]


def named(report: dict, code: str = "formula-text") -> list:
    return [text for warning in report["warnings"] if warning["code"] == code for text in warning["texts"]]


# --- one formula -------------------------------------------------------------------------------


@pytest.mark.parametrize("text, expected, stays", RESULTS, ids=[row[0] for row in RESULTS])
def test_what_a_formula_gives(text, expected, stays):
    result = convert_document(zipped(result_book(text)))
    assert formulas(result.data) == [expected]
    assert named(result.report) == list(stays)


@pytest.mark.parametrize("text, expected, stays", RESULTS, ids=[row[0] for row in RESULTS])
def test_the_same_in_ods(text, expected, stays):
    result = convert_document(zipped(result_ods(open_formula(text))))
    assert formulas(result.data) == [open_formula(expected)]
    assert named(result.report) == list(stays)


def test_all_of_them_together():
    """In one workbook each formula is as it is alone, but for the texts that another one gives."""
    whole = {text for one, _, _ in RESULTS for at, end, whole in _given(one, False) if whole for text in [one[at:end].lower()]}
    assert {"кўп", "кам", "аъло", "ҳавола", "оз"} <= whole and "жами: " not in whole
    for make, change in ((result_book, str), (result_ods, open_formula)):
        result = convert_document(zipped(make(*(change(text) for text, _, _ in RESULTS))))
        for found, (_, expected, stays) in zip(formulas(result.data), RESULTS):
            for text in stays:
                if text.lower() in whole:
                    expected = expected.replace(f'"{text}"', f'"{convert(text)}"')
            assert found == change(expected)


def test_no_more_than_the_texts_changes():
    """What is outside the quotes is the same, character for character."""
    for text, expected, _ in RESULTS:
        outside = [re.split("\"(?:[^\"]|\"\")*\"|'[^']*'", one) for one in (text, expected)]
        assert outside[0] == outside[1], text


# --- the map ------------------------------------------------------------------------------------


def test_what_looks_for_a_text_that_only_a_formula_gives():
    """A formula, a filter and a rule of a format look for the whole text: they
    change with it. For a part of it they do not: no cell has that text."""
    result = convert_document(zipped(BY_ID["xlsx-results"].parts))
    page = parts(result.data)[SHEET]
    assert 'COUNTIF(D:D,"&lt;&gt;yaxşi")+COUNTIF(D:D,"Жами: ")' in page
    assert '<filter val="Yomon"/><filter val="Жами: 5 сўм"/>' in page
    assert '<formula>"Aʼlo"</formula>' in page and '<formula>"Аълочи"</formula>' in page
    assert "<v>Köp</v>" in page  # the saved result, as before
    # A name is not a cell: its text is looked up as any other.
    assert '<definedName name="энг">"Seşanba"</definedName><definedName name="номи">"Тошкент"</definedName>' in parts(result.data)["xl/workbook.xml"]
    assert "fullCalcOnLoad" in parts(result.data)["xl/workbook.xml"]


def test_the_formula_may_come_after_what_looks_for_it():
    book = result_book('COUNTIF(B:B,"Кўп")', 'IF(B2="кўп",1,2)', 'IF(F6>1,"Кўп","Оз")')
    result = convert_document(zipped(book), target="latin_1995")
    assert formulas(result.data) == ['COUNTIF(B:B,"Koʻp")', 'IF(B2="koʻp",1,2)', 'IF(F6>1,"Koʻp","Oz")']
    assert result.report["warnings"] == [{"code": "sheet-name", "part": "xl/workbook.xml", "sheet": "Варақ1"}]


def test_columns_of_a_table():
    """The formulas of a column, and that of its total."""
    book = xlsx(
        workbook("A"), [sheet(cells(0))], shared("Баҳо"),
        ("xl/tables/table1.xml", f'<table {X} id="1" name="T" displayName="T" ref="A1:A3"><tableColumns><tableColumn id="1" name="Баҳо">'
         '<calculatedColumnFormula>IF(T[[#This Row],[Баҳо]]&gt;1,"Кўп","Оз")</calculatedColumnFormula><totalsRowFormula>"Жами: "&amp;SUM(T[Баҳо])</totalsRowFormula>'
         "</tableColumn></tableColumns></table>"))
    table = parts(convert_document(zipped(book)).data)["xl/tables/table1.xml"]
    assert '<calculatedColumnFormula>IF(T[[#This Row],[Baho]]&gt;1,"Köp","Oz")</calculatedColumnFormula>' in table
    assert '<totalsRowFormula>"Jami: "&amp;SUM(T[Baho])</totalsRowFormula>' in table


def test_a_name_that_stays_stays_in_what_a_formula_gives():
    """Two columns that would have one name: the text stays everywhere."""
    book = xlsx(
        workbook("A"), [sheet(cells(0, 1) + formula("B9", 'IF(A1&gt;1,"Сони","Нархи")', "0"))], shared("Сони", "Soni"),
        ("xl/tables/table1.xml", f'<table {X} id="1" name="T" displayName="T" ref="A1:B3"><tableColumns><tableColumn id="1" name="Сони"/><tableColumn id="2" name="Soni"/></tableColumns></table>'))
    result = convert_document(zipped(book))
    assert formulas(result.data) == ['IF(A1>1,"Сони","Narxi")']


def test_a_text_too_long_for_a_formula():
    """255 characters are the most that Excel takes: the text stays, and what looks for it too."""
    long = "ш" * 200
    result = convert_document(zipped(result_book(f'IF(F6>1,"{long}","Кам")', f'COUNTIF(A:A,"{long}")')), target="latin_1995")
    assert formulas(result.data) == [f'IF(F6>1,"{long}","Kam")', f'COUNTIF(A:A,"{long}")']
    assert named(result.report, "kept-text") == [long[:100]] and named(result.report) == [long[:100]]
    assert (result.report["words"], result.report["changed"]) == (1, 1)
    assert formulas(convert_document(zipped(result_book(f'"{long}"'))).data) == ['"' + "ş" * 200 + '"']


# --- the formats of numbers -------------------------------------------------------------------------


@pytest.mark.parametrize("code, expected", FORMATS, ids=[row[0][:40] for row in FORMATS])
def test_the_format_of_a_number(code, expected):
    book = result_book()
    book.append(("xl/styles.xml", f'<styleSheet {X}><numFmts><numFmt numFmtId="164" formatCode="{quoted(code)}"/></numFmts></styleSheet>'))
    book[0] = ("[Content_Types].xml", book[0][1].replace("</Types>", '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/></Types>'))
    after = ElementTree.fromstring(parts(convert_document(zipped(book)).data)["xl/styles.xml"])
    assert [one.get("formatCode") for one in after.iter(MAIN + "numFmt")] == [expected]


def test_a_format_too_long_for_excel():
    """The last of FORMATS has 134 characters, and 264 with sh for each ш."""
    code = FORMATS[-1][0]
    styles = parts(convert_document(zipped(BY_ID["xlsx-results-1995"].parts), target="latin_1995").data)["xl/styles.xml"]
    assert quoted(code) in styles and quoted('#,##0" soʻm"') in styles


def test_the_formats_of_a_chart_and_of_a_rule():
    after = parts(convert_document(zipped(BY_ID["xlsx-results"].parts)).data)
    assert 'formatCode="0&quot; kişi&quot;"' in after["xl/styles.xml"]
    assert 'formatCode="0&quot; söm&quot;"' in after["xl/charts/chart1.xml"]
    assert '<c:formatCode>#,##0" söm"</c:formatCode>' in after["xl/charts/chart1.xml"]
    result = convert_document(zipped(BY_ID["docx-chart-format"].parts))
    chart = parts(result.data)["word/charts/chart1.xml"]
    assert '<c:formatCode>0" söm"</c:formatCode>' in chart and 'formatCode="0&quot; söm&quot;"' in chart
    # The text of the formats is counted once, and is no paragraph.
    assert (result.report["paragraphs"], result.report["words"], result.report["changed"]) == (1, 2, 2)


def test_the_formats_of_ods():
    after = parts(convert_document(zipped(BY_ID["ods-results"].parts)).data)["content.xml"]
    assert "<number:text> söm</number:text>" in after
    assert "<number:text>&#160;şahar<!-- a --> </number:text>" in after or "<number:text>&#160;şa<!-- a -->har </number:text>" in after
    assert '<number:currency-symbol number:language="uz">сўм</number:currency-symbol>' in after


# --- the report, and the other functions --------------------------------------------------------------


def test_what_is_counted():
    """Each text once, as a text of a cell is; none is a paragraph."""
    book = result_book('IF(F6>1,"Кўп","Кам")', 'IF(F6>2,"Кўп","Оз")', 'F6&" та кўп"')
    report = convert_document(zipped(book)).report
    # Кам is the text of a cell; Кўп, Оз and " та кўп" are of the formulas.
    assert (report["paragraphs"], report["words"], report["changed"]) == (1, 5, 5)
    assert document_texts(zipped(book)) == ["Кам"]


def test_from_latin():
    result = convert_document(zipped(BY_ID["xlsx-results-latin"].parts), target="cyrillic")
    assert formulas(result.data)[:3] == ['IF(F6>5,"Кўп","Кам")', '"Жами: "&F6&" сўм"', 'IF(B1="Кам","Ҳа","Йўқ")']
    # The codes of a date are no words: only the last two have one.
    assert named(result.report) == ["0 soʻm", "dd mmmm yyyy yil"]
    assert formulas(result.data)[3:] == formulas(zipped(BY_ID["xlsx-results-latin"].parts))[3:]


def test_replace_in_document_leaves_them():
    """document_texts does not give them, so replace_in_document does not
    change them, but for the text of a cell, which formulas look for."""
    book = result_book('IF(F6>1,"xafta","oy")', 'IF(B1="kam xafta","kam xafta","xafta kuni")', first="kam xafta")
    book.append(("xl/styles.xml", f'<styleSheet {X}><numFmts><numFmt numFmtId="164" formatCode="0&quot; xafta&quot;"/></numFmts></styleSheet>'))
    book[0] = ("[Content_Types].xml", book[0][1].replace("</Types>", '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/></Types>'))
    result = replace_in_document(zipped(book), {"xafta": "hafta"})
    assert formulas(result.data) == ['IF(F6>1,"xafta","oy")', 'IF(B1="kam hafta","kam hafta","xafta kuni")']
    assert parts(result.data)["xl/styles.xml"] == dict(book)["xl/styles.xml"]
    assert result.report["replaced"] == {"xafta": 1} and named(result.report) == ["xafta", "xafta kuni"]


def test_mended():
    """With mend=True the texts are mended as those of the cells are."""
    book = result_book('IF(F6>1,"O ‘rtacha","Kam")', 'COUNTIF(A:A,"O ‘rtacha")', first="Kam")
    assert formulas(convert_document(zipped(book), target="latin_1995", mend=True).data) == ['IF(F6>1,"Oʻrtacha","Kam")', 'COUNTIF(A:A,"Oʻrtacha")']


def test_an_ods_with_a_filter():
    book = ods('<table:table table:name="A"><table:table-row>' + ods_cell("0", f'table:formula="{quoted(chr(111) + "f:=IF([.F6]>1;" + chr(34) + "Кўп" + chr(34) + ";" + chr(34) + "Оз" + chr(34) + ")")}" office:value-type="float" office:value="0"')
               + '</table:table-row></table:table><table:database-ranges><table:database-range><table:filter><table:filter-condition table:value="Оз" table:operator="="/></table:filter></table:database-range></table:database-ranges>')
    result = convert_document(zipped(book))
    assert 'table:value="Oz"' in parts(result.data)["content.xml"] and result.report["warnings"] == []


# --- time -----------------------------------------------------------------------------------------------


@pytest.mark.parametrize("name, one", (
    ("parentheses", "("), ("closed", "()"), ("calls", 'IF(1,"Оз",'), ("groups", '("а"&'), ("spaces", " ("), ("arguments", ","), ("brackets", "["),
    ("braces", '{"а",'), ("texts", '"а"&'), ("quotes", '"'), ("names", "a."), ("signs", "="),
))
def test_a_long_formula_takes_linear_time(name, one):
    linear(lambda n: one * n, lambda text: (_given(text, False), _given(text, True)), 20_000)


@pytest.mark.parametrize("one", ('"', "[", "\\", '"а"', '["', "_"))
def test_a_long_format_takes_linear_time(one):
    def make(n):
        book = result_book()
        book.append(("xl/charts/chart1.xml", '<c:chartSpace xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"><c:formatCode>' + one * n + "</c:formatCode></c:chartSpace>"))
        book[0] = ("[Content_Types].xml", book[0][1].replace("</Types>", '<Override PartName="/xl/charts/chart1.xml" ContentType="application/vnd.openxmlformats-officedocument.drawingml.chart+xml"/></Types>'))
        return zipped(book)

    linear(make, convert_document, 20_000)
