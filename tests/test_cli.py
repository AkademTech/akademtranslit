"""The command-line tool, run in this process with main(argv); one test runs
python -m akademtranslit in a subprocess."""

from __future__ import annotations

import io
import json
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

import akademtranslit
from akademtranslit import RULES_VERSION, __version__
from akademtranslit.cli import main
from akademtranslit.documents import convert_document, document_texts

sys.path.insert(0, str(Path(__file__).resolve().parent))

import workbook_samples  # noqa: E402
from document_samples import docx, p  # noqa: E402

SAMPLE = "Oʻzbekiston Respublikasi\nToshkent shahri, Isʼhoq va MChJning\nma'no https://shahar.uz\n"

COMBINING_DIAERESIS = chr(0x0308)
SOFT_HYPHEN = chr(0x00AD)


@pytest.fixture
def sample(tmp_path):
    path = tmp_path / "sample.txt"
    path.write_bytes(SAMPLE.encode("utf-8"))
    return str(path)


@pytest.fixture
def run(monkeypatch, capsysbinary):
    """main(argv) with ``stdin`` (bytes) as standard input: (exit code, stdout, stderr)."""

    def _run(argv, stdin=b""):
        monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(stdin), encoding="utf-8"))
        try:
            code = main(argv)
        except SystemExit as exc:
            code = exc.code
        out, err = capsysbinary.readouterr()
        return code, out.decode("utf-8"), err.decode("utf-8")

    return _run


# --- convert ----------------------------------------------------------------------


def test_convert(run, sample):
    assert run(["convert", "--from", "latin_1995", "--to", "uz-Latn-2026", sample]) == (
        0,
        "Özbekiston Respublikasi\nToşkent şahri, Ishoq va MÇJning\nmaʼno https://shahar.uz\n",
        "",
    )


def test_convert_reads_standard_input_and_adds_nothing(run):
    assert run(["convert"], "Тошкент".encode("utf-8")) == (0, "Toşkent", "")
    assert run(["convert", "-", "--to", "cyrillic"], "Toshkent".encode("utf-8")) == (0, "Тошкент", "")


def test_convert_keeps_crlf(run, tmp_path):
    path = tmp_path / "crlf.txt"
    path.write_bytes("Toshkent\r\nshahri\r\n".encode("utf-8"))
    code, out, _ = run(["convert", "--from", "latin_1995", str(path)])
    assert code == 0 and out == "Toşkent\r\nşahri\r\n"


def test_convert_no_protect(run):
    text = "https://shahar.uz".encode("utf-8")
    assert run(["convert", "--to", "cyrillic"], text)[1] == "https://shahar.uz"
    assert run(["convert", "--to", "cyrillic", "--no-protect"], text)[1] == "ҳттпс://шаҳар.уз"


def test_convert_no_lexicon(run):
    text = "obyekt".encode("utf-8")
    assert run(["convert", "--to", "cyrillic"], text)[1] == "объект"
    assert run(["convert", "--to", "cyrillic", "--no-lexicon"], text)[1] == "обект"
    assert run(["convert", "--to", "latin_2026", "--no-lexicon"], "объект".encode("utf-8"))[1] == "obyekt"


def test_convert_fold(run):
    url = "https://t" + chr(0x043E) + "shkent.uz"  # a Cyrillic о: protected, as it is
    text = ("Ig" + chr(0x0415) + " " + url).encode("utf-8")  # a Cyrillic Е
    assert run(["convert", "--to", "latin_1995"], text)[1] == "IgYe " + url
    assert run(["convert", "--to", "latin_1995", "--fold"], text)[1] == "IgE " + url


def test_convert_no_dates(run):
    text = "2017 йил 25 декабрдаги".encode("utf-8")
    assert run(["convert", "--to", "latin_1995"], text)[1] == "2017-yil 25-dekabrdagi"
    assert run(["convert", "--to", "latin_1995", "--no-dates"], text)[1] == "2017 yil 25 dekabrdagi"
    text = "1991-yil 1-sentabr".encode("utf-8")
    assert run(["convert", "--to", "cyrillic", "--no-dates"], text)[1] == "1991-йил 1-сентябрь"


def test_a_library_warning_goes_to_standard_error(run):
    code, out, err = run(["convert", "--to", "uz"], "Тошкент".encode("utf-8"))
    assert (code, out) == (0, "Toshkent")
    assert err.startswith("akademtranslit: warning: 'uz' names no orthography")
    assert err.endswith("\n") and err.count("\n") == 1


# --- validate ---------------------------------------------------------------------


def test_validate(run, sample):
    assert run(["validate", "--orthography", "latin_1995", sample]) == (
        1,
        f"{sample}:3:1: mark-form: ma'no -> maʼno\n",
        "",
    )


def test_validate_ignore(run, sample):
    assert run(["validate", "--orthography", "latin_1995", "--ignore", "mark-form", sample]) == (0, "", "")
    assert run(["validate", "--orthography", "latin_1995", "--ignore", "digraph,mark-form", sample])[0] == 0


MIXED = "O" + COMBINING_DIAERESIS + "zbekiston va Tosh" + SOFT_HYPHEN + "kent shahri, Oʻzbekiston"


def test_validate_codes(run):
    text = MIXED.encode("utf-8")
    assert run(["validate", "--orthography", "latin_2026", "--codes", "digraph"], text) == (
        1,
        "<stdin>:1:16: digraph: Tosh -> Toş\n<stdin>:1:26: digraph: shahri -> şahri\n",
        "",
    )
    assert run(["validate", "--orthography", "latin_2026", "--codes", "invisible,latin-1995-word"], text) == (
        1,
        "<stdin>:1:20: invisible: U+00AD\n<stdin>:1:34: latin-1995-word: Oʻzbekiston -> Özbekiston\n",
        "",
    )
    assert run(["validate", "--orthography", "latin_2026", "--codes", "mark-form"], text) == (0, "", "")


def test_validate_codes_is_the_codes_argument(run):
    # o'zbеk (a Cyrillic е) is mixed-script; without it, nothing in its place.
    text = "o'zbеk".encode("utf-8")
    assert run(["validate", "--orthography", "latin_1995"], text)[1] == "<stdin>:1:1: mixed-script: o'zbеk -> o'zbek\n"
    assert run(["validate", "--orthography", "latin_1995", "--codes", "mark-form"], text) == (0, "", "")
    assert run(["validate", "--orthography", "latin_1995", "--ignore", "mixed-script"], text) == (0, "", "")


def test_validate_codes_and_ignore(run):
    text = MIXED.encode("utf-8")
    argv = ["validate", "--orthography", "latin_2026", "--codes", "digraph,invisible", "--ignore", "digraph"]
    assert run(argv, text) == (1, "<stdin>:1:20: invisible: U+00AD\n", "")
    argv = ["validate", "--orthography", "latin_2026", "--codes", "digraph", "--ignore", "digraph"]
    assert run(argv, text) == (0, "", "")


def test_validate_counts(run, sample):
    text = MIXED.encode("utf-8")
    assert run(["validate", "--orthography", "latin_2026", "--counts"], text) == (
        1,
        "invisible: 1\ndecomposed: 1\nlatin-1995-word: 1\ndigraph: 2\n",
        "",
    )
    argv = ["validate", "--orthography", "latin_2026", "--counts", "--codes", "digraph,decomposed"]
    assert run(argv, text) == (1, "decomposed: 1\ndigraph: 2\n", "")
    argv = ["validate", "--orthography", "latin_2026", "--counts", "--ignore", "digraph"]
    assert run(argv, text) == (1, "invisible: 1\ndecomposed: 1\nlatin-1995-word: 1\n", "")
    assert run(["validate", "--orthography", "latin_1995", "--counts", sample]) == (1, "mark-form: 1\n", "")
    assert run(["validate", "--orthography", "latin_1995", "--counts"], b"Toshkent") == (0, "", "")
    assert run(["validate", "--orthography", "latin_1995", "--counts"], b"") == (0, "", "")


def test_validate_counts_json(run):
    text = MIXED.encode("utf-8")
    code, out, err = run(["validate", "--orthography", "latin_2026", "--counts", "--json"], text)
    assert (code, err) == (1, "")
    assert list(json.loads(out).items()) == [
        ("invisible", 1), ("decomposed", 1), ("latin-1995-word", 1), ("digraph", 2)
    ]
    assert out == json.dumps(json.loads(out), ensure_ascii=False, indent=2) + "\n"
    assert run(["validate", "--orthography", "latin_1995", "--counts", "--json"], b"Toshkent") == (0, "{}\n", "")


def test_validate_shows_invisible_and_decomposed_by_code_point(run):
    text = "O" + COMBINING_DIAERESIS + "zbekiston va Tosh" + SOFT_HYPHEN + "kent"
    assert run(["validate", "--orthography", "latin_2026"], text.encode("utf-8")) == (
        1,
        "<stdin>:1:1: decomposed: U+004F U+0308 -> U+00D6\n"
        "<stdin>:1:16: digraph: Tosh -> Toş\n"
        "<stdin>:1:20: invisible: U+00AD\n",
        "",
    )


def test_validate_counts_lines_and_columns_from_one(run):
    text = "Тошкент\r\nva\n  shahar"
    assert run(["validate", "--orthography", "latin_2026"], text.encode("utf-8"))[1] == (
        "<stdin>:1:1: cyrillic-word: Тошкент -> Toşkent\n"
        "<stdin>:3:3: digraph: shahar -> şahar\n"
    )


def test_validate_json(run, sample):
    code, out, _ = run(["validate", "--orthography", "latin_1995", "--json", sample])
    assert code == 1 and out.endswith("]\n")
    assert json.loads(out) == [
        {"line": 3, "column": 1, "start": 61, "end": 66, "code": "mark-form", "text": "ma'no", "suggestion": "maʼno"}
    ]
    assert out == json.dumps(json.loads(out), ensure_ascii=False, indent=2) + "\n"


def test_validate_json_with_nothing_found(run):
    assert run(["validate", "--orthography", "latin_1995", "--json"], b"Toshkent") == (0, "[]\n", "")


def test_validate_no_protect(run):
    text = "https://shahar.uz".encode("utf-8")
    assert run(["validate", "--orthography", "latin_2026"], text)[0] == 0
    assert run(["validate", "--orthography", "latin_2026", "--no-protect"], text)[1] == (
        "<stdin>:1:9: digraph: shahar -> şahar\n"
    )


def test_validate_no_lexicon(run):
    text = "Тошкент obyektgoʻshti".encode("utf-8")
    assert run(["validate", "--orthography", "cyrillic"], text)[1] == (
        "<stdin>:1:9: latin-1995-word: obyektgoʻshti -> объектгўшти\n"
    )
    assert run(["validate", "--orthography", "cyrillic", "--no-lexicon"], text)[1] == (
        "<stdin>:1:9: latin-1995-word: obyektgoʻshti -> обектгўшти\n"
    )


# --- report -----------------------------------------------------------------------


def test_report(run, sample):
    assert run(["report", sample]) == (
        1,
        "words: 8\n"
        "changed: 5\n"
        "protected: 1\n"
        "round trip: yes\n"
        f"rules: {RULES_VERSION}\n"
        "to check: 2\n"
        f"{sample}:2:18: separator: Isʼhoq -> Ishoq\n"
        f"{sample}:3:1: mark-form: ma'no -> maʼno\n",
        "",
    )


def test_report_of_a_word_that_does_not_come_back(run):
    # MChJ does since 0.16.0; AQSh is not in the list.
    code, out, _ = run(["report"], "MChJning va AQShda".encode("utf-8"))
    assert code == 1
    assert "round trip: no\n" in out and out.endswith("to check: 1\n<stdin>:1:13: round-trip: AQShda -> AQSHda\n")


def test_report_with_only_separators_to_check_is_fine(run):
    code, out, _ = run(["report"], "Isʼhoq va asʼhob".encode("utf-8"))
    assert code == 0
    assert "round trip: yes\n" in out and "to check: 2\n" in out


def test_report_with_another_finding_to_check_is_not_fine(run):
    # The text comes back, but ma'no is a mark-form.
    code, out, _ = run(["report"], "ma'no https://shahar.uz".encode("utf-8"))
    assert code == 1
    assert "round trip: yes\n" in out and out.endswith("<stdin>:1:1: mark-form: ma'no -> maʼno\n")


def test_report_json(run, sample):
    code, out, _ = run(["report", "--json", sample])
    report = json.loads(out)
    assert code == 1
    assert list(report) == ["words", "changed", "protected", "round_trip", "rules_version", "check", "result"]
    assert [(f["line"], f["column"], f["code"]) for f in report["check"]] == [
        (2, 18, "separator"), (3, 1, "mark-form")
    ]
    assert report["result"] == "Özbekiston Respublikasi\nToşkent şahri, Ishoq va MÇJning\nmaʼno https://shahar.uz\n"


# --- normalize --------------------------------------------------------------------


def test_normalize(run):
    text = "Şoşimova N.\nShoshimova N.\r\nШошимова Н."
    assert run(["normalize"], text.encode("utf-8")) == (0, "shoshimova n\n" * 3, "")


# --- hyphenate (0.13.0) -------------------------------------------------------------


def test_hyphenate(run, sample):
    text = "Maktab kitob.uz\r\nдафтар\n".encode("utf-8")
    assert run(["hyphenate"], text) == (0, f"Mak{SOFT_HYPHEN}tab kitob.uz\r\nдаф{SOFT_HYPHEN}тар\n", "")
    assert run(["hyphenate", "--mark", "-"], text) == (0, "Mak-tab kitob.uz\r\nдаф-тар\n", "")
    assert run(["hyphenate", "--mark=|", "--no-protect", "-"], text) == (0, "Mak|tab ki|tob.uz\r\nдаф|тар\n", "")
    assert run(["hyphenate", sample]) == (0, akademtranslit.hyphenate(SAMPLE), "")


# --- mend (0.18.0) ------------------------------------------------------------------


def test_mend(run, tmp_path):
    text = "Bu to ‘g ‘ri masa-\r\nla. Shahar chetidagi yangi tad- qiqot\r\nboshlandi.\n".encode("utf-8")
    joined = "Bu toʻgʻri masala. Shahar chetidagi yangi "
    assert run(["mend"], text) == (0, joined + "tad- qiqot\r\nboshlandi.\n", "")
    assert run(["mend", "--lines", "-"], text) == (0, joined + "tad- qiqot boshlandi.\n", "")
    words = tmp_path / "words.txt"
    words.write_bytes("# words\ntadqiqot\nkitob\n".encode("utf-8"))
    assert run(["mend", "--words", str(words)], text) == (0, joined + "tadqiqot\r\nboshlandi.\n", "")
    path = tmp_path / "page.txt"
    path.write_bytes(text)
    assert run(["mend", "--lines", "--words", str(words), str(path)]) == (0, joined + "tadqiqot boshlandi.\n", "")


def test_mend_errors(run, tmp_path):
    code, out, err = run(["mend", "--words", str(tmp_path / "none.txt")], b"kitob")
    assert (code, out) == (2, "") and "cannot read" in err
    bad = tmp_path / "bad.txt"
    bad.write_bytes(b"\xff\n")
    code, out, err = run(["mend", "--words", str(bad)], b"kitob")
    assert (code, out) == (2, "") and "is not UTF-8" in err


# --- document (0.11.0) --------------------------------------------------------------


@pytest.fixture
def document(tmp_path):
    """A DOCX with the texts of ``paragraphs``, and ``more`` parts."""

    def _document(*paragraphs, more=(), name="in.docx"):
        path = tmp_path / name
        with zipfile.ZipFile(path, "w") as file:
            for part, data in docx("".join(p(text) for text in paragraphs), *more):
                file.writestr(part, data)
        return str(path)

    return _document


def _texts(path) -> list:
    with zipfile.ZipFile(path) as file:
        return re.findall("<w:t[^>]*>([^<]*)<", file.read("word/document.xml").decode("utf-8"))


ENGLISH = "The article describes the role of water in the village."


def test_document(run, document, tmp_path):
    source, out = document("Тошкент шаҳри", ENGLISH), tmp_path / "out.docx"
    before = Path(source).read_bytes()
    assert run(["document", source, str(out)]) == (
        0, "", "format: docx\nwords: 12\nchanged: 2\nambiguous: 0\nwarnings: 0\n")
    assert _texts(out) == ["Toşkent şahri", ENGLISH]
    assert Path(source).read_bytes() == before
    assert sorted(path.name for path in tmp_path.iterdir()) == ["in.docx", "out.docx"]


def test_document_writes_what_convert_document_gives(run, document, tmp_path):
    source, out = document("Kons bog' 1991-yil", "https://shahar.uz obyekt"), tmp_path / "out.docx"
    data = Path(source).read_bytes()
    for flags, options in (
        ([], {}), (["--no-protect"], {"protect": False}), (["--no-lexicon"], {"lexicon": False}),
        (["--no-dates"], {"dates": False}), (["--fold"], {"fold": True}), (["--skip-english"], {}),
        (["--no-skip-english"], {"skip_english": False}), (["--from", "latin_1995"], {"source": "latin_1995"}),
        (["--mend"], {"mend": True}),
    ):
        assert run(["document", source, str(out), "--to", "cyrillic", "--force", *flags])[0] == 0
        assert out.read_bytes() == convert_document(data, target="cyrillic", **options).data, flags


def test_keep(run, document, tmp_path):
    """``--keep`` (0.12.0): each word as it is, and its suffix converted."""
    text = "AKADEMTECH va AslMatnning sayti: https://shahar.uz, SHAHAR"
    assert run(["convert", "--to", "cyrillic"], text.encode())[1] == (
        "АКАДЕМТЕЧ ва AslMatnning сайти: https://shahar.uz, ШАҲАР")
    keep = ["--keep", "AKADEMTECH", "--keep=AslMatn"]
    kept = "AKADEMTECH ва AslMatnнинг сайти: https://shahar.uz, ШАҲАР"
    assert run(["convert", "--to", "cyrillic", *keep], text.encode())[1] == kept
    assert run(["convert", "--to", "cyrillic", "--no-protect", *keep], text.encode())[1] == (
        "AKADEMTECH ва AslMatnнинг сайти: ҳттпс://шаҳар.уз, ШАҲАР")
    out = tmp_path / "out.docx"
    assert run(["document", document(text), str(out), "--to", "cyrillic", *keep])[0] == 0
    assert _texts(out) == [kept]


def test_keep_takes_no_empty_word(run, document, tmp_path):
    out = tmp_path / "out.docx"
    for argv in (["convert", "--keep", ""], ["document", document("Тошкент"), str(out), "--keep", ""]):
        code, written, err = run(argv, b"x")
        assert (code, written) == (2, "") and "a term must not be empty" in err
    assert not out.exists()


def test_document_no_skip_english(run, document, tmp_path):
    source, out = document(ENGLISH), tmp_path / "out.docx"
    assert run(["document", source, str(out), "--to", "cyrillic", "--no-skip-english"])[0] == 0
    assert _texts(out)[0].startswith("Тҳе article")


def test_document_mend(run, document, tmp_path):
    """``--mend`` (0.18.0): the texts were copied from a PDF."""
    source, out = document("Bu masa- bo ‘yicha", "o ‘quv"), tmp_path / "out.docx"
    argv = ["document", source, str(out), "--to", "cyrillic", "--force"]
    assert run([*argv, "--mend"]) == (0, "", "format: docx\nwords: 4\nchanged: 4\nmended: 2\nambiguous: 0\nwarnings: 0\n")
    assert _texts(out) == ["Бу маса- бўйича", "ўқув"]
    assert "mended" not in run(argv)[2] and _texts(out) == ["Бу маса- бо ‘йича", "о ‘қув"]


def test_document_writes_the_report_to_standard_error(run, document, tmp_path):
    """The names of the parts are written with escapes for what a terminal would obey."""
    source = document("'bog' va 'bog'", more=[("word/embeddings/a\x1b[2J.bin", ""), ("word/vbaProject.bin", "")])
    code, out, err = run(["document", source, str(tmp_path / "out.docx"), "--to", "cyrillic", "--from", "uz-Latn"])
    assert (code, out) == (0, "")
    head, warning = err.split("akademtranslit: warning: ")
    assert head == (
        "format: docx\nwords: 3\nchanged: 3\nambiguous: 2\n  bog': 2\nwarnings: 2\n"
        "  embedded-file: word/embeddings/a\\x1b[2J.bin\n  macro: word/vbaProject.bin\n"
    )
    assert warning.startswith("'uz-Latn' names no orthography")


def test_a_workbook(run, tmp_path):
    """A warning with the sheet and the texts it is about (0.12.0)."""
    book = workbook_samples.xlsx(
        workbook_samples.workbook("Варақ"),
        [workbook_samples.sheet(workbook_samples.cells(0) + workbook_samples.formula("B1", 'COUNTIF(A:A,"Тош*")+COUNTIF(A:A,"Қар*")', "1"))],
        workbook_samples.shared("Тошкент"),
    )
    source = tmp_path / "in.xlsx"
    source.write_bytes(workbook_samples.zipped(book))
    assert run(["document", str(source), str(tmp_path / "out.xlsx")]) == (
        0, "",
        "format: xlsx\nwords: 1\nchanged: 1\nambiguous: 0\nwarnings: 2\n  sheet-name: xl/workbook.xml (Варақ)\n"
        "  formula-text: xl/worksheets/sheet1.xml (Варақ): Тош*, Қар*\n",
    )


def test_a_page_is_told_by_its_name(run, tmp_path):
    """An HTML file (0.12.0); under another name it is no document."""
    for name, code in (("in.html", 0), ("in.HTM", 0), ("in.xhtml", 0), ("in.txt", 2)):
        (tmp_path / name).write_bytes("<p>Тош<b>кент".encode("utf-8"))
        out = tmp_path / (name + ".out")
        assert run(["document", str(tmp_path / name), str(out)])[0] == code
        assert not out.exists() if code else out.read_bytes() == "<p>Toş<b>kent".encode("utf-8")


def test_the_other_text_files_are_told_by_their_names(run, tmp_path):
    """0.12.0: .srt, .vtt, .po and .json."""
    for name, text in (
        ("a.srt", "1\n00:00:01,000 --> 00:00:02,000\n{}\n"), ("a.vtt", "WEBVTT\n\n00:01.000 --> 00:02.000\n{}\n"),
        ("a.po", 'msgid "шаҳар"\nmsgstr "{}"\n'), ("a.JSON", '{{"шаҳар": "{}"}}'),
    ):
        (tmp_path / name).write_bytes(text.format("Шаҳар").encode("utf-8"))
        out = tmp_path / (name + ".out")
        assert run(["document", str(tmp_path / name), str(out)])[0] == 0
        assert out.read_bytes() == text.format("Şahar").encode("utf-8")


def test_document_does_not_write_over_a_file(run, document, tmp_path):
    source, out = document("Тошкент"), tmp_path / "out.docx"
    out.write_bytes(b"other")
    code, _, err = run(["document", source, str(out)])
    assert code == 2 and f"{out} exists; --force writes over it" in err and out.read_bytes() == b"other"
    assert run(["document", source, str(out), "--force"])[0] == 0 and _texts(out) == ["Toşkent"]


def test_document_never_writes_over_its_input(run, document, tmp_path, monkeypatch):
    source = document("Тошкент")
    before = Path(source).read_bytes()
    monkeypatch.chdir(tmp_path)
    names = [source, "in.docx", os.path.join(".", "in.docx")]
    try:
        os.link(source, tmp_path / "link.docx")
        names.append("link.docx")
    except OSError:
        pass  # a file system with no hard links
    for name in names:
        for force in ([], ["--force"]):
            code, _, err = run(["document", source, name, *force])
            assert code == 2 and "OUT is the same file as IN" in err, name
    assert Path(source).read_bytes() == before


def test_document_errors(run, document, tmp_path):
    out = tmp_path / "out.docx"
    code, _, err = run(["document", str(tmp_path / "no.docx"), str(out)])
    assert code == 2 and "cannot read " in err
    text = tmp_path / "text.docx"
    text.write_bytes(b"Toshkent")
    code, _, err = run(["document", str(text), str(out)])
    assert code == 2 and f"cannot convert {text}: not-a-document: not a DOCX" in err
    bad = document("&\x1b[2J;", name="bad.docx")
    code, _, err = run(["document", bad, str(out)])
    assert code == 2 and "damaged: word/document.xml: " in err and "\x1b" not in err
    code, _, err = run(["document", document("Тошкент"), str(tmp_path / "no" / "out.docx")])
    assert code == 2 and "cannot write " in err
    assert run(["document", "a.docx"])[0] == 2
    code, _, err = run(["document", document("Тошкент"), str(out), "--to", "klingon"])
    assert code == 2 and "argument --to: unknown orthography: 'klingon'" in err
    assert not out.exists()


# --- texts (0.14.0) -----------------------------------------------------------------


def test_texts(run, document):
    """A line for each paragraph; nothing is written but standard output."""
    source = document("Тошкент  шаҳри", "", "xafta\u00a0kuni ", "1991")
    before = Path(source).read_bytes()
    assert run(["texts", source]) == (0, "Тошкент шаҳри\nxafta\u00a0kuni\n", "")
    code, out, err = run(["texts", source, "--json"])
    assert (code, err) == (0, "") and json.loads(out) == ["Тошкент  шаҳри", "xafta\u00a0kuni "]
    assert json.loads(out) == document_texts(before) and Path(source).read_bytes() == before


def test_texts_of_a_file_told_by_its_name(run, tmp_path):
    """A line end, a control character and U+2028 in a text do not make a line of their own."""
    page = tmp_path / "in.HTML"
    page.write_bytes("<p>Birinchi\n  qator<br>ikkinchi\x1b[2J\u2028uchinchi</p><p>Yangi xafta".encode("utf-8"))
    assert run(["texts", str(page)]) == (0, "Birinchi qator ikkinchi [2J uchinchi\nYangi xafta\n", "")
    messages = tmp_path / "in.json"
    messages.write_bytes(b'{"a": "xafta\\n\\ud800 kuni", "b": 1}')
    assert run(["texts", str(messages)]) == (0, "xafta \ufffc kuni\n", "")
    messages.write_bytes(b"[1]")
    assert run(["texts", str(messages)]) == (0, "", "") and run(["texts", str(messages), "--json"]) == (0, "[]\n", "")


def test_texts_errors(run, document, tmp_path):
    code, out, err = run(["texts", str(tmp_path / "no.docx")])
    assert (code, out) == (2, "") and "cannot read" in err
    text = tmp_path / "in.txt"
    text.write_bytes(b"xafta")
    code, out, err = run(["texts", str(text)])
    assert (code, out) == (2, "") and f"cannot read {text} as a document: not-a-document: not a DOCX" in err
    code, out, err = run(["texts", document("&\x1b[2J;", name="bad.docx")])
    assert (code, out) == (2, "") and "damaged: word/document.xml: " in err and "\x1b" not in err
    assert run(["texts"])[0] == 2


# --- errors -----------------------------------------------------------------------


@pytest.mark.parametrize(
    "argv,stdin,message",
    [
        (["convert", "no-such-file.txt"], b"", "cannot read no-such-file.txt: "),
        (["convert"], b"Tosh\xffkent", "<stdin> is not UTF-8 (byte 4)"),
        (["convert", "--to", "klingon"], b"x", "argument --to: unknown orthography: 'klingon'"),
        (["convert", "--from", "klingon"], b"x", "argument --from: unknown orthography: 'klingon'"),
        (["validate", "--orthography", "auto"], b"x", "argument --orthography: unknown orthography: 'auto'"),
        (["validate", "--orthography", "latin_1995", "--ignore", "foo"], b"x", "unknown code: 'foo'"),
        (["validate", "--orthography", "latin_1995", "--ignore", "round-trip"], b"x", "unknown code: 'round-trip'"),
        (["validate", "--orthography", "latin_1995", "--codes", "foo"], b"x", "unknown code: 'foo'"),
        (["validate", "--orthography", "latin_1995", "--codes", "separator"], b"x", "unknown code: 'separator'"),
        (["validate", "--orthography", "latin_1995", "--codes", ""], b"x", "argument --codes: no code given"),
        (["validate", "--orthography", "latin_1995", "--codes", ","], b"x", "argument --codes: no code given"),
        (["validate", "--orthography", "latin_1995", "--counts", "--codes", ""], b"x", "no code given"),
        ([], b"", None),
        (["validate"], b"x", None),
    ],
)
def test_errors_exit_with_code_2(run, argv, stdin, message):
    code, out, err = run(argv, stdin)
    assert (code, out) == (2, "")
    if message is not None:
        assert message in err


def test_a_file_that_is_not_utf_8_is_named(run, tmp_path):
    path = tmp_path / "latin1.txt"
    path.write_bytes("Gödel".encode("latin-1"))
    code, _, err = run(["convert", str(path)])
    assert code == 2 and f"{path} is not UTF-8 (byte 1)" in err


def test_version(run):
    assert run(["--version"]) == (0, f"akademtranslit {__version__} (rules {RULES_VERSION})\n", "")


def test_python_m_akademtranslit():
    # The package this test imported, wherever it is: src/ or an installed wheel.
    env = dict(os.environ, PYTHONPATH=str(Path(akademtranslit.__file__).resolve().parent.parent))
    done = subprocess.run(
        [sys.executable, "-m", "akademtranslit", "--version"], capture_output=True, env=env, timeout=60
    )
    assert done.returncode == 0, done.stderr
    assert done.stdout.decode("utf-8").strip() == f"akademtranslit {__version__} (rules {RULES_VERSION})"
