"""Workbooks for the tests of akademtranslit.documents (0.12.0), as those of
``document_samples.py``: written by hand as XML, with invented texts.

``tests/test_workbooks.py`` and ``js/tools/make-fixtures.py`` read them.
"""

from __future__ import annotations

import io
import re
import zipfile

from document_samples import CDR, DECLARATION, MC, MICROSOFT, OASIS, ODF, OOXML, STRICT, A, C, M, R, Sample, body, content_types, p

X = f'xmlns="{OOXML}spreadsheetml/2006/main"'
XDR = f'xmlns:xdr="{OOXML}drawingml/2006/spreadsheetDrawing"'
X14 = f'xmlns:x14="{MICROSOFT}spreadsheetml/2009/9/main"'
X12AC = f'xmlns:x12ac="{MICROSOFT}spreadsheetml/2011/1/ac"'
XM = f'xmlns:xm="{MICROSOFT}excel/2006/main"'
TC = f'xmlns="{MICROSOFT}spreadsheetml/2018/threadedcomments"'
RELATIONS = f"{OOXML}officeDocument/2006/relationships/"

_SHEETS = "application/vnd.openxmlformats-officedocument.spreadsheetml."
_TYPES = (
    ("xl/workbook", _SHEETS + "sheet.main+xml"),
    ("xl/worksheets/", _SHEETS + "worksheet+xml"),
    ("xl/chartsheets/", _SHEETS + "chartsheet+xml"),
    ("xl/sharedStrings", _SHEETS + "sharedStrings+xml"),
    ("xl/styles", _SHEETS + "styles+xml"),
    ("xl/comments", _SHEETS + "comments+xml"),
    ("xl/tables/", _SHEETS + "table+xml"),
    ("xl/pivotTables/", _SHEETS + "pivotTable+xml"),
    ("xl/pivotCache/pivotCacheDefinition", _SHEETS + "pivotCacheDefinition+xml"),
    ("xl/pivotCache/pivotCacheRecords", _SHEETS + "pivotCacheRecords+xml"),
    ("xl/externalLinks/", _SHEETS + "externalLink+xml"),
    ("xl/threadedComments/", "application/vnd.ms-excel.threadedcomments+xml"),
    ("xl/slicerCaches/", "application/vnd.ms-excel.slicerCache+xml"),
    ("xl/slicers/", "application/vnd.ms-excel.slicer+xml"),
    ("xl/macrosheets/", "application/vnd.ms-excel.macrosheet+xml"),
    ("xl/drawings/", "application/vnd.openxmlformats-officedocument.drawing+xml"),
    ("xl/charts/", "application/vnd.openxmlformats-officedocument.drawingml.chart+xml"),
    ("docProps/core", "application/vnd.openxmlformats-package.core-properties+xml"),
)


def types(names, more: str = "") -> str:
    """``[Content_Types].xml`` for the parts ``names`` of a workbook."""
    overrides = "".join(
        f'<Override PartName="/{name}" ContentType="{kind}"/>'
        for name in names for start, kind in _TYPES if name.startswith(start) and name.endswith(".xml")
    )
    return f'{DECLARATION}<Types xmlns="{OOXML}package/2006/content-types"><Default Extension="xml" ContentType="application/xml"/>{overrides}{more}</Types>'


def relations(*rows) -> str:
    """A list of relations: ``(id, kind, target)``."""
    return f'{DECLARATION}<Relationships xmlns="{OOXML}package/2006/relationships">' + "".join(
        f'<Relationship Id="{key}" Type="{RELATIONS}{kind}" Target="{target}"/>' for key, kind, target in rows
    ) + "</Relationships>"


def workbook(*sheets, names: str = "", more: str = '<calcPr calcId="191029"/>') -> str:
    listed = "".join(f'<sheet name="{name}" sheetId="{n}" r:id="rId{n}"/>' for n, name in enumerate(sheets, 1))
    defined = f"<definedNames>{names}</definedNames>" if names else ""
    return f"{DECLARATION}<workbook {X} {R}><bookViews><workbookView/></bookViews><sheets>{listed}</sheets>{defined}{more}</workbook>"


def sheet(rows: str, more: str = "", namespaces: str = "") -> str:
    return f"{DECLARATION}<worksheet {X} {R}{namespaces and ' '}{namespaces}><sheetData>{rows}</sheetData>{more}</worksheet>"


def shared(*items) -> str:
    """The shared strings: a text, or the XML of one that begins with ``<``."""
    return f'{DECLARATION}<sst {X} count="{len(items)}" uniqueCount="{len(items)}">' + "".join(
        f"<si>{item if item.startswith('<') else f'<t>{item}</t>'}</si>" for item in items
    ) + "</sst>"


def cells(*places, column: str = "A", first: int = 1) -> str:
    """A cell in each row, of the shared strings ``places``."""
    return "".join(f'<row r="{n}"><c r="{column}{n}" t="s"><v>{place}</v></c></row>' for n, place in enumerate(places, first))


def formula(place: str, text: str, result: str = "", kind: str = "") -> str:
    """A row with a formula and its saved result."""
    row = place.lstrip("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    return f'<row r="{row}"><c r="{place}"{kind and f" t={chr(34)}{kind}{chr(34)}"}><f>{text}</f><v>{result}</v></c></row>'


def xlsx(main: str, sheets, strings: str = "", *more, relate=()) -> list:
    """The parts of a workbook: its sheets, their texts, and ``more``."""
    parts = [
        ("xl/workbook.xml", main),
        ("xl/_rels/workbook.xml.rels", relations(*(
            (f"rId{n}", "worksheet", f"worksheets/sheet{n}.xml") for n in range(1, len(sheets) + 1)), *relate)),
        *((f"xl/worksheets/sheet{n}.xml", text) for n, text in enumerate(sheets, 1)),
        *([("xl/sharedStrings.xml", strings)] if strings else []),
        *more,
    ]
    return [("[Content_Types].xml", types([name for name, _ in parts])), *parts]


def zipped(parts) -> bytes:
    """The bytes of a ZIP file of ``parts``, the same each time."""
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as file:
        for name, data in parts:
            info = zipfile.ZipInfo(name, (2026, 12, 24, 10, 30, 0))
            info.create_system = 3  # on Windows too
            file.writestr(info, data)
    return out.getvalue()


def ods(content: str, *more, before: str = "") -> list:
    spaces = (
        f'{ODF} xmlns:calcext="urn:org:documentfoundation:names:experimental:calc:xmlns:calcext:1.0" '
        'xmlns:tableooo="http://openoffice.org/2009/table" xmlns:of="urn:oasis:names:tc:opendocument:xmlns:of:1.2"'
    )
    return [
        ("mimetype", "application/vnd.oasis.opendocument.spreadsheet"),
        ("content.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<office:document-content {spaces}>{before}<office:body>'
                        f"<office:spreadsheet>{content}</office:spreadsheet></office:body></office:document-content>"),
        *more,
    ]


def ods_cell(text: str, attributes: str = 'office:value-type="string"') -> str:
    return f"<table:table-cell {attributes}><text:p>{text}</text:p></table:table-cell>"


CELLS = xlsx(
    workbook("Ҳисобот", "Malumot"),
    [
        sheet(
            cells(0, 1, 2, 3, 4, 5, 6, 7)
            + '<row r="9"><c r="A9" t="inlineStr"><is><t>Ички шаҳар</t></is></c><c r="B9" t="inlineStr"><is><r><t>Ич</t></r><r><rPr><b/></rPr><t>ки шаҳар</t></r></is></c></row>'
            + '<row r="10"><c r="A10"><v>12.5</v></c><c r="B10" t="b"><v>1</v></c><c r="C10" t="d"><v>2026-12-24</v></c><c r="D10" t="e"><v>#N/A</v></c></row>'
            + formula("A11", "A1&amp;B1", "Тошкент шаҳри", "str") + formula("A12", "1+1", "2"),
            '<mergeCells count="1"><mergeCell ref="A1:B1"/></mergeCells>'
            "<hyperlinks><hyperlink ref=\"A1\" location=\"'Ҳисобот'!A1\" display=\"Ҳисоботга ўтиш\" tooltip=\"Босинг\"/></hyperlinks>"
            '<headerFooter differentFirst="1"><oddHeader>&amp;L&amp;"Arial,Bold"&amp;12Йил&amp;Bлик ҳисобот&amp;C&amp;A&amp;RБет &amp;P / &amp;N</oddHeader>'
            '<oddFooter>&amp;CШартнома &amp;&amp; илова&amp;K01+000шарт&amp;KFF0000нома</oddFooter><firstHeader>&amp;D</firstHeader></headerFooter>',
        ),
        sheet(cells(0, 1)),
    ],
    shared(
        "Тошкент", "<r><t>Тош</t></r><r><rPr><b/></rPr><t>кент шаҳри</t></r>",
        '<t xml:space="preserve">  Чирчиқ </t>', "Биринчи_x000D_\nиккинчи _x005F_x0041_ қатор", "Limited Liability Company",
        "<t>Қарши</t><rPh sb=\"0\" eb=\"1\"><t>Қарши</t></rPh><phoneticPr fontId=\"1\"/>", "<r><t>1991-</t></r><r><t>yil</t></r>", "12,5",
    ),
    ("xl/worksheets/_rels/sheet1.xml.rels", relations(("rId1", "comments", "../comments1.xml"), ("rId2", "drawing", "../drawings/drawing1.xml"))),
    ("xl/styles.xml", f'<styleSheet {X}><numFmts count="1"><numFmt numFmtId="164" formatCode="0 &quot;дона&quot;"/></numFmts><cellStyles count="1"><cellStyle name="Оддий" xfId="0"/></cellStyles></styleSheet>'),
    ("xl/comments1.xml", f'<comments {X}><authors><author>Ғани Чориев</author></authors><commentList><comment ref="A1" authorId="0"><text><r><t>Изоҳ: </t></r><r><t>шаҳ</t></r><r><t>ар</t></r></text></comment></commentList></comments>'),
    ("xl/threadedComments/threadedComment1.xml", f'<ThreadedComments {TC}><threadedComment ref="A1" id="{{1}}"><text>Шуни текширинг</text></threadedComment>'
     '<threadedComment ref="A2" id="{2}"><text>@Ғани шуни кўринг</text><mentions><mention startIndex="0" length="5"/></mentions></threadedComment></ThreadedComments>'),
    ("xl/drawings/drawing1.xml", f'<xdr:wsDr {XDR} {A}><xdr:sp textlink="Лист1!$A$1"><xdr:nvSpPr><xdr:cNvPr id="2" name="Шакл 1" descr="Харита чизмаси"/></xdr:nvSpPr>'
     '<xdr:txBody><a:p><a:fld id="{3}" type="TxLink"><a:t>Тошкент</a:t></a:fld></a:p><a:p><a:r><a:t>Чиз</a:t></a:r><a:r><a:t>ма</a:t></a:r></a:p></xdr:txBody></xdr:sp></xdr:wsDr>'),
    ("xl/charts/chart1.xml", f'<c:chartSpace {C} {A} {CDR}><c:ser><c:tx><c:strRef><c:f>Ҳисобот!$A$1</c:f><c:strCache><c:ptCount val="1"/><c:pt idx="0"><c:v>Тошкент</c:v></c:pt></c:strCache></c:strRef></c:tx>'
     "<c:cat><c:strRef><c:f>Ҳисобот!$A$2</c:f><c:strCache><c:pt idx=\"0\"><c:v>Тошкент шаҳри</c:v></c:pt></c:strCache></c:strRef></c:cat></c:ser></c:chartSpace>"),
    ("docProps/core.xml", f'<cp:coreProperties xmlns:cp="{OOXML}package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>Йиллик ҳисобот</dc:title><dc:creator>Ғани</dc:creator></cp:coreProperties>'),
    ("docProps/app.xml", "<Properties><TitlesOfParts>Ҳисобот</TitlesOfParts></Properties>"),
    ("xl/externalLinks/externalLink1.xml", f'<externalLink {X}><externalBook><sheetNames><sheetName val="Ташқи"/></sheetNames></externalBook></externalLink>'),
    ("xl/embeddings/oleObject1.bin", "OLE"),
    ("xl/vbaProject.bin", "VBA"),
)

# (formula, the formula converted): each looks for a text of the cells.
FORMULAS = [
    ('COUNTIF(A:A,"Тошкент")', 'COUNTIF(A:A,"Toşkent")'),
    ('COUNTIF(A:A,"тошкент")', 'COUNTIF(A:A,"toşkent")'),
    ('COUNTIF(A:A,"&lt;&gt;Қарши")', 'COUNTIF(A:A,"&lt;&gt;Qarşi")'),
    ('SUMIFS(B:B,A:A,"Чирчиқ",C:C,"Ҳа")', 'SUMIFS(B:B,A:A,"Çirçiq",C:C,"Ha")'),
    ('IF(A1="Тошкент","Ҳа","Йўқ")', 'IF(A1="Toşkent","Ha","Yöq")'),
    ('VLOOKUP("Чирчиқ",A:B,2,FALSE)', 'VLOOKUP("Çirçiq",A:B,2,FALSE)'),
    ('MATCH("Қарши",{"Тошкент","Қарши"},0)', 'MATCH("Qarşi",{"Toşkent","Qarşi"},0)'),
    ('COUNTIF(A:A,"""Наврўз"" МЧЖ")', 'COUNTIF(A:A,"""Navröz"" MÇJ")'),
    ("COUNTIF('Ҳисо\"бот'!A:A,\"Қарши\")", "COUNTIF('Ҳисо\"бот'!A:A,\"Qarşi\")"),
    ('TEXT(B1,"Тошкент")', 'TEXT(B1,"Тошкент")'),
    ('TEXT(IF(A1="Қарши",1,2),"йил")', 'TEXT(IF(A1="Qarşi",1,2),"йил")'),
    # A part of what the formula gives (0.18.0).
    ('"Жами: "&amp;B2', '"Jami: "&amp;B2'),
    # What stays, with the warning.
    ('COUNTIF(A:A,"Тош*")', 'COUNTIF(A:A,"Тош*")'),
    ('LEFT(A1,3)="Тош"', 'LEFT(A1,3)="Тош"'),
    ("INDIRECT(\"'Лист'!A1\")", "INDIRECT(\"'Лист'!A1\")"),
    ('INDIRECT("Қарши")', 'INDIRECT("Қарши")'),
    ('"тугамаган', '"тугамаган'),
]

# (formula, the formula converted, the texts that the warning names): what a
# formula gives (0.18.0). Each is alone in a workbook whose cell B1 is "Кам".
RESULTS = [
    # The formula is a text, or gives one of its arguments.
    ('"Ўртача"', '"Örtaça"', ()),
    ('IF(F6>5000000,"Кўп","Кам")', 'IF(F6>5000000,"Köp","Kam")', ()),
    ('IF(F6>5,"Кўп")', 'IF(F6>5,"Köp")', ()),
    ('_xlfn.IFS(F6>1,"Оз",F6>0,"Ўртача")', '_xlfn.IFS(F6>1,"Oz",F6>0,"Örtaça")', ()),
    ('_xlfn.SWITCH(F6,1,"Бир",2,"Икки","Бошқа")', '_xlfn.SWITCH(F6,1,"Bir",2,"Ikki","Boşqa")', ()),
    ('_xlfn.SWITCH(B2,"Ҳа",1,"Йўқ","Нол")', '_xlfn.SWITCH(B2,"Ҳа",1,"Йўқ","Nol")', ("Ҳа", "Йўқ")),
    ('CHOOSE(F6,"Душанба","Сешанба")', 'CHOOSE(F6,"Duşanba","Seşanba")', ()),
    ('IFERROR(VLOOKUP("Кам",A1:B9,2,0),"Топилмади")', 'IFERROR(VLOOKUP("Kam",A1:B9,2,0),"Topilmadi")', ()),
    ('_xlfn.IFNA(B1,"Йўқ")', '_xlfn.IFNA(B1,"Yöq")', ()),
    ('HYPERLINK("https://example.org/шу","Ҳавола")', 'HYPERLINK("https://example.org/шу","Havola")', ()),
    ('HYPERLINK("#Варақ!A1","Варақ")', 'HYPERLINK("#Варақ!A1","Varaq")', ("#Варақ!A1",)),
    # One in another, and in parentheses.
    ('IF(F6>90,"Аъло",IF(F6>70,"Яхши","Ёмон"))', 'IF(F6>90,"Aʼlo",IF(F6>70,"Yaxşi","Yomon"))', ()),
    ('IFERROR(IF(F6>5,"Кўп","Оз"),"")', 'IFERROR(IF(F6>5,"Köp","Oz"),"")', ()),
    ('IF (F6>5, ("Кўп") , ( ("Оз") ) )', 'IF (F6>5, ("Köp") , ( ("Oz") ) )', ()),
    ('=+IF(F6>5,"Кўп","Оз")', '=+IF(F6>5,"Köp","Oz")', ()),
    ('if(F6>5,"Кўп","Оз")', 'if(F6>5,"Köp","Oz")', ()),
    # Parts of a text that is put together.
    ('"Жами: "&F6&" сўм"', '"Jami: "&F6&" söm"', ()),
    ('("Жами: "&F6)&" сўм"', '("Jami: "&F6)&" söm"', ()),
    ('CONCATENATE("Жами: ",F6," сўм")', 'CONCATENATE("Jami: ",F6," söm")', ()),
    ('_xlfn.TEXTJOIN(" ва ",TRUE,B1:B9)&_xlfn.CONCAT("шаҳар",F6)', '_xlfn.TEXTJOIN(" va ",TRUE,B1:B9)&_xlfn.CONCAT("şahar",F6)', ()),
    ('F6&IF(F6>1," дона","")', 'F6&IF(F6>1," dona","")', ()),
    ('"МЧЖ ""Наврўз"""', '"MÇJ ""Navröz"""', ()),
    ("'Ҳисо\"бот'!A1&\" сўм\"", "'Ҳисо\"бот'!A1&\" söm\"", ()),
    ('Савдо[[#This Row],[Сони]]&" дона"', 'Савдо[[#This Row],[Сони]]&" dona"', ()),
    # What it compares is not what it gives, but may be the text of a cell.
    ('IF(B2="Ҳа","Бор","Йўқ")', 'IF(B2="Ҳа","Bor","Yöq")', ("Ҳа",)),
    ('IF(B1="Кам","Озгина",B1)', 'IF(B1="Kam","Ozgina",B1)', ()),
    ('IF(LEFT(B1,3)="Тош","Ҳаққоний","Шубҳали")', 'IF(LEFT(B1,3)="Тош","Haqqoniy","Şubhali")', ("Тош",)),
    ('IF(F6>1,B2<>"Тош","Йўқ")', 'IF(F6>1,B2<>"Тош","Yöq")', ("Тош",)),
    ('("Тош"&F6)=B2', '("Тош"&F6)=B2', ("Тош",)),
    ('IF(F6>1,"Кўп","Оз")="Оз"', 'IF(F6>1,"Кўп","Оз")="Оз"', ("Кўп", "Оз")),
    # What another function has.
    ('COUNTIF(B1:B9,"Кам")', 'COUNTIF(B1:B9,"Kam")', ()),
    ('COUNTIF(B1:B9,"Тош*")', 'COUNTIF(B1:B9,"Тош*")', ("Тош*",)),
    ('COUNTIF(B1:B9,"*"&"Тош"&"*")', 'COUNTIF(B1:B9,"*"&"Тош"&"*")', ("Тош",)),
    ('COUNTIF(B1:B9,IF(F6>1,"Тош*","Кам"))', 'COUNTIF(B1:B9,IF(F6>1,"Тош*","Kam"))', ("Тош*",)),
    ('IF(F6>1,UPPER("тош"),"Оз")', 'IF(F6>1,UPPER("тош"),"Oz")', ("тош",)),
    ('F6+N("изоҳ")', 'F6+N("изоҳ")', ("изоҳ",)),
    ('МойIF(1,"Тош")&Йиғ("Тош")', 'МойIF(1,"Тош")&Йиғ("Тош")', ("Тош",)),
    # An array of constants: its commas are not between the arguments.
    ('CHOOSE(MATCH(F6,{"бир","уч"},0),"Бир","Икки")', 'CHOOSE(MATCH(F6,{"bir","уч"},0),"Bir","Ikki")', ("уч",)),
    ('IF({1,0},"Кўп","Оз")', 'IF({1,0},"Köp","Oz")', ()),
    ('INDEX({"Душанба";"Сешанба"},F6)', 'INDEX({"Душанба";"Сешанба"},F6)', ("Душанба", "Сешанба")),
    # The format of a number.
    ('TEXT(F6,"0 сўм")', 'TEXT(F6,"0 сўм")', ("0 сўм",)),
    ('TEXT(F6,"[Red]#,##0"" сўм""")&" жами"', 'TEXT(F6,"[Red]#,##0"" сўм""")&" jami"', ('[Red]#,##0" сўм"',)),
    ('TEXT(F6,"0 см")&TEXT(F6,"дд ммм, йил")', 'TEXT(F6,"0 см")&TEXT(F6,"дд ммм, йил")', ("0 см", "дд ммм, йил")),
    ('TEXT(F6,"ДД.ММ.ГГГГ чч:мм")&TEXT(F6,"[$-419]ГГГГММДД")&TEXT(F6,"Основной")', 'TEXT(F6,"ДД.ММ.ГГГГ чч:мм")&TEXT(F6,"[$-419]ГГГГММДД")&TEXT(F6,"Основной")', ()),
    # A text with no end.
    ('IF(F6>5,"Кўп","Оз', 'IF(F6>5,"Köp","Оз', ()),
]

# (format of a number, the format converted): only a text in quotes changes.
FORMATS = [
    ('#,##0" сўм"', '#,##0" söm"'),
    ('0" дона";[Red]-0" дона";"йўқ";@" (матн)"', '0" dona";[Red]-0" dona";"yöq";@" (matn)"'),
    ('_-* #,##0.00\\ [$сўм-843]_-;\\"0" сўм"', '_-* #,##0.00\\ [$сўм-843]_-;\\"0" söm"'),
    ('ДД.ММ.ГГГГ" йил"', 'ДД.ММ.ГГГГ" yil"'),
    ('0\\ \\с\\ў\\м', '0\\ \\с\\ў\\м'),
    ('0 сўм', '0 сўм'),
    ('_"0" сўм"*"', '_"0" söm"*"'),
    ('["а"]0"шт"', '["а"]0"şt"'),
    ('0"тугамаган', '0"тугамаган'),
    ('0"""шаҳар"', '0"""şahar"'),
    ('0' + '"' + "ш" * 130 + '"', '0' + '"' + "ş" * 130 + '"'),
]


def quoted(text: str) -> str:
    """``text`` as the value of an attribute or the text of an element."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def result_book(*formulas, first: str = "Кам", more: str = "") -> list:
    """A workbook with ``first`` in B1 and the formulas from D2 down."""
    return xlsx(workbook("Варақ1"), [sheet(cells(0, column="B") + "".join(formula(f"D{n}", quoted(text), "0") for n, text in enumerate(formulas, 2)), more)], shared(first))


def open_formula(text: str) -> str:
    """A formula of :data:`RESULTS` as ODS writes it: ``;`` between the
    arguments, references in brackets, other names of newer functions."""
    out = []
    for n, piece in enumerate(re.split('("(?:[^"]|"")*"|\'[^\']*\'!A1)', text.lstrip("="))):
        if n % 2 == 0:
            piece = piece.replace(";", "|").replace(",", ";").replace("_xlfn.", "COM.MICROSOFT.")
            piece = re.sub("([A-Z][0-9]):([A-Z][0-9])", r"[.\1:.\2]", piece)
            piece = re.sub(r"(?<![.\w])([A-Z][0-9])\b", r"[.\1]", piece)
        elif piece.startswith("'"):
            piece = f"[{piece[:-3]}.A1]"
        out.append(piece)
    return "of:=" + "".join(out)


def result_ods(*formulas, first: str = "Кам", before: str = "") -> list:
    return ods('<table:table table:name="A"><table:table-row>' + ods_cell(first) + "".join(
        ods_cell("0", f'table:formula="{quoted(text)}" office:value-type="float" office:value="0"') for text in formulas
    ) + "</table:table-row></table:table>", before=before)


#: The formulas of :data:`RESULTS` together, with what looks for a text that only
#: they give: a filter, a rule of a format, another formula; and the formats.
RESULT_BOOK = xlsx(
    workbook("Варақ1", names='<definedName name="энг">"Сешанба"</definedName><definedName name="номи">"Тошкент"</definedName>'),
    [sheet(
        cells(0, column="B") + formula("B2", 'IF(F6&gt;1,"Кўп","Кам")', "Кўп", "str")
        + "".join(formula(f"D{n}", quoted(text), "0") for n, (text, _, _) in enumerate(RESULTS, 3))
        + formula("E99", 'COUNTIF(D:D,"&lt;&gt;яхши")+COUNTIF(D:D,"Жами: ")', "0"),
        '<autoFilter ref="D1:D9"><filterColumn colId="0"><filters><filter val="Ёмон"/><filter val="Жами: 5 сўм"/></filters></filterColumn></autoFilter>'
        '<conditionalFormatting sqref="D1:D9"><cfRule type="cellIs" operator="equal"><formula>"Аъло"</formula></cfRule>'
        '<cfRule type="cellIs" operator="equal"><formula>"Аълочи"</formula></cfRule></conditionalFormatting>',
    )],
    shared("Кам"),
    ("xl/styles.xml", f'<styleSheet {X}><numFmts count="{len(FORMATS)}">' + "".join(
        f'<numFmt numFmtId="{n}" formatCode="{quoted(code)}"/>' for n, (code, _) in enumerate(FORMATS, 164))
     + '</numFmts><dxfs count="1"><dxf><numFmt numFmtId="199" formatCode="0&quot; киши&quot;"/></dxf></dxfs></styleSheet>'),
    ("xl/charts/chart1.xml", f'<c:chartSpace {C} {A}><c:ser><c:dLbls><c:numFmt formatCode="0&quot; сўм&quot;" sourceLinked="0"/></c:dLbls><c:val><c:numRef><c:f>A1</c:f>'
     '<c:numCache><c:formatCode>#,##0" сўм"</c:formatCode><c:pt idx="0"><c:v>12</c:v></c:pt></c:numCache></c:numRef></c:val></c:ser></c:chartSpace>'),
)

#: The formats of ODS, and the formulas of :data:`RESULTS` in its form.
RESULT_ODS = result_ods(
    *(open_formula(text) for text, _, _ in RESULTS),
    before='<office:automatic-styles><number:number-style xmlns:number="urn:oasis:names:tc:opendocument:xmlns:datastyle:1.0" style:name="N1"><number:number number:min-integer-digits="1"/>'
           "<number:text> сўм</number:text></number:number-style><number:currency-style xmlns:number=\"urn:oasis:names:tc:opendocument:xmlns:datastyle:1.0\"><number:number/>"
           '<number:text>&#160;ша<!-- a -->ҳар </number:text><number:currency-symbol number:language="uz">сўм</number:currency-symbol></number:currency-style></office:automatic-styles>',
)

FORMULA_BOOK = xlsx(
    workbook("Лист", "2-varaq", names='<definedName name="Қарши">Лист!$A$1</definedName><definedName name="Рўйхат">"Тошкент"</definedName>'
             '<definedName name="_xlnm.Print_Area" localSheetId="0">Лист!$A$1:$B$9</definedName>',
             more='<calcPr calcId="1" fullCalcOnLoad="0"/>'),
    [
        sheet(
            "".join(formula(f"D{n}", text, "1") for n, (text, _) in enumerate(FORMULAS, 1))
            + cells(0, 1, 2, 3, 4, 5, 0, first=40),
            '<autoFilter ref="A1:B9"><filterColumn colId="0"><filters><filter val="Тошкент"/><filter val="Қарши"/></filters></filterColumn>'
            '<filterColumn colId="1"><customFilters><customFilter val="Чирчиқ"/><customFilter operator="notEqual" val="*Чир*"/></customFilters></filterColumn></autoFilter>'
            '<conditionalFormatting sqref="A1:A9"><cfRule type="cellIs" operator="equal"><formula>"Тошкент"</formula></cfRule>'
            '<cfRule type="containsText" operator="containsText" text="Қарши"><formula>NOT(ISERROR(SEARCH("Қарши",A1)))</formula></cfRule>'
            '<cfRule type="beginsWith" operator="beginsWith" text="Чир"><formula>LEFT(A1,LEN("Чир"))="Чир"</formula></cfRule></conditionalFormatting>'
            '<dataValidations count="3"><dataValidation type="list" sqref="C1" promptTitle="Танланг" prompt="Рўйхатдан танланг" errorTitle="Хато" error="Бундай қиймат йўқ">'
            '<formula1>"Ҳа, Йўқ,Қарши"</formula1></dataValidation>'
            '<dataValidation type="list" sqref="C2"><formula1>$A$1:$A$9</formula1></dataValidation>'
            '<dataValidation type="custom" sqref="C3"><formula1>C3="Қарши"</formula1></dataValidation></dataValidations>'
            '<extLst><ext><x14:conditionalFormattings><x14:conditionalFormatting><x14:cfRule type="containsText" text="Тошкент"><xm:f>NOT(ISERROR(SEARCH("Тошкент",A1)))</xm:f></x14:cfRule></x14:conditionalFormatting></x14:conditionalFormattings>'
            '<x14:dataValidations><x14:dataValidation type="list" prompt="Танланг"><x14:formula1><xm:f>"Ҳа,Йўқ"</xm:f></x14:formula1><xm:sqref>D1</xm:sqref></x14:dataValidation></x14:dataValidations></ext></extLst>',
            f"{X14} {XM}",
        ),
        sheet(
            cells(0),
            '<dataValidations><dataValidation type="list" sqref="C1"><mc:AlternateContent><mc:Choice Requires="x12ac"><x12ac:list>Ҳа,"Йўқ, албатта",""</x12ac:list></mc:Choice>'
            '<mc:Fallback><formula1>"Ҳа,Йўқ, албатта"</formula1></mc:Fallback></mc:AlternateContent></dataValidation></dataValidations>',
            f"{X12AC} {MC}",
        ),
    ],
    shared("Тошкент", "Қарши", "Чирчиқ", '"Наврўз" МЧЖ', "Ҳа", "Йўқ"),
)

TABLE = (
    '<table {x} id="{n}" name="{name}" displayName="{name}" ref="A1:D3" totalsRowCount="1"><autoFilter ref="A1:D2"><filterColumn colId="0"><filters><filter val="Тошкент"/></filters></filterColumn></autoFilter>'
    "<tableColumns>{columns}</tableColumns></table>"
)

TABLES = xlsx(
    workbook("Sotuv", names='<definedName name="jami">SUM(Савдо[Сони])</definedName>'),
    [sheet(
        '<row r="1">' + "".join(f'<c r="{c}1" t="s"><v>{n}</v></c>' for n, c in enumerate("ABCD")) + "</row>"
        '<row r="2"><c r="A2" t="s"><v>4</v></c><c r="B2"><v>3</v></c><c r="C2"><v>5</v></c><c r="D2"><f>Савдо[[#This Row],[Сони]]*Савдо[[#This Row],[Нархи \'[сўм\']]]</f><v>15</v></c></row>'
        '<row r="3"><c r="A3" t="s"><v>5</v></c><c r="B3"><f>SUBTOTAL(109,Савдо[сони])</f><v>3</v></c></row>'
        + formula("F1", "SUM(Савдо[[#Headers],[Сони]:[Якуний_x000a_қиймат]])", "0") + formula("F2", "Савдо[#All]", "0")
        + formula("F3", "SUM([1]Лист1!Сони,[1]!Сони,Бошқа[Сони])", "0") + formula("F4", "Савдо[[ Сони ]]", "0"),
    )],
    shared("Вилоят", "Сони", "Нархи [сўм]", "Якуний\nқиймат", "Тошкент", "Жами"),
    ("xl/tables/table1.xml", TABLE.format(x=X, n=1, name="Савдо", columns=(
        '<tableColumn id="1" name="Вилоят" totalsRowLabel="Жами"/><tableColumn id="2" name="Сони" totalsRowFunction="sum"/><tableColumn id="3" name="Нархи [сўм]"/>'
        "<tableColumn id=\"4\" name=\"Якуний_x000a_қиймат\"><calculatedColumnFormula>Савдо[[#This Row],[Сони]]*Савдо[[#This Row],[Нархи '[сўм']]]</calculatedColumnFormula><totalsRowFormula>COUNTIF(Савдо[Вилоят],\"Тошкент\")</totalsRowFormula></tableColumn>"))),
    ("xl/worksheets/_rels/sheet1.xml.rels", relations(("rId1", "table", "/xl/tables/table1.xml"))),
)

CLASH = xlsx(
    workbook("Sotuv"),
    [sheet(
        '<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c><c r="C1" t="s"><v>2</v></c></row>'
        + formula("F1", 'SUM(T[Сони],T[Soni],T[Нархи])+COUNTIF(A:A,"Сони")', "0") + cells(0, 3, first=5),
    )],
    shared("Сони", "Soni", "Нархи", "Сони шаҳар"),
    ("xl/tables/table1.xml", TABLE.format(x=X, n=1, name="T", columns='<tableColumn id="1" name="Сони"/><tableColumn id="2" name="Soni"/><tableColumn id="3" name="Нархи"/>')),
    ("xl/pivotCache/pivotCacheDefinition1.xml", f'<pivotCacheDefinition {X}><cacheFields><cacheField name="Ой"><sharedItems><s v="сентябрь"/><s v="сентябр"/><s v="март"/></sharedItems></cacheField></cacheFields></pivotCacheDefinition>'),
    ("xl/worksheets/_rels/sheet1.xml.rels", relations(("rId1", "table", "../tables/table1.xml"))),
)

PIVOT = xlsx(
    workbook("Sotuv"),
    [sheet(cells(0, 1, 2) + cells(3, 4, column="B", first=4) + formula("F1", 'GETPIVOTDATA("Сони йиғиндиси",$A$3,"Вилоят","Тошкент")', "7"))],
    shared("Вилоят", "Тошкент", "Қарши", "Сони", "Ой"),
    ("xl/pivotCache/pivotCacheDefinition1.xml", f'<pivotCacheDefinition {X} {R} r:id="rId1"><cacheSource type="worksheet"><worksheetSource ref="A1:C3" sheet="Лист"/></cacheSource><cacheFields count="4">'
     '<cacheField name="Вилоят" numFmtId="0"><sharedItems count="2"><s v="Тошкент"/><s v="Қарши"/></sharedItems></cacheField>'
     '<cacheField name="Сони" numFmtId="0"><sharedItems containsNumber="1"><n v="5"/></sharedItems></cacheField>'
     '<cacheField name="Ой"><fieldGroup><groupItems><s v="&lt;январь"/><s v="Биринчи чорак"/></groupItems></fieldGroup></cacheField>'
     '<cacheField name="Ҳисоб" formula="Сони*2+\'Ой\'-SUM(Сони)+Ставка" databaseField="0"/>'
     '<cacheField name="[Measures].[Сони]"/></cacheFields></pivotCacheDefinition>'),
    ("xl/pivotCache/pivotCacheRecords1.xml", f'<pivotCacheRecords {X} count="2"><r><x v="0"/><n v="3"/><s v="Биринчи чорак"/></r><r><x v="1"/><n v="4"/><s v="Иккинчи чорак"/></r></pivotCacheRecords>'),
    ("xl/pivotTables/pivotTable1.xml", f'<pivotTableDefinition {X} name="Жадвал1" dataCaption="Қийматлар" rowHeaderCaption="Вилоятлар" grandTotalCaption="Жами"><pivotFields><pivotField axis="axisRow" name="Ҳудуд">'
     '<items><item x="0" n="Пойтахт"/><item t="default"/></items></pivotField></pivotFields><dataFields><dataField name="Сони йиғиндиси" fld="1"/></dataFields>'
     '<filters><filter fld="0" type="captionEqual" stringValue1="Тошкент"><autoFilter ref="A1"><filterColumn colId="0"><customFilters><customFilter val="Тошкент"/></customFilters></filterColumn></autoFilter></filter></filters></pivotTableDefinition>'),
    ("xl/slicerCaches/slicerCache1.xml", f'<slicerCacheDefinition xmlns="{MICROSOFT}spreadsheetml/2009/9/main" name="Кесим_Вилоят" sourceName="Вилоят"/>'),
    ("xl/slicers/slicer1.xml", f'<slicers xmlns="{MICROSOFT}spreadsheetml/2009/9/main"><slicer name="Вилоят" cache="Кесим_Вилоят" caption="Вилоят"/></slicers>'),
)

LONG = "ш" * 130
LONGER = xlsx(
    workbook("Varaq", more=""),
    [sheet(
        cells(0) + formula("B1", f'COUNTIF(A:A,"{LONG}")', "1"),
        f'<headerFooter><oddHeader>&amp;L{LONG}</oddHeader><oddFooter>&amp;LКелишув</oddFooter></headerFooter>'
        f'<dataValidations><dataValidation type="list" promptTitle="Шунчаки ишончли шартнома" prompt="Чиқиш" sqref="C1"><formula1>"{LONG},Ҳа"</formula1></dataValidation></dataValidations>',
    )],
    shared(LONG),
)

STRICT_BOOK = [
    ("[Content_Types].xml", types(["xl/workbook.xml", "xl/worksheets/sheet1.xml"])),
    ("xl/workbook.xml", f'<s:workbook xmlns:s="{STRICT}spreadsheetml/main" xmlns:rr="{STRICT}officeDocument/relationships"><s:sheets><s:sheet name="Варақ" rr:id="a"/></s:sheets><s:extLst/></s:workbook>'),
    ("xl/_rels/workbook.xml.rels", relations(("a", "worksheet", "worksheets/sheet1.xml"))),
    ("xl/worksheets/sheet1.xml", f'<s:worksheet xmlns:s="{STRICT}spreadsheetml/main"><s:sheetData><s:row><s:c t="inlineStr"><s:is><s:t>Шаҳар</s:t></s:is></s:c>'
     '<s:c t="str"><s:f>IF(1,"Шаҳар","Қишлоқ")</s:f><s:v>Шаҳар</s:v></s:c></s:row></s:sheetData></s:worksheet>'),
]


def with_chart(workbook_data: bytes, name: str = "word/embeddings/Microsoft_Excel_Worksheet.xlsx") -> list:
    """A DOCX with a chart, whose workbook is ``workbook_data``."""
    chart = (
        f'<c:chartSpace {C} {A} {R}><c:chart><c:ser><c:cat><c:strRef><c:f>Лист1!$A$1:$A$2</c:f><c:strCache><c:pt idx="0"><c:v>Тошкент</c:v></c:pt>'
        '<c:pt idx="1"><c:v>Қарши</c:v></c:pt></c:strCache></c:strRef></c:cat></c:ser></c:chart><c:externalData r:id="rId3"/></c:chartSpace>'
    )
    parts = [
        ("word/document.xml", body(p("Шаҳарлар"))),
        ("word/charts/chart1.xml", chart),
        ("word/charts/_rels/chart1.xml.rels", relations(("rId3", "package", "../" + name[5:]), ("rId4", "package", "../embeddings/yoq.xlsx"))),
        (name, workbook_data),
        ("word/embeddings/boshqa.xlsx", workbook_data),
    ]
    return [("[Content_Types].xml", content_types([part for part, _ in parts])), *parts]


INNER = zipped(xlsx(
    workbook("Лист1"),
    [sheet(cells(0, 1) + formula("B1", 'COUNTIF(A:A,"Тошкент")+COUNTIF(A:A,"Тош*")', "2"))],
    shared("Тошкент", "Қарши"),
    ("xl/embeddings/ichki.xlsx", "PK"),
))

CHART = '<office:document-content {ns}><office:body><office:chart><chart:chart xmlns:chart="urn:oasis:names:tc:opendocument:xmlns:chart:1.0"><chart:title><text:p>Шаҳарлар</text:p></chart:title><table:table table:name="local-table"><table:table-row><table:table-cell office:value-type="string"><text:p>Тошкент</text:p></table:table-cell></table:table-row></table:table></chart:chart></office:chart></office:body></office:document-content>'
MANIFEST = f'<manifest:manifest xmlns:manifest="{OASIS}manifest:1.0"><manifest:file-entry manifest:full-path="Object 1/" manifest:media-type="application/vnd.oasis.opendocument.chart"/><manifest:file-entry manifest:full-path="Object 2/" manifest:media-type="application/vnd.oasis.opendocument.text"/></manifest:manifest>'

ODS_BOOK = ods(
    '<table:content-validations><table:content-validation table:name="v1" table:condition="of:cell-content-is-in-list(&quot;Ҳа&quot;;&quot;Йўқ&quot;)"><table:help-message table:title="Танланг"><text:p>Рўйхатдан танланг</text:p></table:help-message>'
    '<table:error-message table:title="Хато"/></table:content-validation><table:content-validation table:name="v2" table:condition="of:cell-content()=&quot;Тошкент&quot;"/></table:content-validations>'
    '<table:table table:name="Ҳисобот"><table:table-row>'
    + ods_cell("Тош<text:span>кент</text:span>") + ods_cell("Биринчи</text:p><text:p>шаҳар") + ods_cell("Қарши<text:s text:c=\"2\"/>шаҳри<text:tab/>бор")
    + ods_cell("Қарши", 'office:value-type="string" office:string-value="Қарши"')
    + ods_cell("24 декабрь 2026", 'office:value-type="date" office:date-value="2026-12-24"') + ods_cell("12 минг", 'office:value-type="float" office:value="12"')
    + '<table:table-cell table:number-columns-repeated="3"/>'
    + '<table:table-cell office:value-type="string"><office:annotation><dc:creator>Ғани</dc:creator><text:p>Изоҳ матни</text:p></office:annotation><text:p>Чирчиқ</text:p></table:table-cell>'
    + '<table:covered-table-cell/></table:table-row><table:table-row>'
    + ods_cell("2", 'table:formula="of:=COUNTIF([$\'Ҳисо&quot;бот\'.A1:.A9];&quot;Тошкент&quot;)" office:value-type="float" office:value="2"')
    + ods_cell("Ҳа", 'table:formula="of:=IF([.A1]=&quot;Қарши&quot;;&quot;Ҳа&quot;;&quot;Йўқ&quot;)" office:value-type="string" office:string-value="Ҳа"')
    + ods_cell("0", 'table:formula="of:=COUNTIF([.A1:.A9];&quot;Тош.*&quot;)+LEN(TEXT([.A1];&quot;йил&quot;))" office:value-type="float" office:value="0"')
    + ods_cell("0", 'table:formula="of:=INDIRECT(&quot;Ҳисобот&quot;)" office:value-type="float" office:value="0"')
    + "</table:table-row><table:shapes><draw:frame><draw:text-box><text:p>Шакл матни</text:p></draw:text-box><svg:desc>Харита</svg:desc></draw:frame></table:shapes></table:table>"
    '<calcext:conditional-formats><calcext:conditional-format><calcext:condition calcext:value="=&quot;Тошкент&quot;"/><calcext:condition calcext:value="begins-with(&quot;Тош&quot;)"/></calcext:conditional-format></calcext:conditional-formats>'
    '<table:named-expressions><table:named-range table:name="Рўйхат" table:cell-range-address="$Ҳисобот.$A$1"/><table:named-expression table:name="пойтахт" table:expression="of:=&quot;Тошкент&quot;"/></table:named-expressions>'
    '<table:database-ranges><table:database-range><table:filter><table:filter-and><table:filter-condition table:field-number="0" table:value="Тошкент" table:operator="="><table:filter-set-item table:value="Қарши"/></table:filter-condition>'
    '<table:filter-condition table:value="Тош"/></table:filter-and></table:filter></table:database-range></table:database-ranges>'
    '<table:data-pilot-tables><table:data-pilot-table table:name="Жадвал1"><table:data-pilot-field table:source-field-name="Қарши"><table:data-pilot-level><table:data-pilot-members><table:data-pilot-member table:name="Тошкент"/></table:data-pilot-members></table:data-pilot-level></table:data-pilot-field></table:data-pilot-table></table:data-pilot-tables>',
    ("styles.xml", f'<office:document-styles {ODF}><office:styles><style:style style:name="Оддий"><style:map style:condition="cell-content()=&quot;Тошкент&quot;" style:apply-style-name="Оддий"/></style:style></office:styles>'
     "<office:master-styles><style:master-page><style:header><style:region-left><text:p>Варақ: <text:sheet-name>Ҳисобот</text:sheet-name></text:p></style:region-left></style:header></style:master-page></office:master-styles></office:document-styles>"),
    ("Object 1/content.xml", CHART.format(ns=ODF)),
    ("Object 2/content.xml", "<office:document-content/>"),
    ("META-INF/manifest.xml", MANIFEST),
    before='<office:automatic-styles><style:style style:name="ce1"><style:map style:condition="cell-content()=&quot;Қарши&quot;"/></style:style></office:automatic-styles>',
)

SAMPLES = [
    Sample("xlsx-cells", "what a workbook has: cells, comments, shapes, a chart, headers", CELLS),
    Sample("xlsx-cells-1995", "the same to latin_1995", CELLS, target="latin_1995"),
    Sample("xlsx-formulas", "what looks for a text of a cell", FORMULA_BOOK),
    Sample("xlsx-formulas-1995", "the same to latin_1995", FORMULA_BOOK, target="latin_1995"),
    Sample("xlsx-tables", "the columns of a table", TABLES),
    Sample("xlsx-tables-1995", "the same to latin_1995", TABLES, target="latin_1995"),
    Sample("xlsx-clash", "two columns and two items that would have one name", CLASH),
    Sample("xlsx-pivot", "a pivot table and a slicer", PIVOT),
    Sample("xlsx-long", "texts that would be longer than Excel takes", LONGER, target="latin_1995"),
    Sample("xlsx-strict", "the strict namespaces, a prefix, no calcPr", STRICT_BOOK),
    Sample("xlsx-same", "nothing to change", xlsx(workbook("Varaq"), [sheet(cells(0) + formula("B1", 'COUNTIF(A:A,"Tosh*")', "1"))], shared("Suv"))),
    Sample("xlsx-to-cyrillic", "from Latin", xlsx(
        workbook("Varaq"), [sheet(
            cells(0, 1, 2) + formula("B1", 'COUNTIF(A:A,"Toshkent")+COUNTIF(A:A,"PDF")', "2") + formula("B2", 'TEXT(A1,"dd.mm.yyyy")&amp;"yil"', "0"))],
        shared("Toshkent", "PDFga", "_x0041__x005F_x0042_ shahar", "<r><t>1991-</t></r><r><rPr><b/></rPr><t>yil</t></r>",
               '<r><t>1991</t></r><r><t xml:space="preserve">-yil</t></r>')), target="cyrillic"),
    Sample("xlsx-spaces", "a text that gets a space at an edge or at both, with every state of xml:space", xlsx(
        workbook("Varaq"), [sheet(cells(0, 1, 2, 3, 4, 5))], shared(
            "<r><t>1991</t></r><r><t>-yil katta shahar bor edi, 1991-</t></r><r><t>yil</t></r>",
            "<r><t>1991</t></r><r><t>-yil 1992-</t></r><r><t>yil</t></r><r><t>, 1993</t></r><r><t>-yil</t></r>",
            '<r><t>1991</t></r><r><t xml:space="default">-yil 1992-</t></r><r><t>yil</t></r>',
            "<r><t>1991</t></r><r><t  xml:space = '' >-yil</t></r>",
            "<r><t>1991</t></r><r><t><!-- a -->-yil<![CDATA[ 1992-]]></t></r><r><t>yil</t></r>",
            "<r><t>1991</t></r><r><t>&#45;yil shahar<!-- a --> 1992&#x2D;</t></r><r><t>yil</t></r>")), target="cyrillic"),
    Sample("xlsx-equations", "formulas in the shapes of two sheets, counted once; a cell with the text of one (0.18.0)", xlsx(
        workbook("Varaq", "Boshqa"), [sheet(cells(0)), sheet(cells(1))], shared("тезлик", "Сув"),
        *((f"xl/drawings/drawing{n}.xml", f'<xdr:wsDr {XDR} {A} {M}><xdr:sp><xdr:txBody><a:p><a:r><a:t>Бунда </a:t></a:r>'
           f'<a14:m xmlns:a14="{MICROSOFT}drawing/2010/main"><m:oMath><m:r><m:t>v=тезлик</m:t></m:r></m:oMath></a14:m></a:p></xdr:txBody></xdr:sp></xdr:wsDr>')
          for n in (1, 2)))),
    Sample("xlsx-macro", "sheets of Excel 4 macros, and no text", xlsx(
        workbook("Varaq"), [sheet(cells(0))], shared("Шаҳар"), ("xl/macrosheets/sheet1.xml", f"<macrosheet {X}/>"))),
    Sample("docx-chart-workbook", "a chart with its workbook, and another workbook", with_chart(INNER)),
    Sample("docx-chart-not-a-workbook", "the workbook of a chart cannot be read", with_chart(b"PK\x03\x04")),
    Sample("docx-chart-document", "the workbook of a chart is a document", with_chart(zipped([
        ("[Content_Types].xml", content_types(["word/document.xml"])), ("word/document.xml", body(p("Матн")))]))),
    Sample("ods-cells", "an ODF spreadsheet", ODS_BOOK),
    Sample("ods-cells-1995", "the same to latin_1995", ODS_BOOK, target="latin_1995"),
    Sample("xlsx-results", "the texts that formulas give, and those of formats (0.18.0)", RESULT_BOOK),
    Sample("xlsx-results-1995", "the same to latin_1995", RESULT_BOOK, target="latin_1995"),
    Sample("ods-results", "the same in ODS", RESULT_ODS),
    Sample("xlsx-results-latin", "the same from Latin to Cyrillic", result_book(
        'IF(F6>5,"Koʻp","Kam")', '"Jami: "&F6&" soʻm"', 'IF(B1="Kam","Ha","Yoʻq")', 'TEXT(F6,"dd.mm.yyyy hh:mm")', 'TEXT(F6,"yyyymmdd")',
        'TEXT(F6,"[Red]0.00E+00")', 'TEXT(F6,"General")', 'TEXT(F6,"0 soʻm")', 'TEXT(F6,"dd mmmm yyyy yil")', first="Kam"), target="cyrillic"),
    Sample("docx-chart-format", "the format of the numbers of a chart (0.18.0)", [
        ("[Content_Types].xml", content_types(["word/document.xml", "word/charts/chart1.xml"])), ("word/document.xml", body(p("Нархлар"))),
        ("word/charts/chart1.xml", f'<c:chartSpace {C} {A}><c:ser><c:val><c:numRef><c:numCache><c:formatCode>0" сўм"</c:formatCode><c:pt idx="0"><c:v>5</c:v></c:pt></c:numCache></c:numRef></c:val></c:ser>'
         '<c:valAx><c:numFmt formatCode="0&quot; сўм&quot;" sourceLinked="1"/></c:valAx></c:chartSpace>')]),
]
