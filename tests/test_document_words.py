"""document_texts and replace_in_document of akademtranslit.documents (0.14.0).

Both read a document as convert_document does, so its samples are theirs. On
every one of them: the texts are those that the report of convert_document
counts, with the same words; after a replacement they are what a replacement in
the texts gives, by a rule of this file that shares no code with the library;
and the replacement made back gives the file as it was, byte for byte.
"""

from __future__ import annotations

import html
import io
import random
import re
import sys
import unicodedata
import zipfile
from pathlib import Path

import pytest

from akademtranslit import WordList, convert, convert_detailed, segments, suggest_spelling
from akademtranslit.documents import (
    FORMATS,
    DocumentError,
    DocumentResult,
    convert_document,
    document_texts,
    replace_in_document,
)
from akademtranslit.spreadsheets import _given
from akademtranslit.tables import SCRIPTS

sys.path.insert(0, str(Path(__file__).resolve().parent))

import document_samples  # noqa: E402
import page_samples  # noqa: E402
import program_workbooks  # noqa: E402
import text_samples  # noqa: E402
import workbook_samples  # noqa: E402
from document_samples import MC, P, W, alternate, ap, docx, field, instruction, odf, ooxml, p, runs, shape, slide  # noqa: E402
from page_samples import epub, package, page  # noqa: E402
from test_documents import LONG, packed, part, unpacked  # noqa: E402
from timing import linear  # noqa: E402
from workbook_samples import cells, formula, ods, ods_cell, shared, sheet, workbook, xlsx  # noqa: E402

LETTER = re.compile(r"[^\W\d_]")

# (id, format or None, the bytes, the arguments of convert_document)
FILES = [
    (sample.id, None, packed(sample.parts), {"source": sample.source, "target": sample.target, **sample.options})
    for sample in document_samples.SAMPLES + workbook_samples.SAMPLES + program_workbooks.SAMPLES + page_samples.SAMPLES
]
FILES += [(f"html-{name}", "html", text.encode("utf-8"), {"target": target}) for name, target, text, _ in page_samples.PAGES]
FILES += [(f"{form}-{name}", form, text.encode("utf-8"), {"target": target}) for name, form, target, text, *_ in text_samples.TEXTS]
FILES += [(f"{form}-{name}", form, text.encode("utf-8"), {}) for name, form, text, *_ in text_samples.REFUSED]


def refused(call) -> tuple:
    try:
        call()
    except DocumentError as error:
        return error.code, str(error)
    return ()


REFUSED = {name: found for name, form, data, options in FILES if (found := refused(lambda: convert_document(data, format=form, **options)))}
GOOD = [file for file in FILES if file[0] not in REFUSED]
IDS = [file[0] for file in GOOD]
BY_ID = {file[0]: file for file in GOOD}


def test_every_format_has_samples():
    assert {convert_document(data, format=form).report["format"] for _, form, data, _ in GOOD} == set(FORMATS)
    assert len(GOOD) > 130 and len(REFUSED) > 40


# --- the texts --------------------------------------------------------------------------------------

# What is marked as deleted, which convert_document converts on its own.
DELETED = {"docx-changes": ["ча\tшаҳар", "чироқ"], "html-deleted": ["ҳар"]}
# How many words of formulas convert_document converts (0.18.0): they are in no text of the list.
IN_FORMULAS = {"docx-pictures": 1, "docx-formulas": 38, "docx-formulas-latin": 11, "pptx-formulas": 2, "xlsx-equations": 1}


def given_texts(data: bytes, options: dict) -> list:
    """The texts that only the formulas of a workbook give, or the formats of
    numbers have (0.18.0), each once: they are in no text of the list either."""
    out = {}
    for name, content in unpacked(data).items() if data[:2] == b"PK" else ():
        text = content.decode("utf-8", "replace") if name.endswith(".xml") else ""
        for found in re.findall(r"<(?:s:)?(?:f|calculatedColumnFormula|totalsRowFormula)(?: [^>]*)?>([^<]*)<", text) if "/worksheets/" in name or "/tables/" in name else ():
            found = html.unescape(found)
            out.update((found[at:end].replace('""', '"'), None) for at, end, _ in _given(found, False))
        for found in re.findall('table:formula=(?:"([^"]*)"|\'([^\']*)\')', text):
            found = html.unescape("".join(found))
            out.update((found[at:end].replace('""', '"'), None) for at, end, _ in _given(found, True))
        for found in re.findall('formatCode="([^"]*)"|<c:formatCode>([^<]*)<', text):
            code = html.unescape("".join(found))
            texts = re.findall('[\\\\_*].|\\[[^\\]]*\\]|"([^"]+)"', code)
            if len(convert(code, target=options.get("target", "latin_2026"))) < 256:  # else it stays
                out.update((one, None) for one in texts if one)
        out.update((html.unescape(re.sub("<!--.*?-->", "", one)), None) for one in re.findall("<number:text>(.*?)</number:text>", text))
    return list(out)


def word_count(text: str, options: dict) -> int:
    given = {"skip_english": True, **options}
    source, target = given.pop("source", "auto"), given.pop("target", "latin_2026")
    given.pop("max_unpacked", None)
    return sum(LETTER.search(word.source) is not None for word in convert_detailed(text, source, target, **given))


@pytest.mark.parametrize("name", IDS)
def test_the_texts_are_those_that_convert_document_counts(name):
    """As many as its paragraphs, with as many words as it finds in them."""
    _, form, data, options = BY_ID[name]
    texts = document_texts(data, format=form)
    report = convert_document(data, format=form, **options).report
    deleted = DELETED.get(name, [])
    assert len(texts) + len(deleted) == report["paragraphs"]
    given = [text for text in given_texts(data, options) if text not in texts]
    assert sum(word_count(text, options) for text in texts + deleted + given) + IN_FORMULAS.get(name, 0) == report["words"]
    assert all(LETTER.search(text) for text in texts)


@pytest.mark.parametrize("name", IDS)
def test_the_words_of_the_report_are_those_of_the_texts(name):
    """The report of replace_in_document: a passage in English is not one word there."""
    _, form, data, _ = BY_ID[name]
    texts = document_texts(data, format=form)
    report = replace_in_document(data, {}, format=form).report
    assert list(report) == ["format", "parts", "paragraphs", "words", "changed", "replaced", "warnings"]
    assert report["paragraphs"] == len(texts)
    assert report["parts"] == [] and report["changed"] == 0 and report["replaced"] == {}
    assert report["words"] == sum(word_count(text, {"skip_english": False}) for text in texts)


@pytest.mark.parametrize("word", ["ўзбек", "özbek", "майдон", "ЙЎЛ", "bugʻdoй"])
def test_a_letter_written_as_two_characters(word):
    """A word is found whichever way it is given, and counted as the document has it (0.15.0)."""
    apart = unicodedata.normalize("NFD", word)
    assert apart != word
    data = f"<p>{apart}, {word} {apart}\u0301 {apart}lar</p>".encode()
    for key in (word, apart):
        result = replace_in_document(data, {key: "X"}, format="html")
        assert result.data.decode() == f"<p>X, X {apart}\u0301 {apart}lar</p>"
        assert result.report["replaced"] == {apart: 1, word: 1} and result.report["changed"] == 2
    # Each of them as it is given, when both are.
    result = replace_in_document(data, {word: "X", apart: "Y"}, format="html")
    assert result.data.decode() == f"<p>Y, X {apart}\u0301 {apart}lar</p>"


def test_the_texts_of_a_docx():
    assert document_texts(packed(docx(document_samples.CYRILLIC_RUNS)))[:2] == [
        "Ўзбекистон Республикаси ва Қорақалпоғистон", "исҳоқ; кация; масъул; шаҳар; шол",
    ]
    assert document_texts(BY_ID["docx-gaps"][2]) == [
        "Таб\tдан\nкейин\nянги\tқатор", "илмий-амалий е-илова", "маърифатчи", "сўз лар ер", "1991\tйил",
    ]


def test_a_text_begins_where_its_first_letter_is():
    """The paragraph, then the alternative text of the picture that is in it,
    then a text box; and a text box that a paragraph begins with is before it."""
    assert document_texts(BY_ID["docx-pictures"][2]) == [
        "Расм остида", "Тоғ & дарё манзараси", "Манзара", "Қишлоқ «йўли»", "Мат  ндан сўнг", "Матн қутиси", "Қутидаги матн",
        "Аҳоли", "Шаҳарлар бўйича", "Шаҳар", "Формула   эса",
    ]
    box = "<w:p><w:r>" + alternate(p("Қути")) + "</w:r>" + runs("Абзац") + "</w:p>"
    assert document_texts(packed(docx(box, namespaces=MC))) == ["Қути", "Абзац"]


def test_a_text_box_is_in_the_list_once():
    assert document_texts(BY_ID["docx-versions"][2]) == ["Қути", "Сув", "дарё", "Сув", "кўл", "боғ", "йўл", "Қути"]


def test_what_is_not_text():
    """Deleted text, instructions and kept results of fields, formulas."""
    assert document_texts(BY_ID["docx-changes"][2]) == ["Ўзбеклар юрти", "Олмалар чироқ бор"]
    assert [" ".join(text.split()) for text in document_texts(BY_ID["docx-fields"][2])] == [
        "ҳужжатга ҳавола бор", "Биринчи боб", "Иккинчи боб", "Матн", "Бугун куни", "1-расм", "ҳа ўтди",
    ]
    assert not any("тезлик" in text for text in document_texts(BY_ID["docx-pictures"][2]))
    assert document_texts(b"<p>\xd0\xa8\xd0\xb0<del>\xd2\xb3\xd0\xb0\xd1\x80</del>\xd1\x80</p>", format="html") == ["Шар"]


def test_the_texts_of_a_workbook_once_and_no_formulas():
    book = packed(xlsx(workbook("Ҳисобот"), [sheet(
        cells(0, 1, 0, 0) + formula("A9", 'COUNTIF(A1:A4,"Тош*")&amp;"матн"', "Тошкент", "str"),
    )], shared("Тошкент", "Самарқанд")))
    assert document_texts(book) == ["Тошкент", "Самарқанд"]


def test_the_workbook_of_a_chart_is_not_read_twice():
    """Its texts are in the chart."""
    data = BY_ID["docx-chart-workbook"][2]
    inside = next(content for entry, content in unpacked(data).items() if entry.endswith(".xlsx"))
    texts = document_texts(data)
    assert set(document_texts(inside)) & set(texts) and len(texts) == len(set(texts))


def test_the_texts_of_a_book_and_of_text_files():
    assert document_texts(BY_ID["epub-book"][2])[:4] == ["Шаҳар қиссаси", '<p class="ш">Чўл ҳақида</p>', "Мундарижа", "1-боб. Чўл"]
    srt = "1\n00:00:01,000 --> 00:00:02,500\nKeling, <i>ko</i>'chat\nekaylik\n"
    assert document_texts(srt.encode(), format="srt") == ["Keling, ko'chat ekaylik"]
    po = 'msgid ""\nmsgstr "Language: uz\\n"\n\n#~ msgid "a"\nmsgid "Open"\nmsgstr "Faylni "\n"och\\n"\n'
    assert document_texts(po.encode(), format="po") == ["Faylni och\n"]
    messages = '{"@@locale": "uz", "til": "uz_Cyrl", "a": "Salom, \\u0448\\u0430\\u04b3\\u0430\\u0440", "b": [1, "$t(kalit) so\'z"], "@a": {"description": "matn"}}'
    assert document_texts(messages.encode(), format="json") == ["Salom, шаҳар", "\ufffc so'z"]


# --- a replacement --------------------------------------------------------------------------------------

# A word of this file's own rule: letters with no other letter, digit, mark or
# apostrophe beside them, nor after a soft hyphen. A letter may be two
# characters, if there is one for it (0.15.0).
JOINS = "\\w'\u2018\u2019\u02bb\u02bc`\u00b4\u02b9\u0300-\u036f"
WORD = re.compile(f"(?<![{JOINS}])(?<![{JOINS}]\u00ad)(?:[^\\W\\d_][\u0300-\u036f]*)+(?!\u00ad*[{JOINS}])")


def words_of(text: str) -> list:
    """The words of ``text`` by that rule, outside what is protected."""
    found = [match.group() for piece, kind in pieces(text) if kind is None for match in WORD.finditer(piece)]
    return [word for word in found if unicodedata.normalize("NFC", word).isalpha()]


def substituted(text: str, table: dict) -> str:
    """``text`` with the words of ``table`` replaced, outside what is
    protected. The table has each word in every spelling that the text has."""
    return "".join(
        piece if kind is not None else WORD.sub(lambda match: table.get(match.group(), match.group()), piece)
        for piece, kind in pieces(text)
    )


def pieces(text: str):
    """The pieces of ``text`` that are protected, and those between them with
    a character of what is beside each, so that a word at the edge is seen."""
    return [(text[a:b], kind) for a, b, kind in spans(text)]


def spans(text: str) -> list:
    found, at = [], 0
    for piece in segments(text):
        value, kind = piece[0], piece[1]
        found.append((at, at + len(value), None if kind in (None, "text") else kind))
        at += len(value)
    return found


def some_words(texts: list) -> dict:
    """Every second word of ``texts``, in all the spellings that they have of
    it, and a longer one for each that no other is."""
    words = {word for text in texts for word in words_of(text)}
    chosen = sorted({unicodedata.normalize("NFC", word) for word in words})[::2]
    return {word: word + ("QX" if word.isupper() else "qx") for word in sorted(words) if unicodedata.normalize("NFC", word) in chosen}


@pytest.mark.parametrize("name", IDS)
def test_the_texts_after_a_replacement(name):
    """What a replacement in the texts gives; the counts; and what is made
    back is the document as it was."""
    _, form, data, _ = BY_ID[name]
    texts = document_texts(data, format=form)
    table = some_words(texts)
    result = replace_in_document(data, table, format=form)
    report = result.report
    assert isinstance(result, DocumentResult)
    assert document_texts(result.data, format=form) == [substituted(text, table) for text in texts]
    assert report["changed"] == sum(report["replaced"].values())
    found = [word for text in texts for word in words_of(text)]
    assert report["replaced"] == {word: found.count(word) for word in table if word in found}
    assert (result.data == data) == (not report["changed"])
    back = replace_in_document(result.data, {new: word for word, new in table.items()}, format=form)
    assert back.report["replaced"] == {table[word]: count for word, count in report["replaced"].items()}
    if form is not None:
        assert unescaped(back.data) == unescaped(data)
    else:
        assert files(back.data) == files(data)


def unescaped(data: bytes) -> str:
    """A text with its references and escapes read: in a word that is replaced
    a letter is written as it is, and in JSON by its number where the file has
    no other letter than those of ASCII."""
    text = html.unescape(data.decode("utf-8"))
    return re.sub(r"\\u([0-9a-fA-F]{4})", lambda match: chr(int(match.group(1), 16)), text)


def files(data: bytes) -> list:
    """What is in a ZIP file, in order, that of a workbook in it too; without
    what asks Excel for a calculation."""
    out = []
    for name, content in unpacked(data).items():
        if zipfile.is_zipfile(io.BytesIO(content)):
            content = files(content)
        elif b"&#" in content:
            content = unescaped(content)
        elif name == "xl/workbook.xml":
            content = re.sub(rb"<(?:\w+:)?calcPr[^>]*>", b"", content)
        out.append((name, content))
    return out


@pytest.mark.parametrize("name", IDS)
def test_what_is_not_there_changes_nothing(name):
    _, form, data, _ = BY_ID[name]
    texts = " ".join(document_texts(data, format=form))
    table = {"yoʻqsoʻz": "bor", "йўқсўз": "бор"}
    assert not any(word in texts for word in table)
    result = replace_in_document(data, table, format=form)
    assert result.data == data and result.report["parts"] == [] and result.report["replaced"] == {}


@pytest.mark.parametrize("name", list(REFUSED))
def test_the_errors_are_those_of_convert_document(name):
    _, form, data, _ = next(file for file in FILES if file[0] == name)
    assert refused(lambda: document_texts(data, format=form)) == REFUSED[name]
    assert refused(lambda: replace_in_document(data, {"а": "б"}, format=form)) == REFUSED[name]


@pytest.mark.parametrize("name", IDS)
def test_before_and_after_convert_document(name):
    """The texts of a converted document are the converted texts, and a
    document with replaced words converts as any other."""
    _, form, data, options = BY_ID[name]
    texts = document_texts(data, format=form)
    given = {"skip_english": True, **options}
    source, target = given.pop("source", "auto"), given.pop("target", "latin_2026")
    after = document_texts(convert_document(data, format=form, **options).data, format=form)
    if not (name.startswith(("xlsx", "ods", "docx-date-space")) or "date" in name):  # a text that stays; a space that Word keeps
        given.pop("max_unpacked", None)
        assert after == [convert(text, source, target, **given) for text in texts]
    table = some_words(after)
    once = replace_in_document(convert_document(data, format=form, **options).data, table, format=form)
    assert once.report["changed"] == sum(once.report["replaced"].values())
    again = convert_document(replace_in_document(data, some_words(texts), format=form).data, format=form, **options)
    if name != "xlsx-long":  # the title of a message is longer than Excel takes, and is not counted
        assert again.report["paragraphs"] == len(texts) + len(DELETED.get(name, []))


# --- which words ----------------------------------------------------------------------------------------


def in_page(text: str, words: dict) -> str:
    return replace_in_document(text.encode(), words, format="html").data.decode()


def test_a_whole_word_in_this_spelling():
    words = {"xafta": "hafta"}
    for text, expected in (
        ("xafta", "hafta"),
        ("Bu xafta, xafta. (xafta) «xafta» 'xafta' xafta!", "Bu hafta, hafta. (hafta) «hafta» 'hafta' hafta!"),
        ("Xafta XAFTA xaftalik haftaxafta", "Xafta XAFTA xaftalik haftaxafta"),
        ("xafta-xafta, 2-xafta, xafta/kun", "hafta-hafta, 2-hafta, hafta/kun"),
        ("xafta2 2xafta xafta_kun", "xafta2 2xafta xafta_kun"),
        ("xafta\u00adlik xaf\u00adta xafta\u0301 a\u200bxafta", "xafta\u00adlik xaf\u00adta xafta\u0301 a\u200bxafta"),
        ("\u00adxafta\u00ad \u200exafta\u200f", "\u00adhafta\u00ad \u200ehafta\u200f"),
        ("https://xafta.uz/xafta xafta@xafta.uz {xafta} xafta", "https://xafta.uz/xafta xafta@xafta.uz {xafta} hafta"),
        ("хафта", "хафта"),
    ):
        assert in_page(text, words) == expected, ascii(text)


def test_the_three_orthographies():
    assert in_page("Bu kitop, bu kitoplar", {"kitop": "kitob"}) == "Bu kitob, bu kitoplar"
    assert in_page("Şahar, şaxar, şaxarlar", {"şaxar": "şahar"}) == "Şahar, şahar, şaxarlar"
    assert in_page("Албом, албомлар, АЛБОМ", {"Албом": "Альбом", "АЛБОМ": "АЛЬБОМ"}) == "Альбом, албомлар, АЛЬБОМ"
    assert {convert("sinov", "latin_1995", script) for script in SCRIPTS} == {"sinov", "синов"}


def test_an_apostrophe_in_any_of_its_characters():
    """``o'zbek`` is written in many ways, and all are one word (0.15.0; in
    0.14.0 a word was the one that was given). A word without the mark is another."""
    text = "o'gil o\u02bbgil o\u2018gil o`gil O'gil ogil"
    for key in ("o'gil", "o\u02bbgil", "o\u2019gil"):
        result = replace_in_document(text.encode(), {key: "o\u02bbg\u02bbil"}, format="html")
        assert result.data.decode() == "o\u02bbg\u02bbil o\u02bbg\u02bbil o\u02bbg\u02bbil o\u02bbg\u02bbil O'gil ogil"
        assert result.report["replaced"] == {"o'gil": 1, "o\u02bbgil": 1, "o\u2018gil": 1, "o`gil": 1}
    assert in_page("jam jam\u02bc", {"jam": "zam"}) == "zam jam\u02bc"
    assert in_page("tog tog' 'tog'", {"tog": "to\u02bbg"}) == "to\u02bbg tog' 'to\u02bbg'"
    assert in_page("ma'no ma\u02bcno ma`no mano", {"ma\u2019no": "mazmun"}) == "mazmun mazmun mazmun mano"
    # The mark and a letter of two characters in one word.
    assert in_page("bug'doи\u0306", {"bug\u02bbdoй": "arpa"}) == "arpa"


def test_the_marks_alone_can_be_made_right():
    """What is right already is not written again, nor counted."""
    result = replace_in_document("o'quv o\u2018quv o\u02bbquv".encode(), {"o'quv": "o\u02bbquv"}, format="html")
    assert result.data.decode() == "o\u02bbquv o\u02bbquv o\u02bbquv"
    assert result.report["replaced"] == {"o'quv": 1, "o\u2018quv": 1} and result.report["changed"] == 2


def test_two_keys_for_one_word():
    """Each is found as it is given. For another spelling both would do: it is
    replaced if they are to be written alike, and stays if not."""
    text = "o'gil o\u02bbgil o`gil"
    assert in_page(text, {"o'gil": "a", "o\u02bbgil": "b"}) == "a b o`gil"
    assert in_page(text, {"o'gil": "a", "o\u02bbgil": "a"}) == "a a a"
    assert in_page(text, {"o'gil": "a", "o\u02bbgil": "b", "o\u2019gil": "a"}) == "a b o`gil"
    # A word that is given as its own replacement stays, and is no key for the others.
    assert in_page(text, {"o'gil": "a", "o\u02bbgil": "o\u02bbgil"}) == "a o\u02bbgil a"
    assert in_page(text, {"o\u02bbgil": "o\u02bbgil"}) == text


def test_every_word_that_suggest_spelling_names_can_be_replaced():
    """The two cut a text into the same words."""
    words = WordList(["patsiyent", "ta\u02bcqib", "nitroglitserin"])
    text = "Patsient (patsient) 'taqib' nitrogliserin-patsient, Taqibda; https://taqib.uz patsientlar"
    found = suggest_spelling(text, words)
    chosen = {item.word: item.suggestions[0] for item in found}
    result = replace_in_document(text.encode(), chosen, format="html")
    assert result.data.decode() == (
        "Patsiyent (patsiyent) 'ta\u02bcqib' nitroglitserin-patsiyent, Ta\u02bcqibda; https://taqib.uz patsiyentlar"
    )
    assert result.report["changed"] == len(found) == 7


def test_each_word_is_looked_at_once():
    assert in_page("a b a", {"a": "b", "b": "a"}) == "b a b"
    assert in_page("a a", {"a": "a a"}) == "a a a a"
    assert in_page("a", {"a": "a"}) == "a"


def test_a_key_that_is_no_word_is_not_found():
    for word in ("ikki so'z", "xafta-xafta", "12", "xafta2", " xafta", "-"):
        assert in_page("ikki so'z xafta-xafta 12 xafta2 -", {word: "x"}) == "ikki so'z xafta-xafta 12 xafta2 -"


def test_the_arguments():
    data = b"<p>xafta</p>"
    for words in ({"": "a"}, {"a": ""}, {" ": "a"}, {"a": "\t"}, {"a": "b\nc"}, {"a": "b\x00"}, {"a": "\ud800"}, {"a": "\u2028b"}, {"a": "\uffff"}):
        with pytest.raises(ValueError) as caught:
            replace_in_document(data, words, format="html")
        assert not isinstance(caught.value, DocumentError)
    for words in (None, [("a", "b")], "a", {"a": 1}, {1: "a"}, {"a": None}, {b"a": "b"}):
        with pytest.raises(TypeError):
            replace_in_document(data, words, format="html")
    with pytest.raises(TypeError):
        replace_in_document(data, {"a": "b"}, "html")
    for call in (document_texts, lambda *args, **options: replace_in_document(*args, {"a": "b"}, **options)):
        with pytest.raises(ValueError):
            call(data, format="doc")
        with pytest.raises(ValueError):
            call(data, format="html", max_unpacked=0)
        with pytest.raises(TypeError):
            call("matn", format="html")
        with pytest.raises(DocumentError) as caught:
            call(data, format="html", max_unpacked=4)
        assert caught.value.code == "too-large"
        with pytest.raises(DocumentError) as caught:
            call(data)
        assert caught.value.code == "not-a-document"
        with pytest.raises(DocumentError) as caught:
            call(packed(docx(p("a"))), format="xlsx")
        assert caught.value.code == "unsupported-format"
    words = {"xafta": "hafta"}
    replace_in_document(data, words, format="html")
    assert words == {"xafta": "hafta"}


# --- a word over runs ------------------------------------------------------------------------------------


def test_a_word_over_runs():
    """Cut where its letters are, as convert_document cuts it."""
    for cut, words, expected in (
        (("Bu xaf", "ta keldi"), {"xafta": "hafta"}, ["Bu haf", "ta keldi"]),
        (("x", "afta"), {"xafta": "hafta"}, ["h", "afta"]),
        (("kito", "p"), {"kitop": "kitob"}, ["kito", "b"]),
        (("kit", "o", "p"), {"kitop": "kitob"}, ["kit", "o", "b"]),
        (("pats", "ient"), {"patsient": "patsiyent"}, ["pats", "iyent"]),
        (("ал", "бом", "лар"), {"албомлар": "альбомлар"}, ["ал", "ьбом", "лар"]),
        # No place in the new word is where the old one is cut: it goes to the first run.
        (("ab", "cd"), {"abcd": "xyz"}, ["xyz", ""]),
        (("bir", " ikki"), {"bir": "ikki", "ikki": "bir"}, ["ikki", " bir"]),
        # Another spelling of the key (0.15.0): cut where its letters are too.
        (("o'q", "uvchi"), {"oʻquvchi": "oʻqituvchi"}, ["oʻq", "ituvchi"]),
        (("o'q", "ish"), {"oʻqish": "oʻqishlar"}, ["oʻq", "ishlar"]),
        (("маи\u0306", "дон"), {"майдон": "майдони"}, ["май", "дони"]),
        (("маи", "\u0306дон"), {"майдон": "майдонлар"}, ["май", "донлар"]),
    ):
        result = replace_in_document(packed(docx(p(*cut))), words)
        assert re.findall("<w:t[^>]*>([^<]*)</w:t>", part(result)) == expected
        assert document_texts(result.data) == ["".join(expected)]


@pytest.mark.parametrize("seed", range(4))
def test_words_cut_at_random_join_to_the_text(seed):
    rng = random.Random(seed)
    alphabet = "abdeхйў-"
    for _ in range(60):
        text = " ".join("".join(rng.choices(alphabet, k=rng.randint(1, 7))) for _ in range(6))
        found = sorted(set(WORD.findall(text)))
        words = {word: "".join(rng.choices("abdeхй", k=rng.randint(1, 8))) for word in found if rng.random() < 0.6}
        places = sorted(rng.sample(range(1, len(text)), min(6, len(text) - 1)))
        cut = [text[a:b] for a, b in zip([0] + places, places + [len(text)])]
        result = replace_in_document(packed(docx(p(*cut))), words)
        assert document_texts(result.data) == ([substituted(text, words)] if LETTER.search(text) else [])


# --- what stays -------------------------------------------------------------------------------------------


def test_the_language_tags_stay():
    """Each of these has a tag that convert_document would change."""
    tagged = docx(
        '<w:p><w:r><w:rPr><w:lang w:val="uz-Cyrl-UZ"/></w:rPr><w:t>xafta</w:t></w:r></w:p>',
        ("word/styles.xml", f'<w:styles {W}><w:lang w:val="uz-Cyrl-UZ"/></w:styles>'),
    )
    result = replace_in_document(packed(tagged), {"xafta": "hafta"})
    assert result.report["parts"] == ["word/document.xml"]
    assert part(result) == dict(tagged)["word/document.xml"].replace("xafta", "hafta")
    text = odf("text", '<text:p>xafta</text:p><style:style><style:text-properties fo:language="uz" fo:script="Cyrl" '
                       'style:rfc-language-tag="uz-Cyrl-UZ"/></style:style>')
    result = replace_in_document(packed(text), {"xafta": "hafta"})
    assert part(result, "content.xml") == dict(text)["content.xml"].replace("xafta", "hafta")
    book = epub(package("<dc:title>xafta</dc:title><dc:language>uz-Cyrl</dc:language>", ("1.xhtml", "application/xhtml+xml")),
                ("OEBPS/1.xhtml", page("<p>xafta</p>")))
    result = replace_in_document(packed(book), {"xafta": "hafta"})
    assert unpacked(result.data) == {name: data.replace("xafta", "hafta").encode() for name, data in book}
    for form, file in (
        ("html", '<html lang="uz-Cyrl"><p>xafta'),
        ("vtt", "WEBVTT\nLanguage: uz-Cyrl\n\n00:01.000 --> 00:02.500\n<lang uz-Cyrl>xafta</lang>\n"),
        ("po", 'msgid ""\nmsgstr "Language: uz@cyrillic\\n"\n\nmsgid "week"\nmsgstr "xafta"\n'),
        ("json", '{"@@locale": "uz_Cyrl", "til": "uz-Cyrl", "a": "xafta"}'),
    ):
        assert convert_document(file.encode(), target="latin_2026", format=form).data == file.encode()
        assert convert_document((file + " ").replace("xafta", "шаҳар").encode(), format=form).data.count(b"Cyrl") < file.count("Cyrl") or form == "po"
        result = replace_in_document(file.encode(), {"xafta": "hafta", "uz": "ru", "Cyrl": "Latn"}, format=form)
        assert result.data.decode() == file.replace("xafta", "hafta"), form


def test_deleted_text_and_fields_stay():
    text = (
        "<w:p>" + runs("xafta ") + "<w:del><w:r><w:delText>xafta</w:delText></w:r></w:del>" + runs("kuni") + "</w:p>"
        "<w:p>" + field("begin") + instruction(' HYPERLINK "xafta" ') + field("separate") + runs("xafta") + field("end") + "</w:p>"
        "<w:p>" + runs("Yangi ") + "<w:moveFrom>" + runs("xafta") + "</w:moveFrom></w:p>"
    )
    data = docx(text)
    result = replace_in_document(packed(data), {"xafta": "hafta"})
    expected = dict(data)["word/document.xml"]
    first = expected.index("xafta")
    expected = expected[:first] + "h" + expected[first + 1:]
    third = expected.index("xafta", expected.index("separate"))
    assert part(result) == expected[:third] + "h" + expected[third + 1:]
    assert result.report["changed"] == 2
    assert in_page("<p>xafta <del>xafta</del>", {"xafta": "hafta"}) == "<p>hafta <del>xafta</del>"


def test_a_text_box_changes_twice_and_counts_once():
    data = packed(docx("<w:p><w:r>" + alternate(p("xafta"), p("xafta")) + "</w:r></w:p>", namespaces=MC))
    result = replace_in_document(data, {"xafta": "hafta"})
    assert part(result).count("hafta") == 2 and "xafta" not in part(result)
    assert result.report["replaced"] == {"xafta": 1} and result.report["words"] == 1


def test_what_is_written_has_the_escapes_of_its_place():
    words = {"va": 'R&D <"a"> \'b\''}
    result = replace_in_document(packed(docx(
        "<w:p>" + runs("a va b") + '<w:r><w:drawing><wp:docPr descr="va"/></w:drawing></w:r></w:p>',
        namespaces='xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"')), words)
    assert "a R&amp;D &lt;\"a\"&gt; 'b' b" in part(result) and 'descr="R&amp;D &lt;&quot;a&quot;&gt; &apos;b&apos;"' in part(result)
    assert document_texts(result.data)[0].strip() == "a R&D <\"a\"> 'b' b"
    assert replace_in_document(b'{"a": "va"}', words, format="json").data == b'{"a": "R&D <\\"a\\"> \'b\'"}'
    assert replace_in_document(b'msgid "a"\nmsgstr "va"\n', words, format="po").data == b'msgid "a"\nmsgstr "R&D <\\"a\\"> \'b\'"\n'
    # A file with no letter but those of ASCII stays so.
    assert replace_in_document(b'{"a": "\\u0448", "b": "va"}', {"va": "ва"}, format="json").data == b'{"a": "\\u0448", "b": "\\u0432\\u0430"}'


# --- workbooks -------------------------------------------------------------------------------------------------


def test_a_workbook_with_what_looks_for_its_texts():
    """The cell, the text in the formula, the filter and the list change together."""
    book = xlsx(workbook("Xafta"), [sheet(
        cells(0, 1, 0) + formula("B1", 'COUNTIF(A1:A3,"xafta")') + formula("B2", 'IF(A1="xafta kuni","xaftalik","xafta*")'),
        '<autoFilter ref="A1:A3"><filterColumn colId="0"><filters><filter val="xafta"/></filters></filterColumn></autoFilter>'
        '<dataValidations count="1"><dataValidation type="list" sqref="C1"><formula1>"xafta,oy"</formula1></dataValidation></dataValidations>',
    )], shared("xafta", "xafta kuni"))
    result = replace_in_document(packed(book), {"xafta": "hafta"})
    after = {name: data.decode() for name, data in unpacked(result.data).items()}
    one = next(name for name in after if name.endswith("sheet1.xml"))
    assert 'COUNTIF(A1:A3,"hafta")' in after[one] and 'IF(A1="hafta kuni","xaftalik","xafta*")' in after[one]
    assert '<filter val="hafta"/>' in after[one] and '"hafta,oy"' in after[one]
    assert "xafta" not in after["xl/sharedStrings.xml"]
    assert 'name="Xafta"' in after["xl/workbook.xml"] and "fullCalcOnLoad" in after["xl/workbook.xml"]
    # Two texts have the word; three cells, a formula, a filter and a list look for them.
    assert result.report["replaced"] == {"xafta": 2} and result.report["changed"] == 2
    assert [(item["code"], item["texts"]) for item in result.report["warnings"]] == [("formula-text", ["xafta*"])]
    # Nothing to replace: Excel is not asked to calculate.
    assert replace_in_document(packed(book), {"yil": "oy"}).data == packed(book)


def test_a_workbook_of_odf():
    book = ods('<table:table table:name="A"><table:table-row>' + ods_cell("xafta")
               + ods_cell("2", "office:value-type=\"float\" table:formula='of:=COUNTIF([.A1];\"xafta\")'")
               + "</table:table-row></table:table>")
    result = replace_in_document(packed(book), {"xafta": "hafta"})
    assert part(result, "content.xml") == dict(book)["content.xml"].replace("xafta", "hafta")
    assert result.report["replaced"] == {"xafta": 1}


def test_a_name_that_would_be_there_twice_stays():
    """Two columns of a table, "Сони" and "Soni": the text stays in every cell and formula, and is not counted."""
    data = packed(workbook_samples.CLASH)
    assert document_texts(data) == ["Сони", "Soni", "Нархи", "Сони шаҳар", "Ой", "сентябрь", "сентябр", "март"]
    result = replace_in_document(data, {"Нархи": "Soni"})
    assert result.data == data
    assert result.report["replaced"] == {} and result.report["changed"] == 0
    assert [(item["code"], item["texts"]) for item in result.report["warnings"]] == [("kept-text", ["Нархи"])]
    # Another text with the word changes, and is what is counted.
    result = replace_in_document(data, {"Сони": "Soni"})
    assert document_texts(result.data) == ["Сони", "Soni", "Нархи", "Soni шаҳар", "Ой", "сентябрь", "сентябр", "март"]
    assert result.report["replaced"] == {"Сони": 1} and result.report["changed"] == 1
    assert "T[Сони],T[Soni]" in part(result, "xl/worksheets/sheet1.xml")


def test_a_text_that_would_be_too_long_stays():
    book = packed(xlsx(workbook("A"), [sheet(cells(0, 1))], shared("a " * 16000 + "b", "a")))
    result = replace_in_document(book, {"a": "abc"})
    assert result.report["replaced"] == {"a": 1}
    assert [warning["code"] for warning in result.report["warnings"]] == ["kept-text"]


def test_the_workbook_of_a_chart_changes_with_the_chart():
    data = BY_ID["docx-chart-workbook"][2]
    inside = next(entry for entry in unpacked(data) if entry.endswith(".xlsx"))
    both = next(text for text in document_texts(unpacked(data)[inside]) if text in document_texts(data) and WORD.fullmatch(text))
    result = replace_in_document(data, {both: "Boshqa"})
    assert inside in result.report["parts"] and result.report["replaced"] == {both: 1}
    assert "Boshqa" in document_texts(result.data) and "Boshqa" in document_texts(unpacked(result.data)[inside])


# --- any file --------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("seed", range(3))
def test_a_file_changed_at_random(seed):
    """A part or a text file with other characters in it: a DocumentError of
    all three functions, or of none; and what is written is read again."""
    rng = random.Random(seed)
    marks = ["<", ">", "&", ";", '"', "'", "/", "=", "&#1096;", "\\", "\\u04", "\n", "\u0301", "\u00ad", " ", "]]>", "<b>", "{", ","]
    # The samples of 0.16.0 and of 0.18.0 are left out, so that the choices are those of 0.15.0:
    # a few files in a thousand are judged otherwise by convert_document, which
    # reads the language tags, and substituted() takes the quotes of 'шаҳар' for
    # apostrophes.
    out = ("docx-encodings", "epub-utf-16", "xlsx-long", "docx-abbreviations", "docx-abbreviations-1995",
           "docx-formulas", "docx-formulas-latin", "pptx-formulas", "xlsx-equations",
           "xlsx-results", "xlsx-results-1995", "ods-results", "xlsx-results-latin", "docx-chart-format")
    good = [file for file in GOOD if file[0] not in out and not file[0].startswith("html-less-than-")]
    done = {True: 0, False: 0}
    for _ in range(400):
        name, form, data, _ = rng.choice(good)
        entries = [["", data]] if form is not None else [list(entry) for entry in unpacked(data).items()]
        entry = rng.choice([entry for entry in entries if entry[1][:2] != b"PK"])
        text = entry[1].decode("utf-8")
        for _ in range(rng.choice((1, 2, 4))):
            at = rng.randrange(len(text) + 1)
            text = text[:at] + rng.choice(marks) + text[at + rng.choice((0, 0, 1, 5)):]
        entry[1] = text.encode("utf-8")
        data = entries[0][1] if form is not None else packed(entries)
        error = refused(lambda: convert_document(data, format=form))
        assert refused(lambda: document_texts(data, format=form)) == error, name
        assert refused(lambda: replace_in_document(data, {"а": "б"}, format=form)) == error, name
        done[not error] += 1
        if error:
            continue
        texts = document_texts(data, format=form)
        table = some_words(texts)
        result = replace_in_document(data, table, format=form)
        if not result.report["warnings"]:
            assert document_texts(result.data, format=form) == [substituted(text, table) for text in texts], name
    assert min(done.values()) > 60


# --- the time ------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("call", ("document_texts", "replace_in_document"))
@pytest.mark.parametrize("form, text", (
    ("html", "<p>{}</p>".format), ("srt", "1\n00:00:01,000 --> 00:00:02,000\n{}\n".format), ("json", '["{}"]'.format),
), ids=("html", "srt", "json"))
@pytest.mark.parametrize("piece", ("xafta ", "xa<b>f</b>ta ", "<b>x</b>", "\u00ad", "x\u00ad", "xafta<br>", "<p>xafta"))
def test_words_of_a_document_are_linear(call, form, text, piece):
    def run(data: bytes) -> None:
        if call == "document_texts":
            document_texts(data, format=form)
        else:
            replace_in_document(data, {"xafta": "hafta", "x": "h"}, format=form)

    linear(lambda n: text("xafta" + piece * n + "xafta").encode(), run, 4000)


@pytest.mark.parametrize("name", LONG)
def test_long_documents_are_linear(name):
    """Those of the test of convert_document."""

    def run(data: bytes) -> None:
        refused(lambda: document_texts(data))
        refused(lambda: replace_in_document(data, {"шаҳар": "шахар", "ш": "ч"}))

    linear(lambda n: packed(LONG[name](n)), run, 60_000)


def test_the_paragraphs_of_a_docx_are_linear():
    """Many short paragraphs, each with a text box in it, and one of many runs."""
    box = "<w:p><w:r>" + alternate(p("xaf", "ta")) + "</w:r>" + runs("xaf", "ta") + "</w:p>"

    def run(data: bytes) -> None:
        assert document_texts(data)[0] == "xafta"
        replace_in_document(data, {"xafta": "hafta"})

    linear(lambda n: packed(docx(box * n + "<w:p>" + runs("xaf", "ta ") * n + "</w:p>", namespaces=MC)), run, 1000)


def test_the_texts_of_a_slide():
    data = ooxml(("ppt/presentation.xml", f"<p:presentation {P}/>"), ("ppt/slides/slide1.xml", slide("sld", shape(ap("xaf", "ta")))))
    result = replace_in_document(packed(data), {"xafta": "hafta"})
    assert document_texts(result.data) == ["hafta"] and "<a:t>haf</a:t>" in part(result, "ppt/slides/slide1.xml")
