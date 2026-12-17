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

``js/test/changes-0.9.0.test.js`` has the same tables for the JavaScript
port.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from akademtranslit import CYRILLIC, LATIN_1995, LATIN_2026, convert, to_cyrillic
from akademtranslit.lexicon import Lexicon, builtin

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
    ("polsha", LATIN_1995, "полша"),
    ("Polsha", LATIN_2026, "Полсҳа"),  # read as latin_2026, sh is s and h
    ("Polsha bilan şartnoma", "auto", "Полсҳа билан шартнома"),  # the same: a 2026 text
    ("Polshax", LATIN_1995, "Полшах"),  # not a suffix
    ("Polsha Тошкент шаҳри", "auto", "Polsha Тошкент шаҳри"),  # a Latin word in Cyrillic text
]


def _names_0_8_0() -> Lexicon:
    """The table of 0.8.0: the stems and prefixes of lexicon=True, its four names."""
    from akademtranslit.lexicon_data import ENTRIES, PREFIXES, SOURCE

    return Lexicon(ENTRIES, SOURCE, PREFIXES, [pair for pair in builtin().names if pair[0] in NAMES_0_8_0])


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
    assert builtin().names == tuple(rows) and len(rows) == 24
    assert sorted(latin for latin, _ in rows) == sorted(NAMES_0_8_0 + NAMES_0_9_0)
    for latin, cyrillic in rows:
        spelled_2026 = convert(latin, LATIN_1995, LATIN_2026)
        for text, source in ((latin, LATIN_1995), (spelled_2026, LATIN_2026), (latin, "auto")):
            assert convert(text, source, CYRILLIC) == cyrillic, (text, source)
            assert convert(text.upper(), source, CYRILLIC) == cyrillic.upper(), (text, source)
            assert convert(text + "da", source, CYRILLIC) == cyrillic + "да", (text, source)
        assert convert(latin, LATIN_1995, CYRILLIC, lexicon=stems) != cyrillic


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

    table = Lexicon(ENTRIES, SOURCE, PREFIXES)  # the table of steps 1-8, as main() passes it
    names = bl.read_names(table=table)
    assert [latin for latin, _ in names if latin in NAMES_0_9_0] == list(NAMES_0_9_0)
    head = "# names\nlatin_1995\tcyrillic\tsource\n"
    path = tmp_path / "names.tsv"
    path.write_text(head + "Şveys\tШвейц\tx\n", encoding="utf-8")
    with pytest.raises(ValueError, match="does not come back"):
        bl.read_names(path, table)


def test_the_classifier_check():
    """classifier-check.tsv: the 24 rows of the table are the official
    Cyrillic, every other row is as 0.7.0 wrote it (the four other "other"
    rows among them); 225 -> 245 same."""
    names = {latin.upper() for latin, _ in builtin().names}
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
