"""Changes in 0.15.0.

A. Names of places and of people: ``tables.KNOWN_NAMES``, the 90 of
   ``evaluation/names-2026-12/names.tsv`` (``Irkutsk`` Иркутск, ``Nyu-York``
   Нью-Йорк, ``Nobel`` Нобель). A name is found whole, alone or with Uzbek
   suffixes, by ``convert`` with its table and by ``convert_name`` always. A
   ``ь`` that ends it goes before a suffix (``Marselga`` Марселга). The places
   and the people known by one name are found in lowercase too, except
   ``versal``; the first names with a capital only, but in ``convert_name`` in
   any case. Words that only begin as a name are as they were (``KEPT``).

``js/test/changes-0.15.0.test.js`` has the same tables for the JavaScript
port.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from akademtranslit import (
    CYRILLIC,
    LATIN_1995,
    LATIN_2026,
    convert,
    convert_detailed,
    convert_name,
    cyrillic_spelling,
    to_cyrillic,
)
from akademtranslit.lexicon import Lexicon, builtin
from akademtranslit.lexicon_data import PROPER_NAMES
from akademtranslit.tables import KNOWN_NAMES

REPO = Path(__file__).resolve().parent.parent
NAMES_FILE = REPO / "evaluation" / "names-2026-12" / "names.tsv"

# --- A: names of places and of people --------------------------------------------------------


def _capital(word: str) -> str:
    return "-".join(part[:1].upper() + part[1:] for part in word.split("-"))


def _suffixed(latin: str) -> list:
    ga = ("ka", "ка") if latin.endswith("k") else ("ga", "га")
    return [ga, ("ning", "нинг"), ("da", "да"), ("dan", "дан"), ("lik", "лик"), ("liklar", "ликлар"), ("lari", "лари")]


def test_the_list_is_the_file():
    if not NAMES_FILE.is_file():
        pytest.skip("evaluation/ is not here")
    lines = NAMES_FILE.read_bytes().decode("utf-8").splitlines()
    assert lines[1].split("\t") == ["latin_1995", "cyrillic", "kind", "case"]
    rows = [line.split("\t") for line in lines[2:]]
    assert len(rows) == 90 and rows == sorted(rows)
    assert {(row[2], row[3]) for row in rows} == {
        ("place", "any"), ("place", "capital"), ("person", "any"), ("first-name", "capital"),
    }
    in_table = {(name[0], name[1]) for name in KNOWN_NAMES}
    assert in_table == {
        (latin.lower(), cyrillic.lower()) if case == "any" else (latin, cyrillic) for latin, cyrillic, _, case in rows
    }
    assert len(KNOWN_NAMES) == 90 and builtin().names == PROPER_NAMES + KNOWN_NAMES
    # The ь that ends a name goes before a suffix.
    assert all((len(name) == 3) == name[1].endswith("ь") for name in KNOWN_NAMES)


@pytest.mark.parametrize("name", KNOWN_NAMES, ids=lambda name: name[0])
def test_a_name(name):
    latin, cyrillic, before = _capital(name[0]), _capital(name[1]), _capital(name[-1])
    in_2026 = convert(latin, LATIN_1995, LATIN_2026)
    for function in (convert, convert_name):
        for text, source in ((latin, LATIN_1995), (latin, "auto"), (in_2026, LATIN_2026)):
            assert function(text, source, CYRILLIC) == cyrillic
            assert function(text.upper(), source, CYRILLIC) == cyrillic.upper()
            for ending, written in _suffixed(latin):
                assert function(text + ending, source, CYRILLIC) == before + written
                assert function((text + ending).upper(), source, CYRILLIC) == (before + written).upper()
    assert convert_name(name[0].lower(), LATIN_1995, CYRILLIC) == name[1].lower()
    if name[0].islower():
        assert convert(name[0], LATIN_1995, CYRILLIC) == name[1]
        assert convert(name[0] + "da", LATIN_1995, CYRILLIC) == name[-1] + "да"
    assert cyrillic_spelling(cyrillic) is None


# (latin_1995, convert, convert_name)
TEXTS = [
    ("Marselga", "Марселга", "Марселга"),
    ("Gogolning", "Гоголнинг", "Гоголнинг"),
    ("Irkutskda", "Иркутскда", "Иркутскда"),
    ("Irkutskka", "Иркутскка", "Иркутскка"),
    ("Nyu-Yorklik", "Нью-Йорклик", "Нью-Йорклик"),
    ("Nyu-Yorklikka", "Нью-Йоркликка", "Нью-Йоркликка"),
    ("Nyu-Yorkkacha", "Нью-Йорккача", "Нью-Йорккача"),
    ("Albert Rudolf Mendel", "Альберт Рудольф Мендель", "Альберт Рудольф Мендель"),
    ("albert, elza", "алберт, элза", "альберт, эльза"),
    ("versal, Versal, VERSAL", "версал, Версаль, ВЕРСАЛЬ", "версаль, Версаль, ВЕРСАЛЬ"),
    ("Syerra-Leone, Syerra", "Сьерра-Леоне, Сьерра", "Сьерра-Леоне, Сьерра"),
    ("Sent-Kits va Nevis, Kits", "Сент-Китс ва Невис, Китс", "Сент-Китс ва Невис, Китс"),
    ("'Nyu-York' va Marsel.", "'Нью-Йорк' ва Марсель.", "Нью-Йорк' ва Марсель."),
]

# Words that begin as a name of the list does, and are no form of it: as in 0.14.0.
KEPT = [
    ("Mendeleyev", "Менделеев"), ("Mendeleyevga", "Менделеевга"), ("Kazanova", "Казанова"), ("kazanova", "казанова"),
    ("Bazelyuk", "Базелюк"), ("Olimpiya", "Олимпия"), ("permanganat", "перманганат"), ("Permanent", "Перманент"),
    ("tverdogo", "твердого"), ("Lilliput", "Лиллипут"), ("kitsimon", "китсимон"), ("Danielyan", "Даниэлян"),
    ("Alberto", "Алберто"), ("Elzaxon", "Элзахон"), ("Sibiryak", "Сибиряк"), ("Nobeliy", "Нобелий"),
    ("Perma", "Перма"), ("Kits-Kot", "Китс-Кот"),
]


@pytest.mark.parametrize("latin, cyrillic, name", TEXTS)
def test_texts(latin, cyrillic, name):
    assert convert(latin, LATIN_1995, CYRILLIC) == cyrillic
    assert convert_name(latin, LATIN_1995, CYRILLIC) == name


@pytest.mark.parametrize("latin, cyrillic", KEPT)
def test_words_that_begin_as_a_name(latin, cyrillic):
    without = Lexicon("", "", (), PROPER_NAMES + tuple(name for name in KNOWN_NAMES if name[0] != "kits"))
    assert to_cyrillic(latin) == cyrillic
    if not latin.startswith("Kits"):
        assert to_cyrillic(latin, lexicon=without) == to_cyrillic(latin, lexicon=False)


def test_the_names_are_for_cyrillic_with_the_table_only():
    assert to_cyrillic("Irkutsk, Nyu-York", lexicon=False) == "Иркуцк, Ню-Ёрк"
    assert convert("Irkutsk, Nyu-York, Marselga", LATIN_1995, LATIN_2026) == "Irkutsk, Nyu-York, Marselga"
    assert convert_name("Иркутск, Нью-Йорк, Марсель", CYRILLIC, LATIN_1995) == "Irkutsk, Nyu-York, Marsel"
    assert [(word.result, word.reasons) for word in convert_detailed("Marselga", LATIN_1995, CYRILLIC)] == [
        ("Марселга", ("proper-name",)),
    ]
    # An official name keeps its ь before a suffix, as before (0.9.0).
    assert to_cyrillic("Belarusda") == "Беларусьда"


def test_cyrillic_spelling_of_names():
    for right in ("Иркутск", "Китс", "Нью-Йорк", "Марсель", "Марселга", "Сент-Китс", "Ницца", "Казань", "казань"):
        assert cyrillic_spelling(right) is None, right
    for wrong, right in (
        ("Марсел", "Марсель"), ("Ню-Йорк", "Нью-Йорк"), ("ню-йоркда", "нью-йоркда"), ("Филаделфия", "Филадельфия"),
        ("Албертга", "Альбертга"), ("Сюрих", "Цюрих"), ("Казан", "Казань"),
    ):
        assert cyrillic_spelling(wrong) == right
    # A word with a hyphen that is no name; capitals.
    for word in ("автомобил-фургон", "е-илова", "Ню-Ёрк", "НЮ-ЙОРК", "-Марсел", "Марсел-", "Марсел--Марсел", "-", "---"):
        assert cyrillic_spelling(word) is None, word


def test_a_table_with_names_in_lowercase():
    table = Lexicon("", "test", (), [("marsel", "марсель", "марсел"), ("Versal", "Версаль"), ("shosh-kent", "шошь-кент")])
    assert table.names == (("marsel", "марсель", "марсел"), ("Versal", "Версаль"), ("shosh-kent", "шошь-кент"))
    for latin, cyrillic in (
        ("marsel Marsel MARSEL", "марсель Марсель МАРСЕЛЬ"), ("marselga MARSELGA", "марселга МАРСЕЛГА"),
        ("versal Versal Versalga", "версал Версаль Версальга"), ("Shosh-Kent shosh-kentda", "Шошь-Кент шошь-кентда"),
    ):
        assert convert(latin, LATIN_1995, CYRILLIC, lexicon=table) == cyrillic
        assert convert(convert(latin, LATIN_1995, LATIN_2026), LATIN_2026, CYRILLIC, lexicon=table) == cyrillic
    assert table.name_before_suffix(("Марсель",)) == "Марсел"
    assert table.name_before_suffix(("Версаль",)) == "Версаль"
    for bad in ([("marsel", "марсель", "марс")], [("marsel", "марсел", "марсел")]):
        with pytest.raises(ValueError):
            Lexicon("", "", (), bad)
    with pytest.raises(TypeError):
        Lexicon("", "", (), [("a", "а", "а", "а")])
