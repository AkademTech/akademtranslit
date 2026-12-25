"""Changes in 0.9.0.

A. Official foreign names: ``evaluation/places-2026-12/proper-names.tsv``
   has 24 names, 20 more than 0.8.0: the names of the classifier whose
   official Cyrillic writes ``ь``, ``э`` or ``й`` that the Latin does not
   show, and ``ц`` for a Latin ``s`` (``Polsha`` -> ``Польша``,
   ``Pitkern`` -> ``Питкэрн``, ``Fransiya`` -> ``Франция``). The mechanism
   of 0.8.0: a name is found whole, as the table writes it or in capitals,
   its last word with Uzbek suffixes or none, before the stems and the
   rules, with the table (``lexicon=True``). A word read as ``latin_2026``
   is compared with the name as ``latin_2026`` writes it (``Polşa``):
   three of the 20 have ``sh``, which 0.8.0's names did not. ``men`` and
   ``Men`` alone are the pronoun; ``malta`` and ``polsha`` in lowercase are
   as before. ``classifier-check.tsv``: 245 of 249 rows the official
   Cyrillic (225 at 0.8.0).

B. The closing quote in Cyrillic: converting to Cyrillic, a quote that
   closes a word after ``o`` or ``g`` (the rule of 0.8.0), when it is ``ʻ``
   or ``ʼ``, is written by the mark that opens the word: ``'`` and `````
   as themselves, ``‘`` and ``’`` as ``’``; after ``ʻ`` or ``ʼ`` it stays
   (``'bogʻ dedi`` -> ``'бог' деди``, 0.8.0 ``'богʻ деди``). The other
   closing marks, the Latin targets and ``normalize_apostrophes`` are as
   0.8.0 has them. ``convert_detailed``: the record keeps ``closing-quote``,
   its result and the other forms end in the new mark.

C. ``dates``: ``convert``, ``to_latin``, ``to_cyrillic`` and
   ``convert_detailed`` take ``dates=True``; ``False`` does not run
   ``rules.dates``, so the separator after the number of a year or a day
   of the month stays as the source has it (``2017 йил 25 декабрдаги`` ->
   ``2017 yil 25 dekabrdagi``, not ``2017-yil 25-dekabrdagi``). Only
   ``True`` or ``False`` (``TypeError``). The command line has ``convert
   --no-dates`` (test_cli.py).

D. The JavaScript port has ``russian_spans``, ``skip_russian`` and
   ``convert_detailed`` (``js/test/changes-0.9.0.test.js``); the Python
   library is as 0.8.0 has them.

E. The golden file: 18 new inputs (c1301-c1318, tagged ``names-0.9.0``,
   ``closing-quote-0.9.0``, ``dates-0.9.0``, ``closing-quote-0.9.0b``,
   ``latin-1995-foreign-0.9.0b``) and the fields ``convert_nodates_to_*``;
   on the 1300 inputs of 0.8.0, the fields differ only where F and G say
   (``OLD_INPUTS_CHANGED``).

F. A quote pairs with its closing mark on its line: the rule of 0.8.0 for
   the mark after ``o`` or ``g`` at the end of a word, but instead of "the
   word begins with a quote", the quote that a mark opens before it on its
   line -- after the start of the line, a space, ``Ps`` or ``Pi`` -- closes
   there, as ``rules._closers`` pairs them (``QUOTE_PAIRS``). ``'Sogʻ boʻl'
   dedi`` -> ``'Соғ бўл' деди`` (0.8.0 and 0.9.0 before it: ``'Сог' бўл'
   деди``), ``'Yaxshi boʻling' dedi`` -> ``'Яхши бўлинг' деди`` (``'Яхши
   бўлинғ деди``). B is as it was: a closing ``ʻ`` or ``ʼ`` of several words
   pairs only with the same mark, and stays. ``validate``,
   ``normalize_apostrophes``, ``migration_report``, the spelling
   suggestions and ``convert_detailed`` read the words so too. Golden: c1283.

G. Read from ``latin_1995`` (``source="latin_1995"``, not ``"auto"``), a
   word with a letter that the 1995 alphabet has not -- ``ö ğ ş ç`` or
   their other input forms ``ō ǒ ș``, in either case
   (``rules.NOT_LATIN_1995_LETTERS``) -- is foreign and comes out as it is,
   as ``Călărași`` with ``ă`` did before: ``Iași``, ``Toşkent``, ``Köln va
   Toshkent`` -> ``Köln ва Тошкент`` (0.8.0: ``Иаșи``, ``Тоşкент``, ``Кöлн
   ва Тошкент``). ``auto`` and ``latin_2026`` read such a word as
   ``latin_2026``, as before; ``validate``, ``word_class`` and the other
   functions that classify words are as they were. Golden: the 74 inputs of
   ``FOREIGN_IN_1995`` among c0001-c1300, and c1304.

``js/test/changes-0.9.0.test.js`` has the same tables for the JavaScript
port.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from akademtranslit import (
    CYRILLIC,
    LATIN_1995,
    LATIN_1995_ALPHABET,
    LATIN_2026,
    LATIN_2026_ALPHABET,
    convert,
    convert_detailed,
    detect_script,
    migration_report,
    normalize_apostrophes,
    to_cyrillic,
    to_latin,
    validate,
)
from akademtranslit.lexicon import Lexicon, builtin
from akademtranslit.lexicon_data import PROPER_NAMES
from akademtranslit.rules import (
    CYRILLIC_CLOSING_MARKS,
    LATIN_2026_WORD,
    NOT_LATIN_1995_LETTERS,
    QUOTE_MARKS,
    QUOTE_PAIRS,
    UZBEK_LATIN_LETTERS,
    _closing_quote,
    _words,
    cyrillic_closing_mark,
    foreign_in_latin_1995,
    foreign_word,
    word_class,
)
from timing import linear

REPO = Path(__file__).resolve().parent.parent
PLACES = REPO / "evaluation" / "places-2026-12"

# --- A: the official names ------------------------------------------------------------------

#: The names of proper-names.tsv at 0.8.0.
NAMES_0_8_0 = ("Botsvana", "Montserrat", "San-Tome va Prinsipi", "Sent-Kits va Nevis")

#: The 20 names 0.9.0 adds.
NAMES_0_9_0 = (
    "Angilya", "Belarus", "Belgiya", "Fransiya", "Maldiv", "Malta", "Mayotta", "Men oroli", "Myanma",
    "Pitkern", "Polsha", "Reyunon", "Salvador", "Sen-Pyer va Mikelon", "Shpitsbergen va Yan-Mayen",
    "Shveysariya", "Syerra-Leone", "Tayvan", "Vyetnam", "Xerd va Makdonald",
)

#: Four of them are stems of the table too since 0.14.0, so in lowercase as well.
LOANWORDS_0_14_0 = ("belarus", "belgiya", "polsha", "vyetnam")

# (text, source, 0.9.0, 0.8.0), to Cyrillic with the table.
NAMES = [
    ("Polsha", LATIN_1995, "Польша", "Полша"),
    ("Vyetnam", LATIN_1995, "Вьетнам", "Ветнам"),
    ("Fransiya", LATIN_1995, "Франция", "Франсия"),
    ("Shveysariya", LATIN_1995, "Швейцария", "Швейсария"),
    ("Pitkern", LATIN_1995, "Питкэрн", "Питкерн"),
    ("Polshada", LATIN_1995, "Польшада", "Полшада"),
    ("Vyetnamga", LATIN_1995, "Вьетнамга", "Ветнамга"),
    ("Fransiyaning", LATIN_1995, "Франциянинг", "Франсиянинг"),
    ("Sen-Pyer va Mikelonda", LATIN_1995, "Сен-Пьер ва Микелонда", "Сен-Пер ва Микелонда"),
    ("SHVEYSARIYA", LATIN_1995, "ШВЕЙЦАРИЯ", "ШВЕЙСАРИЯ"),
    ("SHVEYSARIYA", "auto", "ШВЕЙЦАРИЯ", "ШВЕЙСАРИЯ"),
    ("Shpitsbergen va Yan-Mayen", LATIN_1995, "Шпицберген ва Ян-Майен", "Шпицберген ва Ян-Маен"),
    ("Xerd va Makdonaldga", LATIN_1995, "Херд ва Макдональдга", "Херд ва Макдоналдга"),
    ("Men oroli", LATIN_1995, "Мэн ороли", "Мен ороли"),
    ("MEN OROLI", LATIN_1995, "МЭН ОРОЛИ", "МЕН ОРОЛИ"),
    ("Men orolida", LATIN_1995, "Мэн оролида", "Мен оролида"),
    ("Malta va Polsha", "auto", "Мальта ва Польша", "Малта ва Полша"),
    ("Syerra-Leone, Tayvan, Myanma", LATIN_1995, "Сьерра-Леоне, Тайвань, Мьянма", "Серра-Леоне, Тайван, Мянма"),
    # latin_2026 writes sh as ş: the name is found as latin_2026 writes it.
    ("Polşa", LATIN_2026, "Польша", "Полша"),
    ("Polşada", LATIN_2026, "Польшада", "Полшада"),
    ("ŞVEYSARIYA", LATIN_2026, "ШВЕЙЦАРИЯ", "ШВЕЙСАРИЯ"),
    ("Şpitsbergen va Yan-Mayen", LATIN_2026, "Шпицберген ва Ян-Майен", "Шпицберген ва Ян-Маен"),
    ("Polşa va Şveysariya", "auto", "Польша ва Швейцария", "Полша ва Швейсария"),
    ("Vyetnamdan", LATIN_2026, "Вьетнамдан", "Ветнамдан"),
]

# (text, source, output): as 0.8.0 gives them.
NOT_NAMES = [
    ("men", LATIN_1995, "мен"),  # the pronoun
    ("Men", LATIN_1995, "Мен"),  # at the start of a sentence, alone
    ("Men oroldan qaytdim", LATIN_1995, "Мен оролдан қайтдим"),
    ("Men keldim.", LATIN_1995, "Мен келдим."),
    ("men oroli", LATIN_1995, "мен ороли"),  # neither as the table writes it nor in capitals
    ("Men  oroli", LATIN_1995, "Мен  ороли"),  # two spaces
    ("malta", LATIN_1995, "малта"),
    ("shveysariya", LATIN_1995, "швейсария"),
    ("Polsha", LATIN_2026, "Полсҳа"),  # read as latin_2026, sh is s and h
    ("Polsha bilan şartnoma", "auto", "Полсҳа билан шартнома"),  # the same: a 2026 text
    ("Maltax", LATIN_1995, "Малтах"),  # not a suffix
    ("Polsha Тошкент шаҳри", "auto", "Polsha Тошкент шаҳри"),  # a Latin word in Cyrillic text
]


def _names_0_8_0() -> Lexicon:
    """The table of 0.8.0: the stems and prefixes of lexicon=True, but the four
    names that are loanwords of the table too since 0.14.0, and its four names."""
    from akademtranslit.lexicon_data import ENTRIES, PREFIXES, SOURCE

    lines = [line for line in ENTRIES.splitlines(True) if line.split()[0] not in LOANWORDS_0_14_0]
    return Lexicon("".join(lines), SOURCE, PREFIXES, [pair for pair in PROPER_NAMES if pair[0] in NAMES_0_8_0])


@pytest.mark.parametrize("text, source, new, old", NAMES)
def test_the_official_names(text, source, new, old):
    assert convert(text, source, CYRILLIC) == new
    assert convert(text, source, CYRILLIC, lexicon=_names_0_8_0()) == old


@pytest.mark.parametrize("text, source, expected", NOT_NAMES)
def test_what_is_not_one_of_the_names(text, source, expected):
    assert convert(text, source, CYRILLIC) == expected
    assert convert(text, source, CYRILLIC, lexicon=_names_0_8_0()) == expected


def test_no_table_no_names():
    assert to_cyrillic("Polsha") == "Польша"
    assert to_cyrillic("Polsha", lexicon=False) == "Полша"
    assert convert("Men oroli", LATIN_1995, CYRILLIC, lexicon=False) == "Мен ороли"
    assert convert("Польша", CYRILLIC, LATIN_1995) == "Polsha"
    assert convert("Polsha", LATIN_1995, LATIN_2026) == "Polşa"


def _rows() -> list:
    return [
        tuple(line.split("\t")[:2])
        for line in (PLACES / "proper-names.tsv").read_text(encoding="utf-8").splitlines()[2:]
    ]


def test_the_table_of_24_names():
    from akademtranslit.lexicon_data import ENTRIES, PREFIXES, SOURCE

    stems = Lexicon(ENTRIES, SOURCE, PREFIXES)  # no names
    rows = _rows()
    assert PROPER_NAMES == tuple(rows) and len(rows) == 25  # 0.14.0: Sent-Kits
    assert sorted(latin for latin, _ in rows) == sorted((*NAMES_0_8_0, *NAMES_0_9_0, "Sent-Kits"))
    for latin, cyrillic in rows:
        spelled_2026 = convert(latin, LATIN_1995, LATIN_2026)
        for text, source in ((latin, LATIN_1995), (spelled_2026, LATIN_2026), (latin, "auto")):
            assert convert(text, source, CYRILLIC) == cyrillic, (text, source)
            assert convert(text.upper(), source, CYRILLIC) == cyrillic.upper(), (text, source)
            assert convert(text + "da", source, CYRILLIC) == cyrillic + "да", (text, source)
        by_stems = convert(latin, LATIN_1995, CYRILLIC, lexicon=stems) == cyrillic
        assert by_stems == (latin.lower() in LOANWORDS_0_14_0), latin
    assert convert("polsha, Polshax, belarusning", LATIN_1995, CYRILLIC) == "польша, Польшах, беларуснинг"


def test_name_forms_in_latin_2026():
    table = builtin()
    assert table.name_forms("P") == table.name_forms("P", LATIN_1995)
    assert (("Polsha",), (), ("Польша",), False) in table.name_forms("P")
    assert (("Polşa",), (), ("Польша",), False) in table.name_forms("P", LATIN_2026)
    assert (("Polsha",), (), ("Польша",), False) not in table.name_forms("P", LATIN_2026)
    assert (("ŞVEYSARIYA",), (), ("ШВЕЙЦАРИЯ",), True) in table.name_forms("Ş", LATIN_2026)
    assert table.name_forms("Ş") == ()
    # The 21 names without sh are written the same in both.
    assert table.name_forms("B", LATIN_2026) == table.name_forms("B")
    with pytest.raises(ValueError):
        table.name_forms("P", CYRILLIC)


def test_build_lexicon_step_9_takes_the_20(tmp_path):
    """tools/build_lexicon.py, step 9: none of the 20 is refused (the rules
    write each otherwise, and each comes back from its latin_2026
    spelling); a name that does not come back is."""
    import importlib.util

    import akademtranslit

    generator = REPO / "tools" / "build_lexicon.py"
    if not generator.is_file():
        pytest.skip("tools/ is not here")
    spec = importlib.util.spec_from_file_location("build_lexicon", generator)
    bl = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bl)
    bl.lib = akademtranslit
    from akademtranslit.lexicon_data import ENTRIES, PREFIXES, SOURCE

    # The table of steps 1-8, as main() passes it: without the loanwords of step 10 (0.14.0).
    loanwords = {entry[0] for entry in bl.read_loanwords()}
    lines = [line for line in ENTRIES.splitlines(True) if line.split()[0].rstrip("+") not in loanwords]
    table = Lexicon("".join(lines), SOURCE, PREFIXES)
    names = bl.read_names(table=table)
    assert [latin for latin, _ in names if latin in NAMES_0_9_0] == list(NAMES_0_9_0)
    head = "# names\nlatin_1995\tcyrillic\tsource\n"
    path = tmp_path / "names.tsv"
    # Bytes: in text mode Windows would write \r\n, and the file is read with
    # newline="\n", as the files of the repository are.
    path.write_bytes((head + "Şveys\tШвейц\tx\n").encode("utf-8"))
    with pytest.raises(ValueError, match="does not come back"):
        bl.read_names(path, table)


def test_the_classifier_check():
    """classifier-check.tsv: the 24 rows of the table are the official
    Cyrillic, every other row is as 0.7.0 wrote it (the four other "other"
    rows among them); 225 -> 245 same."""
    names = {latin.upper() for latin, _ in PROPER_NAMES}
    header, same, taken = None, 0, 0
    for line in (PLACES / "classifier-check.tsv").read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            continue
        fields = line.split("\t")
        if header is None:
            header = fields
            continue
        row = dict(zip(header, fields))
        got = convert(row["latin"], LATIN_1995, CYRILLIC)
        if row["latin"].upper() in names:
            taken += 1
            assert got == row["cyrillic_official"].upper(), row
        else:
            assert got == row["cyrillic_0_7_0"], row
        same += got.upper() == row["cyrillic_official"].upper()
    assert (taken, same) == (24, 245)


# --- B: the closing quote in Cyrillic ----------------------------------------------------------

# (text, source, 0.9.0, 0.8.0), to Cyrillic.
CLOSING = [
    ("'bogʻ dedi", LATIN_1995, "'бог' деди", "'богʻ деди"),
    ("'bogʻ dedi", LATIN_2026, "'бог' деди", "'богʻ деди"),
    ("'bogʻ dedi", "auto", "'бог' деди", "'богʻ деди"),
    ("‘maʼnoʻ", LATIN_1995, "‘маъно’", "‘маъноʻ"),
    ("`togʻ", LATIN_1995, "`тог`", "`тогʻ"),
    ("’togʻ", LATIN_1995, "’тог’", "’тогʻ"),
    ("'bogʼ", LATIN_1995, "'бог'", "'богʼ"),
    ("'bogʻ, 'togʻ", LATIN_1995, "'бог', 'тог'", "'богʻ, 'тогʻ"),
    ("('bogʻ)", LATIN_1995, "('бог')", "('богʻ)"),
    ("U ‘BOGʻ!", "auto", "У ‘БОГ’!", "У ‘БОГʻ!"),
]

# (text, source, output): to Cyrillic, as 0.8.0 gives them.
CLOSING_UNCHANGED = [
    ("ʻbogʻ", LATIN_1995, "ʻбогʻ"),  # opened by ʻ: 0.6.1 and 0.8.0
    ("ʼbogʻ", LATIN_1995, "ʼбогʻ"),
    ("bogʻ", LATIN_1995, "боғ"),  # no quote opens the word: gʻ
    ("'bogʻ5", LATIN_1995, "'боғ5"),
    ("'bog'", LATIN_1995, "'бог'"),  # the other closing marks as they are
    ("‘ma’no’", LATIN_1995, "‘маъно’"),
    ("`bog`", LATIN_1995, "`бог`"),
    ("'bog’", LATIN_1995, "'бог’"),
    ("'Тоғ'", "auto", "'Тоғ'"),  # Cyrillic: no o or g of Latin
    ("'Тоғʻ", "auto", "'Тоғʼ"),  # the mark of a Cyrillic word, as 0.8.0 writes it
]


@pytest.mark.parametrize("text, source, new, old", CLOSING)
def test_a_closing_mark_in_cyrillic_follows_the_opening_one(text, source, new, old):
    assert convert(text, source, CYRILLIC) == new != old
    assert convert(text, source, CYRILLIC, lexicon=False) == new


@pytest.mark.parametrize("text, source, expected", CLOSING_UNCHANGED)
def test_the_other_closing_marks_in_cyrillic(text, source, expected):
    assert convert(text, source, CYRILLIC) == expected


def test_the_closing_marks():
    assert CYRILLIC_CLOSING_MARKS == {"'": "'", "`": "`", "‘": "’", "’": "’"}
    for opening in "'`‘’ʻʼ":
        for closing in "'`‘’ʻʼ":
            got = cyrillic_closing_mark(opening, closing)
            if closing in "ʻʼ" and opening in CYRILLIC_CLOSING_MARKS:
                assert got == CYRILLIC_CLOSING_MARKS[opening]
            else:
                assert got == closing


def test_to_cyrillic_too_and_the_latin_targets_as_before():
    assert to_cyrillic("'bogʻ dedi") == "'бог' деди"
    assert to_cyrillic("‘maʼnoʻ", lexicon=False) == "‘маъно’"
    for target in (LATIN_1995, LATIN_2026):
        assert convert("'bogʻ dedi", LATIN_1995, target) == "'bogʻ dedi"
        assert to_latin("‘maʼnoʻ", target) == "‘maʼnoʻ"
    assert normalize_apostrophes("'bogʻ dedi") == "'bogʻ dedi"
    assert normalize_apostrophes("‘maʼnoʻ", "ascii") == "‘ma'noʻ"
    assert validate("'bogʻ dedi", LATIN_1995) == []
    assert convert("'бог' деди", CYRILLIC, LATIN_1995) == "'bog' dedi"


def test_convert_detailed_the_record_of_the_word():
    words = convert_detailed("'bogʻ dedi", LATIN_1995, CYRILLIC)
    assert "".join(w.result for w in words) == "'бог' деди"
    word = words[1]
    assert (word.start, word.end, word.source, word.result) == (1, 5, "bogʻ", "бог'")
    assert (word.confidence, word.reasons, word.alternatives) == ("ambiguous", ("closing-quote",), ("боғ",))
    word = convert_detailed("'Tsiklogʻ", LATIN_1995, CYRILLIC, lexicon=False)[1]
    assert (word.result, word.reasons, word.alternatives) == (
        "Циклог'", ("closing-quote", "ts-split"), ("Циклоғ", "Тсиклог'")
    )
    word = convert_detailed("‘maʼnoʻ", LATIN_1995, CYRILLIC)[1]
    assert (word.source, word.result, word.alternatives) == ("maʼnoʻ", "маъно’", ("маънў",))
    word = convert_detailed("'Tsiklogʻ", LATIN_1995, LATIN_2026)[1]
    assert (word.result, word.alternatives) == ("Tsiklogʻ", ("Tsikloğ",))
    for text in [case[0] for case in CLOSING + CLOSING_UNCHANGED]:
        for source in (LATIN_1995, "auto"):
            words = convert_detailed(text, source, CYRILLIC)
            assert "".join(w.result for w in words) == convert(text, source, CYRILLIC)
            assert all(w.result not in w.alternatives for w in words)


# --- C: dates ---------------------------------------------------------------------------------

# (text, source, target, dates=True, dates=False).
DATES = [
    ("2017 йил 25 декабрдаги", CYRILLIC, LATIN_1995, "2017-yil 25-dekabrdagi", "2017 yil 25 dekabrdagi"),
    ("2017 йил 25 декабрдаги", "auto", LATIN_2026, "2017-yil 25-dekabrdagi", "2017 yil 25 dekabrdagi"),
    ("1991-yil 1-sentabr", LATIN_1995, CYRILLIC, "1991 йил 1 сентябрь", "1991-йил 1-сентябрь"),
    ("1991-yil 1-sentabr", "auto", CYRILLIC, "1991 йил 1 сентябрь", "1991-йил 1-сентябрь"),
    ("1991-yilning 1-sentabri", LATIN_2026, CYRILLIC, "1991 йилнинг 1 сентябри", "1991-йилнинг 1-сентябри"),
    ("1956\N{NO-BREAK SPACE}йил 22\N{NO-BREAK SPACE}сентябрь", CYRILLIC, LATIN_1995,
     "1956\N{NON-BREAKING HYPHEN}yil 22\N{NON-BREAKING HYPHEN}sentabr",
     "1956\N{NO-BREAK SPACE}yil 22\N{NO-BREAK SPACE}sentabr"),
    # A known limitation of the rule (README): a year that is no date's.
    ("2000 йил давомида", CYRILLIC, LATIN_1995, "2000-yil davomida", "2000 yil davomida"),
]

# (text, source, target): no date, or one that does not change script: the same either way.
NO_DATES = [
    ("Ilmiy jurnal, 12-son", "auto", LATIN_2026),
    ("2026 yil", LATIN_1995, LATIN_2026),
    ("Тошкент шаҳри", CYRILLIC, LATIN_1995),
    ("Oʻzbekiston Respublikasi", LATIN_1995, CYRILLIC),
    ("Davomida 2000 kishi", LATIN_1995, CYRILLIC),
]


@pytest.mark.parametrize("text, source, target, with_dates, without", DATES)
def test_dates(text, source, target, with_dates, without):
    assert convert(text, source, target) == with_dates
    assert convert(text, source, target, dates=True) == with_dates
    assert convert(text, source, target, dates=False) == without
    for dates in (True, False):
        words = convert_detailed(text, source, target, dates=dates)
        assert "".join(w.result for w in words) == convert(text, source, target, dates=dates)


@pytest.mark.parametrize("text, source, target", NO_DATES)
def test_no_date_no_difference(text, source, target):
    assert convert(text, source, target, dates=False) == convert(text, source, target)


def test_dates_in_to_latin_and_to_cyrillic():
    assert to_latin("2017 йил 25 декабрдаги", LATIN_1995) == "2017-yil 25-dekabrdagi"
    assert to_latin("2017 йил 25 декабрдаги", LATIN_1995, dates=False) == "2017 yil 25 dekabrdagi"
    assert to_latin("2017 йил 25 декабрдаги", dates=False) == "2017 yil 25 dekabrdagi"
    assert to_cyrillic("1991-yil 1-sentabr", dates=False) == "1991-йил 1-сентябрь"
    assert to_cyrillic("1991-yil 1-sentabr", lexicon=False, dates=False) == "1991-йил 1-сентябрь"


@pytest.mark.parametrize("value", [None, 0, 1, "False", [], "yes"])
def test_dates_takes_true_or_false(value):
    for call in (
        lambda: convert("1991-yil", target=CYRILLIC, dates=value),
        lambda: convert_detailed("1991-yil", target=CYRILLIC, dates=value),
        lambda: to_latin("1991 йил", dates=value),
        lambda: to_cyrillic("1991-yil", dates=value),
    ):
        with pytest.raises(TypeError, match="dates must be True or False"):
            call()
    with pytest.raises(TypeError):
        convert("", dates=value)  # checked before the text is looked at


# --- E: the golden file ------------------------------------------------------------------------

NEW_GOLDEN_TAGS = {
    "names-0.9.0": 5, "closing-quote-0.9.0": 3, "dates-0.9.0": 2,
    "closing-quote-0.9.0b": 5, "latin-1995-foreign-0.9.0b": 3,  # F and G
}

#: The fields that 0.9.0 adds.
NODATES_FIELDS = {"convert_nodates_to_cyrillic", "convert_nodates_to_latin_1995", "convert_nodates_to_latin_2026"}


def _golden(name: str) -> dict:
    import json

    return json.loads((REPO / "golden" / name).read_bytes().decode("utf-8"))


def test_the_new_golden_inputs():
    cases = _golden("inputs.json")["cases"]
    # The inputs of 0.9.0, c1301-c1318; 0.10.0 adds more after them (test_changes_0_10_0.py).
    new = [case for case in cases if 1300 < int(case["id"][1:]) < 1319]
    assert [case["id"] for case in new] == [f"c{n}" for n in range(1301, 1319)]
    assert {tag: sum(tag in case["tags"] for case in new) for tag in NEW_GOLDEN_TAGS} == NEW_GOLDEN_TAGS
    assert all(len(case["tags"]) == 2 for case in new)


#: G: the inputs of 0.8.0 with a letter that the 1995 alphabet has not, on which
#: convert_from_latin_1995_to_cyrillic or _to_latin_2026 differs: the word comes out as
#: the input has it (boğbon, 0.8.0 боğбон; to latin_2026 Ōzbekiston, 0.8.0 Özbekiston).
FOREIGN_IN_1995 = (
    "c0257", "c0258", "c0261", "c0262", "c0265", "c0266", "c0269", "c0270", "c0273", "c0274",
    "c0275", "c0279", "c0280", "c0283", "c0292", "c0299", "c0302", "c0313", "c0324", "c0328",
    "c0336", "c0453", "c0466", "c0580", "c0581", "c0636", "c0652", "c0653", "c0719", "c0722",
    "c0723", "c0726", "c0729", "c0733", "c0737", "c0739", "c0740", "c0742", "c0743", "c0871",
    "c1069", "c1070", "c1071", "c1072", "c1073", "c1074", "c1075", "c1076", "c1077", "c1078",
    "c1079", "c1080", "c1081", "c1082", "c1083", "c1084", "c1086", "c1087", "c1088", "c1089",
    "c1090", "c1091", "c1092", "c1103", "c1139", "c1173", "c1174", "c1180", "c1181", "c1182",
    "c1187", "c1196", "c1221", "c1250",
)

#: The inputs of 0.8.0 (c0001-c1300) on which 0.9.0 differs from it, each with why.
OLD_INPUTS_CHANGED = {
    # F: the quote that opens at 'Bu closes at the mark after bog; bog' tog' have no
    # quote before them on the line and keep gʻ.
    "c1283": "F: bog' tog'. 'Bu bog' -- the quote pairs with its closing mark",
    **dict.fromkeys(FOREIGN_IN_1995, "G: from latin_1995, a word with a letter 1995 has not is foreign"),
}


def test_golden_0_9_0_is_0_8_0_on_the_old_inputs():
    """The 37 fields of 0.8.0 on c0001-c1300: no change from A, B and C; F and G
    change the inputs of OLD_INPUTS_CHANGED, and no other, G only the fields read from
    latin_1995. The new inputs and the 3 new fields are where 0.9.0 differs otherwise."""
    old, new = _golden("golden-0.8.0.json"), _golden("golden-0.9.0.json")
    assert (old["rules_version"], new["rules_version"]) == (
        "uz-2026-alphabet+project-2026.12.5", "uz-2026-alphabet+project-2026.12.6"
    )
    changed = []
    for n in range(1, 1301):
        case_id = f"c{n:04d}"
        row = new["results"][case_id]
        fields = [field for field, value in old["results"][case_id].items() if row[field] != value]
        if fields:
            changed.append(case_id)
        if case_id in FOREIGN_IN_1995:
            assert set(fields) <= {"convert_from_latin_1995_to_cyrillic", "convert_from_latin_1995_to_latin_2026"}, case_id
    assert changed == sorted(OLD_INPUTS_CHANGED)
    fields = set(next(iter(new["results"].values())))
    assert fields - set(next(iter(old["results"].values()))) == NODATES_FIELDS


def test_the_quote_of_c1283():
    old, new = _golden("golden-0.8.0.json")["results"]["c1283"], _golden("golden-0.9.0.json")["results"]["c1283"]
    assert (old["to_cyrillic"], new["to_cyrillic"]) == ("боғ тоғ. 'Бу боғ", "боғ тоғ. 'Бу бог'")
    assert (old["to_latin_1995"], new["to_latin_1995"]) == ("bogʻ togʻ. 'Bu bogʻ", "bogʻ togʻ. 'Bu bog'")
    assert new["normalize_apostrophes_unicode"] == "bogʻ togʻ. 'Bu bog'"


#: The fields that read the words of a Latin text with the closing quote (F): what the
#: pairing changes on c1313 and c1315, where both words of a quote are read anew.
READ_THE_WORDS = {
    "convert_detailed_to_cyrillic", "convert_detailed_to_latin_1995", "convert_detailed_to_latin_2026",
    "convert_fold_to_cyrillic", "convert_fold_to_latin_1995", "convert_fold_to_latin_2026",
    "convert_from_latin_1995_to_cyrillic", "convert_from_latin_1995_to_latin_1995",
    "convert_from_latin_1995_to_latin_2026", "convert_from_latin_2026_to_cyrillic",
    "convert_from_latin_2026_to_latin_1995", "convert_from_latin_2026_to_latin_2026",
    "normalize_apostrophes_ascii", "normalize_apostrophes_unicode", "to_cyrillic", "to_latin_1995",
    "to_latin_2026", "validate_latin_1995", "validate_latin_2026",
}
#: c1311, 'Sogʻ boʻl' dedi: in latin_1995, gʻ and a closing ʻ after g are written alike.
WRITTEN_ALIKE_IN_1995 = {
    "convert_fold_to_latin_1995", "convert_from_latin_1995_to_latin_1995", "convert_from_latin_2026_to_latin_1995",
    "convert_from_latin_2026_to_latin_2026", "normalize_apostrophes_unicode", "to_latin_1995", "validate_latin_1995",
}


def test_the_new_inputs_differ_from_0_8_0_where_the_changes_say():
    """On c1301-c1310, 0.9.0 differs from 0.8.0 only in what is written in
    Cyrillic from Latin, and in the Cyrillic suggestion of validate for a
    name in latin_2026 (c1304: Polşa); the homographs (c1305) and the dates
    (c1309, c1310, C changes no default) not at all. On c1311-c1315 (F) it
    differs in the fields that read the words, on c1316-c1318 (G) only in
    what is read from latin_1995."""
    old, new = _golden("golden-0.8.0.json"), _golden("golden-0.9.0.json")
    changed = {}
    for n in range(1301, 1319):
        case_id = f"c{n:04d}"
        a, b = old["results"][case_id], new["results"][case_id]
        fields = sorted(field for field in a if a[field] != b[field])
        if fields:
            changed[case_id] = fields
    cyrillic = [
        "convert_detailed_to_cyrillic", "convert_fold_to_cyrillic", "convert_from_latin_1995_to_cyrillic",
        "convert_from_latin_2026_to_cyrillic", "to_cyrillic",
    ]
    assert changed == {
        "c1301": cyrillic, "c1302": cyrillic, "c1303": cyrillic, "c1304": sorted(cyrillic + ["validate_cyrillic"]),
        "c1306": cyrillic, "c1307": cyrillic, "c1308": cyrillic,
        # F: 'Sogʻ boʻl' dedi, 'Yaxshi boʻling' dedi, ‘Sogʻ boʻling’ dedi, in « », two lines.
        "c1311": sorted(READ_THE_WORDS - WRITTEN_ALIKE_IN_1995),
        "c1312": sorted(READ_THE_WORDS - {"normalize_apostrophes_ascii"}),
        "c1313": sorted(READ_THE_WORDS),
        "c1314": sorted(READ_THE_WORDS - {"normalize_apostrophes_ascii"}),
        "c1315": sorted(READ_THE_WORDS),
        # G: Iași, Botoșani okrugi, Köln va Toshkent.
        "c1316": ["convert_from_latin_1995_to_cyrillic", "convert_from_latin_1995_to_latin_2026"],
        "c1317": ["convert_from_latin_1995_to_cyrillic", "convert_from_latin_1995_to_latin_2026"],
        "c1318": ["convert_from_latin_1995_to_cyrillic"],
    }
    results = new["results"]
    assert results["c1311"]["to_cyrillic"] == "'Соғ бўл' деди"
    assert results["c1315"]["to_latin_2026"] == "'Soğ böling' dedi.\n'Boğ' dedi"
    assert results["c1317"]["convert_from_latin_1995_to_cyrillic"] == "Botoșani округи"
    assert results["c1317"]["to_cyrillic"] == "Ботошани округи"  # auto: as before


def test_the_new_golden_fields():
    results = _golden("golden-0.9.0.json")["results"]
    assert results["c1309"]["convert_nodates_to_latin_1995"] == "2017 yil 25 dekabrdagi"
    assert results["c1309"]["to_latin_1995"] == "2017-yil 25-dekabrdagi"
    assert results["c1310"]["convert_nodates_to_cyrillic"] == "1991-йил 1-сентябрь"
    assert results["c1310"]["to_cyrillic"] == "1991 йил 1 сентябрь"
    assert results["c1306"]["to_cyrillic"] == "'бог' деди"
    assert results["c1301"]["to_cyrillic"] == "Польшада, Вьетнамга, Франциянинг, Сен-Пьер ва Микелонда, ШВЕЙЦАРИЯ"
    # dates=False changes only inputs with a date that changes script.
    for case_id, row in results.items():
        for target in ("cyrillic", "latin_1995", "latin_2026"):
            same = "to_cyrillic" if target == CYRILLIC else f"to_{target}"
            if row[f"convert_nodates_to_{target}"] != row[same]:
                assert any(ch.isdigit() for ch in row[same]), case_id


# --- F: a quote pairs with its closing mark on its line ---------------------------------------

# (text, Cyrillic, latin_2026), from latin_1995: the quote that opens before the first
# word closes at the mark that pairs with it, and the words inside keep oʻ and gʻ.
PAIRED = [
    ("'Sogʻ boʻling' dedi", "'Соғ бўлинг' деди", "'Soğ böling' dedi"),
    ("'Sogʻ boʻl' dedi", "'Соғ бўл' деди", "'Soğ böl' dedi"),
    ("‘Sogʻ boʻling’ dedi", "‘Соғ бўлинг’ деди", "‘Soğ böling’ dedi"),
    ("'Yaxshi boʻling' dedi", "'Яхши бўлинг' деди", "'Yaxşi böling' dedi"),
    ("'Bor, keling' - dedi", "'Бор, келинг' - деди", "'Bor, keling' - dedi"),
    ("'Toʻgʻ boʻl' dedi", "'Тўғ бўл' деди", "'Töğ böl' dedi"),
    ("«'Sogʻ boʻling' dedi»", "«'Соғ бўлинг' деди»", "«'Soğ böling' dedi»"),
    ("'Sogʻ boʻling', dedi u, 'yaxshi boʻling'.", "'Соғ бўлинг', деди у, 'яхши бўлинг'.",
     "'Soğ böling', dedi u, 'yaxşi böling'."),
    ("'Sogʻ boʻling' dedi.\n'Bogʻ' dedi", "'Соғ бўлинг' деди.\n'Боғ' деди", "'Soğ böling' dedi.\n'Boğ' dedi"),
]

# (text, Cyrillic), from latin_1995: as before the pairing.
PAIRED_UNCHANGED = [
    ("'Keling' dedi", "'Келинг' деди"),
    ("'bogʻ dedi", "'бог' деди"),
    ("‘maʼnoʻ", "‘маъно’"),
    ("U 'bogʻ' dedi, keyin 'tog' dedi.", "У 'боғ' деди, кейин 'тог' деди."),
    ("'Sogʻ' dedi, keyin bog'.", "'Соғ' деди, кейин боғ."),
    ("'bogʻ dedi, jamʼ bor", "'бог' деди, жамъ бор"),
    ('("Sog\' bo\'ling")', '("Соғ бўлинг")'),
    # A closing ʻ of several words pairs only with the same opening ʻ: here none does,
    # so the mark at the end of the first word closes the quote (README, Known
    # limitations).
    ("'Sogʻ boʻlingʻ dedi", "'Сог' бўлинғ деди"),
]

# (text, Cyrillic), from latin_1995: B (0.9.0) as it was. A closing ʻ or ʼ is written by
# the mark that opens the quote; one that closes several words pairs only with the same
# ʻ or ʼ (QUOTE_PAIRS), so it stays as it is.
PAIRED_CLOSING_MARKS = [
    ("ʻYaxshi boʻlingʻ dedi", "ʻЯхши бўлингʻ деди"),
    ("ʼYaxshi boʻlingʼ dedi", "ʼЯхши бўлингʼ деди"),
    ("'Yaxshi boʻlingʻ dedi", "'Яхши бўлинғ деди"),  # ʻ does not pair with '
    ("'bogʻ dedi", "'бог' деди"),  # one word: by the opening mark
    ("‘Sogʻ boʻling’ va ‘bogʻ dedi", "‘Соғ бўлинг’ ва ‘бог’ деди"),
]


@pytest.mark.parametrize("text, cyrillic, latin_2026", PAIRED)
def test_a_quote_pairs_with_its_closing_mark(text, cyrillic, latin_2026):
    assert convert(text, LATIN_1995, CYRILLIC) == cyrillic
    assert convert(text, LATIN_1995, LATIN_2026) == latin_2026
    assert convert(text, LATIN_1995, CYRILLIC, lexicon=False) == cyrillic
    assert to_cyrillic(text) == cyrillic
    assert to_latin(text) == latin_2026
    assert convert(text, LATIN_1995, LATIN_1995) == text


@pytest.mark.parametrize("text, cyrillic", PAIRED_UNCHANGED + PAIRED_CLOSING_MARKS)
def test_what_the_pairing_leaves_as_it_was(text, cyrillic):
    assert convert(text, LATIN_1995, CYRILLIC) == cyrillic


def test_the_pairs():
    assert set(QUOTE_PAIRS) == QUOTE_MARKS
    assert QUOTE_PAIRS == {"'": "'’", "‘": "’'", "’": "’", "`": "`'", "ʻ": "ʻ", "ʼ": "ʼ"}


def test_the_closing_quote_helper_pairs_on_a_line():
    text = "'Sogʻ boʻl' dedi"
    assert not _closing_quote(text, 1, 5)  # Sogʻ: the ' after l closes
    assert _closing_quote("'Yaxshi boʻling' dedi", 8, 16)
    assert _closing_quote("«'Sogʻ boʻling' dedi»", 7, 15)  # after Pi
    assert not _closing_quote("x'Sogʻ boʻling' dedi", 7, 15)  # a letter before the mark
    # A line ends at \n, and the edges of the text are its edges.
    assert _closing_quote("'Sogʻ\nboʻling' dedi", 1, 5)
    assert not _closing_quote("'Sogʻ\nboʻling' dedi", 6, 14)
    assert _closing_quote("x 'Yaxshi boʻling' dedi", 10, 18, 2)
    assert not _closing_quote("x 'Yaxshi boʻling' dedi", 10, 18, 3)
    assert [m.group() for m in _words("'Sog' bo'l\n'bog' dedi", closing=True)] == ["Sog", "bo'l", "bog", "dedi"]


def test_the_functions_that_read_the_words_pair_the_quote():
    """validate, normalize_apostrophes, migration_report and convert_detailed read the
    words with the closing quote (_words(..., closing=True)): they pair it too."""
    assert validate("'Yaxshi bo'ling' dedi", LATIN_1995) == [(8, 15, "mark-form", "boʻling")]
    assert validate("'Sog' bo'l' dedi", LATIN_1995) == [(1, 5, "mark-form", "Sogʻ"), (6, 10, "mark-form", "boʻl")]
    assert normalize_apostrophes("'Yaxshi bo'ling' dedi") == "'Yaxshi boʻling' dedi"
    assert normalize_apostrophes("'Sog' bo'l' dedi") == "'Sogʻ boʻl' dedi"
    assert migration_report("'Yaxshi boʻling' dedi")["result"] == "'Yaxşi böling' dedi"
    words = convert_detailed("'Yaxshi boʻling' dedi", LATIN_1995, CYRILLIC)
    assert [(w.source, w.result, w.reasons, w.alternatives) for w in words if w.reasons] == [
        ("boʻling'", "бўлинг'", ("closing-quote",), ("бўлинғ",))
    ]
    assert not any(w.reasons for w in convert_detailed("'Sogʻ boʻl' dedi", LATIN_1995, CYRILLIC))
    # The same ʻ around a word is a quote as 0.6.1 reads it, and its record as 0.8.0 has it.
    word = convert_detailed("ʻbogʻ, dedi", LATIN_1995, CYRILLIC)[1]
    assert (word.source, word.result, word.reasons, word.alternatives) == ("bogʻ", "богʻ", ("closing-quote",), ("боғ",))
    for text in [row[0] for row in PAIRED + PAIRED_UNCHANGED + PAIRED_CLOSING_MARKS]:
        for source in (LATIN_1995, "auto"):
            for target in (CYRILLIC, LATIN_2026):
                words = convert_detailed(text, source, target)
                assert "".join(w.result for w in words) == convert(text, source, target)
                assert all(w.result not in w.alternatives for w in words)


def test_the_pairing_from_latin_2026_and_auto():
    assert convert("'Yaxşi boʻling' dedi", LATIN_2026, CYRILLIC) == "'Яхши бўлинг' деди"
    assert to_cyrillic("'Sogʻ boʻl' dedi") == "'Соғ бўл' деди"
    assert convert("'Sogʻ boʻl' dedi", CYRILLIC, LATIN_1995) == "'Sogʻ boʻl' dedi"  # Latin in Cyrillic text


@pytest.mark.parametrize("make, size", [
    (lambda n: "'bo'g'a " * n + "'bog'", 20_000),
    (lambda n: "'bo" + "gʻ " * n + "bog'", 50_000),
    (lambda n: "'Sogʻ boʻl' dedi\n" * n + "'bog'", 10_000),
])
def test_the_pairing_takes_linear_time(make, size):
    """One line of 20,000 quotes that open, each with marks after it; one quote that
    opens and 50,000 marks; 10,000 lines: each mark is looked at a fixed number of
    times."""

    def pair(text):
        assert _closing_quote(text, len(text) - 4, len(text))

    linear(make, pair, size)


# --- G: from latin_1995, a word with a letter the 1995 alphabet has not is foreign --------------

# (text, Cyrillic, latin_2026), from latin_1995.
FOREIGN_TO_1995 = [
    ("Iași", "Iași", "Iași"),
    ("Botoșani okrugi", "Botoșani округи", "Botoșani okrugi"),
    ("Şiret", "Şiret", "Şiret"),
    ("Toşkent", "Toşkent", "Toşkent"),
    ("Tōkyō", "Tōkyō", "Tōkyō"),
    ("Köln va Toshkent", "Köln ва Тошкент", "Köln va Toşkent"),
    ("Köln-Toshkent, Buxoro", "Köln-Тошкент, Бухоро", "Köln-Toşkent, Buxoro"),
    ("Toşkentda va oʻzbek", "Toşkentda ва ўзбек", "Toşkentda va özbek"),
    ("Călărași va Iași", "Călărași ва Iași", "Călărași va Iași"),  # ă: foreign since 0.5.0
]


@pytest.mark.parametrize("text, cyrillic, latin_2026", FOREIGN_TO_1995)
def test_a_word_with_a_letter_1995_has_not_is_foreign(text, cyrillic, latin_2026):
    assert convert(text, LATIN_1995, CYRILLIC) == cyrillic
    assert convert(text, LATIN_1995, CYRILLIC, lexicon=False) == cyrillic
    assert convert(text, LATIN_1995, LATIN_2026) == latin_2026
    assert convert(text, "uz-Latn-1995", CYRILLIC) == cyrillic  # the tag for latin_1995
    words = convert_detailed(text, LATIN_1995, CYRILLIC)
    assert "".join(w.result for w in words) == cyrillic
    for w in words:
        if any(ch in NOT_LATIN_1995_LETTERS for ch in w.source):
            assert (w.result, w.alternatives) == (w.source, ())


def test_the_letters_1995_has_not():
    import akademtranslit

    assert NOT_LATIN_1995_LETTERS == frozenset("öğşçÖĞŞÇ" "\u014d\u01d2\u0219\u014c\u01d1\u0218")
    assert NOT_LATIN_1995_LETTERS == akademtranslit._REFORM_LETTERS
    assert NOT_LATIN_1995_LETTERS < UZBEK_LATIN_LETTERS
    assert {ch for ch in NOT_LATIN_1995_LETTERS if ch in LATIN_2026_ALPHABET} == (
        set(LATIN_2026_ALPHABET) - set(LATIN_1995_ALPHABET)
    )
    assert foreign_in_latin_1995("Toşkent") and foreign_in_latin_1995("IAȘI")
    assert not foreign_in_latin_1995("Toshkent") and not foreign_in_latin_1995("Călăraşi"[:6])
    assert not foreign_word("Iași") and foreign_word("Călărași")  # foreign_word is as it was


def test_auto_and_latin_2026_read_such_a_word_as_before():
    assert to_cyrillic("Iași") == convert("Iași", "auto", CYRILLIC) == "Иаши"
    assert to_cyrillic("Toşkent") == "Тошкент"
    assert to_latin("Toşkent", LATIN_1995) == "Toshkent"
    assert convert("Iași", LATIN_2026, CYRILLIC) == "Иаши"
    assert convert("Köln va Toshkent", LATIN_2026, CYRILLIC) == "Кўлн ва Тосҳкент"
    # A known limitation of auto (README): one such word makes the text latin_2026.
    assert to_cyrillic("Brașov va Toshkent") == "Брашов ва Тосҳкент"


def test_validate_and_the_classes_as_before():
    assert validate("Toşkent", LATIN_1995) == [(0, 7, "latin-2026-word", "Toshkent")]
    assert validate("Köln", LATIN_1995) == [(0, 4, "latin-2026-word", "Koʻln")]
    assert validate("Toşkent", LATIN_2026) == []
    assert word_class("Iași") == word_class("Toşkent") == LATIN_2026_WORD
    assert detect_script("Iași") == LATIN_2026
    # migration_report converts from latin_1995: its result keeps the word, and
    # validate's findings in it are as before.
    report = migration_report("Iași va Toshkent")
    assert report["result"] == "Iași va Toşkent"
    assert report["check"] == [(0, 4, "letter-form", "Iashi")]


def test_a_decomposed_letter_1995_has_not():
    # NFC first, as always: O and U+0308 are Ö.
    assert convert("O\u0308zbekiston", LATIN_1995, CYRILLIC) == "Özbekiston"
    assert convert("Ias\u0326i", LATIN_1995, LATIN_2026) == "Iași"
