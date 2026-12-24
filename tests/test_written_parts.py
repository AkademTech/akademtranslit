"""What gets out of convert_document (0.12.0): a document whose parts can be read, or a DocumentError.

The other tests of documents look at a few samples closely. These look at
every kind of document in every state they can make, at one thing: each XML
part that changed is read again by ``ElementTree``, and has the elements and
the attributes it had, in the same order. ``program_workbooks.py`` makes
workbooks as openpyxl, LibreOffice and Excel write them, and any of the
documents is then changed at random.
"""

from __future__ import annotations

import io
import random
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree

import pytest

from akademtranslit import documents
from akademtranslit.documents import DocumentError, convert_document
from akademtranslit.parts import _Part

sys.path.insert(0, str(Path(__file__).resolve().parent))

import document_samples  # noqa: E402
import page_samples  # noqa: E402
import program_workbooks  # noqa: E402
import workbook_samples  # noqa: E402
from workbook_samples import cells, formula, shared, sheet, workbook, xlsx, zipped  # noqa: E402

MAIN = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
SPACE = "{http://www.w3.org/XML/1998/namespace}space"
TARGETS = ("latin_2026", "latin_1995", "cyrillic")


def outline(data):
    """The elements of a part in order, each with how many it has in it and
    the names of its attributes; ``None`` if it is not XML. Left out are what
    asks Excel for a calculation, and ``xml:space``."""
    try:
        root = ElementTree.fromstring(data)
    except (ElementTree.ParseError, ValueError):
        return None
    return [
        (item.tag, sum(not child.tag.endswith("}calcPr") for child in item), [key for key in item.attrib if key != SPACE])
        for item in root.iter() if not item.tag.endswith("}calcPr")
    ]


def unpacked(data: bytes) -> dict:
    with zipfile.ZipFile(io.BytesIO(data)) as file:
        return {info.filename: file.read(info) for info in file.infolist()}


def check(parts, target: str, where, **options) -> tuple:
    """Convert, and read each changed part again: ``(result, how many were read)``."""
    before = {name: data.encode("utf-8", "surrogatepass") if isinstance(data, str) else data for name, data in parts}
    result = convert_document(zipped(before.items()), target=target, **options)
    now = unpacked(result.data)
    assert list(now) == list(before), where
    read = 0
    for name, old in before.items():
        assert (name in result.report["parts"]) == (now[name] != old), (where, name)
        if now[name] == old or not name.endswith((".xml", ".rels", ".xhtml", ".opf", ".ncx")):
            continue
        one = outline(old)
        if one is None:  # not XML for ElementTree from the start: a page of an old book, a part with a prefix it does not know
            continue
        assert outline(now[name]) == one, (where, name)
        read += 1
    return result, read


# --- x:calcPr: every state, with what may be next to it ----------------------------------------------

NAMES = '<definedNames><definedName name="a">Varaq!$A$1</definedName></definedNames>'
ASKED = '<calcPr fullCalcOnLoad="1"/>'
CALCULATION = {
    "none": ("", ASKED),
    "no attributes": ("<calcPr/>", ASKED),
    "another attribute": ('<calcPr calcId="1"/>', '<calcPr fullCalcOnLoad="1" calcId="1"/>'),
    "0": ('<calcPr calcId="1" fullCalcOnLoad="0"/>', '<calcPr calcId="1" fullCalcOnLoad="1"/>'),
    "1": ('<calcPr calcId="124519" fullCalcOnLoad="1"/>',) * 2,
    "true": ('<calcPr calcId="1" fullCalcOnLoad="true"/>',) * 2,
    "false": ("<calcPr fullCalcOnLoad='false' calcId='1'/>", "<calcPr fullCalcOnLoad='1' calcId='1'/>"),
    "empty": ('<calcPr fullCalcOnLoad=""/>', ASKED),
    "with an end tag": ('<calcPr fullCalcOnLoad="1"></calcPr>',) * 2,
    "twice": ('<calcPr fullCalcOnLoad="0"/><calcPr calcId="2"/>', '<calcPr fullCalcOnLoad="1"/><calcPr fullCalcOnLoad="1" calcId="2"/>'),
    "with a prefix": (f'<x:calcPr xmlns:x="{MAIN[1:-1]}" fullCalcOnLoad="1"/>',) * 2,
}
BESIDE = {
    "nothing": "", "names": NAMES, "no names": "<definedNames/>", "no names, two tags": "<definedNames></definedNames>",
    "other elements": f'<functionGroups/><externalReferences></externalReferences>{NAMES}',
}


@pytest.mark.parametrize("state, beside, order", [
    (state, beside, order) for state in CALCULATION for beside in BESIDE for order in ("before", "after")
    if order == "before" or state != "none" and beside != "nothing"
])
def test_every_state_of_the_calculation(state, beside, order):
    """One that asks for a calculation already stays as it is: openpyxl writes
    it so in every workbook, after a ``<definedNames/>`` with nothing in it."""
    old, new = CALCULATION[state]

    def parts(calculation):
        more = BESIDE[beside] + calculation if order == "before" else calculation + BESIDE[beside]
        return xlsx(workbook("Varaq", more=more + "<extLst/>"), [sheet(cells(0) + formula("B1", 'COUNTIF(A:A,"шаҳар")', "1"))], shared("шаҳар"))

    result, _ = check(parts(old), "latin_2026", state)
    assert unpacked(result.data)["xl/workbook.xml"].decode("utf-8") == dict(parts(new))["xl/workbook.xml"]
    again = convert_document(result.data)
    assert again.data == result.data and again.report["changed"] == 0


@pytest.mark.parametrize("state", CALCULATION)
def test_no_calculation_is_asked_for_without_a_formula(state):
    parts = xlsx(workbook("Varaq", more=CALCULATION[state][0]), [sheet(cells(0))], shared("шаҳар"))
    result, _ = check(parts, "latin_2026", state)
    assert result.report["parts"] == ["xl/sharedStrings.xml"]


# --- as programs write them -------------------------------------------------------------------------------


def shown(parts: dict) -> list:
    """What is in each cell of each sheet, and the texts in its formulas."""
    table = []
    if "xl/sharedStrings.xml" in parts:
        table = ["".join(item.itertext()) for item in ElementTree.fromstring(parts["xl/sharedStrings.xml"])]
    out = []
    for name in sorted(name for name in parts if name.startswith("xl/worksheets/sheet")):
        texts, asked = [], []
        for cell in ElementTree.fromstring(parts[name]).iter(MAIN + "c"):
            value = "".join(cell.itertext())
            if cell.find(MAIN + "f") is not None:
                asked.append(re.findall('"([^"]*)"', cell.find(MAIN + "f").text))
            elif cell.get("t") in ("s", "inlineStr"):
                texts.append(table[int(value)] if cell.get("t") == "s" else value)
        out.append((texts, asked))
    return out


@pytest.mark.parametrize("seed", range(90))
def test_workbooks_as_programs_write_them(seed):
    """Each text of a formula is found in the cells it was found in, and a
    second conversion changes nothing."""
    parts = program_workbooks.book(seed)
    before = shown(dict(parts))
    for target in TARGETS[:2]:
        result, read = check(parts, target, seed)
        assert read == len(result.report["parts"]) > 0
        now = shown(unpacked(result.data))
        assert now != before
        for (old, asked), (new, wanted) in zip(before, now):
            assert len(old) == len(new)
            for a, b in zip(sum(asked, []), sum(wanted, [])):
                assert [text == a.lstrip("<>") for text in old] == [text == b.lstrip("<>") for text in new], (a, b)
        again = convert_document(result.data, target=target)
        assert again.report["changed"] == 0 and again.data == result.data


def test_every_form_is_made():
    """The generator makes what the samples of 0.12.0 did not have at first."""
    forms = {}
    for seed in range(90):
        main = dict(program_workbooks.book(seed))["xl/workbook.xml"]
        at = main.index("</sheets>") + 9
        forms.setdefault(program_workbooks.PROGRAMS[seed % 3], set()).add(re.sub("<definedName .*</definedName>", "…", main[at:].split("<extLst")[0]))
    assert "<definedNames/><calcPr calcId=\"124519\" fullCalcOnLoad=\"1\"/></workbook>" in forms["openpyxl"]
    assert {name: len(found) >= 5 for name, found in forms.items()} == dict.fromkeys(program_workbooks.PROGRAMS, True), forms


# --- changed at random ------------------------------------------------------------------------------------------

PIECES = (
    "<", ">", "&", ";", '"', "'", "/", "=", "<!--", "-->", "<![CDATA[", "]]>", "<?", "?>", "&#1096;", "&#x", "\0", "\u0301", " ", "шаҳар",
    ' fullCalcOnLoad="1"', ' fullCalcOnLoad="0"', "<calcPr/>", "<definedNames/>", "<a/>", "<a>шаҳар</a>", " a='ш'", ' xml:space="default"',
)


def test_only_a_document_error_gets_out_and_what_is_written_can_be_read():
    """Any document, with pieces of a part cut out, doubled, put elsewhere or
    put in, and with whole elements moved: a DocumentError, or a document
    whose changed parts have the elements they had."""
    rng = random.Random("0120b")
    sources = [
        (sample.id, sample.parts) for sample in document_samples.SAMPLES + workbook_samples.SAMPLES + page_samples.SAMPLES
        if any(isinstance(data, str) and data and name != "mimetype" for name, data in sample.parts)
    ] + [(f"program {seed}", program_workbooks.book(seed)) for seed in range(60)]
    counts = {"refused": 0, "converted": 0, "read again": 0}
    for turn in range(3000):
        source, parts = sources[turn % len(sources)]
        parts = list(parts)
        for _ in range(rng.choice((0, 1, 1, 1, 2))):
            n = rng.choice([n for n, (name, data) in enumerate(parts) if isinstance(data, str) and data and name != "mimetype"])
            name, text = parts[n]
            action = rng.randrange(5)
            if action < 2:  # a whole element, or a tag: moved, doubled or taken out
                tags = [match.span() for match in re.finditer("<([^\\s<>/]+)[^<>]*/>|<([^\\s<>/]+)[^<>/]*>[^<>]*</\\2>", text)]
                if not tags:
                    continue
                (a, b), (at, _) = rng.choice(tags), rng.choice(tags)
                moved = text[:at] + text[a:b] + text[at:]
                text = moved if action or a < at else moved[:a + b - a] + moved[b + b - a:]
            else:
                a, at = rng.randrange(len(text)), rng.randrange(len(text))
                b = min(len(text), a + rng.choice((1, 5, 40)))
                text = {
                    2: text[:a] + text[b:], 3: text[:at] + text[a:b] + text[at:], 4: text[:at] + rng.choice(PIECES) + text[at:],
                }[action]
            parts[n] = name, text
        try:
            _, read = check(parts, rng.choice(TARGETS), (turn, source))
        except DocumentError:
            counts["refused"] += 1
        else:
            counts["converted"] += 1
            counts["read again"] += read
    assert counts["refused"] > 300 and counts["converted"] > 1000 and counts["read again"] > 2000, counts


@pytest.mark.parametrize("arguments, error", [
    (dict(target="latin"), ValueError), (dict(source="arabic"), ValueError), (dict(format="doc"), ValueError), (dict(max_unpacked=0), ValueError),
    (dict(max_unpacked="1"), TypeError), (dict(target=1), (TypeError, ValueError)), (dict(protect=3), ValueError),
])
def test_an_argument_that_is_wrong(arguments, error):
    with pytest.raises(error):
        convert_document(zipped(program_workbooks.book(0)), **arguments)


# --- the guard ---------------------------------------------------------------------------------------------


def test_changes_over_one_another_are_refused():
    part = _Part("<a>шаҳар</a>", {})
    part.changes = [(3, 6, "x"), (5, 8, "y")]
    with pytest.raises(DocumentError, match="over one another at 5"):
        part.result()


@pytest.mark.parametrize("broken", ["<a>", "1<a/><b/>", "<a></b>", "<a b=\"></a>", "шаҳар", "<a/><a/>"])
def test_a_part_is_read_before_it_is_written(broken, monkeypatch):
    """A fault of the library is a DocumentError and not a broken file."""
    data = zipped(program_workbooks.book(0))
    monkeypatch.setattr(documents._Part, "result", lambda part: broken)
    with pytest.raises(DocumentError) as caught:
        convert_document(data)
    assert caught.value.code == "damaged"
