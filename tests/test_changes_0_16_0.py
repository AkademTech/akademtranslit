"""Changes in 0.16.0.

A. Abbreviations of Uzbek: ``tables.UZBEK_ABBREVIATIONS``, the 42 of
   ``evaluation/abbreviations-2026-12/abbreviations.tsv``, in every direction
   (``YTT`` ЯТТ, ``GES`` ГЭС, МЧЖ ``MChJ``), in capitals only, alone or before a
   suffix. ``DXX`` and ``MXX`` are abbreviations, and numerals only where the
   words beside them say so. In a short word all in capitals ``TS`` is ТС, not Ц.
   Going to Cyrillic, the mark between an abbreviation and a suffix is dropped
   (``AQSh'ga`` АҚШга). ``normalize`` is as it was.

``js/test/changes-0.16.0.test.js`` has the same tables for the JavaScript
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
    migration_report,
    normalize,
    segments,
    to_ascii,
    to_cyrillic,
    validate,
)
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
    assert len(rows) == 42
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
