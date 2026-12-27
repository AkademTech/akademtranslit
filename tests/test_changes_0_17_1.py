"""Changes in 0.17.1.

A. ``-sit`` is -цит only in the names of cells (``leykosit`` лейкоцит), by the
   shape of what stands before it: not in ``opposit``, ``kosit``, ``tosit``.
   Loanwords with ``s`` for ``z`` (``deposit`` депозит, ``visa`` виза), and
   ``meyoz`` мейоз, ``stupitsa`` ступица, ``sokol`` цоколь.
   ``cyrillic_spelling("депосит")`` is депозит.

``js/test/changes-0.17.1.test.js`` has the same tables for the JavaScript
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
    convert_name,
    cyrillic_spelling,
    fold_cyrillic,
    normalize,
    to_cyrillic,
)

REPO = Path(__file__).resolve().parent.parent


def _capital(word: str) -> str:
    return word[:1].upper() + word[1:]


def _rows() -> list:
    path = REPO / "evaluation" / "misspellings-2026-12" / "sz.tsv"
    if not path.is_file():
        pytest.skip("evaluation/misspellings-2026-12 is not here")
    lines = path.read_bytes().decode("utf-8").splitlines()
    return [tuple(line.split("\t")) for line in lines if not line.startswith("#")][1:]


# --- A: the file -----------------------------------------------------------------------------

# With a capital it is a name, and stays as it was.
SOKOL = {"sokol": "сокол", "sokolda": "соколда"}


@pytest.mark.parametrize("case", [_capital, str.upper])
def test_every_word_of_the_file(case):
    rows = _rows()
    assert len(rows) == 155 and {row[2] for row in rows} == {"misspelt", "cell", "as-before", "other"}
    assert [row for row in rows if to_cyrillic(row[0]) != row[1]] == []
    assert [row for row in rows if to_cyrillic(case(row[0])) != case(SOKOL.get(row[0], row[1]))] == []


def test_the_file_and_the_other_alphabets():
    for latin, cyrillic, _ in _rows():
        in_2026 = convert(latin, LATIN_1995, LATIN_2026)
        assert convert(in_2026, LATIN_2026, CYRILLIC) == cyrillic
        # The 2026 Latin and the search keys of a misspelt word are as they were: letter by letter.
        assert in_2026 == convert(latin, LATIN_1995, LATIN_2026, lexicon=False)
    assert convert("депозит, цоколь, мейоз", CYRILLIC, LATIN_1995) == "depozit, sokol, meyoz"
    for wrong, right in (("deposit", "depozit"), ("депосит", "депозит")):
        assert normalize(wrong) != normalize(right) and fold_cyrillic(wrong) != fold_cyrillic(right)


# --- A: -sit -----------------------------------------------------------------------------------

# Cells that are in no file.
CELLS = [
    ("astrosit", "астроцит"), ("podosit", "подоцит"), ("keratinosit", "кератиноцит"), ("oligodendrosit", "олигодендроцит"),
    ("timosit", "тимоцит"), ("miosit", "миоцит"), ("kardiomiosit", "кардиомиоцит"), ("melanosit", "меланоцит"),
    ("lipofagosit", "липофагоцит"), ("liposit", "липоцит"), ("preadiposit", "преадипоцит"), ("oosit", "ооцит"),
    ("ovosit", "овоцит"), ("perisit", "перицит"), ("spermatosit", "сперматоцит"), ("amebosit", "амебоцит"),
    ("pinosit", "пиноцит"), ("enterosit", "энтероцит"),
]


@pytest.mark.parametrize("latin,cyrillic", CELLS)
def test_cells(latin, cyrillic):
    for suffix, written in (
        ("", ""), ("lar", "лар"), ("i", "и"), ("larning", "ларнинг"), ("da", "да"), ("oz", "оз"), ("ar", "ар"), ("cha", "ча"),
    ):
        for case in (str, _capital, str.upper):
            assert to_cyrillic(case(latin + suffix)) == case(cyrillic + written)


@pytest.mark.parametrize("latin,cyrillic", [
    ("nosit", "носит"), ("prosit", "просит"), ("imposit", "импосит"), ("transposit", "транспосит"), ("disposit", "диспосит"),
    ("Abdubosit, Abdulbosit", "Абдубосит, Абдулбосит"), ("bevosita, audiovosita", "бевосита, аудиовосита"),
    ("bositlar, tositadi, kositgan", "боситлар, тоситади, коситган"), ("opposito, posito", "оппосито, посито"),
])
def test_words_that_only_look_like_cells(latin, cyrillic):
    assert to_cyrillic(latin) == cyrillic
    assert to_cyrillic(latin.upper()) == cyrillic.upper()
    for word in cyrillic.split(", "):
        assert cyrillic_spelling(word.lower()) is None


# --- A: s for z ----------------------------------------------------------------------------------

SUFFIXES = [
    ("", ""), ("lar", "лар"), ("i", "и"), ("ni", "ни"), ("ning", "нинг"), ("larimizdan", "ларимиздан"), ("da", "да"), ("dagi", "даги"),
    ("ga", "га"), ("li", "ли"), ("chi", "чи"), ("mi", "ми"),
]


@pytest.mark.parametrize("wrong,right,cyrillic", [
    ("deposit", "depozit", "депозит"), ("visa", "viza", "виза"), ("president", "prezident", "президент"),
    ("resurs", "resurs", "ресурс"), ("magasin", "magazin", "магазин"), ("plasma", "plazma", "плазма"),
    ("organisator", "organizator", "организатор"), ("sintes", "sintez", "синтез"), ("desinfektsiya", "dezinfektsiya", "дезинфекция"),
])
def test_the_same_cyrillic_for_both_spellings(wrong, right, cyrillic):
    for suffix, written in SUFFIXES:
        assert to_cyrillic(wrong + suffix) == to_cyrillic(right + suffix) == cyrillic + written


@pytest.mark.parametrize("latin,cyrillic", [
    ("resurs, visol, tasir, hosil, vosita, nosir, musika", "ресурс, висол, тасир, ҳосил, восита, носир, мусика"),
    # They begin as a stem that takes suffixes only.
    ("protest, plasmassa, diagnostika, prognostik", "протест, пласмасса, диагностика, прогностик"),
    ("analitik, sintetik, nevrologiya, musiqa", "аналитик, синтетик, неврология, мусиқа"),
])
def test_words_with_an_s_of_their_own(latin, cyrillic):
    assert to_cyrillic(latin) == cyrillic
    assert to_cyrillic(latin.upper()) == cyrillic.upper()


# --- A: three words of other fields ----------------------------------------------------------------


def test_sokol():
    # A word in lowercase, a name with a capital or all in capitals.
    assert to_cyrillic("sokol, sokoli, sokolni, sokollar") == "цоколь, цоколи, цоколни, цоколлар"
    assert to_cyrillic("Sokol, Sokolda, Sokolov, Sokolova, SOKOL") == "Сокол, Соколда, Соколов, Соколова, СОКОЛ"
    assert to_cyrillic("sokolov") == "соколов"
    assert convert_name("Sokol, sokol", target=CYRILLIC) == "Сокол, сокол"


def test_meyoz_and_stupitsa():
    assert to_cyrillic("meyoz, Meyozning, meyotik") == "мейоз, Мейознинг, мейотик"
    assert to_cyrillic("stupitsa, stupitsani, STUPITSALAR") == "ступица, ступицани, СТУПИЦАЛАР"
    assert to_cyrillic("stupitsa", lexicon=False) == "ступица"


# --- A: cyrillic_spelling ----------------------------------------------------------------------------


def test_cyrillic_spelling_of_z():
    for wrong, right in (
        ("депосит", "депозит"), ("Депоситлар", "Депозитлар"), ("посиция", "позиция"), ("поситсия", "позиция"),
        ("пресидент", "президент"), ("ресултат", "результат"), ("телевисор", "телевизор"), ("висаси", "визаси"),
    ):
        assert cyrillic_spelling(wrong) == right and cyrillic_spelling(right) is None
    # Words of their own.
    for word in ("висит", "сокол", "Сокол", "соколлар", "ресурс", "висол", "косит", "тосит", "оппосит", "мусика", "протест"):
        assert cyrillic_spelling(word) is None


def test_cyrillic_spelling_of_the_file():
    for latin, cyrillic, kind in _rows():
        assert cyrillic_spelling(cyrillic) is None
        as_spelt = to_cyrillic(latin, lexicon=False)
        if kind == "misspelt" and as_spelt != "висит":
            assert cyrillic_spelling(as_spelt) == cyrillic
