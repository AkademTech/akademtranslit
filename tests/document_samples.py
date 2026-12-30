"""Documents for the tests of akademtranslit.documents (0.11.0).

Written by hand as XML, with invented texts; no document of anyone is here.
``tests/test_documents.py`` makes a file of each with :mod:`zipfile`, and
``js/tools/make-fixtures.py`` writes them, with what Python makes of them, to
``js/test/fixtures/documents-<version>.json`` for the JavaScript port.

:data:`SAMPLES` has a :class:`Sample` for each: its parts, in order, as text
(or as bytes, for a part that is not UTF-8), and the arguments.
"""

from __future__ import annotations

OOXML = "http://schemas.openxmlformats.org/"
STRICT = "http://purl.oclc.org/ooxml/"
MICROSOFT = "http://schemas.microsoft.com/office/"
OASIS = "urn:oasis:names:tc:opendocument:xmlns:"

W = f'xmlns:w="{OOXML}wordprocessingml/2006/main"'
A = f'xmlns:a="{OOXML}drawingml/2006/main"'
P = f'xmlns:p="{OOXML}presentationml/2006/main"'
WP = f'xmlns:wp="{OOXML}drawingml/2006/wordprocessingDrawing"'
PIC = f'xmlns:pic="{OOXML}drawingml/2006/picture"'
C = f'xmlns:c="{OOXML}drawingml/2006/chart"'
CDR = f'xmlns:cdr="{OOXML}drawingml/2006/chartDrawing"'
M = f'xmlns:m="{OOXML}officeDocument/2006/math"'
R = f'xmlns:r="{OOXML}officeDocument/2006/relationships"'
MC = f'xmlns:mc="{OOXML}markup-compatibility/2006"'
WPS = f'xmlns:wps="{MICROSOFT}word/2010/wordprocessingShape"'
V = 'xmlns:v="urn:schemas-microsoft-com:vml"'
ODF = " ".join(
    f'xmlns:{prefix}="{OASIS}{name}:1.0"'
    for prefix, name in (
        ("office", "office"), ("text", "text"), ("draw", "drawing"), ("table", "table"), ("style", "style"),
        ("svg", "svg-compatible"), ("fo", "xsl-fo-compatible"), ("meta", "meta"), ("presentation", "presentation"),
    )
) + ' xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:math="http://www.w3.org/1998/Math/MathML"'

DECLARATION = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'

_OFFICE = "application/vnd.openxmlformats-officedocument."
_TYPES = (
    ("word/document", _OFFICE + "wordprocessingml.document.main+xml"),
    ("word/header", _OFFICE + "wordprocessingml.header+xml"),
    ("word/footer", _OFFICE + "wordprocessingml.footer+xml"),
    ("word/footnotes", _OFFICE + "wordprocessingml.footnotes+xml"),
    ("word/endnotes", _OFFICE + "wordprocessingml.endnotes+xml"),
    ("word/comments", _OFFICE + "wordprocessingml.comments+xml"),
    ("word/glossary/document", _OFFICE + "wordprocessingml.document.glossary+xml"),
    ("word/styles", _OFFICE + "wordprocessingml.styles+xml"),
    ("word/settings", _OFFICE + "wordprocessingml.settings+xml"),
    ("word/numbering", _OFFICE + "wordprocessingml.numbering+xml"),
    ("ppt/presentation", _OFFICE + "presentationml.presentation.main+xml"),
    ("ppt/slides/", _OFFICE + "presentationml.slide+xml"),
    ("ppt/slideLayouts/", _OFFICE + "presentationml.slideLayout+xml"),
    ("ppt/slideMasters/", _OFFICE + "presentationml.slideMaster+xml"),
    ("ppt/notesSlides/", _OFFICE + "presentationml.notesSlide+xml"),
    ("ppt/comments/modern", "application/vnd.ms-powerpoint.comments+xml"),
    ("ppt/comments/", _OFFICE + "presentationml.comments+xml"),
    ("word/charts/chartex", "application/vnd.ms-office.chartex+xml"),
    ("word/charts/", _OFFICE + "drawingml.chart+xml"),
    ("ppt/charts/", _OFFICE + "drawingml.chart+xml"),
    ("word/drawings/", _OFFICE + "drawingml.chartshapes+xml"),
    ("word/diagrams/data", _OFFICE + "drawingml.diagramData+xml"),
    ("word/diagrams/drawing", "application/vnd.ms-office.drawingml.diagramDrawing+xml"),
    ("docProps/core", "application/vnd.openxmlformats-package.core-properties+xml"),
)


def content_types(names) -> str:
    """``[Content_Types].xml`` for the parts ``names``."""
    overrides = []
    for name in names:
        kind = next((kind for start, kind in _TYPES if name.startswith(start) and name.endswith(".xml")), None)
        if kind is not None:
            overrides.append(f'<Override PartName="/{name}" ContentType="{kind}"/>')
    return (
        f'{DECLARATION}<Types xmlns="{OOXML}package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/>'
        f'{"".join(overrides)}</Types>'
    )


def ooxml(*parts) -> list:
    """The parts of a DOCX or PPTX: ``[Content_Types].xml`` first, then ``parts``."""
    return [("[Content_Types].xml", content_types([name for name, _ in parts])), *parts]


def body(content: str, namespaces: str = "") -> str:
    return f"{DECLARATION}<w:document {W}{namespaces and ' '}{namespaces}><w:body>{content}</w:body></w:document>"


def docx(content: str, *more, namespaces: str = "") -> list:
    return ooxml(("word/document.xml", body(content, namespaces)), *more)


def runs(*texts, space: bool = True) -> str:
    """A run for each text, every other one bold."""
    keep = ' xml:space="preserve"' if space else ""
    return "".join(
        f"<w:r>{'<w:rPr><w:b/></w:rPr>' if n % 2 else ''}<w:t{keep}>{text}</w:t></w:r>" for n, text in enumerate(texts)
    )


def p(*texts, space: bool = True) -> str:
    return f"<w:p>{runs(*texts, space=space)}</w:p>"


def ap(*texts) -> str:
    """A paragraph of DrawingML."""
    return "<a:p>" + "".join(f'<a:r><a:rPr lang="uz-Cyrl-UZ" b="{n % 2}"/><a:t>{t}</a:t></a:r>' for n, t in enumerate(texts)) + "</a:p>"


def odf(kind: str, content: str, *more, styles: str = "") -> list:
    """The parts of an ODF document of ``kind``, ``text`` or ``presentation``."""
    return [
        ("mimetype", f"application/vnd.oasis.opendocument.{kind}"),
        (
            "content.xml",
            f'<?xml version="1.0" encoding="UTF-8"?>\n<office:document-content {ODF}>{styles}<office:body>'
            f"<office:{kind}>{content}</office:{kind}></office:body></office:document-content>",
        ),
        *more,
    ]


class Sample:
    """``id``, ``about``, ``parts`` and the arguments ``source``, ``target`` and ``options``."""

    def __init__(self, id, about, parts, source="auto", target="latin_2026", **options):
        self.id, self.about, self.parts = id, about, parts
        self.source, self.target, self.options = source, target, options


def field(kind: str) -> str:
    return f'<w:r><w:fldChar w:fldCharType="{kind}"/></w:r>'


def instruction(text: str) -> str:
    return f'<w:r><w:instrText xml:space="preserve">{text}</w:instrText></w:r>'


def alternate(*versions) -> str:
    """The same content in two versions or more, the last one for any program."""
    *choices, fallback = versions
    return (
        "<mc:AlternateContent>" + "".join(f'<mc:Choice Requires="wps">{choice}</mc:Choice>' for choice in choices)
        + f"<mc:Fallback>{fallback}</mc:Fallback></mc:AlternateContent>"
    )


CYRILLIC_RUNS = (
    p("Ўзбек", "истон Республикаси ва ", "Қ", "орақалпоғистон")
    + p("и", "сҳ", "оқ; ка", "ц", "ия; ма", "съ", "ул; ша", "ҳ", "ар; ", "ш", "ол")
    + p("Ш", "АҲ", "АР, Ч", "Ў", "Л, Ё", "Ш", "; объ", "ект; ", "е", "р, по", "езд; альб", "ом; ", "сен", "тяб", "рь")
    + p("Қ", "и", "ш", "л", "о", "қ", " ", "ҳ", "а", "ё", "т", "и")
    + p("1991 ", "йил ", "1 ", "сентябрь", "; ", "2026", " йилнинг 25", " март", "и")
)
LATIN_RUNS = (
    p("O", "ʻzbekiston; s", "hahar; ", "c", "hiroyli; g", "ʻ", "alaba; O", "'", "ZBEK; S", "HAHAR")
    + p("konstitut", "siya; konstituts", "iya; ob", "yekt; oby", "ekt; kompyu", "ter; ak", "siya; aks", "iya; avtomob", "il")
    + p("y", "angi, Y", "OSH, yo", "ʻl; ye", "r; Ma", "ʼ", "no, ", "'bog", "'", " dedi")
    + p("Botsv", "ana va Bots", "vanada; XX", "Ida; Micro", "soft va ", "pH")
)
PICTURE = (
    '<w:r><w:drawing><wp:inline><wp:docPr id="1" name="Расм 1" descr="Тоғ &amp; дарё манзараси" title="Манзара"/>'
    f'<a:graphic {A}><a:graphicData uri="{OOXML}drawingml/2006/picture"><pic:pic {PIC}><pic:nvPicPr>'
    "<pic:cNvPr id=\"2\" name=\"rasm.png\" descr='Қишлоқ «йўли»'/></pic:nvPicPr></pic:pic></a:graphicData></a:graphic>"
    "</wp:inline></w:drawing></w:r>"
)
TEXT_BOX = (
    "<w:r><mc:AlternateContent><mc:Choice Requires=\"wps\"><w:drawing><wp:anchor><wp:docPr id=\"3\" name=\"Матн\"/>"
    f"<wps:wsp><wps:cNvPr id=\"4\" name=\"Quti\" descr=\"Матн қутиси\"/><wps:txbx><w:txbxContent>{p('Қути', 'даги матн')}"
    "</w:txbxContent></wps:txbx></wps:wsp></wp:anchor></w:drawing></mc:Choice><mc:Fallback><w:pict><v:shape>"
    f"<v:textbox><w:txbxContent>{p('Қути', 'даги матн')}</w:txbxContent></v:textbox></v:shape></w:pict></mc:Fallback>"
    "</mc:AlternateContent></w:r>"
)

CHART = (
    f'{DECLARATION}<c:chartSpace {C} {A}><c:chart><c:title><c:tx><c:rich>{ap("Ҳосил", "дорлик")}</c:rich></c:tx></c:title>'
    "<c:plotArea><c:ser><c:tx><c:strRef><c:f>Варақ1!$B$1</c:f><c:strCache><c:ptCount val=\"1\"/><c:pt idx=\"0\">"
    "<c:v>Ғалла</c:v></c:pt></c:strCache></c:strRef></c:tx><c:cat><c:strRef><c:f>Варақ1!$A$2</c:f><c:strCache>"
    '<c:pt idx="0"><c:v>1-чорак</c:v></c:pt></c:strCache></c:strRef></c:cat><c:val><c:numRef><c:f>Варақ1!$B$2</c:f>'
    '<c:numCache><c:formatCode>Умумий</c:formatCode><c:pt idx="0"><c:v>12,5 минг</c:v></c:pt></c:numCache></c:numRef>'
    "</c:val></c:ser></c:plotArea></c:chart></c:chartSpace>"
)


def shape(texts: str, placeholder: str = "", descr: str = "") -> str:
    return (
        f'<p:sp><p:nvSpPr><p:cNvPr id="2" name="Сарлавҳа 1"{descr}/><p:cNvSpPr/><p:nvPr>{placeholder}</p:nvPr></p:nvSpPr>'
        f"<p:spPr/><p:txBody><a:bodyPr/><a:lstStyle><a:lvl1pPr><a:defRPr lang=\"uz-Cyrl-UZ\"/></a:lvl1pPr></a:lstStyle>"
        f"{texts}</p:txBody></p:sp>"
    )


def slide(kind: str, shapes: str) -> str:
    return f"{DECLARATION}<p:{kind} {A} {P}><p:cSld><p:spTree>{shapes}</p:spTree></p:cSld></p:{kind}>"


def mr(text: str, style: str = "") -> str:
    """A run of a formula, as Word writes it. ``style``: what its ``m:rPr`` has."""
    properties = f"<m:rPr>{style}</m:rPr>" if style else ""
    return f'<m:r>{properties}<w:rPr><w:rFonts w:ascii="Cambria Math"/><w:i/></w:rPr><m:t>{text}</m:t></m:r>'


def sub(base: str, index: str) -> str:
    return f"<m:sSub><m:sSubPr><m:ctrlPr/></m:sSubPr><m:e>{base}</m:e><m:sub>{index}</m:sub></m:sSub>"


def fraction(above: str, below: str) -> str:
    return f"<m:f><m:fPr><m:ctrlPr/></m:fPr><m:num>{above}</m:num><m:den>{below}</m:den></m:f>"


#: A text in a formula, not a variable.
NOR = "<m:nor/>"
A14 = f'xmlns:a14="{MICROSOFT}drawing/2010/main"'


def formulas(*given) -> str:
    """A paragraph for each formula, with a word before and after it."""
    return "".join(f"<w:p>{runs('Бунда ')}<m:oMath>{formula}</m:oMath>{runs(' бўлади')}</w:p>" for formula in given)


PH = '<p:ph type="title"/>'

NS0 = (
    f'<?xml version="1.0"?><ns0:document xmlns:ns0="{OOXML}wordprocessingml/2006/main"><ns0:body><ns0:p><ns0:pPr><ns0:tabs>'
    '<ns0:tab ns0:val="left" ns0:pos="720"/></ns0:tabs></ns0:pPr><ns0:r><ns0:rPr><ns0:lang ns0:val="uz-Cyrl-UZ"/></ns0:rPr>'
    '<ns0:t>Ўзб</ns0:t></ns0:r><ns0:r><ns0:t>ек</ns0:t><ns0:tab/><ns0:t>тили</ns0:t></ns0:r></ns0:p></ns0:body></ns0:document>'
)
STRICT_BODY = (
    f'{DECLARATION}<document xmlns="{STRICT}wordprocessingml/main" xmlns:w="{STRICT}wordprocessingml/main" '
    f'xmlns:other="urn:example:other"><body><p><r><rPr><lang w:val="uz-Cyrl-UZ"/></rPr><t>Да</t></r><r><t>рё</t></r></p>'
    "<other:p><other:t>Дарё</other:t></other:p><p><r><noBreakHyphen/><t>бўйи</t></r></p></body></document>"
)

SAMPLES = [
    # --- DOCX: runs -------------------------------------------------------------------------------
    Sample("docx-runs-2026", "words over two runs and more, Cyrillic to the 2026 alphabet", docx(CYRILLIC_RUNS)),
    Sample("docx-runs-1995", "the same to the 1995 alphabet", docx(CYRILLIC_RUNS), target="latin_1995"),
    Sample("docx-runs-cyrillic", "words over two runs and more, Latin to Cyrillic, with the table of stems",
           docx(LATIN_RUNS), target="cyrillic"),
    Sample("docx-runs-rules", "the same by the rules alone, read as latin_1995",
           docx(LATIN_RUNS), source="latin_1995", target="cyrillic", lexicon=False),
    Sample("docx-runs-reform", "the same from the 1995 alphabet to the 2026 one", docx(LATIN_RUNS), source="uz-Latn-1995"),
    Sample("docx-abbreviations", "abbreviations of Uzbek over runs, to Cyrillic (0.16.0)",
           docx(p("YTT", "lar, Y", "TT", "lar") + p("MChJ", "ʼ", "ning, M", "C", "h", "Jʼning, AQSh", "'ga") + p("R", "TS", "ga, D", "XX")),
           target="cyrillic"),
    Sample("docx-abbreviations-1995", "the same from Cyrillic",
           docx(p("ЯТТ", "лар, Я", "ТТ", "лар") + p("М", "Ч", "Ж", "нинг, Д", "ХХ", "га"))),
    Sample("docx-date-space", "a date whose space is at the edge of a text with no xml:space",
           docx(p("1991-", "yil", space=False) + p("1991", "-", "yil", space=False) + p("1991", "-yil", space=False)
                + p("1991-", "yil") + p("2026-yil", " 25-mart", space=False)), target="cyrillic"),
    Sample("docx-dates-kept", "dates=False", docx(p("1991-", "yil", space=False)), target="cyrillic", dates=False),
    Sample("docx-fold", "fold=True: a word of both alphabets over two runs",
           docx(p("Т\u043eshk", "\u0435nt va o", "ʻzb\u0435k")), target="cyrillic", fold=True),
    Sample("docx-astral", "characters outside the BMP and decomposed letters over runs",
           docx(p("\U0001F600 Ў", "збек \U0001D400", "\U0001D401 ш", "аҳар") + p("У", "\u0306збек, и", "\u0306ўл ва О", "\u0308")
                + p("O", "\u0308zbek \U0001F600", "\U0001F600 шаҳар"))),
    # --- DOCX: what is between the texts ------------------------------------------------------------
    Sample("docx-gaps", "tabs, breaks, hyphens, objects, and marks that take no place", docx(
        '<w:p><w:pPr><w:tabs><w:tab w:val="left" w:pos="720"/></w:tabs></w:pPr><w:r><w:t>Таб</w:t><w:tab/><w:t>дан</w:t>'
        "<w:br/><w:t>кейин</w:t><w:cr/><w:t>янги</w:t><w:ptab/><w:t>қатор</w:t></w:r></w:p>"
        "<w:p><w:r><w:t>илмий</w:t><w:noBreakHyphen/><w:t>амалий</w:t></w:r><w:r><w:t> е</w:t><w:noBreakHyphen/><w:t>илова</w:t></w:r></w:p>"
        "<w:p><w:r><w:t>маъ</w:t><w:softHyphen/><w:t>рифат</w:t></w:r><w:proofErr w:type=\"spellStart\"/><w:r><w:t>ч</w:t></w:r>"
        '<w:bookmarkStart w:id="0" w:name="хатчўп"/><w:r><w:lastRenderedPageBreak/><w:t>и</w:t></w:r></w:p>'
        '<w:p><w:r><w:t>сўз</w:t><w:footnoteReference w:id="2"/><w:t>лар</w:t><w:sym w:font="Symbol" w:char="F0B7"/>'
        '<w:t>ер</w:t></w:r></w:p>'
        "<w:p><w:r><w:t>1991</w:t><w:tab/><w:t>йил</w:t></w:r></w:p>")),
    Sample("docx-pictures", "alternative texts, a text box, a formula, the caption of a table", docx(
        "<w:p>" + runs("Расм") + PICTURE + runs("остида") + "</w:p><w:p>" + runs("Мат") + TEXT_BOX + runs("ндан сўнг") + "</w:p>"
        '<w:tbl><w:tblPr><w:tblCaption w:val="Аҳоли"/><w:tblDescription w:val="Шаҳарлар бўйича"/></w:tblPr><w:tr><w:tc>'
        + p("Шаҳар") + "</w:tc><w:tc>" + p("1 234") + "</w:tc></w:tr></w:tbl>"
        "<w:p>" + runs("Формула ") + "<m:oMath><m:r><m:t>Ў=тезлик</m:t></m:r></m:oMath>" + runs(" эса") + "</w:p>",
        namespaces=f"{WP} {WPS} {MC} {V} {M}")),
    Sample("docx-versions", "mc:AlternateContent: every version is converted, and what an earlier one has is counted once", docx(
        "<w:p><w:r>" + alternate(p("Қути"), p("Қути")) + "</w:r></w:p>"
        # The second version has the text twice, and one that the first has not.
        "<w:p><w:r>" + alternate(p("Сув") + p("дарё"), p("дарё") + p("Сув") + p("Сув") + p("кўл")) + "</w:r></w:p>"
        # One in another, and three versions.
        "<w:p><w:r>" + alternate(alternate(p("боғ"), p("боғ")), alternate(p("боғ"), p("боғ"))) + "</w:r></w:p>"
        "<w:p><w:r>" + alternate(p("йўл"), p("йўл"), p("йўл")) + "</w:r></w:p>" + p("Қути"), namespaces=MC)),
    Sample("docx-fields", "fields: links and contents converted, instructions, dates, pages and names kept", docx(
        "<w:p>" + field("begin") + instruction(' HYPERLINK "https://example.uz/ҳужжат" ') + field("separate")
        + runs("ҳуж", "жатга ҳавола") + field("end") + runs(" бор") + "</w:p>"
        "<w:p>" + field("begin") + instruction(' TOC \\o "1-3" ') + field("separate") + field("begin")
        + instruction(" HYPERLINK \\l \"боб\" ") + field("separate") + runs("Биринчи боб") + field("begin")
        + instruction(" PAGE") + instruction("REF боб ") + field("separate") + runs("бет 5") + field("end") + field("end") + "</w:p>"
        "<w:p>" + runs("Иккинчи боб") + "</w:p><w:p>" + field("end") + runs("Матн") + "</w:p>"
        "<w:p>" + runs("Бугун ") + field("begin") + instruction(' DATE \\@ "d MMMM" ') + field("separate")
        + runs("24 декабрь") + field("end") + runs(" куни") + "</w:p>"
        '<w:p><w:fldSimple w:instr=" AUTHOR \\* MERGEFORMAT "><w:r><w:t>Чўлпон Ғаниев</w:t></w:r></w:fldSimple>'
        '<w:fldSimple w:instr=" REF расм "><w:r><w:t>1-расм</w:t></w:r></w:fldSimple></w:p>'
        "<w:p>" + field("begin") + instruction(" IF ") + field("begin") + instruction(" MERGEFIELD ҳолат ") + field("separate")
        + runs("яхши") + field("end") + instruction(' = 1 "ҳа" ') + field("separate") + runs("ҳа") + field("end")
        + field("end") + runs(" ўтди") + "</w:p>")),
    Sample("docx-changes", "tracked changes: deleted and moved text on its own", docx(
        "<w:p>" + runs("Ўзбек") + '<w:del w:id="1" w:author="Ғани"><w:r><w:delText>ча</w:delText></w:r><w:r><w:tab/>'
        "<w:delText>ша</w:delText></w:r></w:del><w:del w:id=\"2\" w:author=\"Ғани\"><w:r><w:delText>ҳар</w:delText></w:r></w:del>"
        '<w:ins w:id="3" w:author="Ғани">' + runs("лар") + "</w:ins>" + runs(" юрти") + "</w:p>"
        "<w:p>" + runs("Олма") + "<w:moveFrom>" + runs("чи", "роқ") + "</w:moveFrom>" + runs("лар") + "<w:moveTo>" + runs(" чироқ")
        + "</w:moveTo><w:r><w:rPr><w:del w:id=\"4\"/></w:rPr><w:t> бор</w:t></w:r></w:p>")),
    # --- DOCX: the other parts ------------------------------------------------------------------------
    Sample("docx-parts", "every part of a DOCX that has text, those that have none, and the warnings", docx(
        '<w:sdt><w:sdtPr><w:alias w:val="Сарлавҳа"/><w:dataBinding w:xpath="/a"/></w:sdtPr><w:sdtContent>' + p("Асосий матн")
        + "</w:sdtContent></w:sdt>",
        ("_rels/.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"/>'),
        ("word/header1.xml", f"<w:hdr {W}>{p('Юқори', ' колонтитул')}</w:hdr>"),
        ("word/footer1.xml", f"<w:ftr {W}>{p('Қуйи колонтитул')}</w:ftr>"),
        ("word/footnotes.xml", f'<w:footnotes {W}><w:footnote w:id="1"><w:p><w:r><w:footnoteRef/></w:r>{runs(" Изоҳ")}</w:p></w:footnote></w:footnotes>'),
        ("word/endnotes.xml", f'<w:endnotes {W}><w:endnote w:id="1">{p("Сўнгги изоҳ")}</w:endnote></w:endnotes>'),
        ("word/comments.xml", f'<w:comments {W}><w:comment w:id="1" w:author="Ғани Чориев" w:initials="ҒЧ">{p("Шарҳ")}</w:comment></w:comments>'),
        ("word/glossary/document.xml", f'<w:glossaryDocument {W}><w:docParts><w:docPart><w:docPartPr><w:name w:val="Блок"/></w:docPartPr><w:docPartBody>{p("Тайёр блок")}</w:docPartBody></w:docPart></w:docParts></w:glossaryDocument>'),
        ("word/styles.xml", f'<w:styles {W}><w:docDefaults><w:rPrDefault><w:rPr><w:lang w:val="uz-Cyrl-UZ" w:eastAsia="en-US" w:bidi="ar-SA"/></w:rPr></w:rPrDefault></w:docDefaults><w:style w:styleId="a"><w:name w:val="Оддий"/><w:rPr><w:lang w:val="ru-RU"/></w:rPr></w:style></w:styles>'),
        ("word/settings.xml", f'<w:settings {W}><w:themeFontLang w:val="uz-Cyrl-UZ"/></w:settings>'),
        ("word/numbering.xml", f'<w:numbering {W}><w:abstractNum w:abstractNumId="0"><w:lvl w:ilvl="0"><w:lvlText w:val="%1-боб"/><w:rPr><w:lang w:val="uz-Cyrl"/></w:rPr></w:lvl></w:abstractNum></w:numbering>'),
        ("word/theme/theme1.xml", f'<a:theme {A} name="Мавзу"/>'),
        ("word/charts/chart1.xml", CHART),
        ("word/charts/chartex1.xml", f'<cx:chartSpace xmlns:cx="{MICROSOFT}drawing/2014/chartex" {A}><cx:chartData><cx:data id="0"><cx:strDim type="cat"><cx:f>Варақ1!$A$1</cx:f><cx:lvl ptCount="1"><cx:pt idx="0">Чўл</cx:pt></cx:lvl></cx:strDim><cx:numDim type="val"><cx:lvl ptCount="1"><cx:pt idx="0">5 минг</cx:pt></cx:lvl></cx:numDim></cx:data></cx:chartData><cx:chart><cx:tx><cx:txData><cx:v>Шамол</cx:v></cx:txData></cx:tx></cx:chart></cx:chartSpace>'),
        ("word/drawings/drawing1.xml", f'<c:userShapes {C} {A} {CDR}><cdr:sp><cdr:cNvPr id="1" name="а" descr="Белги"/><cdr:txBody>{ap("Энг юқори")}</cdr:txBody></cdr:sp></c:userShapes>'),
        ("word/diagrams/data1.xml", f'<dgm:dataModel xmlns:dgm="{OOXML}drawingml/2006/diagram" {A}><dgm:pt><dgm:t>{ap("Бош", "қарма")}</dgm:t></dgm:pt></dgm:dataModel>'),
        ("word/diagrams/drawing1.xml", f'<dsp:drawing xmlns:dsp="{MICROSOFT}drawing/2008/diagram" {A}><dsp:txBody>{ap("Бошқарма")}</dsp:txBody></dsp:drawing>'),
        ("word/embeddings/Sheet1.xlsx", "Ишчи китоб"),
        ("word/vbaProject.bin", "Макрос"),
        ("_xmlsignatures/origin.sigs", ""),
        ("_xmlsignatures/sig1.xml", "<Signature/>"),
        ("customXml/item1.xml", "<a>Сарлавҳа</a>"),
        ("docProps/core.xml", f'<cp:coreProperties xmlns:cp="{OOXML}package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>Ҳисобот</dc:title><dc:subject>Йиллик якун</dc:subject><dc:creator>Ғани Чориев</dc:creator><cp:keywords>сув<cp:value>ғалла</cp:value></cp:keywords><dc:description>Қисқача тавсиф</dc:description><cp:lastModifiedBy>Ғани</cp:lastModifiedBy><cp:category>Тоифа</cp:category></cp:coreProperties>'),
        ("docProps/app.xml", "<Properties><Company>Ширкат</Company></Properties>"),
    )),
    # --- DOCX: the XML -----------------------------------------------------------------------------------
    Sample("docx-ns0", "the prefix ns0 for WordprocessingML", ooxml(("word/document.xml", NS0))),
    Sample("docx-strict", "Strict OOXML in a default namespace, and an element of another namespace",
           ooxml(("word/document2.xml", STRICT_BODY))),
    Sample("docx-escapes", "references, CDATA, comments, both quotes, a byte order mark", ooxml(("word/document.xml",
        f"\ufeff<?xml version='1.0' encoding='utf-8'?><!-- Изоҳ --><w:document {W} {WP}><?лоиҳа матн?><w:body>\n"
        "<w:p ><w:r\t><w:t xml:space = 'preserve' >а &lt; б &amp;&#38; &#x49;&#1096;қ > &quot;сув&quot; &apos;</w:t ></w:r></w:p>\n"
        "<w:p><w:r><w:t>Ша<!-- <w:t> -->ҳар<![CDATA[ & <қишлоқ>]]> ва &#1096;</w:t></w:r><w:r><w:t>аҳар &#x1F600;</w:t></w:r></w:p>"
        "<w:p><w:r><w:drawing><wp:docPr descr='\"Дарё\" &gt; кўл' title=\"&#1096;аҳар\" name='a>b'/></w:drawing></w:r></w:p>"
        "</w:body></w:document>\n<!-- тамом -->"))),
    Sample("docx-encodings", "parts that are not UTF-8 stay, each with a warning", docx(
        p("Матн"),
        ("word/header1.xml", f'<?xml version="1.0" encoding="windows-1251"?><w:hdr {W}>{p("Матн")}</w:hdr>'.encode("cp1251")),
        ("word/header2.xml", f'<?xml version="1.0" encoding="UTF-16"?><w:hdr {W}>{p("Матн")}</w:hdr>'.encode("utf-16")),
        ("word/header3.xml", f"<w:hdr {W}>{p('Матн')}</w:hdr>".encode("utf-16-le")),
        ("word/header4.xml", f'<?xml version="1.0" encoding="windows-1251"?><w:hdr {W}/>'),
    )),
    # --- DOCX: the arguments and the paragraphs --------------------------------------------------------------
    Sample("docx-english", "English passages are kept by default", docx(
        p("Аннотация. Мақолада сув ҳақида ёзилган.") + p("The article describes the role of ", "water in the village.")
        + p("Калит сўзлар: сув, қишлоқ")), target="latin_1995"),
    Sample("docx-english-cyrillic", "the same from Latin",
           docx(p("The article describes the role of water in the village.") + p("Suv haqida maqola")), target="cyrillic"),
    Sample("docx-english-converted", "skip_english=False",
           docx(p("The article describes the role of water in the village.")), target="cyrillic", skip_english=False),
    Sample("docx-russian", "skip_russian=True", docx(p("Йиғилиш бўлди. Мы ещё не ", "закончили работу.")), skip_russian=True),
    Sample("docx-auto", "source auto reads each paragraph on its own",
           docx(p("Ishoq va şahar") + p("Ishoq va gʻalaba") + p("Google ва шаҳар")), target="cyrillic"),
    Sample("docx-protect", "protected spans over runs, and protect=False",
           docx(p("Сайт: www.lex", ".uz, почта: info@", "example.uz") + p("Manba: https://", "shahar.uz")), target="cyrillic"),
    Sample("docx-unprotected", "protect=False", docx(p("Manba: https://", "shahar.uz")), target="cyrillic", protect=False),
    Sample("docx-same", "the 2026 alphabet to itself: nothing changes",
           docx(p("Özbekiston ", "şahri, 1991-", "yil") + '<w:p><w:r><w:rPr><w:lang w:val="uz-Cyrl-UZ"/></w:rPr><w:t>Suv</w:t></w:r></w:p>'),
           source="latin_2026"),
    Sample("docx-empty", "no text: nothing changes, the language tag included",
           docx('<w:p><w:r><w:rPr><w:lang w:val="uz-Cyrl-UZ"/></w:rPr><w:t></w:t><w:t/></w:r></w:p>' + p("12 345,6 — 7 %"))),
    Sample("docx-formulas", "the words of formulas; variables, indexes, functions and points stay (0.18.0)", docx(
        formulas(
            mr("Ў=тез") + mr("лик") + mr("=v,  м/с"),
            sub(mr("v"), mr("ўрт")) + mr("=") + fraction(mr("босиб ўтилган йўл"), mr("вақт")),
            sub(mr("v"), mr("ўртача")) + mr("+") + sub(mr("тезлик"), mr("ўрт") + fraction(mr("йўл"), mr("масофа"))),
            mr("агар x &gt; 0 ва y &lt; 0 бўлса", NOR),
            mr("v") + mr("тезлик", NOR) + mr("t") + mr("вақт", "<m:sty m:val=\"p\"/>"),
            "<m:func><m:funcPr/><m:fName><m:limLow><m:e>" + mr("lim") + "</m:e><m:lim>" + mr("вақт→∞") + "</m:lim></m:limLow></m:fName><m:e>" + mr("масса") + "</m:e></m:func>",
            "<m:nary><m:sub>" + mr("i=1") + "</m:sub><m:sup>" + mr("сони") + "</m:sup><m:e>" + mr("sinx+cos2α+max(а,б)") + "</m:e></m:nary>",
            mr("22 сентябрь 1991 йил, ўрта-арифметик кВт·соат"),
            mr("∠АВС=∠АОВ, АВСЕ, ЭКУБ(а,b)"),
            '<w:del w:id="1"><m:r><m:t>кучи</m:t></m:r></w:del><w:ins w:id="2">' + mr("куч") + "</w:ins><m:r><w:t>+иш</w:t><w:br/><m:t>босим</m:t></m:r>",
            "<m:d><m:e>" + mr("Vтез") + "</m:e><m:e>" + mr("Σмасса") + "</m:e></m:d><m:rad><m:deg>" + mr("даража") + "</m:deg><m:e>" + mr("илдиз") + "</m:e></m:rad>",
        )
        + "<m:oMathPara><m:oMath>" + mr("Матн") + "</m:oMath></m:oMathPara>"
        + "<w:p><m:oMathPara><m:oMathParaPr/><m:oMath>" + mr("бир") + "</m:oMath><m:oMath>" + mr("икки &amp; уч") + "</m:oMath></m:oMathPara></w:p>"
        + '<w:p><w:fldSimple w:instr="DATE"><m:oMath>' + mr("декабрь") + "</m:oMath></w:fldSimple></w:p><m:t>Бегона</m:t>",
        namespaces=M)),
    Sample("docx-formulas-latin", "to Cyrillic: products of variables stay too", docx(
        formulas(
            mr("tezlik=yo‘l/vaqt, F=mgh+abh, Q=UIt"), mr("agar sinx&gt;0 va tgx&lt;0 bo'lsa"), mr("∠AOB=90°, EKUB(a,b), ish, kuch"),
            sub(mr("v"), mr("o‘rt")) + sub(mr("v"), mr("o‘rtacha")),
            "<m:func><m:fName>" + mr("ord") + "</m:fName><m:e>" + mr("son") + "</m:e></m:func>", mr("Vтез"), mr("s") + mr("hahar"),
        ),
        namespaces=M), target="cyrillic"),
    # --- PPTX ----------------------------------------------------------------------------------------------------
    Sample("pptx-formulas", "a formula of a slide, and the picture that other programs show (0.18.0)", ooxml(
        ("ppt/presentation.xml", f"<p:presentation {P}/>"),
        ("ppt/slides/slide1.xml", slide("sld", (
            f'<mc:AlternateContent {MC}><mc:Choice {A14} Requires="a14">'
            + shape("<a:p><a:r><a:t>Бунда </a:t></a:r><a14:m><m:oMathPara " + M + "><m:oMath>"
                    + "".join(f'<m:r><a:rPr lang="uz-Cyrl-UZ" i="1"/><m:t>{text}</m:t></m:r>' for text in ("тезлик=", "йў", "л/t"))
                    + "</m:oMath></m:oMathPara></a14:m></a:p>")
            + "</mc:Choice><mc:Fallback>" + shape("<a:p><a:r><a:t> </a:t></a:r></a:p>") + "</mc:Fallback></mc:AlternateContent>"))),
    )),
    Sample("pptx-parts", "slides, notes, comments, layouts and masters with prompts, a chart", ooxml(
        ("ppt/presentation.xml", f'<p:presentation {P} {A}><p:defaultTextStyle><a:defPPr><a:defRPr lang="uz-Cyrl-UZ"/></a:defPPr></p:defaultTextStyle></p:presentation>'),
        ("ppt/slides/slide1.xml", slide("sld", shape(
            ap("Ўзбек ", "тили") + '<a:p><a:pPr><a:tabLst><a:tab pos="1"/></a:tabLst></a:pPr><a:r><a:t>Биринчи</a:t></a:r><a:br/><a:r><a:t>банд</a:t></a:r>'
            '<a:fld id="{1}" type="slidenum"><a:rPr lang="uz-Cyrl-UZ"/><a:t>бет 1</a:t></a:fld><a:endParaRPr lang="uz-Cyrl-UZ" altLang="en-US"/></a:p>', PH, ' descr="Сарлавҳа"')
            + f'<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="4" name="Жадвал" title="Чорак"/></p:nvGraphicFramePr><a:tbl><a:tr><a:tc><a:txBody>{ap("Ғалла")}</a:txBody></a:tc></a:tr></a:tbl></p:graphicFrame>')),
        ("ppt/slideLayouts/slideLayout1.xml", slide("sldLayout", shape(ap("Сарлавҳа учун босинг"), PH) + shape(ap("Ички ҳужжат")))),
        ("ppt/slideMasters/slideMaster1.xml", slide("sldMaster", f'<p:grpSp>{shape(ap("Матн киритинг"), PH)}</p:grpSp>' + shape(ap("Ширкат номи")))),
        ("ppt/notesSlides/notesSlide1.xml", slide("notes", shape(ap("Маърузачи учун эс", "латма"), '<p:ph type="body"/>'))),
        ("ppt/comments/comment1.xml", f'<p:cmLst {P}><p:cm authorId="0"><p:text>Чиройли &amp; содда</p:text></p:cm></p:cmLst>'),
        ("ppt/comments/modernComment1.xml", f'<p188:cmLst xmlns:p188="{MICROSOFT}powerpoint/2018/8/main" {A}><p188:cm><p188:txBody>{ap("Янги шарҳ")}</p188:txBody></p188:cm></p188:cmLst>'),
        ("ppt/commentAuthors.xml", f'<p:cmAuthorLst {P}><p:cmAuthor name="Ғани"/></p:cmAuthorLst>'),
        ("ppt/charts/chart1.xml", CHART),
        ("ppt/embeddings/Microsoft_Excel_Sheet1.xlsx", "Китоб"),
    )),
    Sample("pptx-cyrillic", "from Latin, with no space at an edge lost: DrawingML keeps it",
           ooxml(("ppt/presentation.xml", f"<p:presentation {P}/>"), ("ppt/slides/slide1.xml", slide("sld", shape(ap("1991-", "yil; s", "hahar"))))),
           target="cyrillic"),
    # --- ODT and ODP ------------------------------------------------------------------------------------------------
    Sample("odt-parts", "every part of an ODT that has text", odf(
        "text",
        '<text:tracked-changes><text:changed-region><text:deletion><office:change-info><dc:creator>Ғани</dc:creator></office:change-info>'
        "<text:p>Ўчирилган</text:p></text:deletion></text:changed-region></text:tracked-changes>"
        '<text:h text:outline-level="1">Биринчи <text:span text:style-name="T1">бо</text:span>б</text:h>'
        '<text:p>Ўзбек<text:span>истон</text:span><text:tab/>таб<text:line-break/>қатор<text:s text:c="2"/>оралиқ <text:a xlink:href="https://example.uz/ҳужжат" xmlns:xlink="http://www.w3.org/1999/xlink">ҳа<text:bookmark text:name="хатчўп"/>вола</text:a></text:p>'
        '<text:p>Сўз<text:note text:note-class="footnote"><text:note-citation>изоҳ</text:note-citation><text:note-body><text:p>Изоҳ матни</text:p></text:note-body></text:note>лар'
        "<office:annotation><dc:creator>Ғани</dc:creator><dc:date>2026</dc:date><text:p>Шарҳ</text:p></office:annotation> ва <text:date>24 декабрь</text:date> куни <text:author-name>Чўлпон</text:author-name></text:p>"
        '<text:p><draw:frame draw:name="Расм"><draw:text-box><text:p>Қути матни</text:p></draw:text-box><svg:title>Манзара</svg:title><svg:desc>Тоғ &amp; дарё</svg:desc></draw:frame>остида<text:soft-page-break/>ги</text:p>'
        "<table:table><table:title>Аҳоли</table:title><table:desc>Шаҳарлар</table:desc><table:table-row><table:table-cell><text:p>Шаҳар</text:p></table:table-cell></table:table-row></table:table>"
        '<text:p>Формула <draw:frame><draw:object><math:math><math:mi>тезлик</math:mi></math:math></draw:object></draw:frame> эса <loext:content-control xmlns:loext="urn:org:documentfoundation:names:experimental:office:xmlns:loext:1.0">майдон</loext:content-control></text:p>',
        ("styles.xml", f'<office:document-styles {ODF}><office:styles><style:style style:display-name="Оддий"><style:text-properties fo:language="uz" fo:script="Cyrl" fo:country="UZ" style:rfc-language-tag="uz-Cyrl-UZ"/></style:style><style:style><style:text-properties fo:language="ru" fo:script="Cyrl"/></style:style></office:styles><office:master-styles><style:master-page><style:header><text:p>Юқори <text:page-number>бет 1</text:page-number></text:p></style:header></style:master-page></office:master-styles></office:document-styles>'),
        ("meta.xml", f"<office:document-meta {ODF}><office:meta><dc:title>Ҳисобот</dc:title><dc:subject>Якун</dc:subject><dc:description>Тавсиф</dc:description><meta:keyword>сув</meta:keyword><meta:initial-creator>Ғани</meta:initial-creator><dc:creator>Ғани</dc:creator></office:meta></office:document-meta>"),
        ("settings.xml", "<a>Созлама</a>"),
        ("Basic/Standard/script-lb.xml", "<a/>"),
        ("Basic/Standard/Module1.xml", "<a>макрос</a>"),
        ("Object 1/content.xml", "<a>График</a>"),
        ("Object 2/content.xml", "<a>Формула</a>"),
        ("Object 3", "OLE"),
        ("META-INF/documentsignatures.xml", "<a/>"),
        ("META-INF/manifest.xml", f'<manifest:manifest xmlns:manifest="{OASIS}manifest:1.0"><manifest:file-entry manifest:full-path="/" manifest:media-type="application/vnd.oasis.opendocument.text"/><manifest:file-entry manifest:full-path="Object 1/" manifest:media-type="application/vnd.oasis.opendocument.chart"/><manifest:file-entry manifest:full-path="Object 2/" manifest:media-type="application/vnd.oasis.opendocument.formula"/><manifest:file-entry manifest:full-path="Object 3" manifest:media-type="application/vnd.sun.star.oleobject"/></manifest:manifest>'),
    )),
    Sample("odt-cyrillic", "from Latin: words over spans, a date", odf(
        "text", "<text:p>s<text:span>hahar</text:span>, 1991-<text:span>yil</text:span>, O<text:span>ʻ</text:span>zbek</text:p>"), target="cyrillic"),
    Sample("odp-parts", "slides and notes of an ODP", odf(
        "presentation",
        '<draw:page draw:name="Биринчи"><draw:frame presentation:class="title"><draw:text-box><text:p>Ўзбек тили</text:p></draw:text-box></draw:frame>'
        "<presentation:notes><draw:frame><draw:text-box><text:p>Эслатма</text:p></draw:text-box></draw:frame></presentation:notes></draw:page>")),
    Sample("odp-prompts", "the prompts of the placeholders in the masters of an ODP stay; an empty placeholder of a slide has no text", odf(
        "presentation",
        '<draw:page><draw:frame presentation:class="title" presentation:placeholder="true"><draw:text-box/></draw:frame>'
        "<draw:frame><draw:text-box><text:p>Сув ҳавзаси</text:p></draw:text-box></draw:frame></draw:page>",
        ("styles.xml", f'<office:document-styles {ODF}><office:master-styles><style:master-page>'
         '<draw:frame presentation:class="title" presentation:placeholder="true"><draw:text-box><text:p>Сарлавҳани <text:span>'
         "таҳрирлаш</text:span> учун босинг</text:p><text:list><text:list-item><text:p>Иккинчи даража</text:p></text:list-item></text:list>"
         "</draw:text-box><svg:title>Сарлавҳа ўрни</svg:title></draw:frame>"
         '<draw:frame presentation:placeholder="false"><draw:text-box><text:p>Ширкат номи</text:p></draw:text-box></draw:frame>'
         "<presentation:notes><draw:frame presentation:class=\"notes\" presentation:placeholder=\"true\"><draw:text-box>"
         "<text:p>Изоҳ учун босинг</text:p></draw:text-box></draw:frame><text:p>Йиғилиш</text:p></presentation:notes>"
         "</style:master-page></office:master-styles></office:document-styles>"))),
    Sample("odp-classes", "the masters LibreOffice makes from a PPTX: frames and shapes with a class and no placeholder attribute", odf(
        "presentation",
        '<draw:page><draw:frame presentation:class="title"><draw:text-box><text:p>Сув ҳавзаси</text:p></draw:text-box></draw:frame>'
        '<draw:custom-shape presentation:class="subtitle"><text:p>Ўзбекистон</text:p></draw:custom-shape></draw:page>',
        ("styles.xml", f'<office:document-styles {ODF}><office:master-styles><style:master-page>'
         + "".join(
             f'<draw:frame presentation:class="{kind}"><draw:text-box><text:p>{text}</text:p></draw:text-box></draw:frame>'
             for kind, text in (("title", "Сарлавҳа намунаси"), ("outline", "Матн намунаси"), ("text", "Иккинчи намуна"),
                                ("header", "Юқори сатр"), ("footer", "Қуйи сатр"), ("date-time", "24 декабрь"),
                                ("page-number", "Бет 1")))
         + '<draw:custom-shape draw:name="Шакл" presentation:class="subtitle"><text:p>Кичик сарлавҳа намунаси</text:p></draw:custom-shape>'
         "<draw:custom-shape><text:p>Ширкат номи</text:p></draw:custom-shape>"
         '<presentation:notes><draw:frame presentation:class="notes"><draw:text-box><text:p>Изоҳ намунаси</text:p></draw:text-box></draw:frame>'
         "</presentation:notes></style:master-page></office:master-styles></office:document-styles>"))),
    # --- what is refused ---------------------------------------------------------------------------------------------
    Sample("bad-doctype", "a declaration in a part", ooxml(("word/document.xml", f'<!DOCTYPE a [<!ENTITY b "в">]>{body(p("&b;"))[57:]}'))),
    Sample("bad-tags", "tags that do not match", ooxml(("word/document.xml", f"<w:document {W}><w:p></w:r></w:document>"))),
    Sample("bad-end", "an element with no end", ooxml(("word/document.xml", f"<w:document {W}><w:body>"))),
    Sample("bad-roots", "two root elements", ooxml(("word/document.xml", f"<w:document {W}/><w:document {W}/>"))),
    Sample("bad-reference", "a reference XML does not have", docx(p("&nbsp;"))),
    Sample("bad-character", "a reference to a surrogate", docx(p("&#xD800;"))),
    Sample("bad-quote", "an attribute with no end", ooxml(("word/document.xml", f'<w:document {W} a="><w:body/></w:document>'))),
    Sample("bad-attribute", "a fault after the attribute that is wanted", [("[Content_Types].xml", content_types(
        ["word/document.xml"]).replace('main+xml"/>', 'main+xml" a/>')), ("word/document.xml", body(p("Матн")))]),
    Sample("bad-styles", "a part with no text that is not well-formed", docx(p("Матн"), ("word/styles.xml", "<w:styles>"))),
    Sample("bad-main", "no main part", [("[Content_Types].xml", content_types(["word/document.xml"]))]),
    Sample("bad-odt", "an ODT with no content.xml", [("mimetype", "application/vnd.oasis.opendocument.text")]),
    Sample("other-xlsb", "a binary workbook", ooxml(("xl/workbook.bin", "xlsb"))),
    Sample("other-odg", "an ODF drawing", odf("graphics", "")),
    Sample("other-zip", "a ZIP file of something else", [("матн.txt", "Матн")]),
    Sample("other-password", "an ODT with a password", odf("text", "", ("META-INF/manifest.xml",
        f'<manifest:manifest xmlns:manifest="{OASIS}manifest:1.0"><manifest:file-entry manifest:full-path="content.xml"><manifest:encryption-data/></manifest:file-entry></manifest:manifest>'))),
]
