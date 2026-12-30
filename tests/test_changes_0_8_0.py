"""Changes in 0.8.0.

B. A quote that closes a word after ``o`` or ``g``. In Latin text, one of
   the six marks ``' ‘ ’ ʻ ʼ``` after ``o``, ``O``, ``g`` or ``G`` at the end
   of a word closes a quote, and is not the mark of ``oʻ`` or ``gʻ``, when
   the end of the text, a space or punctuation (not another mark) follows
   it and the word begins with a quote mark after the start of the text, a
   space or an opening bracket: ``'ma'no'`` -> ``'маъно'``. Otherwise the
   mark is ``oʻ`` or ``gʻ``, as before. ``convert`` (every direction from
   Latin), ``normalize_apostrophes``, ``validate``, ``migration_report`` and
   ``apply_spelling`` read it; the closing mark comes out as it went in.

C. Official foreign names (``evaluation/places-2026-12/proper-names.tsv``):
   the four names whose official Cyrillic writes ``тс`` or ``с`` where the
   rules write ``ц``. A name is found whole, as the table writes it or in
   capitals, its last word with Uzbek suffixes or none, before the stems and
   the rules, when the text is converted to Cyrillic with the table
   (``lexicon=True``): ``Botsvana`` -> ``Ботсвана``. ``prinsipi`` and
   ``Prinsipi`` alone are as before.

D. ``fold``: ``convert``, ``to_latin`` and ``to_cyrillic`` take
   ``fold=False``; ``True`` runs ``fold_homoglyphs`` on the text outside the
   protected spans, after NFC, before it is read: ``IgЕ`` (a Cyrillic ``Е``)
   -> ``IgE`` in ``latin_1995``, ``IgYe`` without it, as 0.7.0 gives. The
   command line has ``convert --fold`` (test_cli.py).

E. Russian passages: ``russian_spans(text)``, the sentences and the quotes
   in a sentence that look Russian (3 Cyrillic words or more, none of
   ``ў қ ғ ҳ``, and ``щ`` or ``ы`` or two different Russian function
   words); ``convert(..., skip_russian=True)`` and ``to_latin`` keep them
   as they are, as protected spans, when the source is Cyrillic or
   ``auto``. Python only (the port: 0.9.0). No golden input but those
   tagged ``russian-0.8.0`` has one.

F. ``convert_detailed``: ``convert`` a piece at a time, a ``Word`` (a named
   tuple: start, end, source, result, confidence, reasons, alternatives) for
   each word, protected span and text between them; the results join to
   ``convert`` on every golden input, in every direction, with the options.
   ``REASONS``: an example of each. Python only (the port: 0.9.0).

``js/test/changes-0.8.0.test.js`` has the same tables for the JavaScript
port, but for E and F.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from akademtranslit import (
    CYRILLIC,
    LATIN_1995,
    LATIN_2026,
    WordList,
    apply_spelling,
    convert,
    migration_report,
    normalize,
    normalize_apostrophes,
    script_spans,
    sort_key,
    to_ascii,
    to_cyrillic,
    to_latin,
    validate,
)
from akademtranslit import REASONS, SCRIPTS, Word, convert_detailed, russian_spans
from akademtranslit.lexicon import Lexicon, builtin
from akademtranslit.lexicon_data import PROPER_NAMES
from akademtranslit.rules import QUOTE_MARKS, _closing_quote, _words
from akademtranslit.tables import APOSTROPHE_VARIANTS

REPO = Path(__file__).resolve().parent.parent
PLACES = REPO / "evaluation" / "places-2026-12"

# --- B: the closing quote ------------------------------------------------------------------

# (text, source, target, 0.8.0, 0.7.0).
CLOSING = [
    ("'ma'no'", LATIN_1995, CYRILLIC, "'маъно'", "'маънў"),
    ("‘ma’no’", LATIN_1995, CYRILLIC, "‘маъно’", "‘маънў"),
    ("'bog'", LATIN_1995, CYRILLIC, "'бог'", "'боғ"),
    ("'bog'", LATIN_1995, LATIN_2026, "'bog'", "'boğ"),
    ("'bog'", LATIN_1995, LATIN_1995, "'bog'", "'bogʻ"),
    ("'bog'", LATIN_2026, LATIN_1995, "'bog'", "'bogʻ"),
    ("'bog'", LATIN_2026, CYRILLIC, "'бог'", "'боғ"),
    ("'bog'", "auto", CYRILLIC, "'бог'", "'боғ"),
    ("U 'tog' dedi.", "auto", LATIN_2026, "U 'tog' dedi.", "U 'toğ dedi."),
    ("('bog')", LATIN_1995, CYRILLIC, "('бог')", "('боғ)"),
    ("['bog'] {'bog'}", LATIN_1995, CYRILLIC, "['бог'] {'бог'}", "['боғ] {'боғ}"),
    ("'BOG', 'Tog'!", LATIN_1995, CYRILLIC, "'БОГ', 'Тог'!", "'БОҒ, 'Тоғ!"),
    ("'o'", LATIN_1995, CYRILLIC, "'о'", "'ў"),
    ("ʼbogʻ", LATIN_1995, CYRILLIC, "ʼбогʻ", "ʼбоғ"),
    ("`bog`", LATIN_1995, CYRILLIC, "`бог`", "`боғ"),
    ("'Toshkentga bordik' dedi va 'bog'?", LATIN_1995, CYRILLIC,
     "'Тошкентга бордик' деди ва 'бог'?", "'Тошкентга бордик' деди ва 'боғ?"),
]

# (text, source, target, output): as 0.7.0 gives them.
UNCHANGED = [
    ("'bog''", LATIN_1995, CYRILLIC, "'боғ'"),  # two marks: the first is ʻ
    ("Bu 'yo'q' degani", LATIN_1995, CYRILLIC, "Бу 'йўқ' дегани"),
    ("(to'g'ri')", LATIN_1995, CYRILLIC, "(тўғри')"),
    ("bog'", LATIN_1995, CYRILLIC, "боғ"),  # no quote before the word
    ("tog'.", LATIN_1995, CYRILLIC, "тоғ."),
    ("'bog'5", LATIN_1995, CYRILLIC, "'боғ5"),  # a digit after the mark
    ("'bog'x", LATIN_1995, CYRILLIC, "'боғх"),  # a letter: the mark joins it
    ("\"'bog'\"", LATIN_1995, CYRILLIC, "\"'боғ\""),  # " before the quote mark
    ("x 'bog´", LATIN_1995, CYRILLIC, "х 'боғ"),  # ´ does not close
    ("x 'bogʹ", LATIN_1995, CYRILLIC, "х 'боғ"),  # nor does ʹ
    ("ʻbogʻ", LATIN_1995, CYRILLIC, "ʻбогʻ"),  # the same mark around the word: 0.6.1
    ("'Тоғ'", "auto", LATIN_1995, "'Togʻ'"),  # Cyrillic: no o or g of Latin
]


@pytest.mark.parametrize("text, source, target, new, old", CLOSING)
def test_a_quote_that_closes_a_word_after_o_or_g(text, source, target, new, old):
    assert convert(text, source, target) == new
    assert new != old


@pytest.mark.parametrize("text, source, target, expected", UNCHANGED)
def test_the_mark_of_o_and_g_where_no_quote_closes(text, source, target, expected):
    assert convert(text, source, target) == expected


def test_the_six_marks_and_what_may_follow():
    assert QUOTE_MARKS == frozenset("'‘’ʻʼ`")
    assert QUOTE_MARKS < frozenset(APOSTROPHE_VARIANTS)
    for mark in QUOTE_MARKS:
        # Each mark closes a quote that ' opens, and opens one that ' closes.
        for after in ("", " ", ",", ".", "!", "?", ")", "»", ":", "\n", "\u00a0"):
            text = "'bog" + mark + after
            # 0.9.0: in Cyrillic a closing ʻ or ʼ after ' is ' (test_changes_0_9_0.py).
            closing = "'" if mark in "ʻʼ" else mark
            assert convert(text, LATIN_1995, CYRILLIC) == "'бог" + closing + after, repr(text)
            text = mark + "bog'" + after
            assert convert(text, LATIN_1995, CYRILLIC) == mark + "бог'" + after, repr(text)
        for after in APOSTROPHE_VARIANTS + ("5", "+", "x"):
            text = "'bog" + mark + after
            assert "бог" + mark not in convert(text, LATIN_1995, CYRILLIC), repr(text)


def test_the_closing_quote_helper():
    assert _closing_quote("'ma'no'", 1, 7)
    assert not _closing_quote("'ma'no'", 1, 7, 1)  # the opening mark outside the text
    assert _closing_quote("x 'bog' y", 3, 7)
    assert _closing_quote("x('bog' y", 3, 7)
    assert not _closing_quote("x'bog' y", 2, 6)  # a letter before the opening mark
    assert not _closing_quote("'bog'y", 1, 5)  # a letter after the mark
    assert _closing_quote("'bog'y", 1, 5, 0, 5)  # the text ends at the mark
    # 0.9.0: the quote pairs with its closing mark on its line; of the marks after o or
    # g that pair with it, the last closes it (0.8.0: ["ma'no", "va", "bog'"]).
    assert [m.group() for m in _words("'ma'no' va bog'", closing=True)] == ["ma'no'", "va", "bog"]
    assert [m.group() for m in _words("'ma'no' va bog'")] == ["ma'no'", "va", "bog'"]


def test_normalize_apostrophes_keeps_a_closing_quote():
    assert normalize_apostrophes("‘ma’no’") == "‘maʼno’"
    assert normalize_apostrophes("'ma'no'", "ascii") == "'ma'no'"
    assert normalize_apostrophes("'bog' va bog'") == "'bogʻ va bog'"  # 0.9.0 (0.8.0: "'bog' va bogʻ")
    assert normalize_apostrophes("'bog''") == "'bogʻ'"
    assert normalize_apostrophes("(to'g'ri')") == "(toʻgʻri')"


def test_validate_reads_the_word_without_its_closing_quote():
    assert validate("'ma'no'", LATIN_1995) == [(1, 6, "mark-form", "maʼno")]
    assert validate("'bog'", LATIN_1995) == []
    assert validate("bog'", LATIN_1995) == [(0, 4, "mark-form", "bogʻ")]
    assert validate("'bog'", LATIN_2026) == []
    # In Cyrillic text the rule is not read: a Latin word with gʻ, as 0.7.0 finds it.
    assert validate("Тоғ 'bog'", CYRILLIC) == [(5, 9, "latin-1995-word", "боғ")]


def test_from_cyrillic_the_rule_is_not_read():
    """The rule is for Latin text: convert from cyrillic reads the mark as
    0.7.0 does, whatever the letters; auto and the Latin sources read it."""
    assert convert("'bog'", CYRILLIC, LATIN_1995) == "'bogʻ"
    assert convert("'bog'", CYRILLIC, CYRILLIC) == "'bogʻ"
    assert convert("'bog'", "auto", LATIN_1995) == "'bog'"
    assert [w.reasons for w in convert_detailed("'bog'", CYRILLIC, LATIN_1995)] == [(), ()]


def test_migration_report_and_apply_spelling():
    report = migration_report("'bog' va bog'")
    assert report["result"] == "'boğ va bog'"  # 0.9.0: the last mark closes (0.8.0: "'bog' va boğ")
    assert (report["words"], report["changed"]) == (3, 1)
    words = WordList(["aʼzo"])
    assert apply_spelling("'azo'", words, tutuq_min_length=3)[0] == "'aʼzo'"
    assert apply_spelling("azo'", words, tutuq_min_length=3)[0] == "azo'"


def test_to_latin_to_cyrillic_and_to_ascii_go_through_convert():
    assert to_cyrillic("'bog'") == "'бог'"
    assert to_latin("'bog'") == "'bog'"
    assert to_ascii("'tog' bog'") == "tog bog"  # the marks go, as before


def test_the_other_functions_keep_the_words_of_0_7_0():
    """sort_key, script_spans, homoglyph_spans, fold_homoglyphs and normalize
    are not among the functions the rule is for: they read the word as 0.7.0
    does."""
    assert script_spans("'bog'") == [("'", None), ("bog'", "latin_1995")]
    assert normalize("'bog'") == normalize("'bogʻ")
    assert sort_key("'bog'", LATIN_1995)[0] == sort_key("'bogʻ", LATIN_1995)[0]


# --- C: the official names ------------------------------------------------------------------

# (text, source, 0.8.0, 0.7.0), to Cyrillic with the table.
NAMES = [
    ("Botsvana", LATIN_1995, "Ботсвана", "Боцвана"),
    ("Montserrat", LATIN_1995, "Монтсеррат", "Монцеррат"),
    ("Sent-Kits va Nevis", LATIN_1995, "Сент-Китс ва Невис", "Сент-Киц ва Невис"),
    ("San-Tome va Prinsipi", LATIN_1995, "Сан-Томе ва Принсипи", "Сан-Томе ва Принципи"),
    ("BOTSVANA", LATIN_1995, "БОТСВАНА", "БОЦВАНА"),
    ("SAN-TOME VA PRINSIPI", LATIN_1995, "САН-ТОМЕ ВА ПРИНСИПИ", "САН-ТОМЕ ВА ПРИНЦИПИ"),
    ("Botsvanada", LATIN_1995, "Ботсванада", "Боцванада"),
    ("San-Tome va Prinsipining", LATIN_1995, "Сан-Томе ва Принсипининг", "Сан-Томе ва Принципининг"),
    ("BOTSVANADA, BOTSVANAda", LATIN_1995, "БОТСВАНАДА, БОТСВАНАда", "БОЦВАНАДА, БОЦВАНАда"),
    ("Montserratdagi", "auto", "Монтсерратдаги", "Монцерратдаги"),
    ("Botsvanaçi va Montserratni", LATIN_2026, "Ботсваначи ва Монтсерратни", "Боцваначи ва Монцерратни"),
    ("Sent-Kits va Nevisga Botsvanadan", LATIN_1995, "Сент-Китс ва Невисга Ботсванадан",
     "Сент-Киц ва Невисга Боцванадан"),
]

# (text, source, output): as 0.7.0 gives them, but Kits, a name since 0.15.0.
NOT_NAMES = [
    ("prinsipi", LATIN_1995, "принципи"),
    ("Prinsipi", LATIN_1995, "Принципи"),  # alone, not the name
    ("botsvana", LATIN_1995, "боцвана"),  # neither as the table writes it nor in capitals
    ("San-Tome Va Prinsipi", LATIN_1995, "Сан-Томе Ва Принципи"),
    ("San-Tome  va Prinsipi", LATIN_1995, "Сан-Томе  ва Принципи"),  # two spaces
    ("Sent Kits va Nevis", LATIN_1995, "Сент Китс ва Невис"),  # a space for the hyphen; Kits (0.15.0)
    ("Botsvanax", LATIN_1995, "Боцванах"),  # not a suffix
    ("BotsvanaDA", LATIN_1995, "BotsvanaDA"),  # irregular case: a token, protected
    ("Botsvana Тошкент шаҳри", "auto", "Botsvana Тошкент шаҳри"),  # a Latin word in Cyrillic text
]


#: The names of proper-names.tsv at 0.8.0; 0.9.0 has 20 more.
NAMES_0_8_0 = ("Botsvana", "Montserrat", "San-Tome va Prinsipi", "Sent-Kits va Nevis")


def _without_names() -> Lexicon:
    """The table of 0.7.0: the stems and prefixes of lexicon=True, no names."""
    from akademtranslit.lexicon_data import ENTRIES, PREFIXES, SOURCE

    return Lexicon(ENTRIES, SOURCE, PREFIXES)


@pytest.mark.parametrize("text, source, new, old", NAMES)
def test_the_official_names(text, source, new, old):
    assert convert(text, source, CYRILLIC) == new
    assert convert(text, source, CYRILLIC, lexicon=_without_names()) == old


@pytest.mark.parametrize("text, source, expected", NOT_NAMES)
def test_what_is_not_one_of_the_names(text, source, expected):
    assert convert(text, source, CYRILLIC) == expected


def test_the_names_are_for_cyrillic_only():
    assert to_cyrillic("Botsvana") == "Ботсвана"
    assert to_cyrillic("Botsvana", lexicon=False) == "Боцвана"
    assert convert("Ботсвана", CYRILLIC, LATIN_1995) == "Botsvana"
    assert convert("Botsvana", LATIN_1995, LATIN_2026) == "Botsvana"


def test_the_table_of_names():
    rows = [
        tuple(line.split("\t")[:2])
        for line in (PLACES / "proper-names.tsv").read_text(encoding="utf-8").splitlines()[2:]
    ]
    # 0.9.0: 24 names, the four of 0.8.0 among them (test_changes_0_9_0.py); 0.14.0: 25;
    # 0.15.0: KNOWN_NAMES after them (test_changes_0_15_0.py).
    assert PROPER_NAMES == tuple(rows) == builtin().names[:25] and len(rows) == 25
    assert set(NAMES_0_8_0) <= {latin for latin, _ in rows}
    table = Lexicon("", "test", (), [("Botsvana", "Ботсвана")])
    assert table.names == (("Botsvana", "Ботсвана"),) and len(table) == 0
    assert convert("Botsvanada", LATIN_1995, CYRILLIC, lexicon=table) == "Ботсванада"
    assert Lexicon("").names == ()
    with pytest.raises(TypeError):
        Lexicon("", "", (), "Botsvana")
    with pytest.raises(TypeError):
        Lexicon("", "", (), [("Botsvana",)])
    with pytest.raises(TypeError):
        Lexicon("", "", (), [("Botsvana", 1)])
    with pytest.raises(ValueError):
        Lexicon("", "", (), [("Sent-Kits va Nevis", "Сент Китс ва Невис")])
    with pytest.raises(ValueError):
        Lexicon("", "", (), [("Sent-Kits  va", "Сент-Китс  ва")])
    with pytest.raises(ValueError):
        Lexicon("", "", (), [("Botsvana2", "Ботсвана2")])


def test_build_lexicon_step_9(tmp_path):
    """tools/build_lexicon.py reads the names (step 9) and refuses a row the
    rules already write, or one that is not words joined by a space or a
    hyphen."""
    import importlib.util

    import akademtranslit

    generator = REPO / "tools" / "build_lexicon.py"
    if not generator.is_file():
        pytest.skip("tools/ is not here")
    spec = importlib.util.spec_from_file_location("build_lexicon", generator)
    bl = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bl)
    bl.lib = akademtranslit
    # The table of steps 1-8, as main() passes it: no names, and no loanwords of step 10 (0.14.0).
    from akademtranslit.lexicon_data import ENTRIES, PREFIXES, SOURCE

    loanwords = {entry[0] for entry in bl.read_loanwords()}
    lines = [line for line in ENTRIES.splitlines(True) if line.split()[0].rstrip("+") not in loanwords]
    table = Lexicon("".join(lines), SOURCE, PREFIXES)
    assert tuple(bl.read_names(table=table)) == PROPER_NAMES
    with pytest.raises(ValueError):
        bl.read_names()  # the rules alone write Принсипи: only the stem prinsip writes ц
    head = "# names\nlatin_1995\tcyrillic\tsource\n"
    for row in ("Toshkent\tТошкент\tx\n", "Botsvana 2\tБотсвана 2\tx\n", "Shimol\tШимол\tx\n"):
        path = tmp_path / "names.tsv"
        path.write_text(head + row, encoding="utf-8")
        with pytest.raises(ValueError):
            bl.read_names(path, table)


# --- D: fold -------------------------------------------------------------------------------

CYR_E, CYR_O, LAT_E = chr(0x0415), chr(0x043E), "e"

# (text, source, target, fold=True, fold=False).
FOLD = [
    ("Ig" + CYR_E, "auto", LATIN_1995, "IgE", "IgYe"),
    ("Ig" + CYR_E, "auto", LATIN_2026, "IgE", "IgYe"),
    ("Ig" + CYR_E, "auto", CYRILLIC, "ИгЭ", "Ig" + CYR_E),  # Ig|E: two letter units
    ("Тошк" + LAT_E + "нт", "auto", LATIN_1995, "Toshkent", "Toshkent"),
    ("Тошк" + LAT_E + "нт", CYRILLIC, LATIN_2026, "Toşkent", "Toşkent"),
    ("Toshk" + chr(0x0435) + "nt", LATIN_1995, CYRILLIC, "Тошкент", "Тошкент"),
    ("T" + CYR_O + "shkent", "auto", CYRILLIC, "Тошкент", "T" + CYR_O + "shkent"),  # read as Cyrillic: kept
    ("Тошкент " + "IgE", "auto", LATIN_1995, "Toshkent IgE", "Toshkent IgE"),
    ("Ta" + chr(0x0219) + "kent", LATIN_2026, LATIN_1995, "Tashkent", "Tashkent"),
]


@pytest.mark.parametrize("text, source, target, folded, plain", FOLD)
def test_fold(text, source, target, folded, plain):
    assert convert(text, source, target, fold=True) == folded
    assert convert(text, source, target) == convert(text, source, target, fold=False) == plain


def test_fold_leaves_the_protected_spans():
    url = "https://t" + CYR_O + "shkent.uz/Ig" + CYR_E
    text = "Ig" + CYR_E + " " + url + " " + "{Ig" + CYR_E + "}"
    assert convert(text, target=LATIN_1995, fold=True) == "IgE " + url + " {Ig" + CYR_E + "}"
    assert convert(text, target=LATIN_1995, fold=True, protect=False).startswith("IgE https://toshkent.uz/IgE")


def test_fold_in_to_latin_and_to_cyrillic():
    assert to_latin("Ig" + CYR_E, "latin_1995", fold=True) == "IgE"
    assert to_latin("Ig" + CYR_E, "latin_1995") == "IgYe"
    assert to_cyrillic("T" + CYR_O + "shkent", fold=True) == "Тошкент"
    assert to_cyrillic("T" + CYR_O + "shkent", fold=True, lexicon=False) == "Тошкент"
    for bad in (None, 1, "yes"):
        with pytest.raises(TypeError):
            convert("a", fold=bad)
        with pytest.raises(TypeError):
            to_latin("a", fold=bad)
        with pytest.raises(TypeError):
            to_cyrillic("a", fold=bad)


# --- E: Russian passages --------------------------------------------------------------------


def _found(text: str) -> list:
    return [text[a:b] for a, b in russian_spans(text)]


# (text, the passages found).
RUSSIAN = [
    ("", []),
    ("Мы ещё не закончили работу.", ["Мы ещё не закончили работу."]),
    ("  Мы ещё не закончили работу.  ", ["Мы ещё не закончили работу."]),
    ("Ҳисобот тайёр. Мы ещё не закончили работу.", ["Мы ещё не закончили работу."]),
    ("Мы ещё не закончили работу. Ҳисобот тайёр.", ["Мы ещё не закончили работу."]),
    ("Мы ещё не закончили работу\nҲисобот тайёр", ["Мы ещё не закончили работу"]),
    ("Это решение было принято единогласно!!! Йўқ.", ["Это решение было принято единогласно!!!"]),
    ("Вы получили наше письмо?", ["Вы получили наше письмо?"]),  # вы, ы
    ("Она не знала, что сказать…", ["Она не знала, что сказать…"]),  # она, не, что
    ("Мы здесь", []),  # two words
    ("Вода в реке была холодной.", ["Вода в реке была холодной."]),  # ы
    ("Погода сегодня тёплая и солнечная.", []),  # one function word, no щ or ы
    ("И он и он.", ["И он и он."]),  # four words, two different function words
    ("Он сказал он.", []),  # one function word, twice
    ("Мы ещё здесь, shahar.uz или 3.5 раз.", ["Мы ещё здесь, shahar.uz или 3.5 раз."]),
    ("Мы ещё здесь, см. сайт.", ["Мы ещё здесь, см."]),  # a known limit: the dot of an abbreviation
    ("Мы шўх бўлдик ва ещё.", []),  # ў: not Russian
    ("ЭТО РЕШЕНИЕ НЕ ПРИНЯТО.", ["ЭТО РЕШЕНИЕ НЕ ПРИНЯТО."]),  # any case
    ("У менга «Как дела у вас, что нового?» деб ёзди.", ["Как дела у вас, что нового?"]),
    ('Газетада "Новый мост откроют в сентябре" деб ёзилган.', ["Новый мост откроют в сентябре"]),
    ("У „Не забудь взять документы“ деди.", ["Не забудь взять документы"]),
    ("У «Как дела? Что нового?» деди.", ["Как дела? Что нового?"]),  # ? in a quote ends no sentence
    # A quote that does not close is no quote: the sentence is read whole.
    ("У «Как дела у вас, что нового деди.", ["У «Как дела у вас, что нового деди."]),
    ("Он сказал «Ўзбекистон» и мы ушли.", ["Он сказал «", "» и мы ушли."]),  # an Uzbek quote is left out
    ("Он сказал «правда» и мы ушли.", ["Он сказал «правда» и мы ушли."]),
    ("Ҳайдовчи «Мы приедем через полчаса» деб хабар берди.", ["Мы приедем через полчаса"]),
    ("Toshkent shahri. Мы ещё здесь.", ["Мы ещё здесь."]),
    ("Тошкент шаҳри", []),
]


@pytest.mark.parametrize("text, expected", RUSSIAN)
def test_russian_spans(text, expected):
    assert _found(text) == expected
    spans = russian_spans(text)
    assert spans == sorted(spans) and all(a < b for a, b in spans)
    assert all(b <= c for (_, b), (c, _) in zip(spans, spans[1:]))


def test_the_words_it_counts():
    from akademtranslit.russian import MIN_FUNCTION_WORDS, MIN_WORDS, RUSSIAN_FUNCTION_WORDS

    assert (MIN_WORDS, MIN_FUNCTION_WORDS) == (3, 2)
    assert RUSSIAN_FUNCTION_WORDS == frozenset(
        "в во на и с со по для от из что как это не к о об при или но же бы ли его её их он она они мы вы я".split()
    )


SKIP = "Йиғилиш бўлди. Мы ещё не закончили работу. Ҳисобот тайёр."


def test_skip_russian():
    assert convert(SKIP, target=LATIN_2026) == "Yiğiliş böldi. Mi yeşyo ne zakonçili rabotu. Hisobot tayyor."
    assert convert(SKIP, target=LATIN_2026, skip_russian=True) == (
        "Yiğiliş böldi. Мы ещё не закончили работу. Hisobot tayyor."
    )
    assert convert(SKIP, CYRILLIC, LATIN_1995, skip_russian=True) == (
        "Yigʻilish boʻldi. Мы ещё не закончили работу. Hisobot tayyor."
    )
    assert to_latin(SKIP, skip_russian=True) == convert(SKIP, target=LATIN_2026, skip_russian=True)
    assert to_latin(SKIP, LATIN_1995, skip_russian=True) == convert(SKIP, CYRILLIC, LATIN_1995, skip_russian=True)


def test_skip_russian_keeps_the_passages_byte_for_byte():
    text = "Ҳисобот. Мы ещ" + "е" + chr(0x0308) + " не закончили работу."  # е and U+0308, not ё
    out = convert(text, target=LATIN_2026, skip_russian=True)
    assert out.endswith("Мы ещ" + "е" + chr(0x0308) + " не закончили работу.")
    url = "Мы ещё не открыли https://shahar.uz сайт."
    assert convert(url, target=LATIN_2026, skip_russian=True) == url


def test_skip_russian_from_latin_changes_nothing():
    for text in (SKIP, "Toshkent. Мы ещё не закончили работу."):
        for source in (LATIN_1995, LATIN_2026):
            for target in (CYRILLIC, LATIN_1995, LATIN_2026):
                assert convert(text, source, target, skip_russian=True) == convert(text, source, target)


def test_the_passages_do_not_count_for_auto():
    """As protected spans: with source auto, the words of a skipped passage
    are not counted when the rest is read."""
    text = "Мы ещё не закончили работу. Telegram Kanal"
    assert convert(text, target=CYRILLIC) == text  # mostly Cyrillic: the Latin words stay
    assert convert(text, target=CYRILLIC, skip_russian=True) == "Мы ещё не закончили работу. Телеграм Канал"


def test_skip_russian_takes_true_or_false():
    for bad in (None, 1, "yes"):
        with pytest.raises(TypeError):
            convert("a", skip_russian=bad)
        with pytest.raises(TypeError):
            to_latin("a", skip_russian=bad)


def test_no_golden_input_but_the_russian_ones_has_a_passage():
    import json

    cases = json.loads((REPO / "golden" / "inputs.json").read_bytes().decode("utf-8"))["cases"]
    uzbek = [case for case in cases if "russian-0.8.0" not in case["tags"]]
    assert len(uzbek) >= 1276
    assert [case["id"] for case in uzbek if russian_spans(case["text"])] == []


def test_the_evaluation_set():
    """tools/evaluate_russian.py on evaluation/russian-2026-12: the counts
    of the README there."""
    import importlib.util

    import akademtranslit

    tool = REPO / "tools" / "evaluate_russian.py"
    if not tool.is_file():
        pytest.skip("tools/ is not here")
    spec = importlib.util.spec_from_file_location("evaluate_russian", tool)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.lib = akademtranslit
    result = module.measure(module.read_rows())
    assert result["counts"] == {"ru": 30, "ru-quote": 10, "uz": 60}
    assert result["found"] == {"ru": 18, "ru-quote": 6}
    assert result["false"] == {"uz": 0, "ru-quote": 0}  # 1 Uzbek sentence before 0.16.0
    # 0.16.0: a Russian word in an Uzbek sentence (0.15.0: all 549 words, all 200 sentences).
    one = module.measure_one_word(module.read_one_word())
    assert one["uz"] == {"rows": 200, "words": 549, "taken": 3, "ids": ["u130"]}
    later = one["uz-later"]
    assert (later["rows"], later["words"], later["taken"], len(later["ids"])) == (35, 93, 14, 7)
    assert one["ru"] == {"rows": 100, "missed": ["u400"]}
    # Each passage found is kept as it is by skip_russian.
    for row, spans, found, _ in result["rows"]:
        out = convert(row["text"], target=LATIN_2026, skip_russian=True)
        for a, b in spans:
            assert row["text"][a:b] in out


# --- F: convert_detailed ----------------------------------------------------------------------


def test_the_reasons():
    assert REASONS == (
        "lexicon", "proper-name", "protected", "russian-skipped", "english-skipped", "homoglyph-folded",
        "closing-quote", "ts-split", "siya-tsiya", "ye-after-consonant", "foreign-letter-c-w",
        "code-or-abbreviation", "name-with-ts",  # 0.18.0
        "soft-sign-lost",
    )  # english-skipped: 0.11.0


def _word(text, source, target, **options):
    """The first record of ``convert_detailed`` with a reason; the only one
    but for a Russian passage, whose every word has one."""
    found = [w for w in convert_detailed(text, source, target, **options) if w.reasons]
    assert len(found) == 1 or {w.reasons for w in found} == {("russian-skipped",)}, found
    return found[0]


# (text, source, target, options, the word's source, result, confidence, reasons, alternatives).
EXAMPLES = [
    ("obyekt", LATIN_1995, CYRILLIC, {}, "obyekt", "объект", "certain", ("lexicon",), ()),
    ("Botsvanada", LATIN_1995, CYRILLIC, {}, "Botsvanada", "Ботсванада", "certain", ("proper-name",), ()),
    ("https://shahar.uz", "auto", CYRILLIC, {}, "https://shahar.uz", "https://shahar.uz", "certain",
     ("protected",), ()),
    ("Тошкент. Мы ещё не закончили.", "auto", LATIN_2026, {"skip_russian": True}, "Мы", "Мы", "certain",
     ("russian-skipped",), ()),
    ("Toshk" + chr(0x0435) + "nt", "auto", LATIN_2026, {"fold": True}, "Toshk" + chr(0x0435) + "nt",
     "Toşkent", "certain", ("homoglyph-folded",), ()),
    ("'bog'", LATIN_1995, CYRILLIC, {}, "bog'", "бог'", "ambiguous", ("closing-quote",), ("боғ",)),
    ("'Tog'", LATIN_1995, LATIN_2026, {}, "Tog'", "Tog'", "ambiguous", ("closing-quote",), ("Toğ",)),
    ("Botsvana", LATIN_1995, CYRILLIC, {"lexicon": False}, "Botsvana", "Боцвана", "ambiguous",
     ("ts-split",), ("Ботсвана",)),
    ("funksiya", LATIN_1995, CYRILLIC, {"lexicon": False}, "funksiya", "функсия", "ambiguous",
     ("siya-tsiya",), ("функция",)),
    ("OBYEKT", LATIN_1995, CYRILLIC, {"lexicon": False}, "OBYEKT", "ОБЕКТ", "ambiguous",
     ("ye-after-consonant",), ("ОБЪЕКТ", "ОБЬЕКТ")),
    ("Facebook", LATIN_1995, CYRILLIC, {}, "Facebook", "Facebook", "ambiguous", ("foreign-letter-c-w",), ()),
    ("show", LATIN_1995, LATIN_2026, {}, "show", "show", "ambiguous", ("foreign-letter-c-w",), ()),
    ("альбом", CYRILLIC, LATIN_1995, {}, "альбом", "albom", "certain", ("soft-sign-lost",), ()),
    ("Сентябрь", CYRILLIC, LATIN_2026, {}, "Сентябрь", "Sentabr", "certain", ("soft-sign-lost",), ()),
]


@pytest.mark.parametrize(
    "text, source, target, options, word, result, confidence, reasons, alternatives", EXAMPLES
)
def test_an_example_of_each_reason(text, source, target, options, word, result, confidence, reasons, alternatives):
    found = _word(text, source, target, **options)
    assert (found.source, found.result, found.confidence, found.reasons, found.alternatives) == (
        word, result, confidence, reasons, alternatives
    )
    assert text[found.start:found.end] == found.source


def test_what_has_no_reason():
    for text, source, target in [
        ("бульон", CYRILLIC, LATIN_1995),  # ь before о is y
        ("Toshkent shahri", LATIN_1995, CYRILLIC),
        ("poyezd", LATIN_1995, CYRILLIC),  # ye after a vowel
        ("Chilonzor", LATIN_1995, CYRILLIC),  # the c of ch
        ("versiya", LATIN_1995, LATIN_2026),  # siya only to Cyrillic
        ("1991-yil", LATIN_1995, CYRILLIC),
    ]:
        assert [w for w in convert_detailed(text, source, target) if w.reasons] == [], text


def test_several_reasons_and_the_alternatives_of_each():
    word = _word("syezdi va", LATIN_1995, CYRILLIC, lexicon=False)
    assert (word.result, word.reasons, word.alternatives) == (
        "сезди", ("ye-after-consonant",), ("съезди", "сьезди")
    )
    # A quote after a, not after o or g: no closing-quote.
    word = _word("'Botsvana'", LATIN_1995, CYRILLIC, lexicon=False)
    assert (word.source, word.reasons, word.alternatives) == ("Botsvana", ("ts-split",), ("Ботсвана",))
    # Two reasons: the other form of each, the closing mark kept with the word.
    word = _word("'Tsiklog'", LATIN_1995, CYRILLIC, lexicon=False)
    assert (word.source, word.result, word.confidence) == ("Tsiklog'", "Циклог'", "ambiguous")
    assert word.reasons == ("closing-quote", "ts-split") and word.alternatives == ("Циклоғ", "Тсиклог'")
    # Suffixes after the rules' letters, capitals, and latin_2026.
    found = [(w.result, w.reasons, w.alternatives)
             for w in convert_detailed("Funksiya OBYEKTI", LATIN_1995, CYRILLIC, lexicon=False) if w.reasons]
    assert found == [
        ("Функсия", ("siya-tsiya",), ("Функция",)),
        ("ОБЕКТИ", ("ye-after-consonant",), ("ОБЪЕКТИ", "ОБЬЕКТИ")),
    ]
    word = _word("Funksiyaçi", LATIN_2026, CYRILLIC, lexicon=False)
    assert (word.result, word.alternatives) == ("Функсиячи", ("Функциячи",))
    # With the table the stems have no reason of the rules; a month keeps its ь.
    assert [w for w in convert_detailed("Funksiya OBYEKTI Sentabr", LATIN_1995, CYRILLIC) if w.reasons] == [
        (0, 8, "Funksiya", "Функция", "certain", ("lexicon",), ()),
        (9, 16, "OBYEKTI", "ОБЪЕКТИ", "certain", ("lexicon",), ()),
    ]


def test_the_records_join_to_convert_on_every_golden_input():
    import json

    cases = json.loads((REPO / "golden" / "inputs.json").read_bytes().decode("utf-8"))["cases"]
    runs = [(source, target, {}) for source in ("auto",) + SCRIPTS for target in SCRIPTS]
    runs += [
        ("auto", target, options)
        for target in SCRIPTS
        for options in ({"protect": False}, {"lexicon": False}, {"fold": True}, {"skip_russian": True})
    ]
    for case in cases:
        text = case["text"]
        for source, target, options in runs:
            words = convert_detailed(text, source, target, **options)
            assert "".join(w.result for w in words) == convert(text, source, target, **options), (case["id"], source,
                                                                                                    target, options)
            assert "".join(w.source for w in words) == text
            assert all(w.start < w.end and text[w.start:w.end] == w.source for w in words)
            assert all(a.end == b.start for a, b in zip(words, words[1:]))
            assert all(w.result not in w.alternatives for w in words)


def test_decomposed_text_is_cut_where_it_can_be():
    text = "O" + chr(0x0308) + "zbek va x" + chr(0x0301) + "y"  # Ö decomposed; x́ does not compose
    words = convert_detailed(text, "auto", CYRILLIC)
    assert "".join(w.source for w in words) == text
    assert "".join(w.result for w in words) == convert(text, "auto", CYRILLIC)
    assert words[0].source == "O" + chr(0x0308) + "zbek" and words[0].result == "Ўзбек"


def test_empty_text_and_the_word_record():
    assert convert_detailed("") == []
    word = convert_detailed("ma'no", LATIN_1995, CYRILLIC)[0]
    assert word == (0, 5, "ma'no", "маъно", "certain", (), ())
    assert isinstance(word, tuple) and isinstance(word, Word) and len(word) == 7
    assert word._fields == ("start", "end", "source", "result", "confidence", "reasons", "alternatives")
    assert (word.start, word.end, word.source, word.result) == (0, 5, "ma'no", "маъно")
    assert word._asdict()["result"] == "маъно" and list(word._asdict()) == list(word._fields)
    assert word._replace(result="x").result == "x" and word.result == "маъно"
    assert Word._make(tuple(word)) == word
    assert repr(word) == ("Word(start=0, end=5, source=\"ma'no\", result='маъно', confidence='certain', "
                          "reasons=(), alternatives=())")
    import copy
    import pickle

    assert pickle.loads(pickle.dumps(word)) == word and type(pickle.loads(pickle.dumps(word))) is Word
    assert copy.copy(word) == word
    start, end, *_ = word
    assert (start, end) == (0, 5)
    with pytest.raises(AttributeError):
        word.result = "x"
    with pytest.raises(ValueError):
        word._replace(colour="x")
    with pytest.raises(TypeError):
        Word._make((1, 2))


def test_convert_detailed_takes_the_arguments_of_convert():
    with pytest.raises(ValueError):
        convert_detailed("a", "klingon")
    with pytest.raises(TypeError):
        convert_detailed("a", fold=1)
    with pytest.raises(TypeError):
        convert_detailed("a", skip_russian=None)
    with pytest.raises(TypeError):
        convert_detailed("a", lexicon="yes")
    import warnings

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        convert_detailed("Тошкент", target="uz")
    assert caught and caught[0].filename == __file__


# --- G: the golden file ------------------------------------------------------------------------

NEW_GOLDEN_TAGS = {
    "closing-quote-0.8.0": 8, "names-0.8.0": 4, "fold-0.8.0": 3, "russian-0.8.0": 4, "loanwords-0.8.0": 1,
    "detailed-0.8.0": 4,
}


def _golden(name: str) -> dict:
    import json

    return json.loads((REPO / "golden" / name).read_bytes().decode("utf-8"))


def test_the_new_golden_inputs():
    cases = _golden("inputs.json")["cases"]
    # The inputs of 0.8.0, c1277-c1300; 0.9.0 adds more after them (test_changes_0_9_0.py).
    new = [case for case in cases if 1276 < int(case["id"][1:]) <= 1300]
    assert [case["id"] for case in new] == [f"c{n}" for n in range(1277, 1301)]
    assert {tag: sum(tag in case["tags"] for case in new) for tag in NEW_GOLDEN_TAGS} == NEW_GOLDEN_TAGS


def test_golden_0_8_0_is_0_7_0_on_the_old_inputs():
    """The 30 fields of 0.7.0 on c0001-c1276: no change (rules B and C touch
    none of them); the 24 new inputs and the 7 new fields are where 0.8.0
    differs."""
    old, new = _golden("golden-0.7.0.json"), _golden("golden-0.8.0.json")
    assert (old["rules_version"], new["rules_version"]) == (
        "uz-2026-alphabet+project-2026.12.4", "uz-2026-alphabet+project-2026.12.5"
    )
    for n in range(1, 1277):
        case_id = f"c{n:04d}"
        row = new["results"][case_id]
        assert {field: row[field] for field in old["results"][case_id]} == old["results"][case_id], case_id
    fields = set(next(iter(new["results"].values())))
    assert fields - set(next(iter(old["results"].values()))) == {
        "convert_fold_to_cyrillic", "convert_fold_to_latin_1995", "convert_fold_to_latin_2026", "russian_spans",
        "convert_detailed_to_cyrillic", "convert_detailed_to_latin_1995", "convert_detailed_to_latin_2026",
    }


def test_the_new_golden_fields():
    cases = {case["id"]: case for case in _golden("inputs.json")["cases"]}
    results = _golden("golden-0.8.0.json")["results"]
    for case_id, row in results.items():
        russian = "russian-0.8.0" in cases[case_id]["tags"]
        assert bool(row["russian_spans"]) == russian, case_id
        for target in SCRIPTS:
            short = row[f"convert_detailed_to_{target}"]
            field = "to_cyrillic" if target == CYRILLIC else f"to_{target}"
            assert "".join(short["results"]) == row[field], (case_id, target)
            for index, confidence, reasons in short["reasons"]:
                assert reasons and all(reason in REASONS for reason in reasons)
                assert confidence == ("ambiguous" if any(
                    reason in ("closing-quote", "ts-split", "siya-tsiya", "ye-after-consonant", "foreign-letter-c-w")
                    for reason in reasons) else "certain")
    assert results["c1289"]["convert_fold_to_latin_1995"] == "IgE"
    assert results["c1289"]["to_latin_1995"] == "IgYe"


def test_the_classifier_check():
    """classifier-check.tsv: the four ts-or-s rows are now the official
    Cyrillic, and every other row is as 0.7.0 wrote it; 221 -> 225 same.
    The 20 rows of the names that 0.9.0 adds, none of them the same at
    0.8.0, are left to test_changes_0_9_0.py (245 same); Sent-Kits alone
    (0.14.0) is not in the classifier."""
    later = {latin.upper() for latin, _ in PROPER_NAMES} - {latin.upper() for latin in NAMES_0_8_0}
    assert len(later) == 21
    header, same = None, 0
    for line in (PLACES / "classifier-check.tsv").read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            continue
        fields = line.split("\t")
        if header is None:
            header = fields
            continue
        row = dict(zip(header, fields))
        if row["latin"].upper() in later:
            continue
        got = convert(row["latin"], LATIN_1995, CYRILLIC)
        if row["class"] == "ts-or-s":
            assert got == row["cyrillic_official"].upper() == got.upper(), row
        else:
            assert got == row["cyrillic_0_7_0"], row
        same += got.upper() == row["cyrillic_official"].upper()
    assert same == 225
