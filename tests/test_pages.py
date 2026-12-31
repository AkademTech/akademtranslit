"""akademtranslit.documents: HTML pages and EPUB books converted (0.12.0).

The pages of ``page_samples.py`` have what they become written by hand. Every
page is read before and after by ``html.parser``, which shares no code with the
library: the tags, their order and every value that holds no text are the same.
"""

from __future__ import annotations

import html
import io
import json
import random
import re
import sys
import zipfile
from html.entities import html5
from html.parser import HTMLParser
from pathlib import Path

import pytest

from akademtranslit import convert
from akademtranslit.documents import DocumentError, convert_document, document_format, replace_in_document
from akademtranslit.pages import _REFERENCES, _WITH_NO_END, unescape_html

sys.path.insert(0, str(Path(__file__).resolve().parent))

from page_samples import BOOK, PAGES, REFUSED, SAMPLES, epub, package, page  # noqa: E402
from timing import linear  # noqa: E402
from workbook_samples import zipped  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
BY_ID = {sample.id: sample for sample in SAMPLES}
GOOD = [sample for sample in SAMPLES if sample.id not in REFUSED]


def of_page(text: str, target: str = "latin_2026", **options) -> str:
    return convert_document(text.encode("utf-8"), target=target, format="html", **options).data.decode("utf-8")


class Reader(HTMLParser):
    """The tags of a page with their values, and its texts, the texts of a
    paragraph joined."""

    BLOCKS = {"p", "li", "td", "h1", "div", "br", "title", "body"}

    def __init__(self, text: str):
        super().__init__(convert_charrefs=True)
        self.tags: list = []
        self.texts: list = [""]
        self.starts: list = []  # (tag of a paragraph, the place of its text)
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, attrs))
        if tag in self.BLOCKS:
            self.texts.append("")
            self.starts.append((tag, len(self.texts) - 1))

    def handle_endtag(self, tag):
        self.tags.append(("/" + tag, []))
        if tag in self.BLOCKS:
            self.texts.append("")

    def handle_data(self, data):
        self.texts[-1] += data


@pytest.mark.parametrize("name,target,text,expected", PAGES, ids=[one[0] for one in PAGES])
def test_a_page(name, target, text, expected):
    result = convert_document(text.encode("utf-8"), target=target, format="html")
    assert result.data.decode("utf-8") == expected
    assert result.report["format"] == "html" and result.report["parts"] == [] and result.report["warnings"] == []
    assert (result.report["changed"] > 0) == (text != expected)
    # Once more: nothing changes.
    assert of_page(expected, target) == expected


@pytest.mark.parametrize("name,target,text,expected", PAGES, ids=[one[0] for one in PAGES])
def test_only_the_texts_change(name, target, text, expected):
    before, after = Reader(text), Reader(expected)
    assert len(before.tags) == len(after.tags)
    for (tag, old), (other, new) in zip(before.tags, after.tags):
        assert tag == other and [key for key, _ in old] == [key for key, _ in new]
        for (key, a), (_, b) in zip(old, new):
            assert a == b or key in ("title", "alt", "aria-label", "placeholder", "content", "lang", "xml:lang"), (tag, key)


def test_the_golden_inputs_in_a_page():
    """Each is a paragraph, a value, and a paragraph cut by elements at
    random: all three are convert() of it, as html.parser reads them."""
    texts = [case["text"] for case in json.loads((REPO / "golden" / "inputs.json").read_text(encoding="utf-8"))["cases"]]
    texts = [text for text in texts if text and not re.search("[\x00-\x1f\x7f-\x9f\ufffc\ufffe\uffff]", text)]
    rng = random.Random("pages")
    lines = []
    for text in texts:
        cuts = sorted(rng.sample(range(1, len(text)), min(len(text) - 1, rng.choice((1, 3)))))
        pieces = [html.escape(text[a:b]) for a, b in zip([0] + cuts, cuts + [len(text)])]
        lines.append(f'<p>{html.escape(text)}</p><h1 title="{html.escape(text)}">{"<b>".join(pieces)}</h1>')
    for source, target in (("auto", "latin_2026"), ("auto", "cyrillic"), ("cyrillic", "latin_1995"), ("latin_1995", "latin_2026")):
        data = convert_document("\n".join(lines).encode("utf-8"), source, target, format="html", skip_english=False).data
        reader = Reader(data.decode("utf-8"))
        found = [reader.texts[place] for _, place in reader.starts]
        titles = [attrs[0][1] for tag, attrs in reader.tags if tag == "h1"]
        for n, text in enumerate(texts):
            assert found[2 * n] == found[2 * n + 1] == titles[n] == convert(text, source, target), text


def test_the_names_of_references():
    """As HTML has them; those with no ";" are all that it reads so."""
    assert {name: html5[name + ";"] for name in _REFERENCES} == _REFERENCES
    assert {name: ch for name, ch in html5.items() if not name.endswith(";")} == _WITH_NO_END


def test_references_as_html_reads_them():
    texts = ["&copy &copyx &ampx &amp;lt; &lt;b&gt &#65 &#x41g; &#128; &#1114112; &; &&amp;& &#; &#x;", "a&ltb", "&notin;x", "&quot", "&sup1a"]
    for text in texts:
        found, places = unescape_html(text)
        assert found.replace("\ufffc", "∉") == html.unescape(text)
        assert places is None or (len(places) == len(found) + 1 and places[-1] == len(text) and places == sorted(places))


def test_a_page_has_to_be_utf_8():
    text = "<meta charset='windows-1251'><p>Шаҳар"
    for data in (text.encode("utf-8"), "Шаҳар".encode("utf-16"), "Шаар".encode("cp1251"),
                 b"<META HTTP-EQUIV='Content-Type' CONTENT='text/html; charset=\"ISO-8859-1\"'>bog'",
                 b"<?xml version='1.0' encoding='windows-1251'?><html/>"):
        with pytest.raises(DocumentError) as caught:
            convert_document(data, format="html")
        assert caught.value.code == "not-utf-8"
    assert of_page("<meta http-equiv=content-type content='text/html;charset=UTF8'>ш") == "<meta http-equiv=content-type content='text/html;charset=UTF8'>ş"
    with pytest.raises(DocumentError) as caught:
        convert_document(b"<p>shahar", format="html", max_unpacked=8)
    assert caught.value.code == "too-large"


def test_a_text_file_is_not_guessed():
    data = "<!DOCTYPE html><html><p>Шаҳар".encode("utf-8")
    assert document_format(data) is None
    with pytest.raises(DocumentError) as caught:
        convert_document(data)
    assert caught.value.code == "not-a-document"


def test_format():
    data = zipped(BOOK)
    assert convert_document(data, format="epub").data == convert_document(data).data
    with pytest.raises(DocumentError, match="the file is epub, not docx") as caught:
        convert_document(data, format="docx")
    assert caught.value.code == "unsupported-format"
    for wrong in ("doc", "HTML", "", 1):
        with pytest.raises(ValueError, match="unknown format"):
            convert_document(data, format=wrong)


# --- EPUB ---------------------------------------------------------------------------------------


def files(data: bytes) -> dict:
    with zipfile.ZipFile(io.BytesIO(data)) as file:
        assert file.testzip() is None
        first = file.infolist()[0]
        assert (first.filename, first.compress_type) == ("mimetype", zipfile.ZIP_STORED)
        return {name: file.read(name) for name in file.namelist()}


@pytest.mark.parametrize("sample", GOOD, ids=lambda sample: sample.id)
def test_a_book(sample):
    """``mimetype`` stays first and stored; what is not in the report stays."""
    data = zipped(sample.parts)
    result = convert_document(data, sample.source, sample.target)
    before, after = files(data), files(result.data)
    assert list(before) == list(after)
    assert [name for name in before if before[name] != after[name]] == result.report["parts"]
    for name in result.report["parts"]:
        old, new = Reader(before[name].decode("utf-8")), Reader(after[name].decode("utf-8"))
        assert [(tag, [key for key, _ in attrs]) for tag, attrs in old.tags] == [(tag, [key for key, _ in attrs]) for tag, attrs in new.tags]
        for (tag, attrs), (_, others) in zip(old.tags, new.tags):
            assert all(a == b or key in ("lang", "xml:lang") for (key, a), (_, b) in zip(attrs, others)), tag


def test_the_texts_of_a_book():
    after = {name: data.decode("utf-8") for name, data in files(convert_document(zipped(BOOK)).data).items()}
    book = after["OEBPS/kitob.opf"]
    for expected in ("<dc:title>Şahar <!-- - -->qissasi</dc:title>", "<dc:creator>Ғани Чориев</dc:creator>", "<dc:language> uz-Latn </dc:language><dc:language>uz<",
                     'xml:lang="uz-Latn-UZ">&lt;p class="ш"&gt;Çöl haqida&lt;/p&gt;<', "<dc:identifier>шаҳар-1<", 'version="3.0" xml:lang="uz-Latn"'):
        assert expected in book
    assert "<title>Mundarija</title>" in after["OEBPS/nav.xhtml"] and '<a href="боб%201.xhtml">1-bob. Çöl</a>' in after["OEBPS/nav.xhtml"]
    assert '<h1 id="чўл">1-bob. Çöl</h1><p>Bu&nbsp;<b>Toş</b>kent <br/>şahri<a id="p1"/>.</p><p>Köça<br/></p><script src="а.js"/><p>Ariq' in after["OEBPS/боб 1.xhtml"]
    assert "<text>1-bob. Çöl</text>" in after["OEBPS/toc.ncx"] and "<docAuthor><text>Ғани Чориев</text>" in after["OEBPS/toc.ncx"]
    assert 'src="боб%201.xhtml#чўл"' in after["OEBPS/toc.ncx"] and "Ikkinçi bob" in after["text/2.html"]
    assert "Рўйхатда" in after["OEBPS/boshqa.xhtml"] and "шаҳар" in after["OEBPS/rasm.svg"]
    # The labels of the contents are the headings.
    assert after["OEBPS/toc.ncx"].count("1-bob. Çöl") == after["OEBPS/nav.xhtml"].count("1-bob. Çöl") == 1


def test_warnings_of_a_book():
    assert convert_document(zipped(BOOK)).report["warnings"] == [{"code": "signature", "part": "META-INF/signatures.xml"}]
    assert convert_document(zipped(BY_ID["epub-utf-16"].parts)).report["warnings"] == [{"code": "not-utf-8", "part": "OEBPS/1.xhtml"}]


@pytest.mark.parametrize("name", REFUSED)
def test_a_book_that_is_refused(name):
    """DRM, though a font may be encrypted; a book with no contents."""
    with pytest.raises(DocumentError) as caught:
        convert_document(zipped(BY_ID[name].parts))
    assert caught.value.code == REFUSED[name]


# --- properties -----------------------------------------------------------------------------------


def test_a_page_is_never_an_error():
    """Pages with pieces cut out and put in: a result, and only words differ."""
    rng = random.Random("0120")
    pieces = ["<", ">", "&", ";", '"', "'", "/", "=", "<!--", "-->", "<p", "</p>", "<b>", "</b>", "<script>", "</script>", "<title>", "<svg>", "<code>",
              "</code>", "<![CDATA[", "]]>", "<?", "?>", "&#x", "&amp", "&nbsp;", " title='ш'", "\n", "шаҳар", "ма'но", "\U0001f600", "\u0301"]
    changed = 0
    for turn in range(3000):
        text = PAGES[turn % len(PAGES)][2]
        for _ in range(rng.choice((1, 2, 5))):
            at = rng.randrange(len(text) + 1)
            text = text[:at] + rng.choice(pieces) + text[at + rng.choice((0, 0, 1, 9)):]
        if re.search("charset|encoding", text, re.I):
            continue
        target = ("latin_2026", "cyrillic")[turn % 2]
        after = of_page(text, target)
        changed += after != text
        # What is not a letter, an apostrophe or a mark of the text stays.
        # A "<" may be written &lt;, see below.
        keep = re.compile("[<>/=!?\\[\\]{}\\n]")
        assert keep.findall(text.replace("&lt;", "<")) == keep.findall(after.replace("&lt;", "<")), text
        assert after.count("&lt;") >= text.count("&lt;")
    assert changed > 1500


def test_a_less_than_sign_makes_no_tag():
    """Read again, a page has the tags that it had, and each text is convert()
    of the one that it was, however many ``<`` stand in it; the ``<`` that
    would begin no tag stay as they are."""
    rng = random.Random("0180")
    pieces = ["<"] * 8 + ["а<б", "х < у", "5<6", "&lt;", "&#1096;", "&amp;", "шаҳар", "имг src=x", "б>", "Ш", "ў", "ş", "7", " ", " ", ",", "\n", "<b>", "</b>", "<i title='а<б'>",
                                "<p>", "</p>", "<!-- а<б -->", "<title>а<б</title>"]
    written = kept = 0
    for turn in range(3000):
        text = "<p>" + "".join(rng.choices(pieces, k=rng.randint(2, 12)))
        target = ("latin_2026", "latin_1995", "cyrillic")[turn % 3]
        after = of_page(text, target, skip_english=False)
        before, again = Reader(text), Reader(after)
        assert [tag for tag, _ in before.tags] == [tag for tag, _ in again.tags], text
        assert [convert(one, target=target) for one in before.texts] == again.texts, text
        written += after.count("&lt;") - text.count("&lt;")
        kept += len(re.findall("<(?![a-z/!])", after))
    assert written > 900 and kept > 2500


def test_a_word_that_is_replaced_makes_no_tag():
    result = replace_in_document("<p>а<шаҳар, 5<6</p>".encode("utf-8"), {"шаҳар": "script"}, format="html")
    assert result.data.decode("utf-8") == "<p>а&lt;script, 5<6</p>"


@pytest.mark.parametrize("name", (
    "text", "tags", "open", "attributes", "quotes", "comments", "short comments", "open scripts", "scripts", "script comments", "titles", "code", "deleted", "references",
    "ampersands", "less-than", "closing", "svg", "instructions", "declarations", "spaces", "numbers", "runs",
))
def test_pages_are_linear(name):
    one = {
        "text": "шаҳар ҳақида ", "tags": "<b>ш</b>", "open": "<div>", "attributes": "<p title='ш' title=ш a>", "quotes": "<p a=\"'", "comments": "<!-- ш -->",
        "short comments": "<!-->", "open scripts": "<script>", "scripts": "<script></script>", "script comments": "<!--<script>", "titles": "<title>ш</title>",
        "code": "<code>", "deleted": "<del>ш", "references": "&#1096;", "ampersands": "&", "less-than": "<", "closing": "</p>", "svg": "<svg><![CDATA[ш]]>",
        "instructions": "<?php ?>", "declarations": "<!a>", "spaces": "<p   =   ", "numbers": "0", "runs": "ш<i>",
    }[name]

    before = {"script comments": "<script>", "attributes": "", "numbers": "&#"}.get(name, "")
    linear(lambda n: (before + one * (n // len(one))).encode("utf-8"),
           lambda data: convert_document(data, format="html"), 60_000)


def test_only_a_document_error_gets_out_of_a_book():
    rng = random.Random("0120")
    codes = set()
    for _ in range(600):
        parts = dict(BOOK)
        name = rng.choice([key for key in parts if key != "mimetype"])
        text = parts[name]
        a = rng.randrange(len(text))
        parts[name] = text[:a] + rng.choice(("", "<", ">", "&", '"', "]", "<![CDATA[")) + text[a + rng.choice((0, 1, 20)):]
        try:
            convert_document(zipped(parts.items()))
        except DocumentError as error:
            codes.add(error.code)
    assert codes == {"damaged", "encrypted"}


def test_a_small_book():
    """The least that is one: a package document and no page."""
    data = zipped(epub(package("<dc:title>Шаҳар</dc:title>")))
    assert convert_document(data).report["changed"] == 1 and document_format(data) == "epub"
    assert "Şahar" in of_page(page("Шаҳар"))
