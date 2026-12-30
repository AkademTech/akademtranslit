"""Documents whose text was copied from a PDF, for ``convert_document(...,
mend=True)`` (0.18.0). ``tests/test_document_mend.py`` reads them, and
``js/tools/make-fixtures.py`` for the JavaScript port.

:data:`SAMPLES` are documents as those of ``tests/document_samples.py``, and
:data:`TEXTS` text files: ``(name, format, target, text, converted, places
mended, options)``.
"""

from __future__ import annotations

from document_samples import M, Sample, ap, docx, odf, ooxml, p, runs, shape, slide
from workbook_samples import TABLE, X, cells, formula, ods, shared, sheet, workbook, xlsx

LINES = (
    "<w:p><w:r><w:t>Olimlar bu masa-</w:t><w:br/><w:t>lani uzoq o‘ rgandi va yangi</w:t><w:br/>"
    "<w:t>kitob-</w:t></w:r><w:r><w:br w:clear=\"all\"></w:br></w:r><w:r><w:rPr><w:b/></w:rPr><w:t>lar yozdi.</w:t></w:r></w:p>"
)

SAMPLES = (
    Sample(
        "mend-docx-runs", "marks apart from their letters, in one run and over runs of other formats",
        docx(
            p("O ‘zbekiston bo ‘yicha ma ’lumot")
            + p("O", " ‘zbekiston ", "bo ", "‘yicha", " ma", " ", "’lumot, o‘", " rganish so", " ‘ ", "zning")
            + p("O ", "‘", "ZBEKISTON, ", "ma’", " lumot", space=False)
            + p("Uzoq o‘tmishdan beri ma’lum: ‘yangi’ so‘z, Tog‘ yo‘li, o‘", "zbek"),
            ("docProps/core.xml", '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/'
             'core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>Bo ‘lim</dc:title></cp:coreProperties>'),
        ),
        target="cyrillic", mend=True,
    ),
    Sample(
        "mend-docx-same", "nothing is converted, only mended", docx(p("O", " ‘zbekiston bo ", "‘yicha") + LINES),
        source="latin_1995", target="latin_1995", mend=True,
    ),
    Sample(
        "mend-docx-2026", "marks in the letters of 2026",
        docx(p("ishlab chiqarish şahri bo ", "‘yicha tog", " ‘lar, O ‘", "ZBEK")), source="latin_2026", target="cyrillic", mend=True,
    ),
    Sample(
        "mend-docx-lines", "a word divided at a line break; the other line breaks stay",
        docx(
            LINES
            + f"<w:p>{runs('Suv kecha-')}<w:r><w:br/></w:r>{runs('kunduz oqdi, 2020-')}<w:r><w:br/><w:t>yilda ish-</w:t><w:cr/><w:t>lar bitdi.</w:t></w:r></w:p>"
            + "<w:p><w:r><w:t>Bu masa-</w:t><w:br w:type=\"page\"/><w:t>lani va kitob-</w:t><w:br w:type=\"column\"/><w:t>lar</w:t></w:r></w:p>"
            + "<w:p><w:r><w:t>Ilmiy-</w:t><w:br/><w:t>va o‘quv ishlari</w:t></w:r></w:p>"
        ),
        target="cyrillic", mend=True,
    ),
    Sample(
        "mend-docx-objects", "what is not a text does not go: a picture, the mark of a note, a hyphen that does not break",
        docx(
            '<w:p><w:r><w:t>bo</w:t><w:footnoteReference w:id="1"/><w:t>‘yicha o</w:t><w:drawing/><w:t>‘quv</w:t></w:r></w:p>'
            "<w:p><w:r><w:t>masa</w:t><w:noBreakHyphen/><w:br/><w:t>lani</w:t></w:r></w:p>"
            f'<w:p><w:r><w:t>Bo ‘lim</w:t></w:r><m:oMath {M}><m:r><m:t>x</m:t></m:r></m:oMath><w:r><w:t>o ‘quv</w:t></w:r></w:p>'
            '<w:p><w:del w:id="1"><w:r><w:delText>bo ‘yicha masa-</w:delText><w:br/><w:delText>lani</w:delText></w:r></w:del>'
            "<w:r><w:t>o ‘rgandi</w:t></w:r></w:p>"
        ),
        target="cyrillic", mend=True,
    ),
    Sample(
        "mend-docx-kept", "links, English and the terms of protect", docx(
            p("https://example.com/o ‘quv matni")
            + p("The study was done at the end of the well-", "known period and the rock 'n roll of the time")
            + p("Marfa o ‘quv uyi, bu o ‘quv ishi")
        ),
        target="cyrillic", mend=True,
    ),
    Sample(
        "mend-pptx", "a slide: a:br has its own format, with a language tag",
        ooxml(
            ("ppt/presentation.xml", slide("presentation", "")),
            ("ppt/slides/slide1.xml", slide("sld", shape(
                ap("O", " ‘zbekiston bo ", "‘yicha")
                + '<a:p><a:r><a:rPr lang="uz-Latn-UZ"/><a:t>Bu masa-</a:t></a:r><a:br><a:rPr lang="uz-Latn-UZ" b="1"/></a:br>'
                '<a:r><a:rPr lang="uz-Latn-UZ"/><a:t>lani</a:t></a:r><a:br><a:rPr lang="uz-Latn-UZ"/></a:br>'
                '<a:r><a:t>yechdik</a:t></a:r></a:p>',
                descr=' descr="Bo ‘lim rasmi"',
            ))),
        ),
        target="cyrillic", mend=True,
    ),
    Sample(
        "mend-odt", "an ODT: spans, a line break, a note",
        odf(
            "text",
            '<text:p>O<text:span text:style-name="T1"> ‘zbekiston</text:span> bo ‘yicha</text:p>'
            "<text:p>Bu masa-<text:line-break/>lani<text:line-break/>yechdik, kitob-<text:span><text:line-break></text:line-break>lar</text:span></text:p>"
            '<text:p>bo<text:note text:note-class="footnote"><text:note-body><text:p>O ‘zbek</text:p></text:note-body></text:note>‘yicha</text:p>',
        ),
        target="cyrillic", mend=True,
    ),
    Sample(
        "mend-xlsx", "a workbook: one text gives one result, and a formula finds it",
        xlsx(
            workbook("O ‘lchov"),
            [sheet(cells(0, 1, 2) + formula("A4", 'COUNTIF(A1:A3,"O ‘zbekiston")', "2"))],
            shared("O ‘zbekiston", '<r><t>O</t></r><r><rPr><b/></rPr><t xml:space="preserve"> ‘zbekiston</t></r>', "Bu masa-\nlani\nyechdik"),
        ),
        target="cyrillic", mend=True,
    ),
    Sample(
        "mend-ods", "the same in ODS, where the lines of a cell are paragraphs",
        ods(
            '<table:table table:name="T"><table:table-row>'
            '<table:table-cell office:value-type="string" office:string-value="Bu masa-&#10;lani&#10;yechdik">'
            '<text:p>Bu masa-</text:p>\n<text:p text:style-name="P1"><text:span>lani</text:span></text:p><text:p>yechdik</text:p></table:table-cell>'
            '<table:table-cell office:value-type="string"><text:p>O<text:span> ‘zbekiston</text:span></text:p></table:table-cell>'
            '<table:table-cell office:value-type="string"><text:p>masa-</text:p><text:h>lani</text:h></table:table-cell>'
            '<table:table-cell office:value-type="string"><text:p>kitob-<text:line-break/>lar</text:p></table:table-cell>'
            '<table:table-cell table:formula="of:=COUNTIF([.A1:.B9];&quot;O ‘zbekiston&quot;)" office:value-type="float" office:value="1">'
            "<text:p>1</text:p></table:table-cell></table:table-row></table:table>"
        ),
        target="cyrillic", mend=True,
    ),
    Sample(
        "mend-xlsx-names", "two columns of a table that would have one name stay",
        xlsx(
            workbook("Varaq"), [sheet(cells(0, 1, 2))], shared("O ‘lcham", "O‘lcham", "Yo ‘l uzunligi"),
            ("xl/tables/table1.xml", TABLE.format(x=X, n=1, name="T", columns=(
                '<tableColumn id="1" name="O ‘lcham"/><tableColumn id="2" name="O‘lcham"/><tableColumn id="3" name="Yo ‘l uzunligi"/>'))),
        ),
        target="cyrillic", mend=True,
    ),
)

TEXTS = (
    (
        "mend-html", "html", "cyrillic",
        '<p title="bo ‘yicha">O<b> ‘zbek</b>iston bo&nbsp;‘yicha</p><p>Bu masa-<br>\n lani<br>\nyechdik, ki&shy;tob-<br/>lar</p>'
        "<p>Bu masa-\n   lani uzoq\n   o‘ rgandi</p><p>masa-<br><br>lani</p><pre>o ‘zbek</pre><p>bo<img>‘yicha ish-</br>lar</p>",
        '<p title="бўйича">Ў<b>збек</b>истон бўйича</p><p>Бу масалани<br>\nечдик, китоблар</p>'
        "<p>Бу масалани узоқ\n   ўрганди</p><p>маса-<br><br>лани</p><pre>o ‘zbek</pre><p>бо<img>‘йича иш-</br>лар</p>",
        8, {},
    ),
    (
        "mend-html-tag", "html", "cyrillic",
        "<p>2 <\u200b\u200bb va <\u00adscript>o ‘quv<\u200b/script></p>",
        "<p>2 <б ва <\u00adscript>ўқув<\u200b/script></p>",
        3, {},
    ),
    (
        "mend-html-less-than", "html", "latin_2026",
        "<p>2 <\u200b\u200bb, 3 <\u200b/b, 4 <\u200b!b, 5 <\u200b?b, 6 <\u200b7, а <\u200bб</p>",
        "<p>2 &lt;b, 3 &lt;/b, 4 &lt;!b, 5 &lt;?b, 6 <7, a &lt;b</p>",
        7, {},
    ),
    (
        "mend-srt", "srt", "cyrillic",
        "1\r\n00:00:01,000 --> 00:00:03,000\r\n<i>Bu masa-\r\nlani</i> o ‘zi\r\nyechdi, 22-\r\nsentabr\r\n\r\n"
        "2\r\n00:00:04,000 --> 00:00:05,000\r\n- Bo ‘ldi.\r\n- Ha, kecha-\\Nkunduz\r\n",
        "1\r\n00:00:01,000 --> 00:00:03,000\r\n<i>Бу масалани</i> ўзи\r\nечди, 22 сентябрь\r\n\r\n"
        "2\r\n00:00:04,000 --> 00:00:05,000\r\n- Бўлди.\r\n- Ҳа, кеча-кундуз\r\n",
        5, {},
    ),
    (
        "mend-vtt", "vtt", "cyrillic",
        "WEBVTT\n\n00:01.000 --> 00:03.000\n<v Ali>Bu masa-\nlani o&nbsp;‘zi\nyechdi\n",
        "WEBVTT\n\n00:01.000 --> 00:03.000\n<v Ali>Бу масалани ўзи\nечди\n",
        2, {},
    ),
    (
        "mend-po", "po", "cyrillic",
        'msgid ""\nmsgstr "Language: uz\\n"\n\nmsgid "a"\nmsgstr ""\n"Bu masa-\\n"\n"lani o "\n"‘zi yechdi\\n"\n',
        'msgid ""\nmsgstr "Language: uz@cyrillic\\n"\n\nmsgid "a"\nmsgstr ""\n"Бу маса"\n"лани ў"\n"зи ечди\\n"\n',
        2, {},
    ),
    (
        "mend-json", "json", "cyrillic",
        '{"o ‘zbek": "Bu masa-\\nlani o ‘zi yechdi\\nva", "b": "bo \\u2018yicha", "c": "{0} o ‘quv", "d": "$t(o ‘quv)"}',
        '{"o ‘zbek": "Бу масалани ўзи ечди\\nва", "b": "\\u0431\\u045e\\u0439\\u0438\\u0447\\u0430", "c": "{0} ўқув", "d": "$t(o ‘quv)"}',
        4, {},
    ),
    (
        "mend-terms", "html", "cyrillic", "<p>bo ‘yicha o ‘quv</p>", "<p>bo ‘yicha ўқув</p>", 1, {"protect": ("bo ‘yicha",)},
    ),
    ("mend-nothing", "html", "latin_1995", "<p>Oʻzbekiston boʻyicha kecha-kunduz</p>", "<p>Oʻzbekiston boʻyicha kecha-kunduz</p>", 0, {}),
)
