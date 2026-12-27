"""Changes in 0.13.0.

M. ``validate``: a word with a capital that ``lower()`` and then ``upper()`` do
   not give back (the capital ``ß``, and ``ǅ ǈ ǋ ǲ``) is not ``decomposed``.

The names, the word forms and the syllables of 0.13.0 have test files of their
own: ``tests/test_names.py``, ``tests/test_forms.py`` and
``tests/test_syllables.py``.

``js/test/changes-0.13.0.test.js`` has the same tables for the JavaScript
port.
"""

from __future__ import annotations

import importlib.util
import json
import unicodedata
from pathlib import Path

import pytest

from akademtranslit import CYRILLIC, LATIN_1995, LATIN_2026, SCRIPTS, convert, migration_report, validate, validate_counts
from akademtranslit import checks
import timing
from timing import linear

GOLDEN = Path(__file__).resolve().parent.parent / "golden"
LATIN = (LATIN_1995, LATIN_2026)
KELVIN = "\u212a"

# --- M: validate and the capitals that have no way back ----------------------------------

#: Foreign words, no findings: as ``Straße`` and ``Facebook`` are.
NO_FINDINGS = [
    "STRAẞE", "ẞ", "Straße", "ǅemal", "ǈuba", "ǋiva", "ǲado", "ǅ", "ǄEMAL", "ǆemal", "ƻ", "ẞƻǅ", "Facebook",
    "ẞaʼno",  # was a wrong-mark in latin_1995: SS is one letter longer
]

#: (word, orthography, code, suggestion): the other findings of such a word stay, with its own letter in the suggestion.
FINDINGS = [
    ("ẞa'no", LATIN_1995, "mark-form", "ẞaʼno"),
    ("Oʼẞ", LATIN_1995, "wrong-mark", "Oʻẞ"),
    ("Oʻẞ", LATIN_2026, "latin-1995-word", "Öẞ"),
    ("SCHLOẞ", LATIN_2026, "digraph", "SÇLOẞ"),
    ("ƻshǅ", LATIN_2026, "digraph", "ƻşǅ"),
    ("ẞö", LATIN_1995, "latin-2026-word", "ẞoʻ"),
    ("ẞó", LATIN_2026, "look-alike", "ẞö"),
    ("Oʻẞ", CYRILLIC, "latin-1995-word", "Ўẞ"),
    (KELVIN + "ẞ", LATIN_2026, "decomposed", "Kẞ"),
]


@pytest.mark.parametrize("orthography", LATIN)
@pytest.mark.parametrize("word", NO_FINDINGS)
def test_a_foreign_word_with_such_a_capital(word, orthography):
    text = f"Bu {word} edi"
    assert validate(text, orthography) == []
    assert validate_counts(text, orthography) == {}
    assert migration_report(text)["check"] == []
    assert all(convert(text, orthography, target).split()[1] == word for target in LATIN)


@pytest.mark.parametrize("word, orthography, code, suggestion", FINDINGS)
def test_its_other_findings_stay(word, orthography, code, suggestion):
    assert validate(word, orthography) == [(0, len(word), code, suggestion)]


def test_the_letters_are_all_that_lose_their_case():
    """The list is complete: every other Latin letter comes back from lower
    case, or NFC changes it."""
    lost = [
        chr(cp) for cp in range(0x110000)
        if chr(cp).lower() != chr(cp) and unicodedata.name(chr(cp), "").startswith("LATIN")
        and unicodedata.normalize("NFC", chr(cp)) == chr(cp)
        and unicodedata.normalize("NFC", chr(cp).lower().upper()) != chr(cp)
    ]
    assert "".join(lost) == checks._CASE_LOST


def test_decomposed_is_what_nfc_changes():
    """The code says what it is on every letter that has a case or that NFC
    changes, wherever it stands in the word."""
    seen = 0
    for cp in range(0x80, 0x110000):
        ch = chr(cp)
        nfc = unicodedata.normalize("NFC", ch)
        if not ch.isalpha() or ch.lower() == ch == ch.upper() == nfc or 0x20000 <= cp < 0x323B0 or 0xF900 <= cp < 0xFB00:
            continue  # ... and not the ideographs that NFC writes as others
        seen += 1
        for word in (ch + "a", "A" + ch + "A"):
            for orthography in SCRIPTS:
                for start, end, code, suggestion in validate(word, orthography):
                    assert code != "decomposed" or unicodedata.normalize("NFC", word) == suggestion != word, (cp, word)
    assert seen > 2_000


def test_the_golden_inputs():
    """Of the inputs of 0.12.0 none has such a letter: nothing changes in
    ``validate``. The three new ones are these words."""
    old, new = (json.loads((GOLDEN / f"golden-{version}.json").read_bytes().decode("utf-8"))["results"]
                for version in ("0.12.0", "0.13.0"))
    fields = [f"validate_{orthography}" for orthography in SCRIPTS]
    changed = {i for i, row in old.items() if any(row[field] != new[i][field] for field in fields)}
    assert changed == {"c1425", "c1426", "c1427"}
    for i in ("c1425", "c1426"):
        assert old[i]["validate_latin_1995"] and not new[i]["validate_latin_1995"]


def test_the_golden_fields_of_convert_are_those_of_0_12_0():
    """On every input, the new ones too. ``convert_name`` changes in Cyrillic
    only: two inputs of 0.12.0 (a name and a degree), and the names added."""
    old, new = (json.loads((GOLDEN / f"golden-{version}.json").read_bytes().decode("utf-8"))
                for version in ("0.12.0", "0.13.0"))
    assert old["rules_version"] == new["rules_version"] == "uz-2026-alphabet+project-2026.12.7"
    changed = {}
    for i, row in old["results"].items():
        for field, value in row.items():
            if new["results"][i][field] != value:
                changed.setdefault(field, []).append(i)
    names = changed.pop("convert_name_to_cyrillic")
    assert set(changed) == {f"validate_{orthography}" for orthography in SCRIPTS}
    assert [i for i in names if i <= "c1424"] == ["c1128", "c1172"]


def test_a_changed_convert_name_does_not_need_a_new_rules_version(tmp_path):
    """RULES_VERSION answers for convert, to_latin and to_cyrillic."""
    spec = importlib.util.spec_from_file_location("golden_tool", GOLDEN.parent / "tools" / "golden.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    for field, problems in (("convert_name_to_cyrillic", 0), ("convert_nodates_to_cyrillic", 1)):
        for version, value in (("0.12.0", "a"), ("0.13.0", "b")):
            doc = {"library_version": version, "rules_version": "uz+project-2026.12", "results": {"c0001": {field: value}}}
            (tmp_path / f"golden-{version}.json").write_text(json.dumps(doc), encoding="utf-8")
        assert len(tool.rules_version_problems(tmp_path)) == problems


def test_the_measure_of_time_tells_quadratic_work(monkeypatch):
    """``timing.linear``: work that grows with the length passes, and work that
    grows with its square does not."""
    linear(range, lambda numbers: sum(n for n in numbers), 100_000)
    monkeypatch.setattr(timing, "PAUSES", ())  # the waits of 0.17.1 would only make this longer
    with pytest.raises(AssertionError, match="ms"):
        linear(range, lambda numbers: sum(1 for _ in numbers for _ in numbers), 1_000)
