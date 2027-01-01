"""Texts with codes, units and names with ``Ц`` (0.18.0): the data of ``tests/test_codes.py``, and of the fixture that
``js/tools/make-fixtures.py`` makes of them for the JavaScript port."""

from __future__ import annotations

# (text, in latin_2026, in Cyrillic, what convert_detailed marks as code-or-abbreviation).
CODES = [
    # Three parts or more, two with letters, one with digits, SH or CH in one of them: a token.
    ("Kod: ID-CH-0045", "Kod: ID-CH-0045", "Код: ID-CH-0045", ""),
    ("Buyurtma UZ-SH-2026-17 tayyor", "Buyurtma UZ-SH-2026-17 tayyor", "Буюртма UZ-SH-2026-17 тайёр", ""),
    ("Detal A-SH-12, SCH-15-X.", "Detal A-SH-12, SCH-15-X.", "Детал A-SH-12, SCH-15-X.", ""),
    ("(12-MCHJ-A), «ID‑CH‑0045», -ID-CH-1", "(12-MCHJ-A), «ID‑CH‑0045», -ID-CH-1", "(12-MCHJ-A), «ID‑CH‑0045», -ID-CH-1", ""),
    # The suffix and the word after a hyphen are not in it.
    ("SCH-15-Xga, UZ-SH-2026-17-son", "SCH-15-Xga, UZ-SH-2026-17-son", "SCH-15-Xга, UZ-SH-2026-17-сон", ""),
    ("ID-CH-0045 va ID-CH-0045ʼni", "ID-CH-0045 va ID-CH-0045ʼni", "ID-CH-0045 ва ID-CH-0045ʼни", ""),
    # Any other code is converted as before.
    ("UZ-AB-0045, GOST-R-52", "UZ-AB-0045, GOST-R-52", "УЗ-АБ-0045, ГОСТ-Р-52", ""),
    # ID stays, as anywhere (0.19.0); the letters after it are converted.
    ("ID-AB-0045", "ID-AB-0045", "ID-АБ-0045", ""),
    ("PF-60 va PQ-4947", "PF-60 va PQ-4947", "ПФ-60 ва ПҚ-4947", ""),
    ("OʻRQ-442-son, SHNQ 2.07.01-23", "ÖRQ-442-son, ŞNQ 2.07.01-23", "ЎРҚ-442-сон, ШНҚ 2.07.01-23", ""),
    ("TOSH-KENT, UZ-TOSH-KENT", "TOŞ-KENT, UZ-TOŞ-KENT", "ТОШ-КЕНТ, УЗ-ТОШ-КЕНТ", ""),
    ("SH-2026-17, 5-SH-2", "Ş-2026-17, 5-Ş-2", "Ш-2026-17, 5-Ш-2", ""),
    ("TOSHKENT-A-12, ID-Sh-12, Oʻ-SH-A-12", "TOŞKENT-A-12, ID-Ş-12, Ö-Ş-A-12", "ТОШКЕНТ-А-12, ID-Ш-12, Ў-Ш-А-12", ""),
    ("ID-CH-12-Oʻ, ID-CH-12-Xabar, B12-CH-12", "ID-Ç-12-Ö, ID-Ç-12-Xabar, B12-Ç-12", "ID-Ч-12-Ў, ID-Ч-12-Хабар, B12-Ч-12", ""),
    # Letters, one hyphen, a number: converted, and marked.
    ("Model SH-200", "Model Ş-200", "Модель Ш-200", "SH-200"),
    ("CHM-7 stanogi, CHM-7da", "ÇM-7 stanogi, ÇM-7da", "ЧМ-7 станоги, ЧМ-7да", "CHM-7 CHM-7"),
    ("CHM-7A", "ÇM-7A", "ЧМ-7A", "CHM"),
    ("SH-200-son", "Ş-200-son", "Ш-200-сон", "SH-200"),
    # Not when the letters are known, or a class at school.
    ("5-SH sinf, 11-CH", "5-Ş sinf, 11-Ç", "5-Ш синф, 11-Ч", ""),
    ("MCHJ va QMJ, MCHJ-2, SHNQ-2, AQSH-1", "MÇJ va QMJ, MÇJ-2, ŞNQ-2, AQŞ-1", "МЧЖ ва ҚМЖ, МЧЖ-2, ШНҚ-2, АҚШ-1", ""),
    ("SSH-2, Sh-2, ID-2", "SSH-2, Ş-2, ID-2", "SSH-2, Ш-2, ID-2", ""),
]

# (Cyrillic text, in latin_1995, [(source, other form) of name-with-ts]).
NAMES = [
    ("Цой келди.", "Soy keldi.", [("Цой", "Tsoy")]),
    ("Эргашев Ц. ва Ц. Цветков", "Ergashev S. va S. Svetkov", [("Ц.", "Ts."), ("Ц.", "Ts."), ("Цветков", "Tsvetkov")]),
    ("ЦОЙ, Ким-Цой, Цойнинг", "SOY, Kim-Soy, Soyning", [("ЦОЙ", "TSOY"), ("Цой", "Tsoy"), ("Цойнинг", "Tsoyning")]),
    ("Цинкевич, Цитович, Цеханов", "Sinkevich, Sitovich, Sexanov", [("Цинкевич", "Tsinkevich"), ("Цитович", "Tsitovich"), ("Цеханов", "Tsexanov")]),
    # Common words, abbreviations, the letter itself.
    ("Цирк келди. Цемент, Центр, Цехда. ЦИРК ВА ЦЕМЕНТ", "Sirk keldi. Sement, Sentr, Sexda. SIRK VA SEMENT", []),
    ("Цивилизация, Цитология, Цинк, Циклон, Цельсий, Цитрус", "Sivilizatsiya, Sitologiya, Sink, Siklon, Selsiy, Sitrus", []),
    ("ЦНС, ЦК, Ц ҳарфи, Ц-бўлим, цой", "SNS, SK, S harfi, S-boʻlim, soy", []),
    ("Моцарт, Куцев", "Motsart, Kutsev", []),
]

# What is the same in every text, and so certain.
UNITS = [
    "20 °C, 20°C, 20° C, 20\u00a0°\u00a0C, 20 ºC", "68 °F, 68° F", "5 kW, 5 kWh, 5 Wh, 3 MW, 3 MWh, 2 GW, 2 GWh, 1 TWh",
    "CO, CO2", "Wi-Fi, WiFi, Wi‑Fi",
]
# ... and what may be anything.
NOT_UNITS = ["C", "20 C", "Co", "COning", "W", "WH", "Wi", "Facebook", "° c"]


def texts() -> list:
    """Every text of this file."""
    return [row[0] for row in CODES] + [row[0] for row in NAMES] + UNITS + NOT_UNITS + ["°F, F, 68 Fga", "\U0001f600SH-7\U0001f600"]
