"""Changes in 0.17.1.

A. ``-sit`` is -цит only in the names of cells (``leykosit`` лейкоцит), by the
   shape of what stands before it: not in ``opposit``, ``kosit``, ``tosit``.
   Loanwords with ``s`` for ``z`` (``deposit`` депозит, ``visa`` виза), and
   ``meyoz`` мейоз, ``stupitsa`` ступица, ``sokol`` цоколь.
   ``cyrillic_spelling("депосит")`` is депозит.
B. ``timing.linear`` measures again after a wait, so that a machine that is slow
   for some seconds fails nothing. A long word of many ``ts`` is read in a time
   that grows with its length.
C. A root, a stem that takes suffixes only, and a name are found before a
   particle and before a verb made with ``-la-`` too (``leykositku`` лейкоцитку,
   ``dietalab`` диеталаб): ``rules.STEM_ENDINGS``.

``js/test/changes-0.17.1.test.js`` has the same tables for the JavaScript
port.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import timing
from timing import linear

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


# --- B: the measure of time ------------------------------------------------------------------------


def _machine(monkeypatch, cost):
    """A clock that only ``run(n)``, by ``cost(n, now)`` seconds, and the waits move; and the waits."""
    now, waits = [0.0], []

    def wait(seconds):
        waits.append(seconds)
        now[0] += seconds

    def run(n):
        now[0] += cost(n, now[0])

    monkeypatch.setattr(timing, "_clock", lambda: now[0])
    monkeypatch.setattr(timing, "_now", lambda: now[0])
    monkeypatch.setattr(timing, "_wait", wait)
    return run, now, waits


def test_a_slow_spell_fails_nothing(monkeypatch):
    # The times of the run that failed by chance: 36.9 ms and 1,042.8 ms, where the long one takes 295 ms on a quiet machine.
    slow_until = 18
    run, now, waits = _machine(
        monkeypatch, lambda n, at: 0.0369 if n == 5_000 else 1.0428 if at < slow_until else 0.295
    )
    linear(lambda n: n, run, 20_000)
    # Twelve turns and a measure of three took it to 16.5 s; it waited, and measured until the machine was itself again.
    assert waits == [0.5] and slow_until < now[0] < slow_until + 5


@pytest.mark.parametrize("unit", [1e-8, 1e-7, 3e-7])
def test_quadratic_work_fails_after_all_the_waits(monkeypatch, unit):
    run, now, waits = _machine(monkeypatch, lambda n, at: unit * n * n)
    with pytest.raises(AssertionError, match="times, size 250: .* ms; size 2000: .* ms"):
        linear(lambda n: n, run, 1_000)
    assert waits == list(timing.PAUSES[:len(waits)]) and waits
    # The turns before the first measure, and then no more than twenty seconds.
    first = 12 * unit * (250 ** 2 + 2_000 ** 2)
    assert now[0] < first + 1 + timing.IN_ALL


def test_linear_work_does_not_wait(monkeypatch):
    run, now, waits = _machine(monkeypatch, lambda n, at: 1e-5 * n)
    linear(lambda n: n, run, 1_000)
    assert waits == [] and now[0] < 1


# --- B: a long word of many ts -----------------------------------------------------------------------


@pytest.mark.parametrize("piece", ["ц", "ца", "тс"])
def test_a_long_word_of_ts(piece):
    # Eight times as long took 22 times as long at 5,000 and 40,000 letters, and more at these.
    linear(lambda n: (piece * n)[:n], cyrillic_spelling, 60_000)


def test_ts_by_what_stands_around_it():
    # The words before a ts, whole and as the end or the beginning of a longer one.
    for latin, cyrillic in (
        ("glitsin, oksitotsin, rifampitsin, amikatsin, aktsiz, patsan", "глицин, окситоцин, рифампицин, амикацин, акциз, пацан"),
        ("azitromitsin, doksorubitsin, levofloksatsin, meditsinam", "азитромицин, доксорубицин, левофлоксацин, медицинам"),
        ("tablitsada, chechevitsa, chechevitsasi", "таблицада, чечевица, чечевицаси"),
        ("kontaktsiz, bitsin, ketsa, patsiz, hayotsizlik", "контактсиз, битсин, кетса, патсиз, ҳаётсизлик"),
        ("adabiyotshunos, tsement, operatsiya, tijoratsaroy", "адабиётшунос, цемент, операция, тижоратсарой"),
    ):
        assert to_cyrillic(latin, lexicon=False) == cyrillic


# --- C: what may close a word after a root, a stem and a name ----------------------------------------------

ENDINGS = [
    ("ku", "ку"), ("ki", "ки"), ("chi", "чи"), ("mikan", "микан"), ("mikin", "микин"), ("larku", "ларку"), ("niki", "ники"),
    ("dirki", "дирки"), ("lab", "лаб"), ("laydi", "лайди"), ("lagan", "лаган"), ("lamoq", "ламоқ"), ("lash", "лаш"),
    ("lashgan", "лашган"), ("lanish", "ланиш"), ("lanmaydi", "ланмайди"), ("lantirildi", "лантирилди"), ("latish", "латиш"),
]


@pytest.mark.parametrize("latin,cyrillic", [
    # roots
    ("leykosit", "лейкоцит"), ("oosit", "ооцит"), ("perisit", "перицит"), ("gentamisin", "гентамицин"), ("motosikl", "мотоцикл"),
    ("retrobulbar", "ретробульбар"), ("pulsar", "пульсар"),
    # stems that take suffixes only
    ("dieta", "диета"), ("rezba", "резьба"), ("visa", "виза"), ("puls", "пульс"), ("sentr", "центр"), ("alfa", "альфа"),
    # words with no root
    ("vosita", "восита"), ("nemis", "немис"), ("kanal", "канал"),
])
def test_a_particle_and_a_verb_change_nothing_before_them(latin, cyrillic):
    for ending, written in ENDINGS:
        for case in (str, str.upper):
            assert to_cyrillic(case(latin + ending)) == case(cyrillic + written)


def test_my_and_your_after_a_vowel():
    assert to_cyrillic("visam, visang, visamni, visangda, plasmamga, dietam, dietangmi, rezbamku, VISAM") == (
        "визам, визанг, визамни, визангда, плазмамга, диетам, диетангми, резьбамку, ВИЗАМ"
    )
    assert to_cyrillic("Nitsam, Yaltamni, Yaltangda") == "Ниццам, Ялтамни, Ялтангда"
    # After a consonant they are no suffixes, and a longer word is another one.
    assert to_cyrillic("sexm, visantiya, dietantioat, protestm") == "сехм, висантия, диэтантиоат, протестм"


def test_valva_and_valvala():
    # The one word whose root goes away: valva is вальва, and valvalamoq (to burn) another word.
    assert to_cyrillic("valva, valvaku, valvalar, valvalarni") == "вальва, вальваку, вальвалар, вальваларни"
    assert to_cyrillic("valvala, valvalab, valvaladi, valvalagan") == "валвала, валвалаб, валвалади, валвалаган"


def test_a_name_before_a_particle():
    assert to_cyrillic("Marselku, Irkutskmi, Irkutskku, Nyu-Yorkmikan, SYURIXKU") == (
        "Марселку, Иркутскми, Иркутскку, Нью-Йоркмикан, ЦЮРИХКУ"
    )
    assert to_cyrillic("Sokolku, sokolku") == "Соколку, цоколку"
    assert convert_name("Albertku, Volterki", target=CYRILLIC) == "Альбертку, Вольтерки"


def test_words_that_only_begin_as_a_stem():
    # The endings are whole ones: replantatsiya and sentroq are not рэп and центр.
    assert to_cyrillic("replantatsiya, replika, sentroq, sentrogʻ") == "реплантация, реплика, сентроқ, сентроғ"
    assert to_cyrillic("protestlar, plasmassaku, dietantioat") == "протестлар, пласмассаку, диэтантиоат"


# Where a word and its suffix met as the letters of a root do: 12 pairs in 0.17.0.
@pytest.mark.parametrize("latin,cyrillic", [
    ("abssizingina, abssizin, abssizini", "абсцизингина, абсцизин, абсцизини"),
    ("ortoftalmi, ortoftalmikan, oftalmolog", "ортофталми, ортофталмикан, офтальмолог"),
    ("tirkalsinidir, kalsinid", "тиркалсинидир, кальцинид"),
    ("laplasianidor, akrosianoz", "лапласианидор, акроцианоз"),
    ("setilov, setili, setilpiridin", "сетилов, сетили, цетилпиридин"),
    ("geologlisinoma, glisin, poliglisini", "геологлисинома, глицин, полиглицини"),
    ("kesiklik, kesiklikda, motosikllar, tetrasiklinlarda", "кесиклик, кесикликда, мотоцикллар, тетрациклинларда"),
    # A front in -o and a word that begins with sit-: not a cell.
    ("mikrosituatsiya, makrosituatsiyada, leykosituriya", "микроситуация, макроситуацияда, лейкоцитурия"),
])
def test_the_borders_that_were_left(latin, cyrillic):
    assert to_cyrillic(latin) == cyrillic


def test_the_endings_in_linear_time():
    for piece in ("lash", "lashtir", "lan", "chi", "lik", "la"):
        for start in ("dieta", "leykosit", "sentr"):
            linear(lambda n: (start + piece * n)[:n] + "x", to_cyrillic, 6_000)
