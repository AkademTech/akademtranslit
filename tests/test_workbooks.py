"""akademtranslit.documents: XLSX and ODS converted (0.12.0).

The workbooks are made here from the parts of ``workbook_samples.py``. They
are read before and after by a reader that shares no code with the library
(``zipfile``, ``ElementTree`` and the few functions below), and what a formula,
a filter, a list or a rule found before must be what it finds after.
"""

from __future__ import annotations

import io
import json
import random
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree

import pytest

from akademtranslit import convert
from akademtranslit.documents import DocumentError, convert_document, document_format

sys.path.insert(0, str(Path(__file__).resolve().parent))

from timing import linear  # noqa: E402
from workbook_samples import (  # noqa: E402
    FORMULAS,
    INNER,
    LONG,
    SAMPLES,
    TABLE,
    X,
    X14,
    XM,
    cells,
    formula,
    ods,
    ods_cell,
    shared,
    sheet,
    with_chart,
    workbook,
    xlsx,
    zipped,
)

REPO = Path(__file__).resolve().parent.parent
BY_ID = {sample.id: sample for sample in SAMPLES}
MAIN = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
TABLE_NS = "{urn:oasis:names:tc:opendocument:xmlns:table:1.0}"
OFFICE = "{urn:oasis:names:tc:opendocument:xmlns:office:1.0}"
TEXT = "{urn:oasis:names:tc:opendocument:xmlns:text:1.0}"


def unpacked(data: bytes) -> dict:
    with zipfile.ZipFile(io.BytesIO(data)) as file:
        assert file.testzip() is None
        return {info.filename: file.read(info) for info in file.infolist()}


def converted(sample):
    return convert_document(zipped(sample.parts), sample.source, sample.target, **sample.options)


def after(name: str) -> dict:
    return {key: data.decode("utf-8") for key, data in unpacked(converted(BY_ID[name]).data).items() if key.endswith(".xml")}


def warned(name: str) -> list:
    return converted(BY_ID[name]).report["warnings"]


# --- an independent reader ------------------------------------------------------------------------


def excel(text: str) -> str:
    return re.sub("_x([0-9A-Fa-f]{4})_", lambda match: chr(int(match.group(1), 16)), text)


def strings(item) -> str:
    """The text of x:si or x:is: of its x:t, but those of x:rPh."""
    return excel("".join(
        (part.text or "") for part in item.iter(MAIN + "t") if all(part not in list(how) for how in item.iter(MAIN + "rPh"))
    ))


def sheet_texts(parts: dict, name: str) -> dict:
    """place -> text, for the cells of a sheet that have a text."""
    table = [strings(item) for item in ElementTree.fromstring(parts["xl/sharedStrings.xml"])] if "xl/sharedStrings.xml" in parts else []
    out = {}
    for cell in ElementTree.fromstring(parts[name]).iter(MAIN + "c"):
        kind, value = cell.get("t"), cell.find(MAIN + "v")
        if kind == "s":
            out[cell.get("r")] = table[int(value.text)]
        elif kind == "str":
            out[cell.get("r")] = excel(value.text or "")
        elif kind == "inlineStr":
            out[cell.get("r")] = strings(cell.find(MAIN + "is"))
    return out


def literals(text: str) -> list:
    """The texts in a formula."""
    return [one.replace('""', '"') for one in re.findall('"((?:[^"]|"")*)"', re.sub("'(?:[^']|'')*'", "", text))]


def hits(wanted: str, texts: dict) -> list:
    """The places a criterion of COUNTIF finds, as Excel compares: case aside,
    with ``*`` for any text, and ``<>`` for the others."""
    sign, rest = re.match("(<>|=|)(.*)", wanted, re.S).groups()
    pattern = "".join(".*" if ch == "*" else re.escape(ch) for ch in rest.lower())
    found = {place for place, text in texts.items() if re.fullmatch(pattern, text.lower(), re.S)}
    return sorted(set(texts) - found if sign == "<>" else found)


def both(name: str) -> tuple:
    sample = BY_ID[name]
    before = {key: data.encode("utf-8") if isinstance(data, str) else data for key, data in sample.parts}
    return before, unpacked(converted(sample).data)


# --- only the texts change ----------------------------------------------------------------------------

# The attributes that may change, and calcPr, which asks to calculate again.
_TEXTS = set(
    "name val text display tooltip promptTitle prompt errorTitle error totalsRowLabel v formula stringValue1 caption n sourceName "
    "dataCaption rowHeaderCaption grandTotalCaption fullCalcOnLoad descr title formatCode".split()  # formatCode: 0.18.0
) | {TABLE_NS + name for name in "condition title value formula expression source-field-name name".split()} | {
    OFFICE + "string-value", "{urn:oasis:names:tc:opendocument:xmlns:style:1.0}condition",
    "{urn:org:documentfoundation:names:experimental:calc:xmlns:calcext:1.0}value",
}


SPACE = "{http://www.w3.org/XML/1998/namespace}space"


@pytest.mark.parametrize("sample", SAMPLES, ids=lambda sample: sample.id)
def test_only_the_texts_change(sample):
    """The elements, their order and the attributes with no text are the same;
    a part that does not change is the same bytes."""
    before, now = both(sample.id)
    assert list(before) == list(now)
    changed = converted(sample).report["parts"]
    for name, old in before.items():
        new = now[name]
        assert (old != new) == (name in changed), name
        if old == new or name.endswith(".xlsx"):
            continue
        calc = re.compile(r'<(?:s:)?calcPr fullCalcOnLoad="1"/>| fullCalcOnLoad="[01]"')
        one = ElementTree.fromstring(calc.sub("", old.decode("utf-8")))
        other = ElementTree.fromstring(calc.sub("", new.decode("utf-8")))
        for a, b in zip(one.iter(), other.iter()):
            # A text with a new space at an edge asks Excel to keep it.
            space = a.attrib.pop(SPACE, None), b.attrib.pop(SPACE, None)
            assert space[0] == space[1] or b.tag == MAIN + "t" and space[1] == "preserve" and b.text != b.text.strip()
            assert (a.tag, list(a.attrib), len(a)) == (b.tag, list(b.attrib), len(b))
            assert {key: value for key, value in a.attrib.items() if value != b.attrib[key]}.keys() <= _TEXTS, a.attrib
        # Names of sheets, ranges, tables and styles.
        for tag, keys in (("sheet", ("name",)), ("definedName", ("name",)), ("table", ("name", "displayName")), ("cellStyle", ("name",)),
                          ("pivotTableDefinition", ("name",))):
            for a, b in zip(one.iter(MAIN + tag), other.iter(MAIN + tag)):
                assert [a.get(key) for key in keys] == [b.get(key) for key in keys]
        # Of the format of a number, all but the texts in quotes (0.18.0).
        for a, b in zip(one.iter(MAIN + "numFmt"), other.iter(MAIN + "numFmt")):
            outside = [re.sub(r'\\"|_"|"[^"]*("|$)', "", numbers.get("formatCode")) for numbers in (a, b)]
            assert outside[0] == outside[1]
        for tag in ("table", "named-range", "named-expression", "content-validation"):
            for a, b in zip(one.iter(TABLE_NS + tag), other.iter(TABLE_NS + tag)):
                assert a.get(TABLE_NS + "name") == b.get(TABLE_NS + "name")


@pytest.mark.parametrize("sample", SAMPLES, ids=lambda sample: sample.id)
def test_a_text_gives_the_same_everywhere(sample):
    """In cells, names of columns, items, comments: one text, one result."""
    before, now = both(sample.id)
    given: dict = {}
    for name in before:
        if name.endswith(".xml") and name.startswith(("xl/shared", "xl/tables", "xl/pivotCache", "xl/charts", "xl/worksheets", "content")):
            old, new = (ElementTree.fromstring(parts[name]) for parts in (before, now))
            for a, b in zip(old.iter(), new.iter()):
                pairs = [(a.get(key), b.get(key)) for key in ("name", "v", "val", "totalsRowLabel") if a.get(key)]
                if a.tag in (MAIN + "si", MAIN + "is"):
                    pairs.append((strings(a), strings(b)))
                elif a.tag == TABLE_NS + "table-cell":
                    pairs.append(("\n".join("".join(p.itertext()) for p in a.findall(TEXT + "p")), "\n".join("".join(p.itertext()) for p in b.findall(TEXT + "p"))))
                for x, y in pairs:
                    if a.tag not in (MAIN + "customFilter", MAIN + "table", TABLE_NS + "table"):
                        given.setdefault(excel(x), set()).add(excel(y))
    assert all(len(results) == 1 for results in given.values()), given


# --- what looks for a text finds what it found ----------------------------------------------------------


@pytest.mark.parametrize("name", ("xlsx-formulas", "xlsx-formulas-1995"))
def test_formulas_find_what_they_found(name):
    before, now = both(name)
    part = "xl/worksheets/sheet1.xml"
    old_texts, new_texts = sheet_texts(before, part), sheet_texts(now, part)
    assert len(old_texts) == 7 and old_texts.keys() == new_texts.keys()
    old, new = (ElementTree.fromstring(parts[part]) for parts in (before, now))
    checked = 0
    for tag in ("f", "formula"):
        for a, b in zip(old.iter(MAIN + tag), new.iter(MAIN + tag)):
            if a.text.startswith(("TEXT(B1", "INDIRECT")):
                assert a.text == b.text  # the format of a number, the name of a range
                continue
            for one, other in zip(literals(a.text), literals(b.text)):
                if one in ("Тош*", "Тош", "Чир", "йил"):
                    assert one == other  # it stays, and is in the warning
                elif one == "Жами: ":
                    assert other == "Jami: "  # a part of what the formula gives (0.18.0)
                else:
                    assert hits(one, old_texts) == hits(other, new_texts), (one, other)
                    checked += bool(hits(one, old_texts))
    assert checked >= 15
    for a, b in zip(old.iter(MAIN + "filter"), new.iter(MAIN + "filter")):
        assert hits(a.get("val"), old_texts) == hits(b.get("val"), new_texts) != []
    rules = [(a, b) for a, b in zip(old.iter(MAIN + "cfRule"), new.iter(MAIN + "cfRule")) if a.get("text")]
    for a, b in rules:
        # The rule and its formula have one text.
        assert a.get("text") in literals(a.find(MAIN + "formula").text) and b.get("text") in literals(b.find(MAIN + "formula").text)
    assert len(rules) == 2
    # The values that a list allows are the texts that the cells have.
    lists = [(a, b) for a, b in zip(old.iter(MAIN + "formula1"), new.iter(MAIN + "formula1")) if a.text.startswith('"')]
    for a, b in lists:
        for one, other in zip(literals(a.text)[0].split(","), literals(b.text)[0].split(",")):
            assert hits(one.strip(), old_texts) == hits(other.strip(), new_texts) != []
    assert len(lists) == 1


def test_each_formula():
    if_1995 = after("xlsx-formulas-1995")["xl/worksheets/sheet1.xml"]
    found = re.findall("<f>(.*?)</f>", after("xlsx-formulas")["xl/worksheets/sheet1.xml"])
    assert found == [new for _, new in FORMULAS]
    assert '<f>IF(A1="Toshkent","Ha","Yoʻq")</f>' in if_1995


def test_what_a_formula_does_not_find_is_named():
    assert warned("xlsx-formulas") == [
        {"code": "sheet-name", "part": "xl/workbook.xml", "sheet": "Лист"},
        {"code": "formula-text", "part": "xl/worksheets/sheet1.xml", "sheet": "Лист",
         # The first two are formats of TEXT, which are named since 0.18.0.
         "texts": ["Тошкент", "йил", "Тош*", "Тош", "INDIRECT", "'Лист'!A1", "Қарши", "*Чир*", "Чир"]},
    ]
    many = xlsx(workbook("Varaq"), [sheet("".join(formula(f"A{n}", f'COUNTIF(B:B,"шаҳар {n}*")') for n in range(1, 31)))])
    warning = convert_document(zipped(many)).report["warnings"]
    assert [len(one["texts"]) for one in warning] == [10] and warning[0]["texts"][0] == "шаҳар 1*"


@pytest.mark.parametrize("name", ("xlsx-tables", "xlsx-tables-1995", "xlsx-clash"))
def test_the_columns_of_a_table(name):
    """The name of a column, its header cell and the formulas are one text,
    and no two columns have one name."""
    before, now = both(name)
    texts = sheet_texts(now, "xl/worksheets/sheet1.xml")
    columns = [excel(one.get("name")) for one in ElementTree.fromstring(now["xl/tables/table1.xml"]).iter(MAIN + "tableColumn")]
    assert columns == [texts[f"{letter}1"] for letter in "ABCD"[:len(columns)]]
    assert len({column.lower() for column in columns}) == len(columns)
    old = [excel(one.get("name")) for one in ElementTree.fromstring(before["xl/tables/table1.xml"]).iter(MAIN + "tableColumn")]
    renamed = {a.lower(): b.lower() for a, b in zip(old, columns)}
    asked = 0
    for part in ("xl/worksheets/sheet1.xml", "xl/tables/table1.xml", "xl/workbook.xml"):
        pairs = zip(ElementTree.fromstring(before[part]).iter(), ElementTree.fromstring(now[part]).iter())
        for a, b in ((a.text, b.text) for a, b in pairs if a.text and "[" in a.text and a.tag != MAIN + "t"):
            def named(text):
                return [excel(re.sub("'(.)", r"\1", one)).lower() for one in re.findall(r"(?:Савдо|T|:|\[|,)\[((?:[^\[\]'#]|'.)+)\]", text)]
            assert [renamed.get(one, one) for one in named(a)] == named(b), (a, b)
            asked += len(named(a))
    assert asked >= 3


def test_names_that_would_be_one():
    """Such a text stays everywhere, and is named in the warning."""
    parts = after("xlsx-clash")
    assert re.findall("<t>(.*?)</t>", parts["xl/sharedStrings.xml"]) == ["Сони", "Soni", "Narxi", "Soni şahar"]
    assert re.findall('<s v="(.*?)"', parts["xl/pivotCache/pivotCacheDefinition1.xml"]) == ["сентябрь", "сентябр", "mart"]
    assert '<f>SUM(T[Сони],T[Soni],T[Narxi])+COUNTIF(A:A,"Сони")</f>' in parts["xl/worksheets/sheet1.xml"]
    assert warned("xlsx-clash")[:2] == [
        {"code": "kept-text", "part": "xl/tables/table1.xml", "sheet": "Sotuv", "texts": ["Сони"]},
        {"code": "kept-text", "part": "xl/pivotCache/pivotCacheDefinition1.xml", "texts": ["сентябрь", "сентябр"]},
    ]
    report = converted(BY_ID["xlsx-clash"]).report
    assert (report["words"], report["changed"]) == (9, 5)


def test_a_chain_of_names_ends():
    """Each name that stays may take the name of another."""
    columns = [f"ш{n}" for n in range(40)] + [f"ş{n}" for n in range(0, 40, 2)]
    table = TABLE.format(x=X, n=1, name="T", columns="".join(f'<tableColumn id="{n}" name="{name}"/>' for n, name in enumerate(columns)))
    parts = unpacked(convert_document(zipped(xlsx(workbook("a"), [sheet("")], shared(*columns), ("xl/tables/table1.xml", table)))).data)
    names = [one.get("name") for one in ElementTree.fromstring(parts["xl/tables/table1.xml"]).iter(MAIN + "tableColumn")]
    assert names == [f"{'ш' if n % 2 == 0 else 'ş'}{n}" for n in range(40)] + columns[40:]


def test_a_pivot_table():
    """The fields are the headers of the source, the items its texts."""
    parts = after("xlsx-pivot")
    cache = ElementTree.fromstring(parts["xl/pivotCache/pivotCacheDefinition1.xml"])
    texts = set(sheet_texts(parts, "xl/worksheets/sheet1.xml").values())
    assert [field.get("name") for field in cache.iter(MAIN + "cacheField")] == ["Viloyat", "Soni", "Oy", "Hisob", "[Measures].[Сони]"]
    assert {item.get("v") for field in cache.iter(MAIN + "sharedItems") for item in field.iter(MAIN + "s")} == {"Toşkent", "Qarşi"} <= texts
    assert 'formula="&apos;Soni&apos;*2+\'Oy\'-SUM(&apos;Soni&apos;)+Ставка"' in parts["xl/pivotCache/pivotCacheDefinition1.xml"]
    table = parts["xl/pivotTables/pivotTable1.xml"]
    assert 'name="Жадвал1" dataCaption="Qiymatlar" rowHeaderCaption="Viloyatlar" grandTotalCaption="Jami"' in table
    assert 'name="Soni yiğindisi" fld="1"' in table and 'stringValue1="Toşkent"' in table and 'n="Poytaxt"' in table
    assert 'GETPIVOTDATA("Soni yiğindisi",$A$3,"Viloyat","Toşkent")' in parts["xl/worksheets/sheet1.xml"]
    assert 'name="Кесим_Вилоят" sourceName="Viloyat"' in parts["xl/slicerCaches/slicerCache1.xml"]
    assert warned("xlsx-pivot") == []


def test_a_chart_has_the_texts_of_the_cells():
    parts = after("xlsx-cells")
    texts = sheet_texts(parts, "xl/worksheets/sheet1.xml")
    assert re.findall("<c:v>(.*?)</c:v>", parts["xl/charts/chart1.xml"]) == [texts["A1"], texts["A2"]] == ["Toşkent", "Toşkent şahri"]
    assert re.findall("<c:f>(.*?)</c:f>", parts["xl/charts/chart1.xml"]) == ["Ҳисобот!$A$1", "Ҳисобот!$A$2"]


# --- what is converted ----------------------------------------------------------------------------------------


def test_the_texts_of_a_workbook():
    parts = after("xlsx-cells")
    texts = sheet_texts(parts, "xl/worksheets/sheet1.xml")
    assert texts == {
        "A1": "Toşkent", "A2": "Toşkent şahri", "A3": "  Çirçiq ", "A4": "Birinçi\r\nikkinçi _x0041_ qator", "A5": "Limited Liability Company",
        "A6": "Qarşi", "A7": "1991-yil", "A8": "12,5", "A9": "Içki şahar", "B9": "Içki şahar", "A11": "Toşkent şahri",
    }
    assert '<rPh sb="0" eb="1"><t>Қарши</t></rPh>' in parts["xl/sharedStrings.xml"]
    page = parts["xl/worksheets/sheet1.xml"]
    assert "location=\"'Ҳисобот'!A1\" display=\"Hisobotga ötiş\" tooltip=\"Bosing\"" in page
    assert "&amp;12Yil&amp;Blik hisobot&amp;C&amp;A&amp;RBet &amp;P / &amp;N<" in page and "ilova&amp;K01+000şart&amp;KFF0000noma<" in page
    assert "<author>Ғани Чориев</author>" in parts["xl/comments1.xml"]
    assert re.findall("<t>(.*?)</t>", parts["xl/comments1.xml"]) == ["Izoh: ", "şah", "ar"]
    assert re.findall("<text>(.*?)</text>", parts["xl/threadedComments/threadedComment1.xml"]) == ["Şuni tekşiring", "@Ғани шуни кўринг"]
    assert re.findall("<a:t>(.*?)</a:t>", parts["xl/drawings/drawing1.xml"]) == ["Toşkent", "Çiz", "ma"]
    assert 'descr="Xarita çizmasi"' in parts["xl/drawings/drawing1.xml"]
    assert "<dc:title>Yillik hisobot</dc:title><dc:creator>Ғани</dc:creator>" in parts["docProps/core.xml"]
    assert [warning["code"] for warning in warned("xlsx-cells")] == ["embedded-file", "macro", "sheet-name", "kept-text"]


def test_formulas_are_calculated_again():
    """Excel is asked for it when it opens the workbook, if there are any."""
    assert '<calcPr fullCalcOnLoad="1" calcId="191029"/>' in after("xlsx-cells")["xl/workbook.xml"]
    assert '<calcPr calcId="1" fullCalcOnLoad="1"/>' in after("xlsx-formulas")["xl/workbook.xml"]
    assert "</s:sheets><s:calcPr fullCalcOnLoad=\"1\"/><s:extLst/>" in after("xlsx-strict")["xl/workbook.xml"]
    assert '</definedNames><calcPr fullCalcOnLoad="1"/>' in unpacked(convert_document(zipped(xlsx(
        workbook("a", names='<definedName name="b">1</definedName>', more=""), [sheet(cells(0) + formula("B1", "1", "1"))], shared("шаҳар")))).data)["xl/workbook.xml"].decode()
    assert "fullCalcOnLoad" not in after("xlsx-macro")["xl/workbook.xml"]


def test_a_date_over_two_runs():
    """Its space is kept: Excel drops one at the edge of a text without
    xml:space="preserve", and a formula looks for the text with it."""
    parts = after("xlsx-to-cyrillic")
    assert '<r><t xml:space="preserve">1991 </t></r><r><rPr><b/></rPr><t>йил</t></r>' in parts["xl/sharedStrings.xml"]
    assert [sheet_texts(parts, "xl/worksheets/sheet1.xml")[place] for place in ("A2", "A3")] == ["PDFга", "А_x0042_ шаҳар"]


def test_nothing_to_change():
    result = converted(BY_ID["xlsx-same"])
    assert result.data == zipped(BY_ID["xlsx-same"].parts) and result.report["changed"] == 0
    assert document_format(result.data) == "xlsx"


def test_texts_too_long_for_excel():
    """A header, a list of values and a text in a formula have at most 255
    characters: they stay, and are named."""
    page = after("xlsx-long")["xl/worksheets/sheet1.xml"]
    assert f"&amp;L{LONG}<" in page and f'"{LONG},Ҳа"' in page and f'COUNTIF(A:A,"{LONG}")' in page
    assert "&amp;LKelishuv<" in page and 'promptTitle="Shunchaki ishonchli shartnoma"' in page
    assert [warning["code"] for warning in warned("xlsx-long")] == ["kept-text"]
    cell = "ш" * 20000
    result = convert_document(zipped(xlsx(workbook("a"), [sheet(cells(0, 1))], shared(cell, "шаҳар"))), target="latin_1995")
    assert cell in unpacked(result.data)["xl/sharedStrings.xml"].decode() and result.report["changed"] == 1
    assert result.report["warnings"] == [{"code": "kept-text", "part": "xl/workbook.xml", "texts": [cell[:100]]}]


def test_an_escape_is_never_made():
    """A Cyrillic х between underscores would become the escape of a character."""
    result = convert_document(zipped(xlsx(workbook("a"), [sheet(cells(0, 1))], shared("_х0041_", "_х004_"))))
    assert "<t>_х0041_</t></si><si><t>_x004_</t>" in unpacked(result.data)["xl/sharedStrings.xml"].decode()


def test_an_ods():
    parts = after("ods-cells")
    content = parts["content.xml"]
    root = ElementTree.fromstring(content)
    texts = ["\n".join("".join(p.itertext()) for p in cell.findall(TEXT + "p")) for cell in root.iter(TABLE_NS + "table-cell")]
    assert texts[:6] == ["Toşkent", "Birinçi\nşahar", "Qarşişahribor", "Qarşi", "24 декабрь 2026", "12 минг"] and "Çirçiq" in texts
    for expected in (
        'office:string-value="Qarşi"><text:p>Qarşi</text:p>', 'office:string-value="Ha"><text:p>Ha</text:p>', "<text:p>Izoh matni</text:p>",
        "of:=COUNTIF([$'Ҳисо&quot;бот'.A1:.A9];&quot;Toşkent&quot;)", "of:=IF([.A1]=&quot;Qarşi&quot;;&quot;Ha&quot;;&quot;Yöq&quot;)",
        "&quot;Тош.*&quot;)+LEN(TEXT([.A1];&quot;йил&quot;))", "of:cell-content-is-in-list(&quot;Ha&quot;;&quot;Yöq&quot;)",
        'calcext:value="=&quot;Toşkent&quot;"', 'calcext:value="begins-with(&quot;Тош&quot;)"', 'table:name="пойтахт" table:expression="of:=&quot;Toşkent&quot;"',
        'table:value="Toşkent" table:operator="="><table:filter-set-item table:value="Qarşi"/>', 'table:source-field-name="Qarşi"',
        '<table:data-pilot-member table:name="Toşkent"/>', "<dc:creator>Ғани</dc:creator>", 'table:title="Tanlang"><text:p>Röyxatdan tanlang</text:p>',
    ):
        assert expected in content, expected
    assert "<text:p>Varaq: <text:sheet-name>Ҳисобот</text:sheet-name></text:p>" in parts["styles.xml"]
    assert "<text:p>Şaharlar</text:p>" in parts["Object 1/content.xml"] and "<text:p>Toşkent</text:p>" in parts["Object 1/content.xml"]
    assert warned("ods-cells") == [
        {"code": "embedded-file", "part": "Object 2/content.xml"}, {"code": "sheet-name", "part": "content.xml", "sheet": "Ҳисобот"},
        {"code": "formula-text", "part": "content.xml", "texts": ["Тош.*", "йил", "INDIRECT", "Ҳисобот", "Тош"]},
    ]


def test_the_formulas_of_an_ods_find_what_they_found():
    before, now = both("ods-cells")

    def texts(parts):
        root = ElementTree.fromstring(parts["content.xml"])
        return {str(n): "\n".join("".join(p.itertext()) for p in cell.findall(TEXT + "p")) for n, cell in enumerate(root.iter(TABLE_NS + "table-cell"))}

    old_texts, new_texts = texts(before), texts(now)
    pattern = "(?:formula|condition|value|expression)=\"([^\"]*&quot;[^\"]*)\""
    old, new = (re.findall(pattern, parts["content.xml"].decode("utf-8")) for parts in (before, now))
    checked = 0
    for a, b in zip(old, new):
        for one, other in zip(literals(a.replace("&quot;", '"')), literals(b.replace("&quot;", '"'))):
            if one != other:
                assert hits(one, old_texts) == hits(other, new_texts)
                checked += bool(hits(one, old_texts))
    assert checked >= 7


# --- the workbook of a chart ---------------------------------------------------------------------------------------


def test_the_workbook_of_a_chart():
    """It is converted with the document; another workbook is not."""
    sample = BY_ID["docx-chart-workbook"]
    result = converted(sample)
    parts = unpacked(result.data)
    name = "word/embeddings/Microsoft_Excel_Worksheet.xlsx"
    inner = unpacked(parts[name])
    assert sheet_texts(inner, "xl/worksheets/sheet1.xml") == {"A1": "Toşkent", "A2": "Qarşi"}
    assert re.findall("<c:v>(.*?)</c:v>", parts["word/charts/chart1.xml"].decode()) == ["Toşkent", "Qarşi"]
    assert 'COUNTIF(A:A,"Toşkent")+COUNTIF(A:A,"Тош*")' in inner["xl/worksheets/sheet1.xml"].decode()
    assert parts["word/embeddings/boshqa.xlsx"] == INNER
    assert result.report["parts"] == ["word/document.xml", "word/charts/chart1.xml", name]
    # Its texts are counted in the chart.
    assert (result.report["words"], result.report["changed"]) == (3, 3)
    assert result.report["warnings"] == [
        {"code": "embedded-file", "part": f"{name}/xl/embeddings/ichki.xlsx"},
        {"code": "sheet-name", "part": f"{name}/xl/workbook.xml", "sheet": "Лист1"},
        {"code": "formula-text", "part": f"{name}/xl/worksheets/sheet1.xml", "sheet": "Лист1", "texts": ["Тош*"]},
        {"code": "embedded-file", "part": "word/embeddings/boshqa.xlsx"},
    ]


def test_an_embedded_file_that_cannot_be_converted():
    for name in ("docx-chart-not-a-workbook", "docx-chart-document"):
        result = converted(BY_ID[name])
        assert [warning["code"] for warning in result.report["warnings"]] == ["embedded-file"] * 2
        assert unpacked(result.data)["word/charts/chart1.xml"].decode().count("Toşkent") == 1
        assert (result.report["words"], result.report["changed"]) == (3, 3)


def test_the_limit_is_for_all_of_it():
    """max_unpacked counts the workbook and what is in it."""
    data = zipped(with_chart(INNER))
    outside = sum(len(part) for part in unpacked(data).values())
    inside = sum(len(part) for part in unpacked(INNER).values())
    name = "word/embeddings/Microsoft_Excel_Worksheet.xlsx"
    assert name in convert_document(data, max_unpacked=outside + inside).report["parts"]
    less = convert_document(data, max_unpacked=outside + inside - 1).report
    assert name not in less["parts"] and {"code": "embedded-file", "part": name} in less["warnings"]
    with pytest.raises(DocumentError):
        convert_document(data, max_unpacked=outside - 1)
    # A bomb inside is not unpacked.
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as file:
        for part, text in xlsx(workbook("a"), [sheet(cells(0))], shared("ш" * 5_000_000)):
            file.writestr(part, text)
    result = convert_document(zipped(with_chart(out.getvalue())), max_unpacked=1_000_000)
    assert name not in result.report["parts"] and {"code": "embedded-file", "part": name} in result.report["warnings"]


# --- properties -----------------------------------------------------------------------------------------------------

GOLDEN = [case["text"] for case in json.loads((REPO / "golden" / "inputs.json").read_text(encoding="utf-8"))["cases"]]
PLAIN = [text for text in GOLDEN if text and not re.search("[\x00-\x1f\x7f-\x9f\ufffe\uffff]", text)]


def escaped(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


@pytest.mark.parametrize("source,target", (("auto", "latin_2026"), ("auto", "latin_1995"), ("auto", "cyrillic"), ("latin_1995", "latin_2026")))
def test_the_golden_inputs_in_cells_and_formulas(source, target):
    """Each input is a cell, plain and cut into runs, and the text that a
    formula looks for: all three are convert() of it."""
    rng = random.Random(f"{source} {target}")
    items, rows = [], []
    for n, text in enumerate(PLAIN):
        cut = sorted(rng.sample(range(1, len(text)), min(len(text) - 1, rng.choice((1, 3)))))
        pieces = [text[a:b] for a, b in zip([0] + cut, cut + [len(text)])]
        items += [f'<t xml:space="preserve">{escaped(text)}</t>', "".join(f'<r><t xml:space="preserve">{escaped(one)}</t></r>' for one in pieces)]
        looked = escaped(text.replace('"', '""'))
        rows.append(f'<row><c r="A{n}" t="s"><v>{2 * n}</v></c><c r="B{n}" t="s"><v>{2 * n + 1}</v></c><c r="C{n}"><f>COUNTIF(A:A,"{looked}")</f><v>1</v></c></row>')
    data = zipped(xlsx(workbook("Varaq"), [sheet("".join(rows))], shared(*items)))
    parts = unpacked(convert_document(data, source, target, skip_english=False).data)
    texts = sheet_texts(parts, "xl/worksheets/sheet1.xml")
    formulas = [literals(one.text) for one in ElementTree.fromstring(parts["xl/worksheets/sheet1.xml"]).iter(MAIN + "f")]
    same = 0
    for n, text in enumerate(PLAIN):
        expected = convert(text, source, target)
        assert texts[f"A{n}"] == texts[f"B{n}"] == expected, text
        if "'" not in text and len(expected) <= 255:
            assert formulas[n] == [expected], text
            same += 1
    assert same > 1000


@pytest.mark.parametrize("name", ("quotes", "names", "brackets", "nested", "columns", "calls", "header", "header quotes", "escapes", "list", "quoted list",
                                  "criteria", "filters", "threads", "fields", "ods cells", "ods quotes", "ods references", "clash"))
def test_workbooks_are_linear(name):
    def book(size):
        def many(text):
            return text * (size // len(text))

        page, strings_, more = "", shared("шаҳар"), ""
        one = {
            "quotes": '"', "names": "'", "brackets": "T[", "nested": "T[[а]", "columns": "T[[а],", "calls": "IF(", "criteria": '"<>шаҳар"', "filters": "",
        }
        if name in one:
            page = f"<row><c><f>{escaped(many(one[name] or 'а'))}</f></c></row>"
            if name == "filters":
                more = "<autoFilter>" + many('<filter val="шаҳар"/>') + "</autoFilter>"
        elif name in ("header", "header quotes"):
            more = f"<headerFooter><oddHeader>{escaped(many('&L' if name == 'header' else '&' + chr(34)))}</oddHeader></headerFooter>"
        elif name == "escapes":
            strings_ = shared(many("_x0448_"))
        elif name == "list":
            more = f'<dataValidations><dataValidation type="list"><formula1>"{many("а,")}"</formula1></dataValidation></dataValidations>'
        elif name == "quoted list":
            more = f'<dataValidations><dataValidation type="list"><z:list xmlns:z="http://schemas.microsoft.com/office/spreadsheetml/2011/1/ac">{many(chr(34) + "а,")}</z:list></dataValidation></dataValidations>'
        elif name == "threads":
            threads = f'<ThreadedComments xmlns="http://schemas.microsoft.com/office/spreadsheetml/2018/threadedcomments">{many("<threadedComment><text>ш</text></threadedComment>")}</ThreadedComments>'
            return xlsx(workbook("a"), [sheet("")], "", ("xl/threadedComments/threadedComment1.xml", threads))
        elif name in ("fields", "clash"):
            count = size // 40
            items = "".join(f'<s v="{"шş"[n % 2]}{n // 2}"/>' for n in range(count)) if name == "clash" else ""
            text = many("а'б ") if name == "fields" else "1"
            return xlsx(workbook("a"), [sheet("")], "", ("xl/pivotCache/pivotCacheDefinition1.xml",
                        f'<pivotCacheDefinition {X}><cacheField name="а" formula="{text}"><sharedItems>{items}</sharedItems></cacheField></pivotCacheDefinition>'))
        elif name == "ods cells":
            return ods('<table:table table:name="a"><table:table-row>' + many(ods_cell("шаҳар")) + "</table:table-row></table:table>")
        else:
            text = many("&quot;" if name == "ods quotes" else "['")
            return ods('<table:table table:name="a"><table:table-row>' + ods_cell("1", f'table:formula="of:=&quot;&quot;{text}"') + "</table:table-row></table:table>")
        return xlsx(workbook("a"), [sheet(page, more, f"{X14} {XM}")], strings_, ("xl/tables/table1.xml", TABLE.format(x=X, n=1, name="T", columns='<tableColumn id="1" name="а"/>')))

    linear(lambda n: zipped(book(n)), convert_document, 60_000)


def test_only_a_document_error_gets_out_of_a_workbook():
    """Workbooks with a piece cut out, doubled or put elsewhere: a result or a DocumentError."""
    rng = random.Random("0120")
    sources = [BY_ID[name] for name in ("xlsx-cells", "xlsx-formulas", "xlsx-tables", "xlsx-pivot", "xlsx-clash", "ods-cells")]
    refused = 0
    for turn in range(600):
        parts = dict(sources[turn % len(sources)].parts)
        name = rng.choice([key for key, data in parts.items() if key.endswith((".xml", ".rels")) and isinstance(data, str)])
        text = parts[name]
        a, b = sorted(rng.choices(range(len(text)), k=2))
        b = min(b, a + rng.choice((1, 5, 40)))
        at = rng.randrange(len(text))
        parts[name] = rng.choice((text[:a] + text[b:], text[:b] + text[a:], text[:at] + text[a:b] + text[at:], text[:at] + rng.choice("\"'[]<>&;,()") + text[at:]))
        try:
            convert_document(zipped(parts.items()))
        except DocumentError:
            refused += 1
    assert 100 < refused < 600
