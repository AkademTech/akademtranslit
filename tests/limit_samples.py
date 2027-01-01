"""Known limits that 0.19.0 lifts: the data of ``tests/test_changes_0_19_0.py``, and of the fixture that
``js/tools/make-fixtures.py`` makes of them for the JavaScript port."""

from __future__ import annotations

# (latin_1995, Cyrillic): to Cyrillic.
TO_CYRILLIC = [
    # A numeral with a suffix is the last of a series.
    ("I–IIIda, I va IIda, I, IIda", "I–IIIда, I ва IIда, I, IIда"),
    ("V, X va XIVga", "V, X ва XIVга"),
    ("I\u00a0–\u00a0IIIda, I VA IIda", "I\u00a0–\u00a0IIIда, I ВА IIда"),
    ("I–Vda, V harfi, V va X harflari", "И–Вда, В ҳарфи, В ва Х ҳарфлари"),
    # MIX and DIV are words, and numerals before yil or in a series with a numeral.
    ("TEMIR MIX, MIX va DIV", "ТЕМИР МИХ, МИХ ва ДИВ"),
    ("MIX yil, DIV bob, MVIII–MIX", "MIX йил, DIV боб, MVIII–MIX"),
    ("MIXda, MIXLAR, MXX", "МИХда, МИХЛАР, МХХ"),
    # A longer name before DU.
    ("TermizDU, QarshiDUda, AndijonDU", "ТермизДУ, ҚаршиДУда, АндижонДУ"),
    ("AndijonDTU, ToshKent, StackedUp, ToshDU'ga", "AndijonDTU, ToshKent, StackedUp, ToshDU'ga"),
    # The names of TECHNICAL_NAMES in capitals.
    ("GOOGLE, GOOGLEDA, GOOGLEda", "GOOGLE, GOOGLEДА, GOOGLEда"),
    ("WI-FI VA WI-FIDA, GITHUBDAN", "WI-FI ВА WI-FIДА, GITHUBДАН"),
    ("APPLE, ADOBE, BLUETOOTH, SKYPE", "APPLE, ADOBE, BLUETOOTH, SKYPE"),
    ("google, BINGO, ZOOMER, TELEGRAM", "гоогле, БИНГО, ЗООМЕР, ТЕЛЕГРАМ"),
    # A mark between a name of the table and its suffix.
    ("Botsvanaʼga, Botsvana'da, BOTSVANAʼGA", "Ботсванага, Ботсванада, БОТСВАНАГА"),
    ("Marselʼga, San-Tome va Prinsipiʼda", "Марселга, Сан-Томе ва Принсипида"),
    ("Toshkentʼga, Botsvanaʼxx", "Тошкентъга, Боцванаъхх"),
]

# (Cyrillic, latin_1995, latin_2026): a number of years, and a year.
TO_LATIN = [
    ("1000 йиллик тарих, 2000 йиллиги", "1000 yillik tarix, 2000 yilligi", "1000 yillik tarix, 2000 yilligi"),
    ("2000 йил аввал, 1500\u00a0йил олдин", "2000 yil avval, 1500\u00a0yil oldin", "2000 yil avval, 1500\u00a0yil oldin"),
    ("2000 ЙИЛ МУҚАДДАМ, 1000 йил илгари.", "2000 YIL MUQADDAM, 1000 yil ilgari.", "2000 YIL MUQADDAM, 1000 yil ilgari."),
    ("2024 йил аввалида, 2024 йил бошида", "2024-yil avvalida, 2024-yil boshida", "2024-yil avvalida, 2024-yil boşida"),
    ("2000 йил давомида, 1991 йил 1 сентябрь", "2000-yil davomida, 1991-yil 1-sentabr", "2000-yil davomida, 1991-yil 1-sentabr"),
]


def texts() -> list:
    """Every text of this file."""
    return [text for rows in (TO_CYRILLIC, TO_LATIN) for row in rows for text in row]
