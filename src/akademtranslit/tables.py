"""Character tables for the three Uzbek orthographies.

Everything context-free lives here as data; anything that needs to look at the
surrounding characters lives in :mod:`akademtranslit.rules`.

Three orthographies are supported:

``cyrillic``
    The Uzbek Cyrillic alphabet (35 letters), in official use 1940-1993 and
    still dominant in older literature, archives and much of the press.

``latin_1995``
    The Latin alphabet adopted in 1993 and revised in 1995. Four sounds are
    written as digraphs or with a modifier mark: ``sh``, ``ch``, ``gʻ``, ``oʻ``.

``latin_2026``
    The reformed Latin alphabet: the four multi-character forms above become
    single letters ``ş``, ``ç``, ``ğ``, ``ö`` -- 28 letters plus the tutuq
    belgisi.
"""

from __future__ import annotations

# --- orthography identifiers -------------------------------------------------

CYRILLIC = "cyrillic"
LATIN_1995 = "latin_1995"
LATIN_2026 = "latin_2026"

SCRIPTS = (CYRILLIC, LATIN_1995, LATIN_2026)

# --- the rules version -------------------------------------------------------

#: Which rules :func:`~akademtranslit.convert`, :func:`~akademtranslit.to_latin`
#: and :func:`~akademtranslit.to_cyrillic` follow. Before ``+``, the official
#: basis: ``uz-2026-alphabet`` is the 2026 alphabet of Law No. O'RQ-1184,
#: without official spelling rules. After it, this project's rule set, named by
#: the year and month of the release that last changed the output of those
#: three functions; when that release is the second or a later one in its
#: month to change it, its number in the month follows (``2026.11.2``). A
#: release that changes none of their output keeps the value;
#: ``tools/golden.py --check`` fails if one does and the value stays.
RULES_VERSION = "uz-2026-alphabet+project-2027.01"

# --- the two modifier marks --------------------------------------------------
#
# These are distinct characters with distinct jobs, and conflating them is the
# single most common defect in Uzbek text processing.

#: U+02BB MODIFIER LETTER TURNED COMMA -- part of the letters ``oʻ`` and ``gʻ``.
TURNED_COMMA = "ʻ"

#: U+02BC MODIFIER LETTER APOSTROPHE -- the tutuq belgisi (glottal stop / vowel
#: length), a letter in its own right. Survives the 2026 reform unchanged.
TUTUQ = "ʼ"

#: Everything seen in the wild for either mark: typewriter quotes, curly quotes,
#: grave and acute accents, prime. Input accepts all of them; output emits only
#: :data:`TURNED_COMMA` and :data:`TUTUQ`.
APOSTROPHE_VARIANTS = (
    "ʻ",  # ʻ turned comma (canonical for oʻ/gʻ)
    "ʼ",  # ʼ modifier apostrophe (canonical for tutuq belgisi)
    "’",  # ’ right single quotation mark
    "‘",  # ‘ left single quotation mark
    "´",  # ´ acute accent
    "ʹ",  # ʹ modifier letter prime
    "'",       # ' ASCII apostrophe
    "`",       # ` grave accent
)

# --- invisible characters --------------------------------------------------------

#: The Default_Ignorable_Code_Point characters of Unicode 15.1, as in ICU 74.2:
#: 4174 code points, as (first, last) ranges, that render as nothing.
#: :func:`~akademtranslit.normalize_apostrophes` removes them with
#: ``strip_invisible=True``. Changes only with the Unicode version it names.
DEFAULT_IGNORABLE = (
    (0x00AD, 0x00AD),  # soft hyphen
    (0x034F, 0x034F),  # combining grapheme joiner
    (0x061C, 0x061C),  # Arabic letter mark
    (0x115F, 0x1160),  # Hangul choseong and jungseong fillers
    (0x17B4, 0x17B5),  # Khmer inherent vowels
    (0x180B, 0x180F),  # Mongolian free variation selectors and vowel separator
    (0x200B, 0x200F),  # zero-width space, non-joiner and joiner; LRM, RLM
    (0x202A, 0x202E),  # bidirectional embeddings and overrides
    (0x2060, 0x206F),  # word joiner, invisible operators, bidirectional isolates
    (0x3164, 0x3164),  # Hangul filler
    (0xFE00, 0xFE0F),  # variation selectors
    (0xFEFF, 0xFEFF),  # byte order mark (zero-width no-break space)
    (0xFFA0, 0xFFA0),  # halfwidth Hangul filler
    (0xFFF0, 0xFFF8),  # unassigned specials
    (0x1BCA0, 0x1BCA3),  # shorthand format controls
    (0x1D173, 0x1D17A),  # musical symbol format controls
    (0xE0000, 0xE0FFF),  # tags, variation selectors supplement, unassigned
)

# --- Cyrillic ----------------------------------------------------------------

#: The code points every function counts as Cyrillic: the Cyrillic block
#: (U+0400-U+04FF) and Cyrillic Supplement (U+0500-U+052F).
CYRILLIC_FIRST = 0x0400
CYRILLIC_LAST = 0x052F

#: Cyrillic vowels. Needed by the ``е`` rule: ``е`` is read ``ye`` at the start
#: of a word and after another vowel, ``e`` elsewhere.
CYRILLIC_VOWELS = frozenset("аеёиоуўэюяы")

#: Context-free Cyrillic to ``latin_1995``. Lowercase keys; case is restored by
#: the caller. Entries whose reading depends on position (``е``, ``ц``, ``с``
#: before ``ҳ``, ``ъ`` where it is dropped, and ``ь`` before ``о``) are handled
#: in :mod:`akademtranslit.rules` instead.
CYRILLIC_TO_LATIN_1995 = {
    "а": "a",
    "б": "b",
    "в": "v",
    "г": "g",
    "д": "d",
    "ё": "yo",
    "ж": "j",
    "з": "z",
    "и": "i",
    "й": "y",
    "к": "k",
    "л": "l",
    "м": "m",
    "н": "n",
    "о": "o",
    "п": "p",
    "р": "r",
    "с": "s",
    "т": "t",
    "у": "u",
    "ф": "f",
    "х": "x",
    "ч": "ch",
    "ш": "sh",
    "ъ": TUTUQ,
    "э": "e",
    "ю": "yu",
    "я": "ya",
    # Uzbek-specific letters
    "ў": "o" + TURNED_COMMA,
    "қ": "q",
    "ғ": "g" + TURNED_COMMA,
    "ҳ": "h",
    # Letters that occur only in Russian loanwords. These folds are LOSSY --
    # see "Known lossy mappings" in docs/limits.md.
    "щ": "sh",  # merges with ш
    "ы": "i",   # merges with и
    "ь": "",    # not represented in the Latin orthographies, except y before о
}

#: ``latin_1995`` to Cyrillic, longest match first. The engine tries these in
#: order at each position, so digraphs must precede their component letters.
#: Positional readings (``e`` vs ``ye``, ``ts`` as ц or т + с) are resolved in
#: :mod:`akademtranslit.rules`.
LATIN_1995_TO_CYRILLIC = (
    # The s+h sequence, written with a tutuq belgisi so it is not read as the
    # ``sh`` digraph. Must be tried before ``sh`` and before the bare tutuq.
    ("s" + TUTUQ + "h", "сҳ"),
    # Letters written with the turned comma.
    ("o" + TURNED_COMMA, "ў"),
    ("g" + TURNED_COMMA, "ғ"),
    # Digraphs.
    ("sh", "ш"),
    ("ch", "ч"),
    # The default only: rules.py splits ts into т + с at a suffix boundary.
    ("ts", "ц"),
    # y before oʻ is й + ў, not ё: yoʻq -> йўқ, yoʻl -> йўл. Must precede
    # ``yo``, which would otherwise take the o and strand the turned comma.
    ("y" + "o" + TURNED_COMMA, "йў"),
    ("yo", "ё"),
    ("yu", "ю"),
    ("ya", "я"),
    # Single letters.
    ("a", "а"),
    ("b", "б"),
    ("d", "д"),
    ("f", "ф"),
    ("g", "г"),
    ("h", "ҳ"),
    ("i", "и"),
    ("j", "ж"),
    ("k", "к"),
    ("l", "л"),
    ("m", "м"),
    ("n", "н"),
    ("o", "о"),
    ("p", "п"),
    ("q", "қ"),
    ("r", "р"),
    ("s", "с"),
    ("t", "т"),
    ("u", "у"),
    ("v", "в"),
    ("x", "х"),
    ("y", "й"),
    ("z", "з"),
    (TUTUQ, "ъ"),
)

#: Latin vowels, for the reverse ``e``/``ye`` rule.
LATIN_VOWELS = frozenset("aeiouö")

#: Loanword stems whose final ``ts`` is ц even though the rest of the word reads
#: like an Uzbek suffix: without this, tablitsa would be tablit + -sa. These are
#: the Russian ``-ица`` nouns common in Uzbek text, and a word must begin with
#: one. The list exists to split ts, not as a dictionary, and is meant to stay
#: this short.
TS_LOANWORD_STEMS = (
    "tablits", "teplits", "stolits", "ulits", "bolnits", "granits", "gostinits",
    # 0.17.0
    "kunits", "ostrits", "yedinits", "pivnits", "pshenits", "mokrits", "chechevits",
    # 0.17.1
    "stupits",
)

# --- the 2026 reform ---------------------------------------------------------
#
# The whole reform is these four rows, as set by Law No. O'RQ-1184 (signed
# 21 October 2026, in force from 22 April 2027). Keeping it as one small table
# means a change to a glyph is one line here.
#
# The law writes ``ö`` for ``oʻ`` and ``ş`` for ``sh``. A few other glyphs are
# accepted for them on input as aliases (LATIN_2026_INPUT_ALIASES); none of
# them is ever output.

#: The four letters the reform changes, as a plain correspondence table. This is
#: the reform, and it is exposed for callers that want to render it (keyboards,
#: cheat sheets, migration reports).
REFORM_PAIRS = (
    ("sh", "ş"),
    ("ch", "ç"),
    ("g" + TURNED_COMMA, "ğ"),
    ("o" + TURNED_COMMA, "ö"),
)

#: Ordered rewrite steps for ``latin_1995`` -> ``latin_2026``.
#:
#: Order is load-bearing. ``sh`` -> ``ş`` must run BEFORE the separator step, so
#: that the genuine digraph in ``ish`` (work) becomes ``iş`` while the separated
#: s+h in ``isʼhoq`` is left alone and only then loses its now-redundant tutuq
#: belgisi. Reversing the two steps turns ``isʼhoq`` into ``işoq``.
LATIN_1995_TO_2026_STEPS = REFORM_PAIRS + (
    # The separator exists only because ``sh`` is a digraph in latin_1995. Once
    # ``ş`` carries that sound, plain ``sh`` is unambiguous again.
    ("s" + TUTUQ + "h", "sh"),
)

#: Ordered rewrite steps for ``latin_2026`` -> ``latin_1995``. The mirror image:
#: re-introduce the separator first, then expand the four single letters.
LATIN_2026_TO_1995_STEPS = (("sh", "s" + TUTUQ + "h"),) + tuple(
    (new, old) for old, new in REFORM_PAIRS
)

#: Accepted input spellings of the reformed letters that are not the canonical
#: output form. Applied before anything else when reading ``latin_2026`` text:
#: o with macron (U+014D) and o with caron (U+01D2) are read as ``ö``, and s
#: with comma below (U+0219), the Romanian letter, which keyboards and fonts
#: show like ``ş`` (s with cedilla, U+015F), is read as ``ş``.
LATIN_2026_INPUT_ALIASES = (
    ("\u014d", "ö"),  # o with macron
    ("\u01d2", "ö"),  # o with caron
    ("\u0219", "ş"),  # s with comma below
)

# --- ASCII for names and logins -------------------------------------------------

#: How :func:`~akademtranslit.to_ascii` writes in ASCII the letters that
#: conversion to ``latin_1995`` leaves: the 1995 letters with the turned comma,
#: and a 2026 letter in a protected span or in a Latin word of Cyrillic text.
#: Capital ``Ş`` and ``Ç`` are in :data:`ASCII_CAPITALS`. The apostrophe marks
#: are removed after it. A project scheme for names and logins, not a passport
#: standard. Frozen: it changes only in a major release.
ASCII_SCHEME = (
    ("o" + TURNED_COMMA, "o"),
    ("O" + TURNED_COMMA, "O"),
    ("g" + TURNED_COMMA, "g"),
    ("G" + TURNED_COMMA, "G"),
    ("ş", "sh"),
    ("ç", "ch"),
    ("ğ", "g"),
    ("Ğ", "G"),
    ("ö", "o"),
    ("Ö", "O"),
)

#: Capital ``Ş`` and ``Ç`` for :func:`~akademtranslit.to_ascii`, as (letter,
#: beside a capital, otherwise). Contextual: ``SH`` and ``CH`` when the
#: character before or after is a capital letter (``ŞAHAR`` -> ``SHAHAR``),
#: ``Sh`` and ``Ch`` otherwise (``Şavkat`` -> ``Shavkat``), the way
#: ``latin_2026`` -> ``latin_1995`` writes them. Applied after
#: :data:`ASCII_SCHEME`. Frozen like it: it changes only in a major release.
ASCII_CAPITALS = (
    ("Ş", "SH", "Sh"),
    ("Ç", "CH", "Ch"),
)

# --- look-alike letters ----------------------------------------------------------

#: Latin and Cyrillic letters that look alike, as (Latin, Cyrillic) pairs:
#: the letters :func:`~akademtranslit.fold_homoglyphs` replaces in a word typed
#: partly in the other alphabet. Chosen from the Unicode confusables (UTS #39).
#: The Cyrillic letters are written by code point, since they look like the
#: Latin ones. A change is a minor release, with a golden diff.
HOMOGLYPHS = (
    # Lowercase.
    ("a", chr(0x0430)),  # CYRILLIC SMALL LETTER A
    ("c", chr(0x0441)),  # CYRILLIC SMALL LETTER ES
    ("e", chr(0x0435)),  # CYRILLIC SMALL LETTER IE
    ("o", chr(0x043E)),  # CYRILLIC SMALL LETTER O
    ("p", chr(0x0440)),  # CYRILLIC SMALL LETTER ER
    ("x", chr(0x0445)),  # CYRILLIC SMALL LETTER HA
    ("y", chr(0x0443)),  # CYRILLIC SMALL LETTER U
    ("i", chr(0x0456)),  # CYRILLIC SMALL LETTER BYELORUSSIAN-UKRAINIAN I
    ("j", chr(0x0458)),  # CYRILLIC SMALL LETTER JE
    ("s", chr(0x0455)),  # CYRILLIC SMALL LETTER DZE
    ("h", chr(0x04BB)),  # CYRILLIC SMALL LETTER SHHA
    ("q", chr(0x051B)),  # CYRILLIC SMALL LETTER QA
    ("w", chr(0x051D)),  # CYRILLIC SMALL LETTER WE
    ("ö", chr(0x04E7)),  # CYRILLIC SMALL LETTER O WITH DIAERESIS
    # Capitals.
    ("A", chr(0x0410)),  # CYRILLIC CAPITAL LETTER A
    ("B", chr(0x0412)),  # CYRILLIC CAPITAL LETTER VE
    ("C", chr(0x0421)),  # CYRILLIC CAPITAL LETTER ES
    ("E", chr(0x0415)),  # CYRILLIC CAPITAL LETTER IE
    ("H", chr(0x041D)),  # CYRILLIC CAPITAL LETTER EN
    ("I", chr(0x0406)),  # CYRILLIC CAPITAL LETTER BYELORUSSIAN-UKRAINIAN I
    ("J", chr(0x0408)),  # CYRILLIC CAPITAL LETTER JE
    ("K", chr(0x041A)),  # CYRILLIC CAPITAL LETTER KA
    ("M", chr(0x041C)),  # CYRILLIC CAPITAL LETTER EM
    ("O", chr(0x041E)),  # CYRILLIC CAPITAL LETTER O
    ("P", chr(0x0420)),  # CYRILLIC CAPITAL LETTER ER
    ("S", chr(0x0405)),  # CYRILLIC CAPITAL LETTER DZE
    ("T", chr(0x0422)),  # CYRILLIC CAPITAL LETTER TE
    ("X", chr(0x0425)),  # CYRILLIC CAPITAL LETTER HA
    ("Y", chr(0x0423)),  # CYRILLIC CAPITAL LETTER U
    ("Ö", chr(0x04E6)),  # CYRILLIC CAPITAL LETTER O WITH DIAERESIS
)

# --- technical abbreviations ---------------------------------------------------
#
# Names of file formats, protocols, hardware and identifiers that Uzbek
# Cyrillic text writes in Latin too. Letter by letter they come out as
# nothing a reader knows (XLSX, HTML and SQL as ХЛСХ, ҲТМЛ and СҚЛ), while
# those with a c or a w (DOCX, CSV, WEBP) stayed as they were, as words with
# a letter Uzbek does not have. The list is closed: an abbreviation whose
# Cyrillic form is also in wide use is not in it and is converted by the
# rules (SMS SIM ATM POS ISO VIP IT PR TV PIN), and so are the Uzbek
# ones (MCHJ BMT OTM). Those of two letters, and USA, GPT, SEO and LED, are in
# a list of their own, KEPT_ABBREVIATIONS: what follows them is read more
# strictly. One with a c or a w (CRM, CEO) needs no list: it stays by its
# letters.
#
# BYD is no technical abbreviation. In Latin text it is mostly the make of
# cars, which Cyrillic text writes in Latin too (BYD автомобили); that it is
# also the Latin of БЮД (bojxona yuk deklaratsiyasi) is rarer. So it stays as
# it is, and БЮД is BYUD by the rules, both ways (0.16.0).

#: The abbreviations that conversion keeps as they are (0.12.0), in capitals
#: only: ``PDF``, not ``pdf`` or ``Pdf``. An Uzbek ending after one in the same
#: word is converted (``PDFga`` -> ``PDFга``):
#: :func:`akademtranslit.rules.technical_abbreviation`. Every direction reads
#: the list: the ``SH`` of ``SSH`` is no ``Ş`` in the 2026 alphabet.
TECHNICAL_ABBREVIATIONS = (
    "PDF", "DOC", "DOCX", "XLS", "XLSX", "PPT", "PPTX", "ODT", "ODS", "ODP", "RTF", "CSV",
    "XML", "HTML", "XHTML", "CSS", "JSON", "YAML", "SQL", "PHP",
    "HTTP", "HTTPS", "FTP", "SFTP", "SSH", "SSL", "TLS", "TCP", "UDP", "DNS", "URL", "URI", "API", "SDK",
    "USB", "HDMI", "VGA", "CPU", "GPU", "RAM", "ROM", "SSD", "HDD", "BIOS",
    "PNG", "JPG", "JPEG", "GIF", "SVG", "TIFF", "BMP", "WEBP", "AVI", "MKV", "WAV", "MP3", "MP4", "ZIP",
    "RAR", "EPUB",
    "ISBN", "ISSN", "DOI", "ORCID",
    "GPS", "GSM", "LTE", "VPN", "NFC", "RFID", "IMEI", "IBAN", "SWIFT",
    "BYD",
)

#: The names that conversion keeps as they are (0.12.0), in this spelling or,
#: since 0.19.0, all in capitals (``GOOGLE``, not ``google``), alone or before
#: an Uzbek suffix, which is converted: ``Googleda`` -> ``Googleда``. Letter by
#: letter they come out as ``Гоогле`` and ``Wi-Фи``. The list is closed: a name
#: whose Cyrillic form is in wide use is not in it (``Telegram`` ->
#: ``Телеграм``, ``Instagram``).
TECHNICAL_NAMES = (
    "Wi-Fi", "WiFi", "Bluetooth", "Google", "Gmail", "Yahoo", "Skype", "Zoom", "GitHub", "LinkedIn", "Apple", "Adobe",
    "Bing",
)

#: The names with a capital inside, or that Cyrillic text writes in Latin, whose
#: Uzbek suffix is converted (0.19.0): ``iPhoneni`` -> ``iPhoneни``. In this
#: spelling only: ``iphone`` and ``IPHONE`` are words, as before. Most of them
#: stayed as tokens already, with their suffix. An apostrophe before the suffix
#: is dropped in Cyrillic: ``iPhoneʼga`` -> ``iPhoneга``. The list is closed.
#: ``GitHub`` and ``LinkedIn`` are in :data:`TECHNICAL_NAMES` too, which keeps
#: them all in capitals as well.
MIXED_CASE_NAMES = (
    "iPhone", "iPad", "iOS", "MacBook", "YouTube", "WhatsApp", "TikTok", "LinkedIn", "ChatGPT", "GitHub", "PayPal",
    "PowerPoint", "JavaScript", "TypeScript", "WordPress", "OpenAI", "DeepSeek", "PhD", "Windows",
)

#: Short abbreviations that conversion keeps as they are too (0.19.0), in
#: capitals only, alone or before an Uzbek suffix, which is converted: ``IDsi``
#: -> ``IDси``, ``QR-kodni`` -> ``QR-кодни``. Letter by letter they come out as
#: ``ИД`` and ``ҚР``. They are not in :data:`TECHNICAL_ABBREVIATIONS`, since
#: their letters begin Uzbek words in a heading in capitals (``IPLAR``,
#: ``AIDA``, ``QRIM``, ``LEDI``), and a part after one is a word (``QR-KOD``),
#: where ``IP`` stays in ``TCP/IP``:
#: :func:`akademtranslit.rules.technical_abbreviation`.
KEPT_ABBREVIATIONS = ("ID", "IP", "QR", "HR", "AI", "EU", "USA", "GPT", "SEO", "LED")

#: The words that conversion keeps as they are (0.19.0), in lowercase, with a
#: capital first or all in capitals (``E-Mail`` too), alone or before an Uzbek
#: suffix, which is converted: ``emailga`` -> ``emailга``. ``onlayn`` and
#: ``oflayn``, as Uzbek spells them, are words: ``онлайн``, ``офлайн``.
KEPT_WORDS = ("email", "e-mail", "online", "offline")

# --- units of measurement ---------------------------------------------------------

#: The units that are written by this table and not by the letters (0.19.0):
#: ``(latin, cyrillic)``, in both Latin alphabets, in this case only, alone or
#: before an Uzbek suffix. ``Hz`` is ``Гц``, which the letters make ``Ҳз`` and
#: ``Gs``; the others have the letters of their Cyrillic, but a small letter
#: before a capital, or a number joined to it, is a token (``kWt``, ``50X``),
#: which stays as it is. Any other unit is converted by its letters (``kg``,
#: ``Gkal``, ``V``) or stays as a token (``mA``).
#: A unit is here if lex.uz writes it in Cyrillic (``evaluation/lexuz-2026-12/``).
UNITS = (
    ("Hz", "Гц"), ("kHz", "кГц"), ("MHz", "МГц"), ("GHz", "ГГц"),
    ("Vt", "Вт"), ("kVt", "кВт"), ("MVt", "МВт"), ("GVt", "ГВт"),
    ("kV", "кВ"), ("kVA", "кВА"), ("MVA", "МВА"), ("kVAr", "кВАр"),
    ("Om", "Ом"), ("kOm", "кОм"), ("MOm", "МОм"),
    ("Pa", "Па"), ("kPa", "кПа"), ("MPa", "МПа"), ("GPa", "ГПа"),
    ("dB", "дБ"), ("dBA", "дБА"), ("kJ", "кЖ"), ("kN", "кН"),
)

#: Those of :data:`UNITS` that may be something else than a unit, in Latin: they
#: are read by the table only after a number, or alone after a comma or an
#: opening bracket, as in the heading of a column (``Chastota, Hz``). The others
#: are units anywhere (``Quvvati, kVt``, ``kVt-soat narxi``).
UNITS_BESIDE_A_NUMBER = ("Hz", "Vt", "Om", "Pa")

# --- the abbreviations of Uzbek --------------------------------------------------
#
# An abbreviation has the first letters of its words, and each alphabet takes
# them from its own spelling: yakka is якка, so YTT is ЯТТ, and yozish is
# ёзиш, so FHDY is ФҲДЁ. Letter by letter they come out as ЙТТ and YATT.
# The same with э (GES is ГЭС), тс (DTS is ДТС) and ц (PSR is ПЦР). Those are
# data. The list is closed.

#: The abbreviations whose letters the rules do not give (0.16.0):
#: ``(latin_1995, cyrillic)``. The 2026 alphabet writes the Latin of 1995 with
#: its own letters (``MÇJ``, ``ŞES``). Each is found in capitals only, as it is
#: written here or all in capitals (``MChJ``, ``MCHJ``), alone or before a
#: suffix (``YTTlar`` -> ``ЯТТлар``), in every direction and with
#: ``lexicon=False`` too: :func:`akademtranslit.rules.uzbek_abbreviation`.
#: ``normalize`` does not read the list. The rows of
#: ``evaluation/abbreviations-2026-12/abbreviations.tsv``.
UZBEK_ABBREVIATIONS = (
    ("AES", "АЭС"), ("ATS", "АТС"), ("AYQSH", "АЁҚШ"), ("BSF", "БЦФ"), ("DTS", "ДТС"), ("DXX", "ДХХ"),
    ("FES", "ФЭС"), ("FHDY", "ФҲДЁ"), ("GES", "ГЭС"), ("GRES", "ГРЭС"), ("GTES", "ГТЭС"),
    ("IES", "ИЭС"), ("ITSI", "ИТСИ"), ("KBTEB", "КБТЭБ"), ("MAGATE", "МАГАТЭ"), ("MChJ", "МЧЖ"), ("MEI", "МЭИ"),
    ("MEK", "МЭК"), ("MET", "МЭТ"), ("MGES", "МГЭС"), ("MTS", "МТС"), ("MXX", "МХХ"), ("OKED", "ОКЭД"),
    ("PET", "ПЭТ"), ("PSR", "ПЦР"), ("PTS", "ПТС"), ("QES", "ҚЭС"), ("QTEL", "ҚТЭЛ"), ("QYoSV", "ҚЙоСВ"),
    ("REV", "РЭВ"), ("RSEM", "РСЭМ"), ("SES", "СЭС"), ("SHES", "ШЭС"), ("SNiP", "СНиП"), ("TAXE", "ТАХЭ"),
    ("TDYU", "ТДЮУ"), ("TEO", "ТЭО"), ("TEQQ", "ТЭҚҚ"), ("TES", "ТЭС"), ("TETS", "ТЭЦ"), ("VED", "ВЭД"),
    ("VEJX", "ВЭЖХ"), ("XEB", "ХЭБ"), ("XEI", "ХЭИ"), ("YIDXP", "ЯИДХП"), ("YTT", "ЯТТ"),
)

#: The short words whose ``ts`` is ``ц`` in capitals too (0.16.0), in lowercase
#: ``latin_1995``. In any other word of at most five capitals ``TS`` is ``ТС``,
#: since it is most likely an abbreviation (``OITS``, ``RTS``):
#: :func:`akademtranslit.rules.capitals_with_ts`. A word that begins with
#: ``ts`` and has a vowel (``TSEX``) need not be here, nor one that the table of
#: stems has (``PITSA``). The words of the lex.uz data and of the library's own
#: lists, with some more of the kind.
TS_SHORT_WORDS = (
    "blits", "frits", "gerts", "grats", "kats", "lits", "litse", "litso", "litsu", "lutsk", "marts", "mets", "metso",
    "natsi", "otets", "ovets", "plats", "setse", "spets", "vitse",
)

#: The abbreviations of Uzbek with ``SH`` or ``CH``, of four capitals or fewer
#: (0.18.0): before a hyphen and a number they are what they are anywhere
#: (``SHNQ-2``), where other letters may be an abbreviation or a model
#: (``SH-200``), and :func:`akademtranslit.convert_detailed` says so. It says
#: nothing else of them, and conversion does not read the list.
SH_CH_ABBREVIATIONS = ("AQSH", "ICHB", "ICHK", "MCHJ", "SHES", "SHHT", "SHNQ", "TSH")

#: How the common words begin that Uzbek writes with ``ц`` first (0.18.0), in
#: lowercase Cyrillic, with some Russian ones that Uzbek texts have. Any other
#: word with a capital ``Ц`` is most likely a name, ``Цой``, which a document
#: in Latin may have with ``Ts``: :func:`akademtranslit.convert_detailed` says
#: so. The names that begin as a common word does come second.
TS_WORDS = (
    "цапф", "цейтнот", "целев", "целей", "целестин", "целик", "целлоф", "целлул", "целлюл", "целом", "целоф", "цель",
    "целю", "целях", "цемент", "цена", "цене", "ценз", "ценн", "ценов", "цент", "цену", "цены", "цеолит", "цербер",
    "цервик", "цереб", "церемон", "церий", "церкв", "церков", "цесарк", "цесси", "цетан", "цетир", "цеф", "цех", "циан",
    "цивилиз", "циветт", "цигар", "цигей", "цигун", "цезий", "цикад", "цикл", "цикор", "цикут", "цилиар",
    "циласт", "цилинд", "цимбал", "цинг", "циник", "циничн", "цинизм", "цинк", "циннамон", "циновк", "ципро", "циркад",
    "цирк", "цирро", "цирюл", "цист", "цитад", "цитат", "цитва", "цитиз", "цито", "цитр", "цифер", "цифл", "цифр",
    "цихлид", "цоиз", "цокол", "цоколь", "цугцванг", "цукат", "цунами",
)
TS_NAMES = ("целиков", "центер", "цехан", "цинкев", "циркун", "цитов", "цитрин")

#: How the Russian names begin that :func:`akademtranslit.convert_name` writes
#: with ``Е`` in Cyrillic when their Latin spelling has ``E`` (0.12.0):
#: ``Elena`` -> ``Елена``, ``Egorova`` -> ``Егорова``. Every other ``E`` that
#: begins a word is ``Э``, as in Uzbek names (``Elbek``, ``Erkin``, ``Eldor``,
#: ``Eshmat``). In lowercase ``latin_1995``. The list is closed, and
#: ``convert`` does not use it: a text has Uzbek words that begin so.
#: ``ermol`` was ``ermola`` in 0.12.0 (``Ermolov``).
RUSSIAN_E_NAMES = (
    "elena", "ekaterin", "evgen", "egor", "elizavet", "efim", "evdokiy", "evdokim", "elisey", "elisee", "emelyan",
    "eremey", "eremin", "ermol", "ermak", "erofe", "efrem", "efrosin", "ershov", "evse", "eltsin", "esenin", "elagin",
    "esipov",
)

#: Of these, the beginnings that Russian does not write letter by letter: what
#: the rules give, with its ``е``, and the spelling (``Eltsin``, ``Eltsina``,
#: ``Emelyanov``).
RUSSIAN_E_SPELLINGS = (("елтсин", "ельцин"), ("елцин", "ельцин"), ("емелян", "емельян"))

#: Russian names with a ``ь`` that the Latin spelling does not show and no rule
#: of :func:`akademtranslit.convert_name` finds (0.13.0): the name in lowercase
#: ``latin_1995`` and its Cyrillic. Whole words, alone or with a case ending
#: (``Olgaga`` -> ``Ольгага``): Uzbek names begin as some of them do
#: (``Maryam``, ``Kuzmamat``). The list is closed.
RUSSIAN_NAMES = (
    ("olga", "ольга"), ("natalya", "наталья"), ("tatyana", "татьяна"), ("darya", "дарья"), ("sofya", "софья"),
    ("marya", "марья"), ("ilya", "илья"), ("ilyich", "ильич"), ("ilich", "ильич"), ("ilyin", "ильин"),
    ("ilyina", "ильина"), ("ilyinichna", "ильинична"), ("kuzma", "кузьма"), ("kuzmin", "кузьмин"),
    ("kuzmina", "кузьмина"), ("kuzmich", "кузьмич"), ("dyachenko", "дьяченко"), ("kovalchuk", "ковальчук"),
)

#: Beginnings with such a ``ь`` (0.13.0), as in :data:`RUSSIAN_E_SPELLINGS`:
#: what the rules give, and the spelling (``Ulyana``, ``Ulyanov``,
#: ``Melnikova``). No Uzbek name begins so.
RUSSIAN_BEGINNINGS = (
    ("лукян", "лукьян"), ("улян", "ульян"), ("третяк", "третьяк"), ("дяк", "дьяк"), ("мелник", "мельник"),
)

#: The names that end in a ``ь`` the Latin spelling does not show (0.13.0), as
#: the rules write them, without it: ``Igor``, ``Lyubov``, ``Gogol``,
#: ``Ravil``, ``Shamil``, ``Kamil``, ``Marsel``, ``Emil``, ``Rafael``. The name
#: alone gets the ``ь``; before a suffix there is none, as in the names of the
#: months (``Игорь``, ``Игорга``). ``Komil`` and ``Jamil`` are other names.
RUSSIAN_SOFT_NAMES = ("игор", "любов", "гогол", "равил", "шамил", "камил", "марсел", "эмил", "рафаэл")

#: Names of places and of people whose Cyrillic has a letter that the Latin does
#: not show, ``ь``, ``ц``, ``й``, ``ё`` or ``э`` (0.15.0): ``(latin_1995,
#: cyrillic)``, and for a name that ends in ``ь`` its Cyrillic before a suffix
#: too, without it (``Marselga`` -> ``Марселга``). One in lowercase is found in
#: any case; one with capitals only so, or all in capitals (``versal`` is
#: another word; the names after it, of 0.16.0, have ``т`` + ``с``, where the
#: rules read ``ц``; ``Sokol``, of 0.17.1, has no such letter, but ``sokol`` in
#: lowercase is ``цоколь``; and the last of the list are first names). They are whole
#: names, alone or with Uzbek suffixes, not beginnings (``Mendeleyev``,
#: ``Kazanova``). ``convert`` finds them with its table, and ``convert_name``
#: always, in any case. The names of ``evaluation/names-2026-12/names.tsv``.
KNOWN_NAMES = (
    ("arxangelsk", "архангельск"), ("astraxan", "астрахань", "астрахан"), ("balzak", "бальзак"),
    ("bazel", "базель", "базел"), ("bristol", "бристоль", "бристол"), ("buxenvald", "бухенвальд"),
    ("dalton", "дальтон"), ("eldorado", "эльдорадо"), ("elzas", "эльзас"), ("engels", "энгельс"),
    ("filadelfiya", "филадельфия"), ("florensiya", "флоренция"), ("furye", "фурье"), ("gaskon", "гасконь", "гаскон"),
    ("gdansk", "гданьск"), ("gegel", "гегель", "гегел"), ("gelmgols", "гельмгольц"), ("gogol", "гоголь", "гогол"),
    ("grenobl", "гренобль", "гренобл"), ("irkutsk", "иркутск"), ("kalkutta", "калькутта"), ("kazan", "казань", "казан"),
    ("kits", "китс"), ("kolsk", "кольск"), ("kordilyera", "кордильера"), ("kyoln", "кёльн"), ("leybnis", "лейбниц"),
    ("leypsig", "лейпциг"), ("lill", "лилль", "лилл"), ("linkoln", "линкольн"), ("liverpul", "ливерпуль", "ливерпул"),
    ("lodz", "лодзь", "лодз"), ("lvov", "львов"), ("lyej", "льеж"), ("marsel", "марсель", "марсел"),
    ("melburn", "мельбурн"), ("melnikov", "мельников"), ("mendel", "мендель", "мендел"),
    ("monreal", "монреаль", "монреал"), ("neapol", "неаполь", "неапол"), ("nitsa", "ницца"), ("nobel", "нобель", "нобел"),
    ("norilsk", "норильск"), ("nyu-dehli", "нью-деҳли"), ("nyu-jersi", "нью-жерси"), ("nyu-meksiko", "нью-мексико"),
    ("nyu-york", "нью-йорк"), ("perm", "пермь", "перм"), ("podgoritsa", "подгорица"), ("poznan", "познань", "познан"),
    ("pxenyan", "пхеньян"), ("ryazan", "рязань", "рязан"), ("san-fransisko", "сан-франциско"), ("santyago", "сантьяго"),
    ("sevastopol", "севастополь", "севастопол"), ("sevilya", "севилья"), ("sibir", "сибирь", "сибир"),
    ("simferopol", "симферополь", "симферопол"), ("sinsinnati", "цинциннати"), ("skopye", "скопье"),
    ("stavropol", "ставрополь", "ставропол"), ("stendal", "стендаль", "стендал"), ("syerra", "сьерра"),
    ("syurix", "цюрих"), ("tolyatti", "тольятти"), ("transilvaniya", "трансильвания"), ("tver", "тверь", "твер"),
    ("tyumen", "тюмень", "тюмен"), ("uels", "уэльс"), ("valparaiso", "вальпараисо"), ("vilnyus", "вильнюс"),
    ("volter", "вольтер"), ("vyentyan", "вьентьян"), ("xelsinki", "хельсинки"), ("yanszi", "янцзи"),
    ("yaroslavl", "ярославль", "ярославл"), ("yeltsin", "ельцин"), ("yoxannesburg", "йоханнесбург"),
    ("zalsburg", "зальцбург"),
    ("Versal", "Версаль", "Версал"),
    ("Bratsk", "Братск"), ("Bratskiy", "Братский"), ("Getsbi", "Гэтсби"), ("Massachusets", "Массачусетс"),
    ("Massachusetts", "Массачусетс"), ("Portsmut", "Портсмут"), ("Robertson", "Робертсон"), ("Uotson", "Уотсон"),
    ("Vatson", "Ватсон"),
    ("Sokol", "Сокол"),
    ("Adolf", "Адольф"), ("Albert", "Альберт"), ("Alfred", "Альфред"), ("Betsi", "Бетси"),
    ("Daniel", "Даниэль", "Даниэл"), ("Elvira", "Эльвира"), ("Elza", "Эльза"), ("Gabriel", "Габриэль", "Габриэл"),
    ("Rudolf", "Рудольф"), ("Valter", "Вальтер"), ("Vilgelm", "Вильгельм"),
)

#: The academic degrees that stay as they are beside a name (0.13.0):
#: ``Karimov I, PhD`` -> ``Каримов И, PhD``. In this spelling only.
DEGREES = ("PhD", "DSc", "MD", "MBA")

# --- alphabets -----------------------------------------------------------------
#
# The letters of each orthography in its alphabetical order. Exposed for callers
# building keyboards, sort keys or validators; :func:`akademtranslit.sort_key`
# sorts by them.

#: The 28 letters of the 2026 alphabet, in the order of Law No. O'RQ-1184.
#: The tutuq belgisi belongs to the alphabet but is not a letter: see TUTUQ.
LATIN_2026_ALPHABET = (
    "a", "b", "d", "e", "f", "g", "ğ", "h", "i", "j", "k", "l", "m", "n",
    "o", "ö", "p", "q", "r", "s", "ş", "ç", "t", "u", "v", "x", "y", "z",
)

#: The 1995 alphabet in sorting order: 24 letters, then oʻ gʻ sh ch
#: (the order of the CLDR "uz" collation). The tutuq belgisi and ng are not units.
LATIN_1995_ALPHABET = (
    "a", "b", "d", "e", "f", "g", "h", "i", "j", "k", "l", "m", "n", "o",
    "p", "q", "r", "s", "t", "u", "v", "x", "y", "z",
    "o" + TURNED_COMMA, "g" + TURNED_COMMA, "sh", "ch",
)

#: The 35 letters of the Uzbek Cyrillic alphabet; Ў Қ Ғ Ҳ follow Я.
CYRILLIC_ALPHABET = (
    "а", "б", "в", "г", "д", "е", "ё", "ж", "з", "и", "й", "к", "л", "м",
    "н", "о", "п", "р", "с", "т", "у", "ф", "х", "ц", "ч", "ш", "ъ", "ь",
    "э", "ю", "я", "ў", "қ", "ғ", "ҳ",
)
