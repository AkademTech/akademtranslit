"""Workbooks at random, in the forms that programs write them (0.12.0).

The samples of ``workbook_samples.py`` are short, and written for the rules one
at a time. These are made as three programs write a whole workbook: openpyxl
(no XML declaration, ``<definedNames/>`` with nothing in it, a ``calcPr`` that
asks for a calculation already, texts in the cells as references to
characters, targets from the root), LibreOffice (``calcPr`` with four
attributes of its own, ``aca="false"`` in the formulas, ``extLst`` after it) and
Excel (``mc:Ignorable``, ``mc:AlternateContent`` before the sheets, prefixes for
its later namespaces). None of the programs is needed: the XML is written here,
with invented texts.

``tests/test_workbooks.py`` reads them, and ``js/tools/make-fixtures.py`` for
the JavaScript port.
"""

from __future__ import annotations

import random

from document_samples import DECLARATION, MICROSOFT, OOXML, Sample
from workbook_samples import RELATIONS, relations, types

MAIN = f'xmlns="{OOXML}spreadsheetml/2006/main"'
R = f'xmlns:r="{OOXML}officeDocument/2006/relationships"'
CHART = f"{OOXML}drawingml/2006/chart"
DRAWING = f"{OOXML}drawingml/2006/main"
PLACES = f"{OOXML}drawingml/2006/spreadsheetDrawing"

PROGRAMS = ("openpyxl", "LibreOffice", "Excel")

WORDS = (
    "Тошкент Самарқанд Бухоро Хива Чирчиқ Қарши Фарғона Гулистон шаҳар туман мева сабзавот ёғ нон "
    "Ўзбекистон ишчи хўжалик ташкилот шартнома ҳисобот".split()
)

#: ``calcPr`` as each program writes it, and what another may leave behind.
CALCULATIONS = {
    "openpyxl": ('<calcPr calcId="124519" fullCalcOnLoad="1"/>',) * 4 + (
        "", '<calcPr calcId="124519"/>', '<calcPr calcId="124519" fullCalcOnLoad="0"/>', '<calcPr calcId="191029" fullCalcOnLoad="1"/>'),
    "LibreOffice": ('<calcPr iterateCount="100" refMode="A1" iterate="false" iterateDelta="0.0001"/>',) * 3 + (
        '<calcPr iterateCount="100" refMode="A1" iterate="false" iterateDelta="0.0001" fullCalcOnLoad="true"/>',),
    "Excel": ('<calcPr calcId="191029"/>', '<calcPr calcId="191029" fullCalcOnLoad="1"/>', '<calcPr calcId="0"/>', "",
              '<calcPr calcId="162913" calcMode="manual" fullCalcOnLoad="false"></calcPr>'),
}

_BEFORE = {
    "openpyxl": "<workbookPr/><workbookProtection/>",
    "LibreOffice": '<fileVersion appName="Calc"/><workbookPr backupFile="false" showObjects="all" date1904="false"/><workbookProtection/>',
    "Excel": (
        '<fileVersion appName="xl" lastEdited="7" lowestEdited="7" rupBuild="28129"/><workbookPr defaultThemeVersion="166925"/>'
        '<mc:AlternateContent xmlns:mc="' + OOXML + 'markup-compatibility/2006"><mc:Choice Requires="x15"><x15ac:absPath '
        'url="C:\\Ҳужжатлар\\" xmlns:x15ac="' + MICROSOFT + 'spreadsheetml/2010/11/ac"/></mc:Choice></mc:AlternateContent>'
        '<xr:revisionPtr revIDLastSave="0" documentId="13_ncr:1_{0}" xr6:coauthVersionLast="47"/>'
    ),
}
_AFTER = {
    "openpyxl": "",
    "LibreOffice": f'<extLst><ext xmlns:loext="http://schemas.libreoffice.org/" uri="{{7626C862-2A13-11E5-B345-FEFF819CDC9F}}">'
                   '<loext:extCalcPr stringRefSyntax="CalcA1"/></ext></extLst>',
    "Excel": f'<extLst><ext uri="{{140A7094-0E35-4892-8432-C4D2E57EDEB5}}" xmlns:x15="{MICROSOFT}spreadsheetml/2010/11/main">'
             '<x15:workbookPr chartTrackingRefBase="1"/></ext></extLst>',
}
_SPACES = {
    "openpyxl": "",
    "LibreOffice": f" {R}",
    "Excel": f' {R} xmlns:mc="{OOXML}markup-compatibility/2006" mc:Ignorable="x15 xr xr6" xmlns:x15="{MICROSOFT}spreadsheetml/2010/11/main" '
             f'xmlns:xr="{MICROSOFT}spreadsheetml/2014/revision" xmlns:xr6="{MICROSOFT}spreadsheetml/2016/revision6"',
}


class _Book:
    def __init__(self, program: str, rng: random.Random):
        self.program = program
        self.rng = rng
        self.strings: list = []  # the shared ones, as the XML of x:si
        self.inline = program == "openpyxl" and rng.random() < 0.5
        self.parts: list = []
        self.tables = 0

    def some(self, often: float) -> bool:
        return self.rng.random() < often

    def written(self, text: str) -> str:
        """openpyxl may write each letter as a reference to a character."""
        text = text.replace("&", "&amp;").replace("<", "&lt;")
        return "".join(ch if ord(ch) < 128 else f"&#{ord(ch)};" for ch in text) if self.inline else text

    def cell(self, place: str, text: str, rich: str = "") -> str:
        style = ' s="0"' if self.program == "LibreOffice" else ""
        if self.inline:
            return f'<c r="{place}"{style} t="inlineStr"><is>{rich or f"<t>{self.written(text)}</t>"}</is></c>'
        space = ' xml:space="preserve"' if self.program == "LibreOffice" else ""
        item = rich or f"<t{space}>{self.written(text)}</t>"
        if item not in self.strings:
            self.strings.append(item)
        return f'<c r="{place}"{style} t="s"><v>{self.strings.index(item)}</v></c>'

    def number(self, place: str, value: int) -> str:
        return f'<c r="{place}"{" t=" + chr(34) + "n" + chr(34) if self.program != "Excel" else ""}><v>{value}</v></c>'

    def formula(self, place: str, text: str) -> str:
        text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        if self.program == "openpyxl":
            return f'<c r="{place}"><f>{self.written(text) if self.inline else text}</f><v>{"" if self.inline else "0"}</v></c>'
        if self.program == "LibreOffice":
            return f'<c r="{place}" s="0" t="n"><f aca="false">{text}</f><v>0</v></c>'
        return f'<c r="{place}"><f>{text}</f><v>0</v></c>'

    def head(self) -> str:
        return "" if self.program == "openpyxl" else DECLARATION.replace("\r\n", "\n") if self.program == "LibreOffice" else DECLARATION

    def add(self, name: str, text: str) -> None:
        self.parts.append((name, self.head() + text))

    def target(self, name: str, up: int = 1) -> str:
        """A target from the root, as openpyxl writes it, or from the part."""
        return "/" + name if self.program == "openpyxl" else "../" * up + name.split("/", 1)[1]

    def sheet(self, n: int, name: str) -> str:
        rng, words = self.rng, WORDS
        a, b = rng.choice(words), rng.choice(words)
        quoted = f"'{name}'"
        columns = rng.sample(words, 4)
        rows = [columns] + [[rng.choice(words), rng.choice(words), rng.randint(1, 50), 1000 * rng.randint(1, 9)] for _ in range(rng.randint(3, 6))]
        last = len(rows)
        lines = []
        for r, row in enumerate(rows, 1):
            line = "".join(
                self.cell(f"{column}{r}", value) if isinstance(value, str) else self.number(f"{column}{r}", value)
                for column, value in zip("ABCD", row)
            )
            if r == 1 and self.some(0.6):
                line += self.cell("H1", "", "<r><t>Таш</t></r><r><rPr><b/></rPr><t>килот</t></r><r><t xml:space=\"preserve\"> рўйхати</t></r>")
            lines.append(line)
        asked = rng.sample((
            f'COUNTIF(A2:A{last},"{a}")', f'SUMIF(A2:A{last},"<>{a}",C2:C{last})', f'IFERROR(VLOOKUP("{a}",A2:D{last},4,FALSE),0)',
            f'COUNTIFS({quoted}!A2:A{last},"{a}",{quoted}!B2:B{last},"{b}")', f'SUMPRODUCT(({quoted}!A2:A{last}="{a}")*C2:C{last})',
            f'IF(A2="{a}","ha","{b}")', "LEN(A2)-LEN(A2)", "IF(EXACT(A2,A3),1,0)",
        ), 4) if self.some(0.9) else []
        lines += [self.formula(f"F{last + k}", text) for k, text in enumerate(asked, 1)]
        data = "".join(f'<row r="{r}">{line}</row>' for r, line in enumerate(lines, 1))

        more, related, after = "", [], ""
        if self.some(0.4):
            values = "".join(f'<filter val="{word}"/>' for word in rng.sample(words, 2))
            more += f'<autoFilter ref="A1:D{last}"><filterColumn colId="0"><filters>{values}</filters></filterColumn>'
            if self.some(0.5):
                more += f'<filterColumn colId="1"><customFilters><customFilter operator="notEqual" val="{b}"/></customFilters></filterColumn>'
            more += "</autoFilter>"
        elif self.some(0.6):
            self.tables += 1
            titles = "".join(f'<tableColumn id="{k}" name="{title}"/>' for k, title in enumerate(columns, 1))
            table = f"xl/tables/table{self.tables}.xml"
            self.add(table, f'<table {MAIN} id="{self.tables}" name="T{self.tables}" displayName="T{self.tables}" ref="A1:D{last}">'
                            f'<autoFilter ref="A1:D{last}"/><tableColumns count="4">{titles}</tableColumns></table>')
            related.append(("rId1", "table", self.target(table)))
            after = '<tableParts count="1"><tablePart r:id="rId1"/></tableParts>'
        if self.some(0.4):
            more += '<mergeCells count="1"><mergeCell ref="J1:K1"/></mergeCells>'
        if self.some(0.6):
            more += f'<conditionalFormatting sqref="A2:A{last}"><cfRule type="cellIs" priority="1" operator="equal"><formula>"{a}"</formula></cfRule></conditionalFormatting>'
        if self.some(0.4):
            more += (f'<conditionalFormatting sqref="B2:B{last}"><cfRule type="containsText" priority="2" operator="containsText" text="{b}">'
                     f'<formula>NOT(ISERROR(SEARCH("{b}",B2)))</formula></cfRule></conditionalFormatting>')
        if self.some(0.6):
            more += ('<dataValidations count="1"><dataValidation type="list" showErrorMessage="1" errorTitle="Хато" error="Хато қиймат" promptTitle="Шаҳар" '
                     f'prompt="Танланг" sqref="G2"><formula1>"{",".join(rng.sample(words, 3))}"</formula1></dataValidation></dataValidations>')
        if self.some(0.5):
            more += f'<hyperlinks><hyperlink ref="A2" location="{quoted}!A1" tooltip="Шаҳарга ўтиш" display="ҳавола"/></hyperlinks>'
        if self.some(0.5):
            more += "<headerFooter><oddFooter>&amp;CҚишлоқ &amp;P</oddFooter></headerFooter>"
        if self.some(0.4):
            drawing, chart = f"xl/drawings/drawing{n}.xml", f"xl/charts/chart{n}.xml"
            self.add(drawing, f'<xdr:wsDr xmlns:xdr="{PLACES}"><xdr:oneCellAnchor><xdr:graphicFrame><xdr:nvGraphicFramePr><xdr:cNvPr id="1" '
                              f'name="Chart 1" descr="Шаҳарлар"/></xdr:nvGraphicFramePr><a:graphic xmlns:a="{DRAWING}"><a:graphicData uri="{CHART}">'
                              f'<c:chart xmlns:c="{CHART}" {R} r:id="rId1"/></a:graphicData></a:graphic></xdr:graphicFrame></xdr:oneCellAnchor></xdr:wsDr>')
            self.add(f"xl/drawings/_rels/drawing{n}.xml.rels", relations(("rId1", "chart", self.target(chart))))
            self.add(chart, f'<chartSpace xmlns="{CHART}"><chart><title><tx><rich><a:p xmlns:a="{DRAWING}"><a:r><a:t>{a}</a:t></a:r></a:p></rich></tx></title>'
                            f"<plotArea><barChart><ser><cat><strRef><f>{quoted}!$A$2:$A$3</f><strCache><ptCount val=\"1\"/><pt idx=\"0\"><v>{b}</v></pt></strCache>"
                            "</strRef></cat></ser></barChart></plotArea></chart></chartSpace>")
            related.append(("rId2", "drawing", self.target(drawing)))
            more += '<drawing r:id="rId2"/>'
        if self.some(0.5):
            comments = f"xl/comments{n}.xml"
            self.add(comments, f"<comments {MAIN}><authors><author>Али</author></authors><commentList><comment ref=\"A2\" authorId=\"0\"><text>"
                               f"<t>Изоҳ: {a}</t></text></comment></commentList></comments>")
            related.append(("rId3", "comments", self.target(comments)))
        if related:
            self.add(f"xl/worksheets/_rels/sheet{n}.xml.rels", relations(*related))
        view = '<sheetViews><sheetView workbookViewId="0"/></sheetViews><sheetFormatPr defaultRowHeight="15"/>'
        return f"<worksheet {MAIN} {R}>{view}<sheetData>{data}</sheetData>{more}{after}</worksheet>"

    def made(self) -> list:
        rng, program = self.rng, self.program
        names = [rng.choice((f"Лист{k}", f"Sheet{k}", f"Ҳисоб {k}")) for k in range(1, rng.randint(1, 3) + 1)]
        sheets = [(f"xl/worksheets/sheet{n}.xml", self.sheet(n, name)) for n, name in enumerate(names, 1)]
        if self.some(0.5):
            defined = f"<definedName name=\"Шаҳарлар\">'{names[0]}'!$A$2:$A$4</definedName>"
            if program == "LibreOffice":
                defined = defined.replace(" name", ' function="false" hidden="false" name').replace('">', '" vbProcedure="false">', 1)
            defined = f"<definedNames>{defined}</definedNames>"
        else:
            defined = {"openpyxl": "<definedNames/>", "LibreOffice": rng.choice(("", "<definedNames></definedNames>")), "Excel": ""}[program]
        listed = "".join(
            f'<sheet {R + " " if program == "openpyxl" else ""}name="{name}" sheetId="{n}" state="visible" r:id="rId{n}"/>'
            for n, name in enumerate(names, 1)
        )
        main = (f'<workbook {MAIN}{_SPACES[program]}>{_BEFORE[program]}<bookViews><workbookView firstSheet="0" activeTab="0"/></bookViews>'
                f"<sheets>{listed}</sheets>{defined}{rng.choice(CALCULATIONS[program])}{_AFTER[program]}</workbook>")
        parts = [("xl/workbook.xml", self.head() + main), *((name, self.head() + text) for name, text in sheets), *self.parts]
        related = [(f"rId{n}", "worksheet", name if program != "openpyxl" else "/" + name) for n, (name, _) in enumerate(sheets, 1)]
        related = [(key, kind, target if target.startswith("/") else target.split("/", 1)[1]) for key, kind, target in related]
        if self.strings:
            count = f'count="{len(self.strings)}" uniqueCount="{len(self.strings)}"'
            parts.append(("xl/sharedStrings.xml", f"{self.head()}<sst {MAIN} {count}>" + "".join(f"<si>{item}</si>" for item in self.strings) + "</sst>"))
            related.append((f"rId{len(related) + 1}", "sharedStrings", "/xl/sharedStrings.xml" if program == "openpyxl" else "sharedStrings.xml"))
        parts.insert(1, ("xl/_rels/workbook.xml.rels", relations(*related)))
        if self.some(0.5):
            parts.append(("docProps/core.xml", f'{self.head()}<cp:coreProperties xmlns:cp="{OOXML}package/2006/metadata/core-properties" '
                                               'xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>Ҳисобот</dc:title>'
                                               "<cp:keywords>шаҳар, туман</cp:keywords></cp:coreProperties>"))
        top = f"{DECLARATION}<Relationships xmlns=\"{OOXML}package/2006/relationships\">" \
              f'<Relationship Id="rId1" Type="{RELATIONS}officeDocument" Target="xl/workbook.xml"/></Relationships>'
        listing = ("[Content_Types].xml", types([name for name, _ in parts]))
        # openpyxl writes the list of the types last, the others first.
        return [("_rels/.rels", top), *parts, listing] if program == "openpyxl" else [listing, ("_rels/.rels", top), *parts]


def book(seed: int) -> list:
    """The parts of a workbook, the same for a seed: one program after another."""
    return _Book(PROGRAMS[seed % len(PROGRAMS)], random.Random(f"program {seed}")).made()


#: Some of them for the JavaScript port, to each alphabet.
SAMPLES = [
    Sample(f"xlsx-{PROGRAMS[seed % 3].lower()}-{seed}", f"a workbook at random, as {PROGRAMS[seed % 3]} writes one", book(seed),
           target=("latin_2026", "latin_1995")[seed // 3 % 2])
    for seed in range(18)
]
