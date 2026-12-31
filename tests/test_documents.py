"""akademtranslit.documents: DOCX, PPTX, ODT and ODP converted (0.11.0).

The documents are made here, with :mod:`zipfile`, from the parts of
``document_samples.py``. Two properties are checked on every sample with
readers that share no code with the library, ``zipfile``, ``ElementTree`` and
the regular expressions below: nothing but the texts and the Uzbek language
tags changes, and the runs of a paragraph join to ``convert`` of the paragraph.
"""

from __future__ import annotations

import io
import json
import pickle
import random
import re
import struct
import subprocess
import sys
import warnings
import zipfile
import zlib
from pathlib import Path
from xml.etree import ElementTree

import pytest

from akademtranslit import convert
from akademtranslit import archive as archive_module
from akademtranslit.documents import (
    FORMATS,
    MAX_ENTRIES,
    TEXT_FORMATS,
    WARNINGS,
    DocumentError,
    DocumentResult,
    convert_document,
    document_format,
)

sys.path.insert(0, str(Path(__file__).resolve().parent))

import page_samples  # noqa: E402
import workbook_samples  # noqa: E402
from document_samples import MC, ODF, SAMPLES, A, C, P, W, alternate, ap, docx, odf, ooxml, p, runs, shape, slide  # noqa: E402
from timing import linear  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
BY_ID = {sample.id: sample for sample in SAMPLES}
GOOD = [sample for sample in SAMPLES if not sample.id.startswith(("bad-", "other-"))]
REFUSED = {
    "bad-doctype": "damaged", "bad-tags": "damaged", "bad-end": "damaged", "bad-roots": "damaged",
    "bad-attribute": "damaged", "bad-reference": "damaged", "bad-character": "damaged", "bad-quote": "damaged", "bad-styles": "damaged",
    "bad-main": "damaged", "bad-odt": "damaged", "other-xlsb": "unsupported-format", "other-odg": "unsupported-format",
    "other-zip": "unsupported-format", "other-password": "encrypted",
}


def packed(parts, method=zipfile.ZIP_DEFLATED) -> bytes:
    """A ZIP file of ``parts``; ``mimetype`` is stored, as ODF asks."""
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", method) as file:
        for name, data in parts:
            info = zipfile.ZipInfo(name, (2026, 12, 24, 10, 30, 0))
            info.compress_type = zipfile.ZIP_STORED if name == "mimetype" else method
            info.external_attr = 0o644 << 16
            file.writestr(info, data)
    return out.getvalue()


def unpacked(data: bytes) -> dict:
    with zipfile.ZipFile(io.BytesIO(data)) as file:
        assert file.testzip() is None
        return {info.filename: file.read(info) for info in file.infolist()}


def entry_names(data: bytes) -> list:
    """The names in the central directory of ``data``, a ZIP file with no
    comment, as they are written there. ``zipfile`` is not asked for them: on
    Windows it gives a backslash in a name as a slash."""
    count, at = struct.unpack_from("<H4xI", data, len(data) - 12)
    names = []
    for _ in range(count):
        name, extra, comment = struct.unpack_from("<HHH", data, at + 28)
        names.append(data[at + 46:at + 46 + name].decode("utf-8"))
        at += 46 + name + extra + comment
    return names


def converted(sample) -> DocumentResult:
    return convert_document(packed(sample.parts), sample.source, sample.target, **sample.options)


def part(result: DocumentResult, name: str = "word/document.xml") -> str:
    return unpacked(result.data)[name].decode("utf-8")


def texts(xml: str, tag: str = "w:t") -> list:
    """The texts of the elements ``tag``, as written."""
    return re.findall(f"<{tag}(?: [^>]*)?>([^<]*)</{tag}>", xml)


def paragraphs(xml: str) -> list:
    """The texts of the runs of each paragraph that has no other in it."""
    return [texts(one) for one in re.findall(r"<w:p>.*?</w:p>", xml, re.S)]


# --- A3: a paragraph is converted whole --------------------------------------------------------


def test_words_over_runs_to_latin():
    """The task's examples: the letters of a word go back to their runs."""
    first, second, third, fourth, fifth = paragraphs(part(converted(BY_ID["docx-runs-2026"])))
    assert first == ["Özbek", "iston Respublikasi va ", "Q", "oraqalpoğiston"]
    assert second == ["i", "sh", "oq; ka", "ts", "iya; ma", "sʼ", "ul; şa", "h", "ar; ", "ş", "ol"]
    assert third == ["Ş", "AH", "AR, Ç", "Ö", "L, YO", "Ş", "; ob", "yekt; ", "ye", "r, po", "yezd; alb", "om; ", "sen", "tab", "r"]
    assert fourth == ["Q", "i", "ş", "l", "o", "q", " ", "h", "a", "yo", "t", "i"]
    assert fifth == ["1991-", "yil ", "1-", "sentabr", "; ", "2026", "-yilning 25", "-mart", "i"]
    in_1995 = paragraphs(part(converted(BY_ID["docx-runs-1995"])))
    assert in_1995[1][:3] == ["i", "sʼh", "oq; ka"]
    assert in_1995[2][:6] == ["SH", "AH", "AR, CH", "Oʻ", "L, YO", "SH"]


def test_words_over_runs_to_cyrillic():
    """A letter that comes of two goes whole to the first run."""
    first, second, third, fourth = paragraphs(part(converted(BY_ID["docx-runs-cyrillic"])))
    assert first == ["Ў", "збекистон; ш", "аҳар; ", "ч", "иройли; ғ", "", "алаба; Ў", "", "ЗБЕК; Ш", "АҲАР"]
    assert second == ["конституц", "ия; конституц", "ия; об", "ъект; объе", "кт; компью", "тер; ак", "ция; акц", "ия; автомоб", "иль"]
    assert third == ["я", "нги, Ё", "Ш, йў", "л; е", "р; Ма", "ъ", "но, ", "'бог", "'", " деди"]
    assert fourth == ["Ботсв", "ана ва Ботс", "ванада; XX", "Iда; Micro", "soft ва ", "pH"]


def test_an_abbreviation_over_runs():
    """0.16.0: the list has the abbreviation as a whole, the runs have its letters."""
    first, second, third = map("".join, paragraphs(part(converted(BY_ID["docx-abbreviations"]))))
    assert (first, second, third) == ("ЯТТлар, ЯТТлар", "МЧЖнинг, МЧЖнинг, АҚШга", "РТСга, ДХХ")
    assert paragraphs(part(converted(BY_ID["docx-abbreviations"])))[0][:2] == ["ЯТТ", "лар, Я"]
    first, second = paragraphs(part(converted(BY_ID["docx-abbreviations-1995"])))
    assert "".join(first) == "YTTlar, YTTlar" and first[:2] == ["YTT", "lar, Y"]
    assert "".join(second) == "MÇJning, DXXga"


def test_the_joined_runs_are_convert_of_the_paragraph():
    checked = 0
    for sample in GOOD:
        if not sample.id.startswith(("docx-runs", "docx-date", "docx-fold", "docx-astral", "docx-english", "docx-russian",
                                     "docx-auto", "docx-protect", "docx-unprotected", "docx-same")):
            continue
        options = {"skip_english": True, **sample.options}
        before = paragraphs(dict(sample.parts)["word/document.xml"])
        after = paragraphs(part(converted(sample)))
        assert [len(one) for one in before] == [len(one) for one in after], sample.id
        for old, new in zip(before, after):
            joined = convert("".join(old), sample.source, sample.target, **options)
            if sample.id == "docx-date-space":
                new = [text.replace("\u00a0", " ") for text in new]
            assert "".join(new) == joined, sample.id
            checked += 1
    assert checked >= 40


GOLDEN = [case["text"] for case in json.loads((REPO / "golden" / "inputs.json").read_text(encoding="utf-8"))["cases"]]
# What XML can hold as it is: no control characters.
PLAIN = [text for text in GOLDEN if text and not re.search("[\x00-\x1f\x7f-\x9f\ufffe\uffff]", text)]


@pytest.mark.parametrize("source,target", (
    ("auto", "latin_2026"), ("auto", "latin_1995"), ("auto", "cyrillic"),
    ("latin_1995", "cyrillic"), ("latin_2026", "cyrillic"), ("latin_1995", "latin_2026"), ("cyrillic", "latin_1995"),
))
def test_the_golden_inputs_cut_at_random(source, target):
    """Each golden input is a paragraph, cut into runs at random places: the
    runs of the result join to convert() of it, and none is lost."""
    rng = random.Random(f"{source} {target}")
    assert len(PLAIN) > 1300
    cut, body = [], []
    for text in PLAIN:
        places = sorted(rng.sample(range(1, len(text)), min(len(text) - 1, rng.choice((0, 1, 3, 8, len(text))))))
        pieces = [text[a:b] for a, b in zip([0] + places, places + [len(text)])]
        cut.append(pieces)
        body.append(runs(*(one.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;") for one in pieces)))
    data = packed(docx("".join(f"<w:p>{one}</w:p>" for one in body)))
    root = ElementTree.fromstring(part(convert_document(data, source, target, skip_english=False)))
    space = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    for pieces, paragraph in zip(cut, root.iter(space + "p")):
        result = [one.text or "" for one in paragraph.iter(space + "t")]
        assert len(result) == len(pieces)
        assert "".join(result) == convert("".join(pieces), source, target), pieces


def test_a_space_at_an_edge_is_not_lost():
    """Word drops a space at the edge of a w:t with no xml:space="preserve":
    a date gets a no-break space there. DrawingML and ODF keep the space."""
    dates = paragraphs(part(converted(BY_ID["docx-date-space"])))
    assert dates == [["1991\u00a0", "йил"], ["1991", "\u00a0", "йил"], ["1991", "\u00a0йил"], ["1991 ", "йил"], ["2026 йил", " 25 март"]]
    slides = part(converted(BY_ID["pptx-cyrillic"]), "ppt/slides/slide1.xml")
    assert texts(slides, "a:t") == ["1991 ", "йил; ш", "аҳар"]
    assert "<text:p>ш<text:span>аҳар</text:span>, 1991 <text:span>йил</text:span>" in part(converted(BY_ID["odt-cyrillic"]), "content.xml")


def test_what_ends_a_word():
    xml = part(converted(BY_ID["docx-gaps"]))
    assert texts(xml) == [
        "Tab", "dan", "keyin", "yangi", "qator", "ilmiy", "amaliy", " e", "ilova", "maʼ", "rifat", "ç", "i", "söz", "lar",
        "yer", "1991", "yil",
    ]
    assert xml.count("<w:tab/>") == 2 and xml.count("<w:noBreakHyphen/>") == 2 and xml.count("<w:softHyphen/>") == 1


def test_deleted_and_moved_text_is_converted_on_its_own():
    xml = part(converted(BY_ID["docx-changes"]))
    assert texts(xml, "w:delText") == ["ça", "şa", "har"]
    assert texts(xml) == ["Özbek", "lar", " yurti", "Olma", "çi", "roq", "lar", " çiroq", " bor"]


# --- A4: what is converted, and what is not --------------------------------------------------------


def test_the_parts_of_a_docx():
    sample = BY_ID["docx-parts"]
    result = converted(sample)
    after = {name: data.decode("utf-8") for name, data in unpacked(result.data).items()}
    before = dict(sample.parts)
    for name, expected in {
        "word/document.xml": ["Asosiy matn"], "word/header1.xml": ["Yuqori", " kolontitul"],
        "word/footer1.xml": ["Quyi kolontitul"], "word/footnotes.xml": [" Izoh"], "word/endnotes.xml": ["Sönggi izoh"],
        "word/comments.xml": ["Şarh"], "word/glossary/document.xml": ["Tayyor blok"],
    }.items():
        assert texts(after[name]) == expected
    assert texts(after["word/charts/chart1.xml"], "a:t") == ["Hosil", "dorlik"]
    # The numbers of a chart, its formulas and the codes in the format of its numbers stay.
    assert texts(after["word/charts/chart1.xml"], "c:v") == ["Ğalla", "1-çorak", "12,5 минг"]
    assert texts(after["word/charts/chart1.xml"], "c:f") == texts(before["word/charts/chart1.xml"], "c:f")
    assert texts(after["word/charts/chartex1.xml"], "cx:pt") == ["Çöl", "5 минг"]
    assert texts(after["word/charts/chartex1.xml"], "cx:v") == ["Şamol"]
    assert 'descr="Belgi"' in after["word/drawings/drawing1.xml"]
    assert texts(after["word/diagrams/data1.xml"], "a:t") == ["Boş", "qarma"]
    assert texts(after["word/diagrams/drawing1.xml"], "a:t") == ["Boşqarma"]
    core = after["docProps/core.xml"]
    assert "<dc:title>Hisobot</dc:title><dc:subject>Yillik yakun</dc:subject><dc:creator>Ғани Чориев</dc:creator>" in core
    assert "<cp:keywords>suv<cp:value>ğalla</cp:value></cp:keywords><dc:description>Qisqaça tavsif</dc:description>" in core
    assert "<cp:lastModifiedBy>Ғани</cp:lastModifiedBy><cp:category>Тоифа</cp:category>" in core
    # Names of authors, styles and blocks, and the text of list numbers.
    assert 'w:author="Ғани Чориев" w:initials="ҒЧ"' in after["word/comments.xml"]
    assert 'w:val="Блок"' in after["word/glossary/document.xml"]
    assert 'w:val="Оддий"' in after["word/styles.xml"] and 'w:val="%1-боб"' in after["word/numbering.xml"]
    assert 'w:alias w:val="Сарлавҳа"' in after["word/document.xml"]
    for name in ("word/theme/theme1.xml", "customXml/item1.xml", "docProps/app.xml", "word/embeddings/Sheet1.xlsx"):
        assert after[name] == before[name]
    assert result.report["warnings"] == [
        {"code": "data-binding", "part": "word/document.xml"},
        {"code": "embedded-file", "part": "word/embeddings/Sheet1.xlsx"},
        {"code": "macro", "part": "word/vbaProject.bin"},
        {"code": "signature", "part": "_xmlsignatures/sig1.xml"},
    ]


def test_language_tags():
    after = unpacked(converted(BY_ID["docx-parts"]).data)
    styles = after["word/styles.xml"].decode("utf-8")
    assert '<w:lang w:val="uz-Latn-UZ" w:eastAsia="en-US" w:bidi="ar-SA"/>' in styles and 'w:val="ru-RU"' in styles
    assert 'w:val="uz-Latn-UZ"' in after["word/settings.xml"].decode("utf-8")
    assert 'w:val="uz-Latn"/>' in after["word/numbering.xml"].decode("utf-8")
    slides = part(converted(BY_ID["pptx-parts"]), "ppt/slides/slide1.xml")
    assert "uz-Cyrl" not in slides and 'lang="uz-Latn-UZ" altLang="en-US"' in slides
    odt = part(converted(BY_ID["odt-parts"]), "styles.xml")
    assert 'fo:language="uz" fo:script="Latn" fo:country="UZ" style:rfc-language-tag="uz-Latn-UZ"' in odt
    assert 'fo:language="ru" fo:script="Cyrl"' in odt
    back = docx('<w:p><w:r><w:rPr><w:lang w:val="uz-Latn-UZ"/></w:rPr><w:t>shahar</w:t></w:r></w:p>')
    assert '<w:lang w:val="uz-Cyrl-UZ"/></w:rPr><w:t>шаҳар' in part(convert_document(packed(back), target="cyrillic"))


def test_pictures_text_boxes_formulas_and_captions():
    xml = part(converted(BY_ID["docx-pictures"]))
    assert 'name="Расм 1" descr="Toğ &amp; daryo manzarasi" title="Manzara"' in xml
    assert "name=\"rasm.png\" descr='Qişloq «yöli»'" in xml and 'descr="Matn qutisi"' in xml
    assert texts(xml)[:8] == ["Rasm", "ostida", "Mat", "Quti", "dagi matn", "Quti", "dagi matn", "ndan söng"]
    assert "<m:t>Ў=tezlik</m:t>" in xml
    assert '<w:tblCaption w:val="Aholi"/><w:tblDescription w:val="Şaharlar böyiça"/>' in xml


def test_a_text_box_is_counted_once():
    """mc:Choice and mc:Fallback have the same text: both change, and the
    report counts one (0.12.0)."""
    box = BY_ID["docx-pictures"]
    boxed = converted(box).report
    single = [(name, data if isinstance(data, bytes) else re.sub("<mc:Fallback>.*?</mc:Fallback>", "", data)) for name, data in box.parts]
    assert single != box.parts
    once = convert_document(packed(single)).report
    assert [boxed[key] for key in ("words", "changed", "paragraphs", "ambiguous")] == [
        once[key] for key in ("words", "changed", "paragraphs", "ambiguous")]

    result = converted(BY_ID["docx-versions"])
    assert texts(part(result)) == ["Quti", "Quti", "Suv", "daryo", "daryo", "Suv", "Suv", "köl"] + ["boğ"] * 4 + ["yöl"] * 3 + ["Quti"]
    # Quti, Suv, daryo; the second Suv and köl, which the first version has not; boğ, yöl; Quti outside.
    assert (result.report["words"], result.report["changed"], result.report["paragraphs"]) == (8, 8, 8)


def test_ambiguous_words_of_a_text_box_are_counted_once():
    data = docx(f"<w:p><w:r>{alternate(p('Кons'), p('Кons'))}</w:r></w:p>", namespaces=MC)
    report = convert_document(packed(data)).report
    assert report["words"] == 1 and list(report["ambiguous"].values()) in ([], [1])


def test_the_prompts_of_an_odp():
    """The text of a placeholder in the masters is a prompt, as in PPTX: it
    stays and is not counted (0.12.0)."""
    result = converted(BY_ID["odp-prompts"])
    styles = part(result, "styles.xml")
    for text in (
        "<text:p>Сарлавҳани <text:span>таҳрирлаш</text:span> учун босинг</text:p>", "<text:p>Иккинчи даража</text:p>",
        "<text:p>Изоҳ учун босинг</text:p>", "<svg:title>Sarlavha örni</svg:title>", "<text:p>Şirkat nomi</text:p>",
        "<text:p>Yiğiliş</text:p>",
    ):
        assert text in styles, text
    assert "<text:p>Suv havzasi</text:p>" in part(result, "content.xml")
    assert result.report["words"] == result.report["changed"] == 7 and result.report["paragraphs"] == 4


def test_the_prompts_of_an_odp_by_the_class():
    """The masters LibreOffice writes for a PPTX: a frame or a shape has a
    class and no ``presentation:placeholder``. A header, a footer, a date and
    a page number have a class too, and their text is shown on the slides."""
    result = converted(BY_ID["odp-classes"])
    styles = part(result, "styles.xml")
    assert texts(styles, "text:p") == [
        "Сарлавҳа намунаси", "Матн намунаси", "Иккинчи намуна", "Yuqori satr", "Quyi satr", "24-dekabr", "Bet 1",
        "Кичик сарлавҳа намунаси", "Şirkat nomi", "Изоҳ намунаси",
    ]
    assert 'draw:name="Шакл"' in styles
    # On a slide, the text of a frame with a class is the user's.
    assert texts(part(result, "content.xml"), "text:p") == ["Suv havzasi", "Özbekiston"]
    assert result.report["paragraphs"] == 7
    # The attribute and the class together, each way.
    frame = '<draw:frame {}><draw:text-box><text:p>Сув</text:p></draw:text-box></draw:frame>'.format
    for attributes, prompt in (
        ('presentation:class="title"', True), ('presentation:class="title" presentation:placeholder="true"', True),
        ('presentation:class="title" presentation:placeholder="false"', True), ('presentation:placeholder="true"', True),
        ('presentation:placeholder="false"', False), ("", False), ('presentation:class="footer"', False),
        ('presentation:class="footer" presentation:placeholder="true"', False), ('draw:class="title"', False),
    ):
        data = packed(odf("presentation", "", ("styles.xml", f"<office:document-styles {ODF}><office:master-styles><style:master-page>"
                                               f"{frame(attributes)}</style:master-page></office:master-styles></office:document-styles>")))
        assert texts(part(convert_document(data), "styles.xml"), "text:p") == ["Сув" if prompt else "Suv"], attributes


def test_fields():
    sample = BY_ID["docx-fields"]
    xml = part(converted(sample))
    assert texts(xml, "w:instrText") == texts(dict(sample.parts)["word/document.xml"], "w:instrText")
    assert paragraphs(xml) == [
        ["huj", "jatga havola", " bor"], ["Birinçi bob", "бет 5"], ["Ikkinçi bob"], ["Matn"], ["Bugun ", "24 декабрь", " kuni"],
        ["Чўлпон Ғаниев", "1-rasm"], ["яхши", "ha", " ötdi"],
    ]


def test_field_marks_out_of_place():
    """A field that ends inside its own instruction, marks with no field, and
    a field with no end: the text around them is converted."""
    mark = '<w:fldChar w:fldCharType="{}"/>'.format
    xml = part(convert_document(packed(docx(
        f'<w:p><w:r>{mark("begin")}<w:instrText>PAGE{mark("end")}шаҳар</w:instrText></w:r>{runs("шаҳар")}</w:p>'
        f'<w:p><w:r>{mark("end")}{mark("separate")}</w:r>{runs("қишлоқ")}</w:p>'
        f'<w:p>{runs("дарё")}<w:r>{mark("begin")}</w:r></w:p>'
    ))))
    assert texts(xml) == ["şahar", "qişloq", "daryo"]
    assert f'PAGE{mark("end")}шаҳар</w:instrText>' in xml


def test_the_parts_of_a_pptx():
    result = converted(BY_ID["pptx-parts"])
    after = {name: data.decode("utf-8") for name, data in unpacked(result.data).items()}
    assert texts(after["ppt/slides/slide1.xml"], "a:t") == ["Özbek ", "tili", "Birinçi", "band", "бет 1", "Ğalla"]
    assert 'name="Сарлавҳа 1" descr="Sarlavha"' in after["ppt/slides/slide1.xml"]
    assert 'name="Жадвал" title="Çorak"' in after["ppt/slides/slide1.xml"]
    # The prompt of a placeholder stays in layouts and masters; their own text does not.
    assert texts(after["ppt/slideLayouts/slideLayout1.xml"], "a:t") == ["Сарлавҳа учун босинг", "Içki hujjat"]
    assert texts(after["ppt/slideMasters/slideMaster1.xml"], "a:t") == ["Матн киритинг", "Şirkat nomi"]
    assert texts(after["ppt/notesSlides/notesSlide1.xml"], "a:t") == ["Maʼruzaçi uçun es", "latma"]
    assert texts(after["ppt/comments/comment1.xml"], "p:text") == ["Çiroyli &amp; sodda"]
    assert texts(after["ppt/comments/modernComment1.xml"], "a:t") == ["Yangi şarh"]
    assert 'name="Ғани"' in after["ppt/commentAuthors.xml"]
    assert result.report["warnings"] == [{"code": "embedded-file", "part": "ppt/embeddings/Microsoft_Excel_Sheet1.xlsx"}]


def test_the_parts_of_an_odt():
    result = converted(BY_ID["odt-parts"])
    after = {name: data.decode("utf-8") for name, data in unpacked(result.data).items()}
    content = after["content.xml"]
    for text in (
        "<text:p>Öçirilgan</text:p>", '>Birinçi <text:span text:style-name="T1">bo</text:span>b</text:h>',
        "<text:p>Özbek<text:span>iston</text:span><text:tab/>tab<text:line-break/>qator<text:s text:c=\"2\"/>oraliq <text:a",
        'xlink:href="https://example.uz/ҳужжат"', '>ha<text:bookmark text:name="хатчўп"/>vola</text:a>',
        "<text:p>Söz<text:note ", "<text:note-citation>изоҳ</text:note-citation>", "<text:p>Izoh matni</text:p>", "</text:note>lar",
        "<dc:creator>Ғани</dc:creator><dc:date>2026</dc:date><text:p>Şarh</text:p>",
        " va <text:date>24 декабрь</text:date> kuni <text:author-name>Чўлпон</text:author-name>",
        'draw:name="Расм"', "<svg:title>Manzara</svg:title><svg:desc>Toğ &amp; daryo</svg:desc>", "ostida<text:soft-page-break/>gi",
        "<table:title>Aholi</table:title><table:desc>Şaharlar</table:desc>", "<math:mi>тезлик</math:mi>", ">maydon</loext:content-control>",
    ):
        assert text in content, text
    assert "<text:p>Yuqori <text:page-number>бет 1</text:page-number></text:p>" in after["styles.xml"]
    assert 'style:display-name="Оддий"' in after["styles.xml"]
    assert (
        "<dc:title>Hisobot</dc:title><dc:subject>Yakun</dc:subject><dc:description>Tavsif</dc:description>"
        "<meta:keyword>suv</meta:keyword><meta:initial-creator>Ғани</meta:initial-creator><dc:creator>Ғани</dc:creator>"
    ) in after["meta.xml"]
    assert result.report["warnings"] == [
        {"code": "macro", "part": "Basic/Standard/Module1.xml"},
        {"code": "embedded-file", "part": "Object 1/content.xml"},
        {"code": "embedded-file", "part": "Object 3"},
        {"code": "signature", "part": "META-INF/documentsignatures.xml"},
    ]


# --- A2: nothing else changes ------------------------------------------------------------------------


def blanked(xml: str) -> str:
    """``xml`` without its texts, the values that hold text and the script of
    Uzbek language tags: what may not change."""
    xml = re.sub(">[^<]+<", "><", xml)
    xml = re.sub("""((?:descr|title)=)("[^"]*"|'[^']*')""", r"\1", xml)
    xml = re.sub('(<w:tbl(?:Caption|Description) w:val=)"[^"]*"', r"\1", xml)
    xml = re.sub("uz-(?:Cyrl|Latn)", "uz-", xml)
    return re.sub('(fo:language="uz" fo:script=)"(?:Cyrl|Latn)"', r"\1", xml)


@pytest.mark.parametrize("sample", GOOD, ids=lambda sample: sample.id)
def test_only_the_texts_change(sample):
    data = packed(sample.parts)
    result = convert_document(data, sample.source, sample.target, **sample.options)
    with zipfile.ZipFile(io.BytesIO(data)) as old, zipfile.ZipFile(io.BytesIO(result.data)) as new:
        assert new.testzip() is None
        assert entry_names(result.data) == entry_names(data) == [name for name, _ in sample.parts]
        for before, after in zip(old.infolist(), new.infolist()):
            assert (before.compress_type, before.date_time, before.external_attr, before.create_system) == (
                after.compress_type, after.date_time, after.external_attr, after.create_system)
            x, y = old.read(before), new.read(after)
            if before.filename not in result.report["parts"]:
                assert x == y and before.compress_size == after.compress_size
                continue
            assert x != y
            one, other = ElementTree.fromstring(x), ElementTree.fromstring(y)
            assert [(e.tag, list(e.attrib)) for e in one.iter()] == [(e.tag, list(e.attrib)) for e in other.iter()]
            if sample.id != "docx-escapes":  # it has ">" where the expressions of blanked() do not look for it
                assert blanked(x.decode("utf-8")) == blanked(y.decode("utf-8"))


def test_what_is_written_keeps_its_escapes():
    """References, CDATA sections, comments and quotes: only the words change."""
    sample = BY_ID["docx-escapes"]
    expected = dict(sample.parts)["word/document.xml"]
    for old, new in (
        ("а &lt; б &amp;&#38; &#x49;&#1096;қ > &quot;сув&quot; &apos;", "a &lt; b &amp;&#38; Işq > &quot;suv&quot; &apos;"),
        ("Ша<!-- <w:t> -->ҳар<![CDATA[ & <қишлоқ>]]> ва &#1096;", "Şa<!-- <w:t> -->har<![CDATA[ & <qişloq>]]> va ş"),
        ("аҳар &#x1F600;", "ahar &#x1F600;"),
        ("descr='\"Дарё\" &gt; кўл' title=\"&#1096;аҳар\"", "descr='\"Daryo\" &gt; köl' title=\"şahar\""),
    ):
        assert expected.count(old) == 1
        expected = expected.replace(old, new)
    assert part(converted(sample)) == expected


def test_a_mark_in_a_value_is_escaped():
    """A closing quote written again in a value that has the same quote around it."""
    data = docx("<w:p><w:r><w:drawing><wp:docPr descr='&apos;bog&apos; dedi'/></w:drawing></w:r></w:p>",
                namespaces='xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"')
    assert "descr='&apos;бог&apos; деди'" in part(convert_document(packed(data), target="cyrillic"))


@pytest.mark.parametrize("name", ("docx-same", "docx-empty"))
def test_with_nothing_to_change_the_bytes_are_the_same(name):
    """A document in the target's orthography, or with no text: the same bytes,
    its language tags included."""
    sample = BY_ID[name]
    data = packed(sample.parts)
    result = convert_document(data, sample.source, sample.target)
    assert result.data == data and result.report["parts"] == [] and result.report["changed"] == 0


def test_parts_by_namespace_and_content_type():
    assert texts(part(converted(BY_ID["docx-ns0"])), "ns0:t") == ["Özb", "ek", "tili"]
    strict = part(converted(BY_ID["docx-strict"]), "word/document2.xml")
    assert texts(strict, "t") == ["Da", "ryo", "böyi"] and texts(strict, "other:t") == ["Дарё"]


def test_parts_in_another_encoding_stay():
    sample = BY_ID["docx-encodings"]
    result = converted(sample)
    after = unpacked(result.data)
    names = [f"word/header{n}.xml" for n in range(1, 5)]
    assert result.report["warnings"] == [{"code": "not-utf-8", "part": name} for name in names]
    before = dict(sample.parts)
    assert all(after[name] == before[name] for name in names[:3])


def test_an_entry_that_does_not_change_keeps_its_compressed_bytes():
    """The image is stored in one archive and deflated at level 1 in another."""
    image = bytes(range(256)) * 40
    parts = docx(p("Матн"), ("word/media/image1.png", ""))
    for method, level in ((zipfile.ZIP_STORED, None), (zipfile.ZIP_DEFLATED, 1)):
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as file:
            for name, data in parts[:-1]:
                file.writestr(name, data)
            file.writestr("word/media/image1.png", image, compress_type=method, compresslevel=level)
        data = out.getvalue()
        result = convert_document(data)
        packed_image = image if method == zipfile.ZIP_STORED else data[data.index(b"image1.png") + 10:][:100]
        assert packed_image in result.data and unpacked(result.data)["word/media/image1.png"] == image
        assert texts(part(result)) == ["Matn"]


def test_the_mimetype_of_odf_is_first_and_stored():
    result = converted(BY_ID["odp-parts"])
    assert result.data[:4] == b"PK\x03\x04" and result.data[30:38] == b"mimetype"
    assert result.data[38:].startswith(b"application/vnd.oasis.opendocument.presentation")


def test_entries_written_to_a_stream():
    """zipfile writes the sizes after the data (a data descriptor) when it
    cannot go back; the result has them before it."""

    class Stream(io.RawIOBase):
        def __init__(self):
            self.data = bytearray()

        def writable(self):
            return True

        def write(self, data):
            self.data += bytes(data)
            return len(data)

    stream = Stream()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as file:
        for name, data in docx(p("Матн")):
            file.writestr(name, data)
    data = bytes(stream.data)
    assert struct.unpack_from("<H", data, 6)[0] & 8
    result = convert_document(data)
    assert texts(part(result)) == ["Matn"] and not struct.unpack_from("<H", result.data, 6)[0] & 8


# --- the arguments and the report ------------------------------------------------------------------------


def test_the_report():
    data = packed(docx(p("Тошкент ", "шаҳри, объект") + p("123") + p("Шаҳар https://shahar.uz"), ("docProps/core.xml", "<a/>")))
    report = convert_document(data).report
    assert report == {
        "format": "docx", "parts": ["word/document.xml"], "paragraphs": 2, "words": 5, "changed": 4, "ambiguous": {}, "warnings": [],
    }
    assert list(report) == ["format", "parts", "paragraphs", "words", "changed", "ambiguous", "warnings"]
    latin = packed(docx(p("Kons", "titutsiya va konstitutsiya") + p("'bog'")))
    assert convert_document(latin, target="cyrillic", lexicon=False).report["ambiguous"] == {
        "Konstitutsiya": 1, "konstitutsiya": 1, "bog'": 1}
    given = {warning["code"] for sample in GOOD + workbook_samples.SAMPLES for warning in converted(sample).report["warnings"]}
    assert given == set(WARNINGS)


def test_skip_english_is_on_by_default():
    kept = "The article describes the role of water in the village."
    assert texts(part(converted(BY_ID["docx-english-cyrillic"]))) == [kept, "Сув ҳақида мақола"]
    assert texts(part(converted(BY_ID["docx-english"])))[1:3] == ["The article describes the role of ", "water in the village."]
    assert texts(part(converted(BY_ID["docx-english-converted"])))[0].startswith("Тҳе article")


def test_source_auto_reads_each_paragraph():
    assert texts(part(converted(BY_ID["docx-auto"]))) == ["Исҳоқ ва шаҳар", "Ишоқ ва ғалаба", "Google ва шаҳар"]


def test_the_arguments_are_read_as_convert_reads_them():
    data = packed(docx(p("Matn")))
    with pytest.raises(ValueError, match="unknown source script"):
        convert_document(data, "auto2")
    with pytest.raises(ValueError, match="unknown target script"):
        convert_document(data, target="auto")
    with pytest.raises(TypeError, match="skip_english must be"):
        convert_document(data, skip_english=1)
    with pytest.raises(TypeError, match="data must be bytes"):
        convert_document("Matn")
    with pytest.raises(TypeError, match="data must be bytes"):
        document_format("Matn")
    for value, error in ((0, ValueError), (-1, ValueError), (True, TypeError), (1.5, TypeError), (None, TypeError)):
        with pytest.raises(error, match="max_unpacked must be"):
            convert_document(data, max_unpacked=value)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        convert_document(data, "uz-Latn", "uz-Cyrl")
    assert [(w.category, w.filename) for w in caught] == [(FutureWarning, __file__)]
    for form in (bytearray(data), memoryview(data)):
        assert texts(part(convert_document(form, target="cyrillic"))) == ["Матн"]


def test_document_format():
    good = GOOD + workbook_samples.SAMPLES + [sample for sample in page_samples.SAMPLES if sample.id not in page_samples.REFUSED]
    assert {document_format(packed(sample.parts)) for sample in good} == set(FORMATS) - set(TEXT_FORMATS)
    for sample in good:
        assert document_format(packed(sample.parts)) == sample.id[:sample.id.index("-")]
    for name in ("other-xlsb", "other-odg", "other-zip", "other-password", "bad-main", "bad-odt"):
        assert document_format(packed(BY_ID[name].parts)) is None
    for data in (b"", b"Matn", b"PK\x03\x04", b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1", b"%PDF-1.7"):
        assert document_format(data) is None


@pytest.mark.parametrize("main,kind", (
    ("application/vnd.ms-word.document.macroEnabled.main+xml", "docx"),
    ("application/vnd.openxmlformats-officedocument.wordprocessingml.template.main+xml", "docx"),
    ("application/vnd.openxmlformats-officedocument.presentationml.slideshow.main+xml", "pptx"),
    ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml", "xlsx"),
    ("application/vnd.ms-excel.sheet.macroEnabled.main+xml", "xlsx"),
    ("application/vnd.ms-excel.sheet.binary.macroEnabled.main", None),
))
def test_documents_with_macros_and_templates(main, kind):
    types = (
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        f'<Override ContentType="{main}" PartName="/Main.XML"/></Types>'
    )
    data = packed([("[Content_Types].xml", types), ("main.xml", f"<w:document {W}>{p('Матн')}</w:document>")])
    assert document_format(data) == kind
    if kind == "docx":
        assert texts(part(convert_document(data), "main.xml")) == ["Matn"]


def test_the_module_is_not_loaded_by_the_package(tmp_path):
    script = tmp_path / "loaded.py"
    script.write_text(
        f"import sys\nsys.path.insert(0, {str(REPO / 'src')!r})\nimport akademtranslit\n"
        "print([m for m in ('documents', 'archive', 'markup', 'parts', 'spreadsheets', 'pages', 'texts') if 'akademtranslit.' + m in sys.modules])\n",
        encoding="utf-8",
    )
    done = subprocess.run([sys.executable, "-B", "-I", str(script)], capture_output=True, text=True, check=True)
    assert done.stdout.strip() == "[]"


# --- A6: what is refused ------------------------------------------------------------------------------------


def code(data: bytes, **options) -> str:
    with pytest.raises(DocumentError) as caught:
        convert_document(data, **options)
    assert isinstance(caught.value, ValueError) and str(caught.value)
    return caught.value.code


@pytest.mark.parametrize("name", REFUSED)
def test_a_sample_that_is_refused(name):
    assert {sample.id for sample in SAMPLES} - {sample.id for sample in GOOD} == set(REFUSED)
    assert code(packed(BY_ID[name].parts)) == REFUSED[name]


def test_the_error_can_be_copied():
    error = pickle.loads(pickle.dumps(DocumentError("damaged", "a part")))
    assert (type(error), error.code, str(error)) == (DocumentError, "damaged", "a part")


DATA = packed(docx(p("Матн, шаҳар"), ("word/media/image1.png", "расм" * 50)))
CENTRAL = DATA.index(b"PK\x01\x02")
END = DATA.index(b"PK\x05\x06")


def patched(*changes, data: bytes = DATA) -> bytes:
    out = bytearray(data)
    for at, form, value in changes:
        struct.pack_into(form, out, at, value)
    return bytes(out)


def entry(name: bytes, data: bytes = DATA) -> int:
    """Where the entry ``name`` is in the central directory."""
    return data.index(name, data.index(b"PK\x01\x02")) - 46


IMAGE = entry(b"word/media/image1.png")
DOCUMENT = entry(b"word/document.xml")


@pytest.mark.parametrize("name,data,expected", (
    ("empty", b"", "not-a-document"),
    ("text", "Матн".encode(), "not-a-document"),
    ("pdf", b"%PDF-1.7\n", "not-a-document"),
    ("flat ODF", b'<?xml version="1.0"?><office:document/>', "not-a-document"),
    ("bytes before the archive", b"x" + DATA, "not-a-document"),
    ("OLE", b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + bytes(504), "old-format"),
    ("an empty archive", b"PK\x05\x06" + bytes(18), "unsupported-format"),
    ("only the start", DATA[:200], "damaged"),
    ("the end cut", DATA[:-1], "damaged"),
    ("bytes after the archive", DATA + b"\0", "damaged"),
    ("no central directory", patched((CENTRAL, "<I", 0)), "damaged"),
    ("more entries than there are", patched((END + 8, "<H", 9), (END + 10, "<H", 9)), "damaged"),
    ("fewer entries than there are", patched((END + 8, "<H", 2), (END + 10, "<H", 2)), "damaged"),
    ("two disks", patched((END + 4, "<H", 1)), "damaged"),
    ("the directory out of the file", patched((END + 16, "<I", END)), "damaged"),
    ("ZIP64: the count", patched((END + 8, "<H", 0xFFFF), (END + 10, "<H", 0xFFFF)), "unsupported-format"),
    ("ZIP64: the directory", patched((END + 16, "<I", 0xFFFFFFFF)), "unsupported-format"),
    ("ZIP64: an entry", patched((IMAGE + 24, "<I", 0xFFFFFFFF)), "unsupported-format"),
    ("an encrypted entry", patched((DOCUMENT + 8, "<H", 1)), "encrypted"),
    ("another method", patched((IMAGE + 10, "<H", 12)), "damaged"),
    ("the checksum of the text", patched((DOCUMENT + 16, "<I", 1)), "damaged"),
    ("the checksum of an image", patched((IMAGE + 16, "<I", 1)), "damaged"),
    ("an entry longer than it says", patched((DOCUMENT + 24, "<I", 10)), "too-large"),
    ("an image longer than it says", patched((IMAGE + 24, "<I", 10)), "too-large"),
    ("an entry shorter than it says", patched((DOCUMENT + 24, "<I", 9999)), "damaged"),
    ("compressed data cut", patched((IMAGE + 20, "<I", 5)), "damaged"),
    ("the place of an entry", patched((IMAGE + 42, "<I", 7)), "damaged"),
    ("two entries over the same bytes", patched((IMAGE + 42, "<I", 0)), "damaged"),
    ("another name before the data", DATA.replace(b"word/media/image1.png", b"word/media/image2.png", 1), "damaged"),
    ("two entries of one name", DATA.replace(b"word/media/image1.png", b"word/media/image2.png").replace(
        b"word/document.xml", b"[Content_Types].xml"[:17]), "damaged"),
))
def test_a_file_that_is_refused(name, data, expected):
    assert code(data) == expected


def test_two_entries_of_one_name():
    parts = docx(p("Матн"))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        data = packed(parts + parts[-1:])
    with pytest.raises(DocumentError, match="two entries of one name"):
        convert_document(data)


def test_the_limits():
    size = sum(info.file_size for info in zipfile.ZipFile(io.BytesIO(DATA)).infolist())
    assert convert_document(DATA, max_unpacked=size).report["changed"] == 2
    assert code(DATA, max_unpacked=size - 1) == "too-large"
    many = io.BytesIO()
    with zipfile.ZipFile(many, "w") as file:
        for n in range(MAX_ENTRIES + 1):
            file.writestr(str(n), "")
    assert code(many.getvalue()) == "too-large"


def test_a_bomb_is_not_unpacked():
    """Ten megabytes of zeros in ten kilobytes, said to be 100 bytes: unpacking
    stops at the first piece over the limit."""
    stream = zlib.compressobj(9, zlib.DEFLATED, -15)
    bomb = stream.compress(bytes(10_000_000)) + stream.flush()
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as file:
        for name, data in docx(p("Матн")):
            file.writestr(name, data)
        file.writestr("word/media/image1.png", bomb)
    data = bytearray(out.getvalue())
    at = entry(b"word/media/image1.png", bytes(data))
    struct.pack_into("<H", data, at + 10, 8)
    struct.pack_into("<I", data, at + 24, 100)
    unpacked_sizes = []

    class Watched:
        def __init__(self, *args):
            self.stream = zlib.decompressobj(*args)

        def decompress(self, piece):
            out = self.stream.decompress(piece)
            unpacked_sizes.append(len(out))
            return out

        def __getattr__(self, name):
            return getattr(self.stream, name)

    class Zlib:
        decompressobj = Watched
        crc32, error, MAX_WBITS = zlib.crc32, zlib.error, zlib.MAX_WBITS

    saved, archive_module.zlib = archive_module.zlib, Zlib
    try:
        assert code(bytes(data)) == "too-large"
    finally:
        archive_module.zlib = saved
    assert max(unpacked_sizes) <= 16 * 1024 * 1032


def test_names_are_not_paths(tmp_path, monkeypatch):
    """Names that would leave a folder are copied as they are, and no file is made.

    On Windows, ``zipfile`` writes a backslash in a name as a slash, so it is
    put in the bytes; for the names of the result see ``entry_names``."""
    monkeypatch.chdir(tmp_path)
    names = ["../../a.txt", "/etc/b", "C:/c", "d/", "қ.txt"]
    data = packed(docx(p("Матн"), *((name, "") for name in names)))
    assert data.count(b"C:/c") == 2  # in the two headers of the entry
    result = convert_document(data.replace(b"C:/c", b"C:\\c"))
    names[2] = "C:\\c"
    entries = archive_module.read_archive(result.data, len(result.data) * 10)
    assert [entry.name for entry in entries] == entry_names(result.data)
    assert entry_names(result.data)[2:] == names and list(tmp_path.iterdir()) == []


def test_only_a_document_error_gets_out():
    """Bytes changed at random, in the archive and in the XML: either a
    document or a DocumentError, never another exception."""
    rng = random.Random(20261224)
    codes = {}
    sources = [packed(BY_ID[name].parts, method) for name in ("docx-fields", "docx-escapes", "odt-parts", "pptx-parts")
               for method in (zipfile.ZIP_DEFLATED, zipfile.ZIP_STORED)]
    for n in range(4000):
        data = bytearray(rng.choice(sources))
        for _ in range(rng.choice((1, 1, 2, 5))):
            at = rng.randrange(len(data))
            action = rng.randrange(4)
            if action == 0:
                data[at] = rng.randrange(256)
            elif action == 1:
                data[at] ^= 1 << rng.randrange(8)
            elif action == 2:
                del data[at:at + rng.randrange(1, 40)]
            else:
                data[at:at] = data[at:at + 20]
        try:
            convert_document(bytes(data))
            codes["-"] = codes.get("-", 0) + 1
        except DocumentError as error:
            codes[error.code] = codes.get(error.code, 0) + 1
    assert codes["damaged"] > 1000 and set(codes) <= {
        "-", "damaged", "not-a-document", "too-large", "encrypted", "unsupported-format"}


def test_only_a_document_error_gets_out_of_the_xml():
    """The same, with the checksums right: the text of a part is changed."""
    rng = random.Random(1224)
    pieces = ["<", ">", "&", ";", '"', "'", "/", "=", "<w:p>", "</w:p>", "<w:t>", "</w:t>", "<!--", "-->", "<![CDATA[", "]]>", "<?", "?>",
              "xmlns:w='x'", "&#x", "&#1096;", "\0", "\ud7ff", "\u0301", " ", "<w:fldChar w:fldCharType=\"end\"/>", "<a:fld/>", "</w:r>"]
    good = 0
    for n in range(3000):
        name = rng.choice(("docx-fields", "docx-escapes", "docx-pictures", "docx-changes"))
        parts = list(BY_ID[name].parts)
        text = parts[1][1]
        for _ in range(rng.choice((1, 2, 4))):
            at = rng.randrange(len(text))
            text = text[:at] + rng.choice(pieces) + text[at + rng.choice((0, 0, 1, 9)):]
        parts[1] = (parts[1][0], text)
        try:
            convert_document(packed(parts))
            good += 1
        except DocumentError as error:
            assert error.code == "damaged"
    assert 100 < good < 2900


# --- linear time ----------------------------------------------------------------------------------------------

LONG = {
    "one paragraph": lambda n: docx(p("шаҳар ҳақида " * (n // 13))),
    "a paragraph of runs": lambda n: docx("<w:p>" + "<w:r><w:t>шаҳ</w:t></w:r>" * (n // 4) + "</w:p>"),
    "long words of runs": lambda n: docx(
        "<w:p>" + ("<w:r><w:t>ш</w:t></w:r>" * 60 + "<w:r><w:tab/></w:r>") * (n // 600) + "</w:p>"),
    "a long tag": lambda n: docx(f'<w:p w:a="{"б" * n}">{p("шаҳар")[5:]}'),
    "a tag of attributes": lambda n: docx("<w:p" + " a='б'" * (n // 4) + f'>{p("шаҳар")[5:]}'),
    "a tag with no end": lambda n: docx("<w:p a='" + '"' * n),
    "elements in one another": lambda n: docx("<w:p>" * (n // 8) + "</w:p>" * (n // 8)),
    "namespaces in one another": lambda n: docx(
        "".join(f'<a xmlns:x{k}="u">' for k in range(n // 16)) + "</a>" * (n // 16)),
    "references": lambda n: docx(p("&#1096;а" * (n // 8))),
    "combining marks": lambda n: docx(p("ш\u0306" + "\u0301\u0316" * (n // 2) + "и\u0306")),
    "open fields": lambda n: docx("<w:p>" + '<w:r><w:fldChar w:fldCharType="begin"/></w:r>' * (n // 16) + "</w:p>"),
    "many versions": lambda n: docx(
        "<mc:AlternateContent>" + f"<mc:Choice>{p('шаҳар')}</mc:Choice>" * (n // 60) + "<mc:Choice/>" * (n // 60)
        + "</mc:AlternateContent>", namespaces=MC),
    "versions in one another": lambda n: docx(
        f"<mc:AlternateContent><mc:Choice>{p('шаҳар')}" * (n // 60) + "</mc:Choice></mc:AlternateContent>" * (n // 60),
        namespaces=MC),
}


@pytest.mark.parametrize("name", LONG)
def test_convert_document_is_linear(name):

    def run(data: bytes) -> None:
        try:
            convert_document(data)
        except DocumentError:
            pass

    linear(lambda n: packed(LONG[name](n)), run, 60_000)


def test_a_million_letters_and_100_000_runs():
    """One paragraph of each. No time is compared here: a quadratic algorithm
    would take minutes."""
    letters = "шаҳар ҳақида " * 77_000
    result = convert_document(packed(docx(p(letters))))
    assert "".join(texts(part(result))) == "şahar haqida " * 77_000
    result = convert_document(packed(docx("<w:p>" + "<w:r><w:t>ш</w:t></w:r><w:r><w:t>аҳар </w:t></w:r>" * 50_000 + "</w:p>")))
    assert texts(part(result)) == ["ş", "ahar "] * 50_000
    # One word over all the runs: longer than a word is, so the first run has it.
    result = convert_document(packed(docx("<w:p>" + "<w:r><w:t>ш</w:t></w:r>" * 100_000 + "</w:p>")))
    assert texts(part(result)) == ["ş" * 100_000] + [""] * 99_999


def test_many_combining_marks_are_left_as_they_are():
    """More than 100 in one run, which no language has: the paragraph stays."""
    text = "ша" + "\u0301" * 101 + "ҳар"
    assert texts(part(convert_document(packed(docx(p(text) + p("шаҳар")))))) == [text, "şahar"]
    text = "ша" + "\u0301" * 100 + "ҳар"
    assert texts(part(convert_document(packed(docx(p(text)))))) == [convert(text)]
