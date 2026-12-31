"""Changes in 0.16.0.

A. Abbreviations of Uzbek: ``tables.UZBEK_ABBREVIATIONS``, the 41 (46 since 0.17.0) of
   ``evaluation/abbreviations-2026-12/abbreviations.tsv``, in every direction
   (``YTT`` ЯТТ, ``GES`` ГЭС, МЧЖ ``MChJ``), in capitals only, alone or before a
   suffix. ``BYD``, the make of cars, stays as it is, and БЮД is ``BYUD``. ``DXX`` and ``MXX`` are abbreviations, and numerals only where the
   words beside them say so. In a short word all in capitals ``TS`` is ТС, not Ц.
   Going to Cyrillic, the mark between an abbreviation and a suffix is dropped
   (``AQSh'ga`` АҚШга). ``normalize`` is as it was.
B. Ten more misspelt loanwords in the table of stems (``reestr`` реестр), and
   stems and names where a ``t`` and an ``s`` of two parts meet (``sportsmen``
   спортсмен, ``Vatson`` Ватсон), which ``cyrillic_spelling`` knows too. The
   rules read ``-soz``, ``-sifat`` and ``-sira-`` after a ``t`` (``soatsoz``
   соатсоз), and the endings of a verb and ``-san`` (``ketsaydi`` кетсайди,
   ``yigitsan`` йигитсан). The questions ``emasmisan`` and ``emasmisiz`` are forms of ``emoq``.
C. ``stems(..., derived=True)`` does not read ``boshlik`` where the list has
   ``boshliq``, ``metallli`` for ``metalli``, nor ``yozmoqli``.
D. ``stems`` reads an abbreviation of two capitals (``PQda``), and
   ``WordList.known`` knows ``DNKka``. A Russian word in an Uzbek sentence
   (Дадам борщ пиширди.) does not make it Russian for ``russian_spans``.

``js/test/changes-0.16.0.test.js`` has the same tables for the JavaScript
port.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from timing import linear

from akademtranslit import (
    CYRILLIC,
    LATIN_1995,
    LATIN_2026,
    WordList,
    convert,
    convert_detailed,
    convert_name,
    cyrillic_spelling,
    migration_report,
    normalize,
    russian_spans,
    segments,
    stems,
    to_ascii,
    to_cyrillic,
    validate,
)
from akademtranslit import forms, russian
from akademtranslit.lexicon import builtin
from akademtranslit.tables import TS_SHORT_WORDS, UZBEK_ABBREVIATIONS

REPO = Path(__file__).resolve().parent.parent
ABBREVIATIONS_FILE = REPO / "evaluation" / "abbreviations-2026-12" / "abbreviations.tsv"

# --- A: the list ----------------------------------------------------------------------------


def _rows() -> list:
    lines = ABBREVIATIONS_FILE.read_text(encoding="utf-8").splitlines()
    assert lines[1].split("\t") == ["latin_1995", "cyrillic", "latin_2026", "source", "meaning"]
    return [line.split("\t") for line in lines[2:]]


def test_the_list_is_the_file():
    if not ABBREVIATIONS_FILE.is_file():
        pytest.skip("evaluation/abbreviations-2026-12 is not here")
    rows = _rows()
    assert len(rows) == 46  # 41 in 0.16.0, 5 more in 0.17.0
    assert [(latin, cyrillic) for latin, cyrillic, *_ in rows] == list(UZBEK_ABBREVIATIONS)
    assert [row[0] for row in rows] == sorted((row[0] for row in rows), key=str.upper)
    for latin, cyrillic, latin_2026, source, meaning in rows:
        assert convert(latin, LATIN_1995, LATIN_2026) == latin_2026
        assert source in ("lex.uz", "team") and meaning


SUFFIXES = [("lar", "лар"), ("ga", "га"), ("ning", "нинг"), ("da", "да"), ("dagi", "даги"), ("i", "и")]


@pytest.mark.parametrize("latin,cyrillic", UZBEK_ABBREVIATIONS, ids=lambda value: value)
@pytest.mark.parametrize("lexicon", [True, False])
def test_every_abbreviation_in_every_direction(latin, cyrillic, lexicon):
    latin_2026 = convert(latin, LATIN_1995, LATIN_2026)
    forms = {LATIN_1995: latin, CYRILLIC: cyrillic, LATIN_2026: latin_2026}
    for source, text in forms.items():
        for target, expected in forms.items():
            assert convert(text, source, target, lexicon=lexicon) == expected
            for ending, written in SUFFIXES:
                ending_of = {CYRILLIC: written, LATIN_1995: ending, LATIN_2026: ending}
                assert convert(text + ending_of[source], source, target, lexicon=lexicon) == expected + ending_of[target]
                # In a heading all is in capitals, and SH, CH, not Sh, Ch.
                heading = (text + ending_of[source]).upper()
                if heading not in ("DXXI", "MXXI"):  # numerals
                    assert convert(heading, source, target, lexicon=lexicon) == (expected + ending_of[target]).upper()


TO_CYRILLIC = [
    # The words of the task.
    ("DTS talablari", "ДТС талаблари"),
    ("ATSlar", "АТСлар"),
    ("YTT sifatida", "ЯТТ сифатида"),
    ("YIDXPga", "ЯИДХПга"),
    ("TDYU rektori", "ТДЮУ ректори"),
    ("GES, SES, MEK, MAGATE", "ГЭС, СЭС, МЭК, МАГАТЭ"),
    ("MChJ, MCHJ, MChJning, MCHJning", "МЧЖ, МЧЖ, МЧЖнинг, МЧЖнинг"),
    # With small letters in the abbreviation: these looked like a token.
    ("QYoSV, SNiP, SNiPga, SNiPʼga", "ҚЙоСВ, СНиП, СНиПга, СНиПга"),
    # -ka after a K, -qa after a Q, and a hyphen, a number, quotes beside it.
    ("MEKka, TEQQqa", "МЭКка, ТЭҚҚқа"),
    ("GES-1, «GES», 'DTS', ATS-32", "ГЭС-1, «ГЭС», 'ДТС', АТС-32"),
    # Lowercase, and words that only begin like one.
    ("ges, met, ytt, Ytt, Ges", "гес, мет, йтт, Йтт, Гес"),
    ("TESLA, SESSIYA, MEKKA, TEOREMA, PETROV", "ТЕСЛА, СЕССИЯ, МЕККА, ТЕОРЕМА, ПЕТРОВ"),
    ("SESHANBA, TESHIK, GRESIYA", "СЕШАНБА, ТЕШИК, ГРЕСИЯ"),
]


@pytest.mark.parametrize("text,cyrillic", TO_CYRILLIC)
def test_abbreviations_to_cyrillic(text, cyrillic):
    assert convert(text, LATIN_1995, CYRILLIC) == cyrillic
    assert to_cyrillic(text) == cyrillic
    assert convert(convert(text, LATIN_1995, LATIN_2026), LATIN_2026, CYRILLIC) == cyrillic


FROM_CYRILLIC = [
    ("МЧЖнинг", "MChJning", "MÇJning"),
    ("ЯТТ, ЯИДХП, АЁҚШ, ТДЮУ", "YTT, YIDXP, AYQSH, TDYU", "YTT, YIDXP, AYQŞ, TDYU"),
    ("ДХХнинг, ТЭЦга, ШЭС", "DXXning, TETSga, SHES", "DXXning, TETSga, ŞES"),
    ("МЧЖЛАР, ЯТТНИНГ", "MCHJLAR, YTTNING", "MÇJLAR, YTTNING"),
    ("ятт, Ятт, юсти", "yatt, Yatt, yusti", "yatt, Yatt, yusti"),
    # Not in the list: a letter for Sh does not say how 1995 writes it.
    ("АҚШда", "AQSHda", "AQŞda"),
]


@pytest.mark.parametrize("cyrillic,latin_1995,latin_2026", FROM_CYRILLIC)
def test_abbreviations_from_cyrillic(cyrillic, latin_1995, latin_2026):
    assert convert(cyrillic, CYRILLIC, LATIN_1995) == latin_1995
    assert convert(cyrillic, CYRILLIC, LATIN_2026) == latin_2026
    assert convert(cyrillic, CYRILLIC, CYRILLIC) == cyrillic


# BYD is a make of cars, and stays; БЮД goes by the rules, both ways.
BYD = [
    ("BYD avtomobili", "BYD автомобили"),
    ("BYDga, BYDning, BYDlar, BYD'da", "BYDга, BYDнинг, BYDлар, BYDʼда"),
    ("BYD, «BYD», BYD-avtomobil", "BYD, «BYD», BYD-автомобиль"),
    ("BYUD, BYUDga, BYUDNING", "БЮД, БЮДга, БЮДНИНГ"),
]


@pytest.mark.parametrize("latin,cyrillic", BYD)
def test_byd_stays(latin, cyrillic):
    for source in (LATIN_1995, LATIN_2026, "auto"):
        assert convert(latin, source, CYRILLIC) == cyrillic
    canonical = latin.replace("'", "ʼ")
    for target in (LATIN_1995, LATIN_2026):
        assert convert(cyrillic, CYRILLIC, target) == canonical
        assert convert(latin, LATIN_1995, target) == canonical


def test_an_abbreviation_of_2026_in_1995():
    assert convert("MÇJ, ŞESga", LATIN_2026, LATIN_1995) == "MChJ, SHESga"
    assert convert("MCHJ, MChJ", LATIN_1995, LATIN_1995) == "MCHJ, MChJ"


# --- A: TS in a short word in capitals --------------------------------------------------------

TS_IN_CAPITALS = [
    ("OITS, OITSga", "ОИТС, ОИТСга"),
    ("RTS, RTSga, UTS, JOʻTS, KVTS", "РТС, РТСга, УТС, ЖЎТС, КВТС"),
    ("TST, TSR", "ТСТ, ТСР"),
    # Ordinary words in a heading.
    ("KONSTITUTSIYA, LITSEY, TSEX, SOTSIAL, TSIRK", "КОНСТИТУЦИЯ, ЛИЦЕЙ, ЦЕХ, СОЦИАЛ, ЦИРК"),
    ("LITSENZIYA, STANSIYA, AKTSIZ, SITSILIYA", "ЛИЦЕНЗИЯ, СТАНЦИЯ, АКЦИЗ, СИЦИЛИЯ"),
    ("BLITS, SPETS, LITSA, PITSA, KATS", "БЛИЦ, СПЕЦ, ЛИЦА, ПИЦЦА, КАЦ"),
    # Longer than five letters, or in lowercase: as before.
    ("rts, Rts", "рц, Рц"),
]


@pytest.mark.parametrize("text,cyrillic", TS_IN_CAPITALS)
def test_ts_in_a_short_word_in_capitals(text, cyrillic):
    assert to_cyrillic(text) == cyrillic
    assert convert(convert(text, LATIN_1995, LATIN_2026), LATIN_2026, CYRILLIC) == cyrillic


def test_the_short_words_with_ts(monkeypatch):
    assert list(TS_SHORT_WORDS) == sorted(TS_SHORT_WORDS)
    for word in TS_SHORT_WORDS:
        assert "ts" in word and len(word) <= 5
        assert "Ц" in to_cyrillic(word.upper())
    # A stem of the table does not need the list; each of the list does.
    written = {word: (to_cyrillic(word.upper()), to_cyrillic(word.upper(), lexicon=False)) for word in TS_SHORT_WORDS}
    monkeypatch.setattr("akademtranslit.rules.TS_SHORT_WORDS", ())
    needless = [
        word for word, before in written.items()
        if before == (to_cyrillic(word.upper()), to_cyrillic(word.upper(), lexicon=False))
    ]
    assert needless == []


def test_ts_says_both_readings():
    [record] = convert_detailed("RTS", target=CYRILLIC)
    assert (record.result, record.confidence, record.reasons, record.alternatives) == (
        "РТС", "ambiguous", ("ts-split",), ("РЦ",)
    )
    [record] = convert_detailed("YTTlar", target=CYRILLIC)
    assert (record.result, record.confidence, record.reasons, record.alternatives) == ("ЯТТлар", "certain", (), ())


# --- A: DXX and MXX, abbreviations and numerals ----------------------------------------------

NUMERALS = [
    ("DXX, MXX, DXXga, MXXning", "ДХХ, МХХ, ДХХга, МХХнинг"),
    ("Oʻzbekiston Respublikasi DXX", "Ўзбекистон Республикаси ДХХ"),
    ("DXX va MXX xodimlari, DXX boʻlimi", "ДХХ ва МХХ ходимлари, ДХХ бўлими"),
    ("XXI asr, XIX, MMXXVI", "XXI аср, XIX, MMXXVI"),
    ("DXX yil, DXX-yil, DXX YIL, MXX asrda, DXX bob", "DXX йил, DXX-йил, DXX ЙИЛ, MXX асрда, DXX боб"),
    ("DXIX–DXX, MXIX, MXX va MXXI", "DXIX–DXX, MXIX, MXX ва MXXI"),
]


@pytest.mark.parametrize("text,cyrillic", NUMERALS)
def test_dxx_and_mxx(text, cyrillic):
    assert convert(text, LATIN_1995, CYRILLIC) == cyrillic
    assert to_cyrillic(text) == cyrillic


# --- A: the mark between an abbreviation and a suffix ------------------------------------------

MARKS = [
    ("MChJʼning", "МЧЖнинг"),
    ("AQSh'ga", "АҚШга"),
    ("AQSHʼda", "АҚШда"),
    ("BMT’dagilar", "БМТдагилар"),
    ("BMK`ka", "БМКка"),
    ("OʻzMU'ga", "ЎзМУга"),
    ("RTS'ga", "РТСга"),
    # The mark is a letter, or belongs to one.
    ("MAʼno, SANʼat", "МАЪно, САНЪат"),
    ("TOGʻga", "ТОҒга"),
    ("maʼno, sanʼat", "маъно, санъат"),
    # No suffix: the quote around a word.
    ("'BMT', 'BMTga'", "'БМТ', 'БМТга'"),
    # The abbreviation stays in Latin, and the mark with it (0.12.0).
    ("PDF'ga", "PDFʼга"),
]


@pytest.mark.parametrize("mark", ["ʻ", "ʼ", "’", "‘", "´", "ʹ", "'", "`"])
def test_every_mark_is_dropped(mark):
    assert to_cyrillic(f"MChJ{mark}ning") == "МЧЖнинг"
    assert to_cyrillic(f"AQSh{mark}ga") == "АҚШга"


@pytest.mark.parametrize("text,cyrillic", MARKS)
def test_the_mark_before_a_suffix(text, cyrillic):
    assert convert(text, LATIN_1995, CYRILLIC) == cyrillic


def test_the_mark_stays_in_latin():
    assert convert("MChJʼning, AQSh'ga, TEO'ga", LATIN_1995, LATIN_2026) == "MÇJʼning, AQŞʼga, TEOʼga"
    # After an o any mark is ʻ in 1995, as in every word.
    assert convert("MÇJʼning, AQŞʼga, TEOʼga", LATIN_2026, LATIN_1995) == "MChJʼning, AQSHʼga, TEOʻga"
    assert convert("AQSh'ga", LATIN_1995, LATIN_1995) == "AQShʼga"


# --- A: the other functions --------------------------------------------------------------------


def test_the_keys_do_not_change():
    # A search key is by the letters: the two spellings are two keys.
    assert normalize("ЯТТ") == "yatt" and normalize("YTT") == "ytt"
    assert normalize("ДХХ") == normalize("DXX") == "dxx"
    assert normalize("МЧЖ") == normalize("MChJ") == normalize("MÇJ") == "mchj"


@pytest.mark.parametrize("word", ["ДЦ", "ГЕС", "ГЭС", "ДТС", "ГЕСга", "ДТСнинг", "ЙТТ", "ЯТТ", "МАГАТЕ", "МЕК", "АЦ"])
def test_cyrillic_spelling_says_nothing_of_abbreviations(word):
    assert cyrillic_spelling(word) is None


def test_the_other_functions():
    assert to_ascii("МЧЖ, ЯТТ") == "MChJ, YTT"
    assert validate("МЧЖ", LATIN_1995) == [(0, 3, "cyrillic-word", "MChJ")]
    assert migration_report("MChJning, YTTlar")["check"] == []
    assert segments("QYoSV va SNiPga") == [("QYoSV va SNiPga", None)]
    # A name is no text: the list is not for it.
    assert convert_name("GES", target=CYRILLIC) == "ГЕС"


# --- B: more misspelt loanwords, and t + s where two parts meet -----------------------------------

MISSPELT = [
    ("dietik", "диетик"), ("gigienist", "гигиенист"), ("ierarxik", "иерархик"), ("kariera", "карьера"),
    ("orientatsion", "ориентацион"), ("pietet", "пиетет"), ("proeksion", "проекцион"), ("proeksiya", "проекция"),
    ("reestr", "реестр"), ("siesta", "сиеста"),
]
TWO_PARTS = [
    ("otsoqol", "отсоқол"), ("oʻtsochar", "ўтсочар"),
    ("autsayder", "аутсайдер"), ("bestseller", "бестселлер"), ("butsi", "бутси"), ("detsad", "детсад"),
    ("detskiy", "детский"), ("internetsayt", "интернетсайт"), ("jitsu", "житсу"), ("kibersportsmen", "киберспортсмен"),
    ("otsos", "отсос"), ("otstavka", "отставка"), ("postskriptum", "постскриптум"), ("postsovet", "постсовет"),
    ("postsovetsk", "постсоветск"), ("sovetsk", "советск"), ("sportsmen", "спортсмен"),
    ("studentskiy", "студентский"), ("yaxtsmen", "яхтсмен"),
]

FORMS = [
    ("reestri", "реестри"), ("reestrlarda", "реестрларда"), ("proeksiyasi", "проекцияси"),
    ("proeksiyalash", "проекциялаш"), ("proeksionlik", "проекционлик"), ("karierasi", "карьераси"),
    ("karieramdan", "карьерамдан"), ("gigienistlar", "гигиенистлар"), ("ierarxiklik", "иерархиклик"),
    ("soatsozlik", "соатсозлик"), ("soatsozning", "соатсознинг"), ("yotsiramoq", "ётсирамоқ"),
    ("yotsirash", "ётсираш"), ("yotsiradi", "ётсиради"), ("yotsirab", "ётсираб"), ("yotsiramasdan", "ётсирамасдан"),
    ("oʻtsocharlar", "ўтсочарлар"), ("otsoqolning", "отсоқолнинг"),
    ("sportsmenlar", "спортсменлар"), ("sportsmenka", "спортсменка"), ("sportsmenlik", "спортсменлик"),
    ("avtosportsmen", "автоспортсмен"), ("kibersportsmenlarning", "киберспортсменларнинг"), ("butsilar", "бутсилар"),
    ("butsisi", "бутсиси"), ("detsadga", "детсадга"), ("sovetskiy", "советский"), ("postsovetskiy", "постсоветский"),
    ("jiu-jitsu", "жиу-житсу"), ("otstavkada", "отставкада"), ("internetsaytsiz", "интернетсайтсиз"),
]

# Right before 0.16.0 too: by the rules, and by the table (samolyot).
RIGHT_BEFORE = [
    ("hayotsevar", "ҳаётсевар"), ("davlatsevar", "давлатсевар"), ("soatsimon", "соатсимон"), ("baytsiz", "байтсиз"),
    ("samolyotsozlik", "самолётсозлик"), ("ketsa", "кетса"), ("litsey", "лицей"), ("konditsioner", "кондиционер"),
    ("reyestr", "реестр"), ("proyeksiya", "проекция"), ("karyera", "карьера"), ("proeksiyaviy", "проекциявий"),
    ("karier", "кариэр"), ("poetik", "поэтик"), ("soat", "соат"), ("yot", "ёт"),
]


def test_the_new_stems_are_in_the_file():
    path = REPO / "evaluation" / "misspellings-2026-12" / "stems.tsv"
    if not path.is_file():
        pytest.skip("evaluation/misspellings-2026-12 is not here")
    rows = [tuple(line.split("\t")) for line in path.read_text(encoding="utf-8").splitlines()[2:]]
    # 75 more, with s for z, and motosikl, in 0.17.1; 51 in -oz and -oza in 0.18.0.
    assert len(rows) == 34 + len(MISSPELT) + len(TWO_PARTS) + 76 + 51
    assert set(MISSPELT + TWO_PARTS) <= {(latin.rstrip("+"), cyrillic) for latin, cyrillic, *_ in rows}
    assert ("butsi+", "бутси") in rows  # with suffixes only
    stems = [row[0].rstrip("+") for row in rows]
    assert stems == sorted(set(stems))


@pytest.mark.parametrize("latin, cyrillic", MISSPELT + TWO_PARTS + FORMS + RIGHT_BEFORE)
def test_the_new_stems(latin, cyrillic):
    in_2026 = convert(latin, LATIN_1995, LATIN_2026)
    for text, source in ((latin, LATIN_1995), (latin, "auto"), (in_2026, LATIN_2026)):
        assert convert(text, source, CYRILLIC) == cyrillic
        assert convert(text.upper(), source, CYRILLIC) == cyrillic.upper()
        assert convert(text[0].upper() + text[1:], source, CYRILLIC) == cyrillic[0].upper() + cyrillic[1:]


@pytest.mark.parametrize("latin, cyrillic", MISSPELT)
def test_a_misspelt_word_stays_so_in_latin(latin, cyrillic):
    assert convert(latin, LATIN_1995, LATIN_2026) == latin == convert(latin, LATIN_2026, LATIN_1995)
    # From Cyrillic the right word comes, and it goes back.
    right = convert(cyrillic, CYRILLIC, LATIN_1995)
    assert right != latin and convert(right, LATIN_1995, CYRILLIC) == cyrillic


@pytest.mark.parametrize("latin, cyrillic", TWO_PARTS)
def test_two_parts_go_both_ways(latin, cyrillic):
    assert convert(cyrillic, CYRILLIC, LATIN_1995) == latin


# --- B: -soz, -sifat and -sira- after a t --------------------------------------------------------

# By the rules, with the table and without it.
BY_THE_RULES = [
    ("avtomatsoz", "автоматсоз"), ("avtomatsozlik", "автоматсозлик"), ("vertolyotsozlik", "вертолётсозлик"),
    ("samolyotsozlik", "самолётсозлик"), ("fotosuratsoz", "фотосуратсоз"), ("soatsozlar", "соатсозлар"),
    ("dastursoz", "дастурсоз"), ("itsifat", "итсифат"), ("yotsiramoq", "ётсирамоқ"), ("yotsiradi", "ётсиради"),
    ("qimmatsiramoq", "қимматсирамоқ"),
    ("soatsoz", "соатсоз"), ("soatsozi", "соатсози"), ("soatsozniki", "соатсозники"), ("soatsozman", "соатсозман"),
    ("avtomatsozlarimizdan", "автоматсозларимиздан"), ("avtomatsozligiga", "автоматсозлигига"),
    ("avtomatsozlikka", "автоматсозликка"), ("avtomatsozlikkacha", "автоматсозликкача"),
    ("itsifatlar", "итсифатлар"), ("itsifatli", "итсифатли"), ("itsifatroq", "итсифатроқ"), ("otsimonroq", "отсимонроқ"),
    ("yotsira", "ётсира"), ("yotsirab", "ётсираб"), ("yotsirama", "ётсирама"), ("yotsiraydi", "ётсирайди"),
    ("yotsirayapti", "ётсираяпти"), ("yotsirayotgan", "ётсираётган"), ("yotsiragandi", "ётсираганди"),
    ("yotsiraganlardan", "ётсираганлардан"), ("yotsiramaslikka", "ётсирамасликка"), ("yotsirasa", "ётсираса"),
    ("yotsirashmoqda", "ётсирашмоқда"), ("yotsirashi", "ётсираши"), ("yotsiratgan", "ётсиратган"),
    ("yotsiragunicha", "ётсирагунича"), ("yotsirarkan", "ётсираркан"), ("yotsirardim", "ётсирардим"),
    ("yotsirayveribdi", "ётсирайверибди"), ("yotsiramogʻi", "ётсирамоғи"), ("yotsirov", "ётсиров"),
    ("yotsirovchining", "ётсировчининг"), ("qimmatsiradi", "қимматсиради"), ("qimmatsiraganlik", "қимматсираганлик"),
]
# These stay ц, with the table and without it: nothing of them begins one of the three.
STAY = [
    ("tsirk", "цирк"), ("tsirkuldan", "циркулдан"), ("natsist", "нацист"), ("natsizm", "нацизм"),
    ("leykotsitoz", "лейкоцитоз"), ("fagotsitoz", "фагоцитоз"), ("litsey", "лицей"), ("mototsikl", "мотоцикл"),
    ("bitseps", "бицепс"), ("militsiyasiz", "милициясиз"), ("mozaitsizm", "мозаицизм"), ("pretsizion", "прецизион"),
    ("glyantsirovka", "глянцировка"), ("glyantsirovkaning", "глянцировканинг"), ("meditsina", "медицина"),
]


@pytest.mark.parametrize("lexicon", [True, False])
@pytest.mark.parametrize("latin, cyrillic", BY_THE_RULES + STAY)
def test_the_suffixes_after_a_t(latin, cyrillic, lexicon):
    in_2026 = convert(latin, LATIN_1995, LATIN_2026)
    for text, source in ((latin, LATIN_1995), (in_2026, LATIN_2026)):
        assert convert(text, source, CYRILLIC, lexicon=lexicon) == cyrillic
        assert convert(text.upper(), source, CYRILLIC, lexicon=lexicon) == cyrillic.upper()
        assert convert(text[0].upper() + text[1:], source, CYRILLIC, lexicon=lexicon) == cyrillic[0].upper() + cyrillic[1:]


# The conditional and the imperative with their persons, past and particles, and -san after a noun.
VERBS_AND_PERSONS = [
    ("ketsaydi", "кетсайди"), ("aytsaydim", "айтсайдим"), ("yetsaydik", "етсайдик"),
    ("kuzatsaydingiz", "кузатсайдингиз"), ("eshitsaydilar", "эшитсайдилар"), ("ketsaydimi", "кетсайдими"),
    ("ketsaydingmi", "кетсайдингми"), ("ketsaydiyu", "кетсайдию"),
    ("ketsamdi", "кетсамди"), ("ketsakdi", "кетсакди"), ("ketsangdi", "кетсангди"), ("ketsangizdi", "кетсангизди"),
    ("ketsalardi", "кетсаларди"), ("ketsayam", "кетсаям"), ("ketsamam", "кетсамам"), ("ketsamikin", "кетсамикин"),
    ("ketsaki", "кетсаки"), ("aytsalaringiz", "айтсаларингиз"), ("aytsalaringizmi", "айтсаларингизми"),
    ("ketsinki", "кетсинки"), ("aytsinlarki", "айтсинларки"), ("ketsindi", "кетсинди"), ("aytsinlardi", "айтсинларди"),
    ("ketsinikin", "кетсиникин"), ("ketsinam", "кетсинам"), ("aytsinlaryoq", "айтсинларёқ"),
    ("yigitsan", "йигитсан"), ("yigitsanmi", "йигитсанми"), ("doʻstsan", "дўстсан"), ("baxtsan", "бахтсан"),
    ("hayotsanki", "ҳаётсанки"), ("studentsan", "студентсан"), ("studentsanlar", "студентсанлар"),
    ("yigitsanda", "йигитсанда"), ("yigitsanku", "йигитсанку"),
]
# Loanwords that end or go on like those: ц, with the table and without it.
LOANWORDS_LIKE_THEM = [
    ("patsan", "пацан"), ("patsanlar", "пацанлар"), ("patsanmi", "пацанми"), ("patsanga", "пацанга"),
    ("patsani", "пацани"), ("matsanov", "мацанов"), ("metsenat", "меценат"), ("glitsin", "глицин"),
    ("glitsinki", "глицинки"), ("azitromitsin", "азитромицин"), ("azitromitsinmikan", "азитромицинмикан"),
    ("natsist", "нацист"), ("meditsinam", "медицинам"), ("meditsinamda", "медицинамда"),
    ("telemeditsinam", "телемедицинам"), ("vaktsinam", "вакцинам"), ("tablitsaki", "таблицаки"),
    ("aktsizdi", "акцизди"),
]


@pytest.mark.parametrize("lexicon", [True, False])
@pytest.mark.parametrize("latin, cyrillic", VERBS_AND_PERSONS + LOANWORDS_LIKE_THEM)
def test_the_endings_of_a_verb_and_san_after_a_t(latin, cyrillic, lexicon):
    in_2026 = convert(latin, LATIN_1995, LATIN_2026)
    for text, source in ((latin, LATIN_1995), (in_2026, LATIN_2026)):
        assert convert(text, source, CYRILLIC, lexicon=lexicon) == cyrillic
        assert convert(text.upper(), source, CYRILLIC, lexicon=lexicon) == cyrillic.upper()
        assert convert(text[0].upper() + text[1:], source, CYRILLIC, lexicon=lexicon) == cyrillic[0].upper() + cyrillic[1:]
    assert convert(cyrillic, CYRILLIC, LATIN_1995) == latin or latin in ("vaktsinam", "aktsizdi")  # vaksinam, aksizdi


# The table has these: the rules alone read -sa in them.
@pytest.mark.parametrize("latin, cyrillic", [("pitsada", "пиццада"), ("litsam", "лицам")])
def test_loanwords_of_the_table_like_a_verb(latin, cyrillic):
    for text, wanted in ((latin, cyrillic), (latin.upper(), cyrillic.upper()), (latin.capitalize(), cyrillic.capitalize())):
        assert to_cyrillic(text) == wanted


def test_pat_is_a_word_too():
    # Only patsan is the loanword, not all that begins with pats.
    assert to_cyrillic("patsiz, patsizlik, patsimon") == "патсиз, патсизлик, патсимон"


@pytest.mark.parametrize("latin, cyrillic", VERBS_AND_PERSONS)
def test_cyrillic_spelling_says_nothing_of_them(latin, cyrillic):
    assert cyrillic_spelling(cyrillic) is None
    assert cyrillic_spelling(cyrillic[0].upper() + cyrillic[1:]) is None


def test_the_suffixes_after_a_t_take_linear_time():
    for piece in ("tsoz", "tsozlik", "tsira", "tsiralar", "tsirashtir", "imiz", "ing", "lar"):
        linear(lambda n: ("yotsira" + piece * n)[:n], lambda text: to_cyrillic(text, lexicon=False), 20_000)
    for start, piece in (("ketsa", "kimi"), ("ketsin", "mikinki"), ("yigitsan", "yamyu"), ("ketsa", "tsaydi")):
        linear(lambda n: (start + piece * n)[:n - 1] + "x", lambda text: to_cyrillic(text, lexicon=False), 20_000)


# Words with a ts that the change must not touch, and names in -тск- that Uzbek writes with ц.
WITH_TS = [
    ("donetsk", "донецк"), ("Donetsk", "Донецк"), ("Lipetsk", "Липецк"), ("Visotskiy", "Висоцкий"),
    ("Trotskiy", "Троцкий"), ("Gorodetskiy", "Городецкий"), ("Kamchatskiy", "Камчацкий"), ("botsman", "боцман"),
    ("lotsman", "лоцман"), ("Potsdam", "Поцдам"), ("Motsart", "Моцарт"), ("Artsimovich", "Арцимович"),
    ("blits", "блиц"), ("marts", "марц"), ("transsendent", "трансцендент"), ("bratsk", "брацк"), ("vatson", "вацон"),
    ("portsmut", "порцмут"),
]


@pytest.mark.parametrize("latin, cyrillic", WITH_TS)
def test_other_words_with_ts(latin, cyrillic):
    assert to_cyrillic(latin) == cyrillic
    if latin not in ("bratsk", "vatson", "portsmut"):  # in capitals these are the names
        assert to_cyrillic(latin.upper()) == cyrillic.upper()


def test_ts_in_capitals_after_the_change():
    assert to_cyrillic("SPORTSMEN, DETSAD, BUTSI") == "СПОРТСМЕН, ДЕТСАД, БУТСИ"
    assert to_cyrillic("METSO-SOPRANO, metso-soprano, Metso") == "МЕЦО-СОПРАНО, мецо-сопрано, Мецо"
    assert to_cyrillic("BRATSK, VATSONGA, Vatsonning") == "БРАТСК, ВАТСОНГА, Ватсоннинг"


# ц where the table has т + с, and right words.
SPELLING = [
    ("спорцмен", "спортсмен"), ("Спорцменлар", "Спортсменлар"), ("киберспорцмен", "киберспортсмен"),
    ("децад", "детсад"), ("буци", "бутси"), ("совецкий", "советский"), ("Вацон", "Ватсон"), ("Гецби", "Гэтсби"),
    ("Брацк", "Братск"), ("Иркуцк", "Иркутск"), ("Массачусец", "Массачусетс"),
    ("спортсмен", None), ("спортсменлар", None), ("детсад", None), ("яхтсмен", None), ("вертолётсозлик", None),
    ("автоматсоз", None), ("Ватсон", None), ("Ватсонга", None), ("ватсон", None), ("вацон", None), ("бутси", None),
    ("ётсирайди", None), ("итсифат", None), ("Гэтсби", None), ("Массачусетс", None), ("советский", None),
    ("лицей", None), ("цирк", None), ("карбетоцин", None), ("донецк", None), ("Донецк", None), ("лейкоцит", None),
    ("акция", None), ("пицца", None), ("глянцировка", None),
]


@pytest.mark.parametrize("word, right", SPELLING)
def test_cyrillic_spelling_of_t_and_s(word, right):
    assert cyrillic_spelling(word) == right
    assert right is None or cyrillic_spelling(right) is None


@pytest.mark.parametrize("latin, cyrillic", TWO_PARTS + BY_THE_RULES + WITH_TS)
def test_cyrillic_spelling_says_nothing_of_a_right_word(latin, cyrillic):
    if latin not in ("bratsk", "vatson", "portsmut"):
        assert cyrillic_spelling(cyrillic) is None
        assert cyrillic_spelling(cyrillic[0].upper() + cyrillic[1:]) is None


def test_the_questions_of_the_defective_verb():
    for word in ("emasmisan", "emasmisiz", "emasmiz", "emasmidi", "Эмасмисиз", "emasmisiz".upper()):
        assert stems(word, {"emoq"}) == ["emoq"], word
    for word in ("emasmisi", "emasmisizlar", "emasmiman", "emasmisanlar", "edimisiz"):
        assert stems(word, {"emoq"}) == [], word


# --- C: three misspellings that derived=True read -------------------------------------------------

# word, the list, with derived=True, by default
DERIVED = [
    # -lik for -liq, if the list has the word in -liq
    ("boshlik", "bosh boshliq", "", ""),
    ("boshligi", "bosh boshliq", "", ""),
    ("boshliklarning", "bosh boshliq", "", ""),
    ("бошлиги", "bosh boshliq", "", ""),
    ("boshligʻi", "bosh boshliq", "boshliq", "boshliq"),
    ("boshliqlar", "bosh boshliq", "boshliq", "boshliq"),
    ("boshlik", "bosh", "bosh", ""),
    ("boshligi", "bosh", "bosh", ""),
    ("boshli", "bosh boshliq", "bosh", ""),
    ("boshligina", "bosh boshliq", "bosh", ""),  # bosh + li + gina
    ("sogʻligiga", "sogʻ sogʻliq", "", ""),
    ("sogʻligʻiga", "sogʻ sogʻliq", "sogʻliq", "sogʻliq"),
    # and not one in -lik: both are words then
    ("otalikni", "ota otaliq", "", ""),
    ("otalikni", "ota otaliq otalik", "otalik ota", "otalik"),
    # a third l
    ("metallli", "metall", "", ""),
    ("metalli", "metall", "metall", "metall"),
    ("metallilarning", "metall", "metall", ""),
    ("metalllilarning", "metall", "", ""),
    ("metallli", "metal metall", "", ""),
    ("koʻngilli", "koʻngil", "koʻngil", ""),
    # -li after a verb
    ("yozmoqli", "yozmoq", "", ""),
    ("yozmoqlilar", "yozmoq yoz", "", ""),
    ("yozmoqlik", "yozmoq", "yozmoq", ""),
    ("yozmoqchi", "yozmoq", "yozmoq", "yozmoq"),
    ("chaqmoqli", "chaqmoq", "chaqmoq", ""),
    ("koʻp-tarmoqli", "koʻp-tarmoq", "koʻp-tarmoq", ""),
    # as before
    ("hurmatli", "hurmat", "hurmat", ""),
    ("hurmatsizligi", "hurmat", "hurmat", ""),
    ("asabiylik", "asab asabiy", "asabiy asab", ""),
]


@pytest.mark.parametrize("word, listed, derived, default", DERIVED)
def test_derived_forms(word, listed, derived, default):
    words = set(listed.split())
    assert stems(word, words, derived=True) == derived.split()
    assert stems(word, words) == default.split()


def test_the_nouns_in_moq():
    assert not forms.MOQ_NOUNS & forms.NOUNS_IN_MOQ
    for noun in sorted(forms.MOQ_NOUNS | forms.NOUNS_IN_MOQ):
        assert stems(noun + "li", {noun}, derived=True) == [noun]
        assert stems(noun + "li", {noun}) == []
    # Those that are the word of a verb too are read as its forms, as before.
    assert stems("chaqdi", {"chaqmoq"}) == ["chaqmoq"] and stems("tomdi", {"tomoq"}) == []


# --- D: abbreviations of two letters, known(), a Russian word in an Uzbek sentence ------------------

TWO_LETTERS = {"pq", "xk", "jk", "sh", "ta", "oʻt", "gʻk", "kgʻ"}
# word, the stem
TWO_CAPITALS = [
    ("PQda", "pq"), ("PQga", "pq"), ("PQqa", "pq"), ("PQning", "pq"), ("PQlarda", "pq"), ("PQda-chi", "pq"),
    ("XKning", "xk"), ("XKka", "xk"), ("XKga", "xk"), ("JKda", "jk"), ("ПҚда", "pq"), ("ХКнинг", "xk"), ("ЖКга", "jk"),
    ("PQ", "pq"), ("pq", "pq"), ("OʻTlar", "oʻt"), ("oʻtlar", "oʻt"),
    ("GʻKda", "gʻk"), ("G'Kga", "gʻk"), ("ҒКда", "gʻk"), ("KGʻda", "kgʻ"), ("КҒда", "kgʻ"), ("gʻkda", ""), ("Gʻkda", ""), ("GʻKDA", ""),
    ("pqda", ""), ("PQDA", ""), ("Pqda", ""), ("pQda", ""), ("пқда", ""), ("ПҚДА", ""), ("PQka", ""), ("Tayoq", ""), ("TAYoq", ""),
    ("PQdA", ""), ("PQda1", ""),
]


@pytest.mark.parametrize("word, stem", TWO_CAPITALS)
def test_abbreviations_of_two_letters(word, stem):
    assert stems(word, TWO_LETTERS) == stem.split()
    assert stems(word, TWO_LETTERS, derived=True) == stem.split()


# word, known with the list of the next line
KNOWN = [
    ("DNK", True), ("DNKga", True), ("DNKka", True), ("DNKkacha", True), ("OAQqa", True), ("OAQga", True), ("MJtKka", True),
    ("dnkka", False), ("DNKKA", False), ("OAQka", False), ("DNKqa", False), ("DNKkada", False), ("bankka", False), ("Kka", False),
    ("DNKkaDNKka", False), ("BANKka", True), ("BankKka", False), ("", False),
    # Two capitals, and a suffix in small letters.
    ("PQ", True), ("pq", True), ("PQda", True), ("PQga", True), ("PQqa", True), ("PQqacha", True), ("PQlarning", True),
    ("ПҚда", True), ("ПҚқа", True), ("GʻKda", True), ("G'Kka", True), ("ҒКда", True), ("SHXda", False),
    ("pqda", False), ("PQDA", False), ("Pqda", False), ("pQda", False), ("пқда", False), ("ПҚДА", False),
    ("PQka", False), ("PQqina", False), ("PQdA", False), ("PQda1", False), ("PQ-da", False), ("PQchada", False),
    ("AQda", False), ("Aqlar", False), ("AHlar", False),
]
KNOWN_LIST = ["DNK", "OAQ", "MJtK", "bank", "PQ", "GʻK"]


@pytest.mark.parametrize("word, known", KNOWN)
def test_known_after_an_abbreviation(word, known):
    words = WordList(KNOWN_LIST)
    assert words.known(word) is known
    assert (words | WordList(["kitob"])).known(word) is known


def test_known_reads_no_other_cyrillic():
    # The README says so: a list in Latin, and a word in Cyrillic to convert first.
    words = WordList(["kitob", "pq"])
    assert [words.known(word) for word in ("китоб", "китоблар", "ПҚ", "пқ")] == [False] * 4
    assert words.known("ПҚда") and words.known(convert("китоблар", CYRILLIC, LATIN_1995))


def test_known_takes_linear_time():
    linear(lambda n: "DNK" + "kaK" * (n // 3), WordList(KNOWN_LIST).known, 50_000)
    linear(lambda n: "DNKka" + "siz" * (n // 3) + "x", WordList(KNOWN_LIST).known, 50_000)
    linear(lambda n: "PQqa" + "siz" * (n // 3) + "x", WordList(KNOWN_LIST).known, 50_000)
    linear(lambda n: "ПҚ" + "сиз" * (n // 3), WordList(KNOWN_LIST).known, 50_000)


def test_known_and_stems_read_the_same_abbreviations_of_two_letters():
    words = WordList(sorted(TWO_LETTERS))
    for word, stem in TWO_CAPITALS:
        # stems alone reads a particle after a hyphen, and a stem of two small letters.
        if "-" not in word and word != "oʻtlar":
            assert words.known(word) is bool(stem), word
    assert not words.known("oʻtlar")


# text, the passages
ONE_RUSSIAN_WORD = [
    ("Сырдарё вилояти маркази.", []),
    ("Дадам борщ пиширди.", []),
    ("Бу товарищ келди.", []),
    ("Плащ сотиб олди.", []),
    ("ДАДАМ БОРЩ ПИШИРДИ.", []),
    ("Она борщ пиширди.", []),  # она: mother
    ("Акам «Новый мир» журналини олди.", []),
    ("Ҳужжат: «Дадам борщ пиширди».", []),
    ("Он купил новый плащ", ["Он купил новый плащ"]),
    ("Она варит борщ.", ["Она варит борщ."]),
    ("Щука, борщ, плащ.", ["Щука, борщ, плащ."]),
    ("Тренинг и скрининг выросли.", ["Тренинг и скрининг выросли."]),
    ("Доллар вырос, суперлиги закрыты.", ["Доллар вырос, суперлиги закрыты."]),
    ("Мы билан не вышли.", ["Мы билан не вышли."]),  # two function words, as before
    ("Я купил плащ билан.", ["Я купил плащ билан."]),  # as many function words as Uzbek ones
    ("Чемпион лыжани ечди.", ["Чемпион лыжани ечди."]),  # a known limit
    ("Игрок сыграл ва-банк.", []),  # a known limit: ва is the Uzbek "and"
    # Russian words and names that Uzbek has too, or that end like Uzbek ones
    ("Яна купила новый плащ.", ["Яна купила новый плащ."]),
    ("Стальные балки выдержали нагрузку.", ["Стальные балки выдержали нагрузку."]),
    ("Рабочим выдали СИЗ бесплатно.", ["Рабочим выдали СИЗ бесплатно."]),
    ("Производство зубных паст выросло.", ["Производство зубных паст выросло."]),
    ("Майнинг требует большие мощности.", ["Майнинг требует большие мощности."]),
    ("Тили-тили тесто, мальчики весёлые.", ["Тили-тили тесто, мальчики весёлые."]),
    ("Ҳисобот тайёр. Он купил новый плащ. Плащ сотиб олди.", ["Он купил новый плащ."]),
]


@pytest.mark.parametrize("text, found", ONE_RUSSIAN_WORD)
def test_a_russian_word_in_an_uzbek_sentence(text, found):
    assert [text[a:b] for a, b in russian_spans(text)] == found
    kept = convert(text, target=LATIN_2026, skip_russian=True)
    assert all(piece in kept for piece in found) and (found or kept == convert(text, target=LATIN_2026))


def test_the_uzbek_words_it_counts():
    words = russian.UZBEK_WORDS
    assert len(words) > 250 and all(word == word.lower() and not set(word) & set("ўқғҳщы") for word in words)
    # Not those that are Russian words, names or abbreviations too, nor a function word.
    assert not words & (russian.RUSSIAN_FUNCTION_WORDS | set(
        "бор дам ким пул сон туман банк бюджет орган салом яна балки сиз паст хат сари кун киши чой нега доим дада минг уч сен "
        "нон бари хайр кам тез тили сони майли эдик агар беринг боринг раиси".split()
    ))
    assert russian._FUNCTION_WORDS_OF_BOTH < russian.RUSSIAN_FUNCTION_WORDS
    # Russian words that end like an Uzbek suffix.
    for word in ("найди продан команда книга корни столик шалаш люди впереди дорога чемодан карлик ослаб гриб тренинг "
                 "скрининг клининг тюнинг спиннинг майнинг браунинг лернинг доллар суперлиги наманган курган орган погоди видим подтвердим "
                 "людьми накорми бумаги лиги шланг сёмга штанга правда кувалда звезда").split():
        assert not russian._uzbek_word(word), word
    for word in "китоблар болаларнинг туманидаги келаётган ишлаяпти берилди очилади борамиз кутдингиз вазирлиги доирасида".split():
        assert russian._uzbek_word(word), word


def test_russian_spans_takes_linear_time():
    linear(lambda n: "лар" * (n // 3) + " борщ щи", russian_spans, 50_000)
    linear(lambda n: "Дадам борщ пиширди " * (n // 19), russian_spans, 50_000)
