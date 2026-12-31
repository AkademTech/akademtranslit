"""The Latin -> Cyrillic exceptions table (0.4.0): how tools/build_lexicon.py
makes it, and the table it made.

The generator's steps are tested on a few rows made up for each one; the table
on words of lex.uz. ``tools/build_lexicon.py --check`` (in CI) checks that the
two table files are what the data and the rules give.
"""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

import pytest

import akademtranslit
from akademtranslit import CYRILLIC, LATIN_1995, LATIN_2026, convert
from akademtranslit.lexicon import Lexicon, builtin

REPO = Path(__file__).resolve().parent.parent
GENERATOR = REPO / "tools" / "build_lexicon.py"
JS_TABLE = REPO / "js" / "src" / "lexicon.js"


def _generator():
    """tools/build_lexicon.py, loaded by path, with the library under test."""
    if not GENERATOR.is_file():
        pytest.skip("tools/ is not here")
    spec = importlib.util.spec_from_file_location("build_lexicon", GENERATOR)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.lib = akademtranslit
    return module


@pytest.fixture(scope="module")
def bl():
    return _generator()


def to_cyrillic(text: str) -> str:
    return convert(text, source=LATIN_1995, target=CYRILLIC, lexicon=True)


# --- the generator, on rows made up for each step ----------------------------------------


def build(bl, rows, **options):
    pairs = bl.prepare([bl.Pair(*row) for row in rows])
    return bl.build(pairs, **options)


def entries(bl, rows, **options) -> dict:
    return {stem: (alone, before) for stem, alone, before, _ in build(bl, rows, **options)["entries"]}


def test_stem_of(bl):
    attested = {"obyekt", "obyektlar", "avtomobil", "neft", "aksiya", "kim", "sexrli", "sex"}
    assert bl.stem_of("obyektlarining", attested) == "obyekt"
    assert bl.stem_of("avtomobillar", attested) == "avtomobil"
    assert bl.stem_of("neftchilik", attested) == "neft"
    assert bl.stem_of("aksiyadorligi", attested) == "aksiya"
    assert bl.stem_of("sexrli", attested) == "sexrli"  # r is no suffix
    assert bl.stem_of("kimdan", attested) == "kim"
    assert bl.stem_of("yangi", attested) == "yangi"  # no word it begins with


def test_a_stem_and_its_forms_make_one_entry(bl):
    rows = [
        ("объект", "obyekt", "word", 100, 10),
        ("объектлари", "obyektlari", "word", 50, 10),
        ("объектларининг", "obyektlarining", "word", 20, 5),
    ]
    assert entries(bl, rows) == {"obyekt": ("объект", "объект")}


@pytest.mark.parametrize("right, wrong, expected", [
    (90, 10, {"neft": ("нефть", "нефт")}),  # 90 % agree: in
    (89, 11, {}),  # below 90 %: left out
])
def test_the_threshold(bl, right, wrong, expected):
    rows = [
        ("нефть", "neft", "word", right, 5),
        ("нефт", "neft", "word", wrong, 5),
        ("нефтни", "neftni", "word", 50, 5),
    ]
    result = build(bl, rows)
    assert {e[0]: e[1:3] for e in result["entries"]} == expected
    assert ("neft" in result["uncertain"]) == (not expected)


def test_the_threshold_can_be_lowered(bl):
    rows = [("нефть", "neft", "word", 60, 5), ("нефт", "neft", "word", 40, 5)]
    assert entries(bl, rows) == {}
    assert entries(bl, rows, threshold=0.5) == {"neft": ("нефть", "нефт")}


@pytest.mark.parametrize("suffixed, before", [
    ("автомобиллар", "автомобил"),  # lex.uz drops the final ь before a suffix
    ("автомобильлар", "автомобиль"),  # or keeps it
])
def test_a_final_soft_sign_before_a_suffix_is_what_the_data_has(bl, suffixed, before):
    rows = [("автомобиль", "avtomobil", "word", 100, 10), (suffixed, "avtomobillar", "word", 50, 10)]
    assert entries(bl, rows) == {"avtomobil": ("автомобиль", before)}


def test_a_soft_sign_inside_the_stem_stays(bl):
    rows = [("компьютер", "kompyuter", "word", 100, 10), ("компьютерлар", "kompyuterlar", "word", 50, 10)]
    assert entries(bl, rows) == {"kompyuter": ("компьютер", "компьютер")}


@pytest.mark.parametrize("docs, expected", [(3, {"obyekt": ("объект", "объект")}), (2, {})])
def test_documents(bl, docs, expected):
    assert entries(bl, [("объект", "obyekt", "word", 100, docs)]) == expected


def test_abbreviations_and_inconsistent_pairs_make_no_entry(bl):
    rows = [
        ("гэс", "ges", "abbr", 700, 60),  # an abbreviation
        ("бюджет", "budjet", "word", 20000, 2000),  # the library writes byudjet
    ]
    result = build(bl, rows)
    assert result["entries"] == [] and result["candidates"] == 0


def test_an_abbreviation_makes_no_entry_but_votes(bl):
    # lex.uz writes mat 235 times as мат (an abbreviation) and 5 times as мать.
    rows = [("мать", "mat", "word", 5, 3), ("мат", "mat", "abbr", 235, 50)]
    result = build(bl, rows)
    assert result["entries"] == [] and result["candidates"] == 1
    assert result["rules"] == ["mat"]  # most of its occurrences are what the rules write


def test_a_stem_shorter_than_three_letters_makes_no_entry(bl):
    result = build(bl, [("иь", "i", "word", 100, 10)])
    assert result["entries"] == [] and result["uncertain"] == {"i": "short stem"}


def test_a_stem_the_rules_write_as_most_forms_do_makes_no_entry(bl):
    rows = [("декабрь", "dekabr", "word", 100, 10), ("декабр", "dekabr", "word", 5, 3)]
    result = build(bl, rows)
    assert result["entries"] == [] and result["rules"] == ["dekabr"]


SEX_ROWS = [
    ("цех", "sex", "word", 500, 50),
    ("цехлар", "sexlar", "word", 100, 20),
    ("сехрли", "sexrli", "word", 30, 10),  # another stem, which the rules write right
]


def test_an_entry_that_breaks_another_stem_takes_suffixes_only(bl):
    # sex would make sexrli цехрли; sex+ is found in sexlar, not in sexrli.
    result = build(bl, SEX_ROWS)
    assert result["entries"] == [("sex", "цех", "цех", True)]
    assert result["suffixes_only"] == ["sex"] and result["broken"] == {}
    assert bl.python_text(result["entries"]).count("\nsex+ цех\n") == 1


# neftlig takes suffixes only and still breaks neftligi, whose stem is neft:
# neftlig + i is neft + ligi.
NEFTLIG_ROWS = [
    ("нэфтлиг", "neftlig", "word", 100, 10),
    ("нефт", "neft", "word", 100, 10),
    ("нефтлиги", "neftligi", "word", 30, 10),
]


def test_an_entry_that_breaks_another_stem_even_so_is_left_out(bl):
    result = build(bl, NEFTLIG_ROWS)
    assert result["entries"] == []
    assert result["broken"]["neftlig"].latn == "neftligi"


@pytest.mark.parametrize("rows, stem", [(SEX_ROWS, "sex"), (NEFTLIG_ROWS, "neftlig")])
def test_without_the_break_check_they_would_be_in(bl, rows, stem):
    result = build(bl, rows, check=False)
    assert [entry[0] for entry in result["entries"]] == [stem]
    assert result["suffixes_only"] == []


def test_a_word_of_the_stem_in_a_compound_is_not_another_stem(bl):
    rows = [
        ("автомобиль", "avtomobil", "word", 100, 10),
        ("автомобил-фургон", "avtomobil-furgon", "word", 3, 3),
    ]
    assert entries(bl, rows) == {"avtomobil": ("автомобиль", "автомобил")}


def test_an_entry_gives_way_to_a_shorter_stem(bl):
    # Step 6: the data have aksenti, not aksent, so aksenti is its own stem;
    # it is aksent + i, and акценти is акцент + и.
    result = build(bl, [("акценти", "aksenti", "word", 5, 3)])
    assert result["entries"] == [("aksent", "акцент", "акцент", False)]
    assert result["shortened"] == {"aksent": (("aksent", "акцент", "акцент", False), ["aksenti"])}
    table = bl.table_of(result["entries"])
    for latin, cyrillic in (("aksent", "акцент"), ("aksenti", "акценти"), ("aksentlar", "акцентлар")):
        assert convert(latin, source=LATIN_1995, target=CYRILLIC, lexicon=table) == cyrillic


def test_a_shorter_stem_that_changes_a_word_the_table_wrote_right_is_not_taken(bl):
    # ats (атс) would write atseton атсетон, which the rules write ацетон.
    rows = [("атслар", "atslar", "word", 5, 3), ("ацетон", "atseton", "word", 10, 3)]
    result = build(bl, rows)
    assert result["entries"] == [("atslar", "атслар", "атслар", False)]
    assert result["shortened"] == {} and result["kept"]["atslar"].startswith("ats: ")


def test_the_guard_keeps_a_word_of_the_shorter_stem_itself(bl):
    # ted (тэд, from tedda) would write ted, which the data have as тед (an
    # abbreviation, so tedda is its own stem). The break check does not see
    # it: ted is the stem of its own pair. The guard of step 6 does.
    rows = [("тэдда", "tedda", "word", 100, 5), ("тед", "ted", "abbr", 5, 3)]
    result = build(bl, rows)
    assert result["entries"] == [("tedda", "тэдда", "тэдда", False)]
    assert result["kept"]["tedda"] == "ted: would write ted otherwise (тед)"


def test_a_shorter_stem_needs_the_votes_of_its_forms(bl):
    # introdyuser: интродюсер 6, интродьюсер 4 -- below 90 %.
    rows = [("интродьюсерлар", "introdyuserlar", "word", 4, 3), ("интродюсери", "introdyuseri", "word", 6, 3)]
    result = build(bl, rows)
    assert [entry[0] for entry in result["entries"]] == ["introdyuserlar"]
    assert result["kept"]["introdyuserlar"].startswith("introdyuser: stem: ")


def test_the_shorter_stem(bl):
    assert bl.shorter_stem(("aksenti", "акценти", "акценти", False)) == "aksent"
    assert bl.shorter_stem(("kulturalari", "культуралари", "культуралари", False)) == "kultura"  # the shortest
    assert bl.shorter_stem(("osi", "оси", "оси", False)) is None  # os has two letters
    assert bl.shorter_stem(("albomi", "альбомы", "альбомы", False)) is None  # ы is not и
    assert bl.shorter_stem(("sentr", "центр", "центр", False)) is None  # r is no suffix


def test_a_stem_that_takes_suffixes_only_does_not_give_way(bl):
    entries = [("aksenti", "акценти", "акценти", True)]
    assert bl.shorten(entries, []) == (entries, {}, {})


def medical(bl, *rows):
    return [bl.Pair(cyrl, latn, "medical", 0, 0, {"status": "listed"}) for latn, cyrl in rows]


def test_medical_stems(bl):
    # Step 7: a row makes an entry when its Latin is the 1995 spelling of its
    # Cyrillic and the rules and the lex.uz table write it otherwise.
    rows = [("объект", "obyekt", "word", 100, 10)]
    stems = medical(
        bl,
        ("ultra", "ультра"),  # an entry
        ("atsidoz", "ацидоз"),  # the rules write it right
        ("braxiosefal", "брахиоцефал"),  # the 1995 spelling is braxiotsefal
        ("obyekt", "обьект"),  # lex.uz has the stem with other Cyrillic
    )
    result = build(bl, rows, medical=stems)
    assert result["entries"] == [("obyekt", "объект", "объект", False), ("ultra", "ультра", "ультра", False)]
    report = result["medical"]
    assert [row.latn for row in report["not_1995"]] == ["braxiosefal"]
    assert [row.latn for row in report["right"]] == ["atsidoz"]
    assert [(row.latn, entry[1]) for row, entry in report["conflicts"]] == [("obyekt", "объект")]
    assert report["added"] == ["ultra"] and report["suffixes_only"] == [] and report["broken"] == {}


# pul (money) is right by the rules; puls (pulse) alone would make pulsiz
# (pul + siz) пульсиз, so it takes suffixes only. With pulsi (pul + si)
# пулси in the data too, it is left out.
PUL_ROWS = [("пул", "pul", "word", 1000, 100), ("пулсиз", "pulsiz", "word", 300, 100)]


def test_a_medical_stem_takes_suffixes_only_when_it_must(bl):
    result = build(bl, PUL_ROWS, medical=medical(bl, ("puls", "пульс")))
    assert result["entries"] == [("puls", "пульс", "пульс", True)]
    assert result["medical"]["suffixes_only"] == ["puls"]
    table = bl.table_of(result["entries"])
    for latin, cyrillic in (("puls", "пульс"), ("pulsni", "пульсни"), ("pulsiz", "пулсиз")):
        assert convert(latin, source=LATIN_1995, target=CYRILLIC, lexicon=table) == cyrillic


def test_a_medical_stem_that_breaks_a_pair_even_so_is_left_out(bl):
    rows = PUL_ROWS + [("пулси", "pulsi", "word", 50, 10)]
    result = build(bl, rows, medical=medical(bl, ("puls", "пульс")))
    assert result["entries"] == [] and result["medical"]["added"] == []
    assert result["medical"]["broken"]["puls"].latn == "pulsi"


def test_medical_stems_are_not_shortened(bl):
    # differensi is a stem that ends in i, not differens + i (step 6 is for
    # lex.uz entries only).
    result = build(bl, [], medical=medical(bl, ("differensi", "дифференци")))
    assert result["entries"] == [("differensi", "дифференци", "дифференци", False)]
    assert result["shortened"] == {}


def test_the_medical_stems_file(bl):
    if not bl.MEDICAL.is_file():
        pytest.skip("evaluation/medical-2026-12 is not here")
    rows = bl.read_medical()
    assert len(rows) == 80 and len({row.latn for row in rows}) == 80
    assert {row.row["status"] for row in rows} == {"confirmed", "listed"}
    assert all(row.kind == "medical" and row.latn == row.latn.lower() for row in rows)


def test_the_loanwords_come_over_everything(bl):
    # Step 10 (0.14.0): each row as it is given, in the place of another entry
    # for the stem, whatever the other steps would say of it.
    rows = [
        ("концлагер", "konslager", "word", 47, 5),  # with a suffix only, so no ь
        ("нефть", "neft", "word", 60, 5), ("нефт", "neft", "word", 40, 5),  # below 90 %
        ("мазмун", "mazmun", "word", 100, 10),
    ]
    assert entries(bl, rows) == {"konslager": ("концлагер", "концлагер")}
    loanwords = [
        ("konslager", "концлагерь", "концлагер", False),
        ("neft", "нефть", "нефт", False),
        ("maz", "мазь", "маз", True),
        ("budjet", "бюджет", "бюджет", False),  # not the 1995 spelling
        ("rolik", "ролик", "ролик", False),  # written so already: kept
        ("lord-neft", "лорд-нефть", "лорд-нефт", False),  # each part is read on its own
    ]
    result = build(bl, rows, loanwords=loanwords)
    assert result["entries"] == sorted(loanwords[:5])
    assert result["reviewed"] == [("konslager", "концлагер", "концлагер", False)]
    report = result["loanwords"]
    assert report["added"] == ["konslager", "neft", "maz", "budjet", "rolik"]
    assert report["replaced"] == [("konslager", "концлагер", "концлагер", False)]
    assert report["guards"] == ["rolik"] and report["hyphen"] == ["lord-neft"]
    # Right before the step and not after it: konslager alone, which the data
    # have without the ь, and the less common spelling of neft.
    assert [(pair.latn, pair.cyrl) for pair in report["lost"]] == [("konslager", "концлагер"), ("neft", "нефт")]
    table = bl.table_of(result["entries"])
    for latin, cyrillic in (("maz", "мазь"), ("mazlar", "мазлар"), ("mazmun", "мазмун"), ("budjetni", "бюджетни")):
        assert convert(latin, source=LATIN_1995, target=CYRILLIC, lexicon=table) == cyrillic
    assert build(bl, rows)["loanwords"]["added"] == []


@pytest.mark.parametrize("row", [
    "Neft\tнефть\tнефт\n",  # not in lowercase
    "neft\t\n",  # no Cyrillic
    "neft\tнефть\n",  # nothing says how it is before a suffix
    "neft\tнефть\tнефть\n",  # the ь goes there
    "albom\tальбом\tалбом\n",  # and no other changes
    "neft\tнефть\tнефт\nneft+\tнефть\tнефт\n",  # twice
])
def test_a_row_of_the_loanwords_that_is_not_right(bl, tmp_path, row):
    path = tmp_path / "stems.tsv"
    path.write_bytes(("# a comment\nstem\tcyrl\tcyrl_suffix\n" + row).encode("utf-8"))
    with pytest.raises(ValueError):
        bl.read_loanwords(path)


def test_the_loanwords_file(bl):
    if not bl.LOANWORDS.is_file():
        pytest.skip("evaluation/loanwords-2026-12 is not here")
    rows = bl.read_loanwords()
    table = builtin()
    assert len(rows) == 737
    entries = {entry[0]: entry for entry in table.items()}
    hyphen = [row[0] for row in rows if "-" in row[0]]
    assert hyphen == ["general-adyutant", "general-feldmarshal", "krep-diagonal", "lord-kansler", "vitse-kansler"]
    # Three have other Cyrillic in the terms, which come last (0.17.0).
    terms = {row[0]: row for row in bl.read_loanwords(bl.TERMS)}
    assert all(entries[row[0]] == terms.get(row[0], row) for row in rows if "-" not in row[0])
    assert {row[0]: (row[1], terms[row[0]][1]) for row in rows if row[0] in terms} == {
        "artralgiya": ("артральгия", "артралгия"),
        "servikalgiya": ("цервикальгия", "цервикалгия"),
        "torakalgiya": ("торакальгия", "торакалгия"),
    }


def test_the_files_are_written_from_one_list(bl):
    rows = [("автомобиль", "avtomobil", "word", 100, 10), ("объект", "obyekt", "word", 100, 10)]
    found = build(bl, rows)["entries"]
    python, js = bl.python_text(found), bl.js_text(found)
    body = "avtomobil автомобиль автомобил\nobyekt объект\n"
    assert 'ENTRIES = """\\\n' + body + '"""\n' in python
    assert "`\\\n" + body + "`," in js


def test_holdout_is_the_same_everywhere(bl):
    # By SHA-256, not hash(), which differs from one process to the next.
    stems = ("avtomobil", "obyekt", "neft", "kompyuter", "sex", "inspeksiya")
    assert [bl.holdout(stem) for stem in stems] == [True, False, True, False, False, False]
    assert sum(bl.holdout(f"stem{i}") for i in range(10000)) == 1960


# --- the Lexicon class ----------------------------------------------------------------------


def test_lexicon_class():
    table = Lexicon("avtomobil автомобиль автомобил\nobyekt объект\n", "test")
    assert len(table) == 2 and table.source == "test"
    assert table.get("avtomobil") == ("автомобиль", "автомобил")
    assert table.get("obyekt") == ("объект", "объект")
    assert table.get("avto") is None
    assert table.items() == [("avtomobil", "автомобиль", "автомобил", False), ("obyekt", "объект", "объект", False)]
    assert convert("avtomobillar obyekti", source=LATIN_1995, target=CYRILLIC, lexicon=table) == (
        "автомобиллар объекти"
    )


def test_a_stem_that_takes_suffixes_only():
    table = Lexicon("sex+ цех\nsentr+ центр\n")
    assert table.items() == [("sentr", "центр", "центр", True), ("sex", "цех", "цех", True)]
    cases = [
        ("sex", "цех"), ("sexlar", "цехлар"), ("sexlarining", "цехларининг"), ("Sexi", "Цехи"),
        ("sexrli", "сехрли"),  # r is no suffix
        ("sentrlashtirish", "центрлаштириш"), ("sentrilobulyar", "сентрилобуляр"),
    ]
    for latin, cyrillic in cases:
        assert convert(latin, source=LATIN_1995, target=CYRILLIC, lexicon=table) == cyrillic


def test_a_stem_that_takes_suffixes_only_lets_a_shorter_one_in():
    table = Lexicon("obyekt объект\nobyektiv+ объективъ\n")
    assert convert("obyektivlar", source=LATIN_1995, target=CYRILLIC, lexicon=table) == "объективълар"
    assert convert("obyektivizm", source=LATIN_1995, target=CYRILLIC, lexicon=table) == "объективизм"


def test_a_stem_ends_where_a_letter_ends():
    # sh is one letter: a stem ending in s is not found in a word with sh there.
    table = Lexicon("kompleks комплекс\n")
    assert convert("komplekslar", source=LATIN_1995, target=CYRILLIC, lexicon=table) == "комплекслар"
    assert convert("kompleksh", source=LATIN_1995, target=CYRILLIC, lexicon=table) == "комплекш"


def test_the_longest_stem_wins():
    table = Lexicon("sex цех\nsexr сеҳр\n")
    assert convert("sexrli", source=LATIN_1995, target=CYRILLIC, lexicon=table) == "сеҳрли"
    assert convert("sexlar", source=LATIN_1995, target=CYRILLIC, lexicon=table) == "цехлар"


def test_on_by_default_to_cyrillic():
    assert akademtranslit.to_cyrillic("Avtomobil va obyektlar") == "Автомобиль ва объектлар"
    assert akademtranslit.to_cyrillic("Avtomobil va obyektlar", lexicon=False) == "Автомобил ва обектлар"
    assert convert("obyekt", target=CYRILLIC) == "объект"
    assert convert("obyekt", source=LATIN_2026, target=CYRILLIC) == "объект"


def test_no_other_target_uses_it():
    for target in (LATIN_1995, LATIN_2026):
        for lexicon in (True, False):
            assert convert("объект obyekt", target=target, lexicon=lexicon) == "obyekt obyekt"
    assert convert("объект", source=CYRILLIC, target=CYRILLIC, lexicon=True) == "объект"


def test_validate_suggests_with_the_table():
    # In Cyrillic text, a Latin word that shows its orthography is a finding;
    # its suggestion is written with the table, or without it.
    found = akademtranslit.validate("Тошкент obyektgoʻshti", "cyrillic")
    assert found == [(8, 21, "latin-1995-word", "объектгўшти")]
    found = akademtranslit.validate("Тошкент obyektgoʻshti", "cyrillic", lexicon=False)
    assert found == [(8, 21, "latin-1995-word", "обектгўшти")]
    with pytest.raises(TypeError):
        akademtranslit.validate("", "cyrillic", lexicon="yes")


def test_lexicon_argument():
    assert convert("obyekt", source=LATIN_1995, target=CYRILLIC, lexicon=False) == "обект"
    assert convert("obyekt", source=LATIN_1995, target=CYRILLIC, lexicon=True) == "объект"
    with pytest.raises(TypeError):
        convert("obyekt", target=CYRILLIC, lexicon="yes")
    with pytest.raises(TypeError):
        convert("obyekt", target=CYRILLIC, lexicon=None)


# --- the table made from lex.uz ---------------------------------------------------------------

TABLE_WORDS = [
    ("avtomobil", "автомобиль"),
    ("avtomobillar", "автомобиллар"),
    ("avtomobillarning", "автомобилларнинг"),
    ("kompyuter", "компьютер"),
    ("kompyuterlar", "компьютерлар"),  # a ь inside the stem stays
    ("obyekt", "объект"),
    ("obyektlarining", "объектларининг"),
    ("subyektlari", "субъектлари"),
    ("rekonstruksiya", "реконструкция"),
    ("inspeksiyasi", "инспекцияси"),
    ("funksional", "функционал"),
    ("poyabzal", "пойабзал"),
    ("kalendar", "календарь"),
    ("alkogol", "алкоголь"),
]


@pytest.mark.parametrize("latin, cyrillic", TABLE_WORDS)
def test_table_words(latin, cyrillic):
    assert to_cyrillic(latin) == cyrillic


@pytest.mark.parametrize("latin, cyrillic", [
    ("Avtomobil", "Автомобиль"),
    ("AVTOMOBIL", "АВТОМОБИЛЬ"),
    ("Avtomobillar", "Автомобиллар"),
    ("AVTOMOBILLAR", "АВТОМОБИЛЛАР"),
    ("Obyektlari", "Объектлари"),
    ("OBYEKTLARI", "ОБЪЕКТЛАРИ"),
    ("Kompyuter", "Компьютер"),
])
def test_table_words_keep_their_case(latin, cyrillic):
    assert to_cyrillic(latin) == cyrillic


def test_table_words_in_latin_2026():
    assert convert("Avtomobillarni", source=LATIN_2026, target=CYRILLIC, lexicon=True) == "Автомобилларни"
    assert convert("obyektşunos", source=LATIN_2026, target=CYRILLIC, lexicon=True) == "объектшунос"


# Stems that most of lex.uz writes one way but not 90 % of it: the rules decide,
# unless the loanwords have the stem (0.14.0).
@pytest.mark.parametrize("latin, cyrillic", [
    ("mobil", "мобил"),  # мобил 4861, мобиль 1196: the rules have it
    ("mat", "мат"),  # мат 235 (an abbreviation), мать 5
])
def test_uncertain_stems_are_not_in_the_table(latin, cyrillic):
    assert to_cyrillic(latin) == cyrillic


@pytest.mark.parametrize("latin, cyrillic", [
    ("neft", "нефть"),  # нефть 3014, нефт 476
    ("model", "модель"),  # модель 572, модел 83
    ("dvigatel", "двигатель"),  # двигатель 614, двигател 110
    ("maz", "мазь"),  # мазь 49, маз 19 (an abbreviation)
])
def test_uncertain_stems_that_the_loanwords_have(latin, cyrillic):
    assert to_cyrillic(latin) == cyrillic


# Words that an entry would have changed without the break check: with sex
# (цех), yul (йул), sirk (цирк) ... in the table for any word that begins
# with them, they would be wrong. These take suffixes only (step 5); aksi
# stays out.
@pytest.mark.parametrize("latin, cyrillic", [
    ("sexrli", "сехрли"),
    ("yulduz", "юлдуз"),
    ("filiali", "филиали"),
    ("sirka", "сирка"),
    ("aksincha", "аксинча"),
    ("unsimon", "унсимон"),
    ("seldan", "селдан"),
    ("yodidan", "ёдидан"),
    ("qatʼiy", "қатъий"),
    ("sentrilobulyar", "центрилобуляр"),  # not by the stem sentr, but by the family of terms (0.17.0)
])
def test_words_the_break_check_keeps(latin, cyrillic):
    assert to_cyrillic(latin) == cyrillic


@pytest.mark.parametrize("latin, cyrillic", [
    ("sex", "цех"),
    ("sexlar", "цехлар"),
    ("sexining", "цехининг"),
    ("sirk", "цирк"),
    ("sirki", "цирки"),
    ("sentr", "центр"),
    ("sentrlari", "центрлари"),
])
def test_stems_that_take_suffixes_only(latin, cyrillic):
    assert to_cyrillic(latin) == cyrillic


def test_every_entry_is_consistent_and_long_enough():
    table = builtin()
    assert len(table) == 2011
    assert table.source == (
        "lexuz-core-2026-12-06+medical-2026-12+review-2026-12+loanwords-2026-12+misspellings-2026-12+terms-2026-12"
    )
    not_1995 = []
    for stem, alone, before, _ in table.items():
        if convert(alone, source=CYRILLIC, target=LATIN_1995) != stem:
            not_1995.append(stem)
        assert sum(ch not in "ʻʼ" for ch in stem) >= 3
        assert before in (alone, alone[:-1]) and (before == alone or alone.endswith("ь"))
    # Only loanwords (0.14.0) and misspelt ones (0.15.0) may be spelt otherwise:
    # budjet, whose 1995 spelling is byudjet; klient, whose is kliyent.
    rows = []
    for folder in ("loanwords-2026-12", "misspellings-2026-12", "terms-2026-12"):
        path = REPO / "evaluation" / folder / "stems.tsv"
        if not path.is_file():
            pytest.skip(f"evaluation/{folder} is not here")
        lines = path.read_bytes().decode("utf-8").splitlines()
        rows += [line.split("\t")[0] for line in lines if not line.startswith("#")][1:]
    assert set(not_1995) <= {row.rstrip("+") for row in rows}
    assert {"budjet", "apellatsiya", "kostum", "batalon", "klient"} <= set(not_1995)
    # 35 before 0.15.0: the misspelt ones, and the double ц (pitssa and pitsseriya
    # for pitsa). 10 more misspelt ones in 0.16.0. absess, bakteremiya, diseksiya
    # and selofan in 0.17.0. The 75 with s for z, and motosikl, in 0.17.1. The 51 in
    # -oz and -oza in 0.18.0.
    assert len(not_1995) == 35 + 31 + 2 + 10 + 4 + 76 + 51
    # puls and serebro are medical stems (0.4.1); pult and senti, the review (0.5.0).
    # albumin was one until 0.17.1: the family writes it, in albuminlangan too.
    assert {stem for stem, *_, only in table.items() if only} == {
        "mev", "multi", "puls", "pult", "seld", "senti", "sentr", "serebro", "sex", "sirk", "uns",
        "volt", "yodid", "yul",
    } | {row[:-1] for row in rows if row.endswith("+")}


def test_the_javascript_table_has_the_same_entries():
    if not JS_TABLE.is_file():
        pytest.skip("js/ is not here")
    js = JS_TABLE.read_text(encoding="utf-8")
    body = js[js.index("`\\\n") + 3:js.index("`,\n")]
    assert body == "".join(
        f"{stem}{'+' if only else ''} {alone}\n" if before == alone
        else f"{stem}{'+' if only else ''} {alone} {before}\n"
        for stem, alone, before, only in builtin().items()
    )
    # The prefixes of compound words (0.5.0), the third argument of Lexicon.
    start = js.index("  [\n", js.index("`,\n"))
    array = js[start:js.index("  ],\n", start)]
    assert tuple(re.findall(r'"([^"]+)",', array)) == builtin().prefixes and len(builtin().prefixes) == 49
    # The official names (0.8.0; 25 since 0.14.0), the fourth, with KNOWN_NAMES of tables.js after them (0.15.0).
    from akademtranslit.lexicon_data import FAMILIES, PROPER_NAMES

    start = js.index("  [\n", js.index("  ],\n", start))
    names = js[start:js.index("  ],\n", start)]
    assert tuple(re.findall(r'\["([^"]+)", "([^"]+)"\],', names)) == PROPER_NAMES and len(PROPER_NAMES) == 25
    assert names.endswith("    ...KNOWN_NAMES,\n")
    # The families of terms (0.17.0), the fifth.
    families = js[js.index("  [\n", js.index("  ],\n", start)):js.index("  ],\n);")]
    assert tuple(re.findall(r'\["(.*)", "(.+)", "(.*)", "(.+)"\],', families)) == FAMILIES == builtin().families
