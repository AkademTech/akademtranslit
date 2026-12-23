"""akademtranslit.documents: subtitles, PO and JSON converted (0.12.0).

The texts of ``text_samples.py`` have what they become written by hand. JSON is
read before and after by ``json``, and PO and subtitles by the readers below,
which share no code with the library.
"""

from __future__ import annotations

import ast
import json
import random
import re
import sys
import time
from pathlib import Path

import pytest

from akademtranslit import convert
from akademtranslit.documents import TEXT_FORMATS, DocumentError, convert_document, document_format

sys.path.insert(0, str(Path(__file__).resolve().parent))

from text_samples import REFUSED, TEXTS  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
TIME = "00:00:01.000 --> 00:00:02.000"


def of(format: str, text: str, source: str = "auto", target: str = "latin_2026", **options) -> str:
    return convert_document(text.encode("utf-8"), source, target, format=format, **options).data.decode("utf-8")


def golden() -> list:
    texts = [case["text"] for case in json.loads((REPO / "golden" / "inputs.json").read_text(encoding="utf-8"))["cases"]]
    assert len(texts) > 1300
    return texts


@pytest.mark.parametrize("name,format,target,text,expected", TEXTS, ids=[one[0] for one in TEXTS])
def test_a_text_file(name, format, target, text, expected):
    data = text.encode("utf-8")
    result = convert_document(data, target=target, format=format)
    assert result.data.decode("utf-8") == expected
    assert (result.report["format"], result.report["parts"], result.report["warnings"]) == (format, [], [])
    assert (result.report["changed"] > 0) == (text != expected)
    assert of(format, expected, target=target) == expected
    # The lines and their ends are as they were.
    assert re.findall("\r\n|\r|\n", text) == re.findall("\r\n|\r|\n", expected)
    assert document_format(data) is None


@pytest.mark.parametrize("name,format,text,code,message", REFUSED, ids=[one[0] for one in REFUSED])
def test_a_text_file_that_is_refused(name, format, text, code, message):
    with pytest.raises(DocumentError) as caught:
        convert_document(text.encode("utf-8"), format=format)
    assert (caught.value.code, str(caught.value)) == (code, message)


def test_every_text_format_has_samples_and_has_to_be_named():
    assert {"html"} | {format for _, format, *_ in TEXTS} == set(TEXT_FORMATS)
    for _, format, _, text, _ in TEXTS:
        with pytest.raises(DocumentError) as caught:
            convert_document(text.encode("utf-8"))
        assert caught.value.code == "not-a-document"
        with pytest.raises(DocumentError) as caught:
            convert_document("Шаҳар".encode("cp1125", "replace"), format=format)
        assert caught.value.code == "not-utf-8"


# --- JSON -----------------------------------------------------------------------------------


def values(data, path=()):
    """Every string that is a value, with its path; the keys in the path."""
    if isinstance(data, dict):
        return [one for key, value in data.items() for one in values(value, (*path, key))]
    if isinstance(data, list):
        return [one for n, value in enumerate(data) for one in values(value, (*path, n))]
    return [(path, data)]


@pytest.mark.parametrize("ascii", (True, False))
def test_the_golden_inputs_in_json(ascii):
    """Each value is convert() of it; the keys, the order and the spaces stay."""
    texts = [text for text in golden() if not re.search("[$@]|\\Auz|[\ud800-\udfff]", text, re.IGNORECASE)]
    given = {f"калит {n}": text if n % 2 else {"ш": [text, n, None]} for n, text in enumerate(texts)}
    text = json.dumps(given, ensure_ascii=ascii, indent=3)
    for source, target in (("auto", "latin_2026"), ("auto", "cyrillic"), ("cyrillic", "latin_1995")):
        after = of("json", text, source, target, skip_english=False)
        assert after.isascii() == ascii
        found = values(json.loads(after))
        assert [path for path, _ in found] == [path for path, _ in values(given)]
        for (_, old), (_, new) in zip(values(given), found):
            assert new == (convert(old, source, target) if isinstance(old, str) else old), old
        # As json writes it: no space, no escape is another one.
        assert after == json.dumps(json.loads(after), ensure_ascii=ascii, indent=3)


def test_json_is_what_python_reads_as_json():
    """Texts changed at random: converted or ``damaged``, as ``json`` reads them or not."""
    rng = random.Random("0120")
    samples = [text for _, format, _, text, _ in TEXTS if format == "json"]
    pieces = ['"', "\\", "{", "}", "[", "]", ",", ":", "\n", " ", "0", "-", "1e5", "true", "nul", "\\u04", "\\u0448", "ш", "@", "\x01", "\t", '""', "'"]
    counts = {True: 0, False: 0}
    for turn in range(4000):
        text = samples[turn % len(samples)].lstrip("\ufeff")
        for _ in range(rng.choice((1, 1, 2, 4))):
            at = rng.randrange(len(text) + 1)
            text = text[:at] + rng.choice(pieces) + text[at + rng.choice((0, 0, 1, 5)):]
        try:
            before = json.loads(text, parse_constant=lambda name: 1 / 0)
        except (ValueError, ZeroDivisionError):
            before = None
        try:
            after = of("json", text)
        except DocumentError as error:
            assert error.code == "damaged" and before is None, text
            counts[False] += 1
        else:
            assert (before is not None or text.strip() == "null"), text
            assert [path for path, _ in values(json.loads(after))] == [path for path, _ in values(before)]
            counts[True] += 1
    assert min(counts.values()) > 500, counts


def test_json_in_json_is_deep():
    text = '{"a":[' * 50_000 + '"шаҳар"' + "]}" * 50_000
    assert of("json", text) == text.replace("шаҳар", "şahar")


# --- PO --------------------------------------------------------------------------------------


def entries(text: str) -> list:
    """``[keyword, string]`` for each of a PO file with a keyword or a string
    on a line; the escapes read as those of Python, which has the same."""
    out: list = []
    for line in text.splitlines():
        match = re.fullmatch(r'(?:(\w+(?:\[\d+\])?) )?(".*")', line)
        if match is not None:
            if match.group(1):
                out.append([match.group(1), ""])
            out[-1][1] += ast.literal_eval(match.group(2))
    return out


def test_the_golden_inputs_in_a_po_file():
    """Each cut into strings at random: they join to convert() of the text."""
    rng = random.Random("po")
    texts = [text for text in golden() if not re.search("[\x00-\x08\x0b-\x1f\x7f-\x9f\u2028\u2029\ud800-\udfff]", text)]

    def quoted(text):
        return '"' + text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t") + '"'

    lines = ['msgid ""', 'msgstr ""', '"Language: uz\\n"']
    for n, text in enumerate(texts):
        cuts = sorted(rng.sample(range(len(text) + 1), min(len(text), rng.choice((0, 1, 4)))))
        pieces = "\n".join(quoted(text[a:b]) for a, b in zip([0] + cuts, cuts + [len(text)]))
        lines += ["", "#. шаҳар", f'msgid "шаҳар {n}"', *(['msgid_plural "шаҳар"', f"msgstr[0] {quoted(text)}", f"msgstr[1] {pieces}"] if n % 2 else [f"msgstr {pieces}"])]
    before = "\n".join(lines)
    for source, target in (("auto", "latin_2026"), ("auto", "cyrillic"), ("latin_1995", "cyrillic")):
        after = of("po", before, source, target, skip_english=False)
        old, new = entries(before), entries(after)
        assert len(old) == len(new) > len(texts)
        assert new[1] == ["msgstr", "Language: uz@cyrillic\n" if target == "cyrillic" else "Language: uz\n"]
        for (keyword, a), (other, b) in zip(old[2:], new[2:]):
            assert keyword == other and b == (convert(a, source, target) if keyword.startswith("msgstr") else a), a


# --- subtitles -------------------------------------------------------------------------------


@pytest.mark.parametrize("format", ("srt", "vtt"))
def test_the_golden_inputs_in_subtitles(format):
    """Each on two lines, cut at a space: as convert() of it on one."""
    texts = [" ".join(text.split()) for text in golden() if not re.search("[<>&{\\\\\x00-\x1f\x7f-\x9f\u2028\u2029]|-->", text)]
    # A soft sign alone has no Latin: its line would be empty.
    texts = [text for text in texts if text.strip("ьЬъЪ")]
    assert len(texts) > 1000
    cues = []
    for text in texts:
        at = text.find(" ", len(text) // 2)
        cues.append(text if at < 0 else text[:at] + "\n" + text[at + 1:])
    before = ("WEBVTT\n\n" if format == "vtt" else "") + "".join(f"{n}\n{TIME}\n{cue}\n\n" for n, cue in enumerate(cues, 1))
    for source, target in (("auto", "latin_2026"), ("auto", "cyrillic"), ("cyrillic", "latin_1995")):
        after = of(format, before, source, target, skip_english=False)
        assert after.count("\n") == before.count("\n")
        found = after[after.index("1\n"):].split("\n\n")[:-1]
        assert len(found) == len(texts)
        for n, (text, cue) in enumerate(zip(texts, found), 1):
            number, time_line, lines = cue.split("\n", 2)
            assert (number, time_line) == (str(n), TIME)
            # The hyphen of a date over the break is before it.
            assert re.sub("(?<=[0-9])-\n", "-", lines).replace("\n", " ") == convert(text, source, target), text


def test_two_lines_are_one_sentence():
    """What a line is depends on the other: read alone, it could be otherwise."""
    english = "The article describes the role of water\nin the village and the city."
    text = f"1\n{TIME}\n{english}\n\n2\n{TIME}\nShahar\nhaqida\n"
    assert of("srt", text, target="cyrillic") == text.replace("Shahar\nhaqida", "Шаҳар\nҳақида")


# --- all of them -------------------------------------------------------------------------------


@pytest.mark.parametrize("format", ("srt", "vtt", "po", "json"))
def test_only_a_document_error_gets_out(format):
    rng = random.Random(format)
    samples = [(text, target) for _, kind, target, text, _ in TEXTS if kind == format and len(text) > 5]
    pieces = ['"', "\\", "<", ">", "{", "}", "{\\", "\n", "\r", "\n\n", "&", "&#x", ";", "-->", TIME, "msgstr", "msgid", '""', "#", "[0]", "\\x", "\\7", "$t(", "@:", "\\ud83d", "\0", "\U0001f600", "\u0301"]
    results = 0
    for turn in range(1500):
        text, target = samples[turn % len(samples)]
        for _ in range(rng.choice((1, 2, 5))):
            at = rng.randrange(len(text) + 1)
            text = text[:at] + rng.choice(pieces) + text[at + rng.choice((0, 0, 1, 9)):]
        try:
            after = of(format, text, target=target)
        except DocumentError as error:
            assert error.code in ("damaged", "not-utf-8")
            continue
        results += 1
        assert "\ufffc" not in after
        assert re.findall("[\r\n]", text) == re.findall("[\r\n]", after)
    assert results > 100


LONG = {
    "srt cues": ("srt", f"{TIME}\nшаҳар\n\n", "", ""),
    "srt one cue": ("srt", "шаҳар ҳақида\n", f"{TIME}\n", ""),
    "srt tags": ("srt", "<i>ш{\\i0}", f"{TIME}\n", ""),
    "srt open": ("srt", "<i{\\", f"{TIME}\n", ""),
    "srt times": ("srt", "0", f"{TIME}\n", ""),
    "vtt open": ("vtt", "<", f"WEBVTT\n\n{TIME}\n", ""),
    "vtt notes": ("vtt", "NOTE\nшаҳар\n\n", "WEBVTT\n\n", ""),
    "po entries": ("po", 'msgid "a"\nmsgstr "шаҳар"\n', "", ""),
    "po strings": ("po", '"ш"\n', 'msgid "a"\nmsgstr ', ""),
    "po escapes": ("po", "\\n\\101", 'msgid "a"\nmsgstr "', '"'),
    "po spaces": ("po", "msgstr[ ", 'msgid "a"\n', ""),
    "json list": ("json", '"шаҳар",', "[", "1]"),
    "json escapes": ("json", "\\u0448", '"', '"'),
    "json open": ("json", '{"a":[', "", ""),
    "json names": ("json", "$t(@:$", '"', '"'),
    "json numbers": ("json", "1", "[", "]"),
}


@pytest.mark.parametrize("name", LONG)
def test_text_files_are_linear(name):
    format, one, before, after = LONG[name]

    def seconds(size):
        data = (before + one * (size // len(one)) + after).encode("utf-8")
        best = 1e9
        for _ in range(3):
            start = time.perf_counter()
            try:
                convert_document(data, format=format)
            except DocumentError:
                pass
            best = min(best, time.perf_counter() - start)
        return best

    assert seconds(240_000) < 40 * max(seconds(30_000), 0.0005)
