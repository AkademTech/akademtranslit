"""Changes in 0.10.0.

A. ``normalize``: a letter that Uzbek does not have becomes the ASCII letter
   nearest to it, where 0.9.0 left a gap (Cyrillic) or a space that split the
   word (Latin): ``Nókis`` was ``n kis`` and ``Нөкис``
   ``nkis``, and both are ``nokis`` now.

   * Latin: NFKD takes the diacritics off, and ``normalize._LATIN_LETTERS``
     has the letters it does not take apart (``ı ø æ œ ß đ ð þ ł ħ ŋ ĸ ŧ ə``).
     The letters of the 2026 alphabet, and their other input forms, are read
     as Uzbek before that, as they were: ``ş`` is ``sh``, ``ç`` ``ch``.
   * Cyrillic: ``normalize._CYRILLIC_LETTERS`` has the letters of Karakalpak,
     Kazakh, Kyrgyz, Tatar, Bashkir, Tajik, Ukrainian, Belarusian and Serbian
     that were lost. The historic letters, and those of other alphabets, are
     dropped as before; ``ў`` is the Uzbek letter, ``o``, in any text.
   * A combining mark that no letter takes (the stress of ``то́шкент``, the dot
     that ``İ`` has in lower case) goes, and does not split the word.

   A Karakalpak word has one key in the Latin alphabet of 2016, in the one of
   1995 (with apostrophes) and in Cyrillic. ``fold_cyrillic`` and every other
   function are as they were, and so are the keys of Uzbek words.

B. The golden file: on c0001-c1318, 0.10.0 differs from 0.9.0 in
   ``normalize`` only, and only on the 17 Karakalpak inputs, c0936-c0952. 33
   new inputs, c1319-c1351, tagged ``normalize-letters``: Karakalpak words in
   the three alphabets, foreign names and words, Cyrillic of other languages.

``js/test/changes-0.10.0.test.js`` has the same tables for the JavaScript
port.
"""

from __future__ import annotations

import importlib
import json
import unicodedata
from pathlib import Path

import pytest

from akademtranslit import fold_cyrillic, normalize

# By module name: the package's normalize() hides the module of that name.
tables = importlib.import_module("akademtranslit.normalize")

REPO = Path(__file__).resolve().parent.parent

# --- A: one key for a Karakalpak word ---------------------------------------------------------

# (Latin 2016, Latin 1995, Cyrillic, key). Place names and dictionary words.
KARAKALPAK = [
    ("Nókis", "No'kis", "Нөкис", "nokis"),
    ("Jańalıqlar", "Jan'ali'qlar", "Жаңалықлар", "janaliqlar"),
    ("qońır", "qon'i'r", "қоңыр", "qonir"),
    ("Tiykarǵı", "Tiykarg'i'", "Тийкарғы", "tiykargi"),
    ("Qońırat", "Qon'i'rat", "Қоңырат", "qonirat"),
    ("Shımbay", "Shi'mbay", "Шымбай", "shimbay"),
    ("Taxtakópir", "Taxtako'pir", "Тахтакөпир", "taxtakopir"),
    ("áke", "a'ke", "әке", "ake"),
    ("úy", "u'y", "үй", "uy"),
    ("kún", "ku'n", "күн", "kun"),
]


@pytest.mark.parametrize("latin_2016, latin_1995, cyrillic, key", KARAKALPAK)
def test_a_karakalpak_word_has_one_key(latin_2016, latin_1995, cyrillic, key):
    for text in (latin_2016, latin_1995, latin_1995.replace("'", "’"), cyrillic):
        assert normalize(text) == normalize(text.upper()) == key, text


def test_cyrillic_is_read_by_the_uzbek_rules():
    """The exceptions: the key does not know the language, so Cyrillic ў is the
    Uzbek letter, o, where Karakalpak Latin has w, and е at the start of a word
    is ye, where it has e. Both as before."""
    assert normalize("жазыў") == "jazio"
    assert normalize("jazıw") == normalize("jazi'w") == "jaziw"
    assert normalize("ўзбек") == normalize("oʻzbek") == "ozbek"
    assert (normalize("еки"), normalize("eki")) == ("yeki", "eki")


# --- A: letters that Uzbek does not have ------------------------------------------------------

# (text, key). Common names, places and dictionary words.
FOREIGN = [
    ("Tiykarģı", "tiykargi"),  # g with cedilla, typed for the acute
    ("LATÍN JAZÍWÍNA", "latin jaziwina"),  # Í is the capital of ı in Karakalpak
    ("José", "jose"),
    ("İzmir", "izmir"),
    ("Kraków", "krakow"),
    ("Łódź", "lodz"),
    ("Zürich", "zurich"),
    ("café", "cafe"),
    ("Ñandú", "nandu"),
    ("Øresund", "oresund"),
    ("Straße", "strasse"),
    ("STRAẞE", "strasse"),
    ("Ærø", "aero"),
    ("Đorđević", "dordevic"),
    ("Þór", "thor"),
    ("cœur", "coeur"),
    ("Azərbaycan", "azarbaycan"),
    ("Đà Nẵng", "da nang"),
    # The letters of the 2026 alphabet are read as Uzbek, as before.
    ("Işık", "ishik"),
    ("Çelik", "chelik"),
    ("Iași", "iashi"),
    ("Köln", "koln"),
]

# (text, key): Cyrillic of other languages.
CYRILLIC_WORDS = [
    ("Өскемен", "oskemen"),  # Kazakh
    ("Ұлытау", "ulitau"),
    ("тілі", "tili"),
    ("Өзгөн", "ozgon"),  # Kyrgyz
    ("үңкүр", "unkur"),
    ("җәй", "jay"),  # Tatar
    ("Өфө", "ofo"),  # Bashkir
    ("ҡаҙ", "qaz"),
    ("баҫма", "basma"),
    ("һыу", "hiu"),
    ("Хуҷанд", "xujand"),  # Tajik
    ("тоҷикӣ", "tojiki"),
    ("Кӯлоб", "kulob"),
    ("ґанок", "ganok"),  # Ukrainian
    ("Чернігів", "chernigiv"),
    ("Мінск", "minsk"),  # Belarusian
]

# (Cyrillic, Latin, key): Serbian, the same key in both of its alphabets.
SERBIAN = [
    ("Ђердап", "Đerdap", "derdap"),
    ("Ћуприја", "Ćuprija", "cuprija"),
    ("Љубљана", "Ljubljana", "ljubljana"),
    ("њива", "njiva", "njiva"),
    ("џеп", "džep", "dzep"),
]


@pytest.mark.parametrize("text, key", FOREIGN + CYRILLIC_WORDS)
def test_no_letter_is_lost(text, key):
    assert normalize(text) == normalize(text.lower()) == key
    assert normalize(unicodedata.normalize("NFD", text)) == key
    assert normalize(key) == key


@pytest.mark.parametrize("cyrillic, latin, key", SERBIAN)
def test_a_serbian_word_has_one_key(cyrillic, latin, key):
    assert normalize(cyrillic) == normalize(latin) == key


def test_the_key_is_wider_than_the_word():
    """On purpose: the key is for matching."""
    assert normalize("José") == normalize("Jose")
    assert normalize("Łódź") == normalize("Lodz")


def test_a_mark_of_its_own_does_not_split_a_word():
    stress = "\u0301"
    assert normalize(f"То{stress}шкент") == normalize("Тошкент") == "toshkent"
    # The mark goes before the words are read: ц is after a vowel here.
    assert normalize(f"поли{stress}ция") == normalize("полиция") == "politsiya"
    assert normalize("x\u0304y") == "xy"
    # U+034F is an invisible character, not a mark: a space, as a soft hyphen is.
    assert normalize("a\u034fb") == normalize("a\u00adb") == "a b"


# --- A: every letter, as a property -----------------------------------------------------------

#: Latin-1 Supplement, Latin Extended-A, Latin Extended Additional.
LATIN_BLOCKS = ((0x0080, 0x00FF), (0x0100, 0x017F), (0x1E00, 0x1EFF))

#: NFKC writes these as a letter and a sign that is no apostrophe, which is a
#: space in the key: l and a middle dot, a and a half ring.
WITH_A_SIGN = "Ŀŀẚ"


def _latin_letters() -> list:
    """The letters of LATIN_BLOCKS that NFKD brings to a Latin letter."""
    letters = []
    for first, last in LATIN_BLOCKS:
        for ch in map(chr, range(first, last + 1)):
            base = [c for c in unicodedata.normalize("NFKD", ch) if not unicodedata.combining(c)]
            if ch.isalpha() and any(c.isascii() and c.isalpha() for c in base):
                letters.append(ch)
    return letters


LATIN_LETTERS = _latin_letters()
TABLE_LETTERS = list(tables._LATIN_LETTERS) + list(tables._CYRILLIC_LETTERS)


def test_every_letter_has_an_ascii_key_the_same_in_both_cases():
    assert (len(LATIN_LETTERS), len(TABLE_LETTERS)) == (415, 35)
    for ch in LATIN_LETTERS + TABLE_LETTERS:
        key = normalize(ch)
        assert key and key.isascii() and key.isalpha() and key == key.lower(), ch
        assert normalize(ch.upper()) == normalize(ch.lower()) == key, ch
        assert normalize(unicodedata.normalize("NFD", ch)) == key, ch
        if ch not in WITH_A_SIGN:
            assert normalize(f"x{ch}x") == f"x{key}x", ch


def test_the_tables_hold_what_nothing_else_folds():
    for ch, base in tables._LATIN_LETTERS.items():
        assert ch == ch.lower() and base.isascii() and base.isalpha(), ch
        assert unicodedata.normalize("NFKD", ch) == ch
        assert ch not in tables._LATIN_2026_FOLD
    for ch, base in tables._CYRILLIC_LETTERS.items():
        assert ch == ch.lower() and base.isascii() and base.isalpha(), ch
        assert ch not in tables._CYRILLIC_FOLD


#: The alphabets whose letters the key keeps, in lower case.
CYRILLIC_ALPHABETS = {
    "Karakalpak": "аәбвгғдеёжзийкқлмнңоөпрстуүўфхҳцчшщъыьэюя",
    "Kazakh": "аәбвгғдеёжзийкқлмнңоөпрстуұүфхһцчшщъыіьэюя",
    "Kyrgyz": "абвгдеёжзийклмнңоөпрстуүфхцчшщъыьэюя",
    "Tatar": "аәбвгдеёжҗзийклмнңоөпрстуүфхһцчшщъыьэюя",
    "Bashkir": "абвгғдҙеёжзийкҡлмнңоөпрсҫтуүфхһцчшщъыьэәюя",
    "Tajik": "абвгғдеёжзиӣйкқлмнопрстуӯфхҳчҷшъэюя",
    "Ukrainian": "абвгґдеєжзиіїйклмнопрстуфхцчшщьюя",
    "Belarusian": "абвгдеёжзійклмнопрстуўфхцчшыьэюя",
    "Serbian": "абвгдђежзијклљмнњопрстћуфхцчџш",
}


@pytest.mark.parametrize("name", CYRILLIC_ALPHABETS)
def test_the_letters_of_an_alphabet_are_kept(name):
    for ch in CYRILLIC_ALPHABETS[name]:
        for letter in (ch, ch.upper()):
            assert bool(normalize(letter)) == (ch not in "ъь"), letter
            assert " " not in normalize(f"x{letter}x"), letter


def test_the_cyrillic_table_is_the_letters_of_those_alphabets():
    letters = set("".join(CYRILLIC_ALPHABETS.values())) - set(tables._CYRILLIC_FOLD)
    assert set(tables._CYRILLIC_LETTERS) == letters | {"ѐ", "ѝ"}


def test_the_other_cyrillic_letters_are_dropped_as_before():
    """The historic ones (c0327: aѫb), and those of alphabets the table has not."""
    dropped = []
    for ch in map(chr, range(0x0400, 0x0530)):
        low = ch.lower()
        if not ch.isalpha() or low in tables._CYRILLIC_FOLD or low in tables._CYRILLIC_LETTERS:
            continue
        assert normalize(f"a{ch}b") == "ab", ch
        dropped.append(ch)
    assert set("ѡѣѥѧѩѫѭѯѱѳѵѷѹѻѽѿҁ") <= set(dropped)


def test_fold_cyrillic_is_as_it_was():
    """normalize() folds the new letters by itself; fold_cyrillic() still drops them."""
    for ch in tables._CYRILLIC_LETTERS:
        assert fold_cyrillic(f"a{ch}b") == "ab", ch
    assert fold_cyrillic("нөкис") == "nkis"


# --- B: the golden file -----------------------------------------------------------------------

#: The inputs of 0.9.0 whose key changes: (key at 0.9.0, key at 0.10.0).
OLD_INPUTS_CHANGED = {
    "c0936": ("", "a"),  # ә
    "c0937": ("", "o"),  # ө
    "c0938": ("", "u"),  # ү
    "c0939": ("", "n"),  # ң
    "c0940": ("nkis", "nokis"),  # Нөкис
    "c0941": ("ke", "ake"),  # әке
    "c0942": ("y", "uy"),  # үй
    "c0943": ("qoir", "qonir"),  # қоңыр
    "c0944": ("", "a"),  # á
    "c0945": ("", "o"),  # ó
    "c0946": ("", "u"),  # ú
    "c0947": ("", "n"),  # ń
    "c0948": ("", "i"),  # ı
    "c0949": ("n kis", "nokis"),  # Nókis
    "c0950": ("ke", "ake"),  # áke
    "c0951": ("y", "uy"),  # úy
    "c0952": ("qo r", "qonir"),  # qońır
}


def _golden(name: str) -> dict:
    return json.loads((REPO / "golden" / name).read_bytes().decode("utf-8"))


def test_golden_0_10_0_is_0_9_0_but_for_17_keys():
    old, new = _golden("golden-0.9.0.json"), _golden("golden-0.10.0.json")
    assert old["rules_version"] == new["rules_version"] == "uz-2026-alphabet+project-2026.12.6"
    changed = {}
    for n in range(1, 1319):
        case_id = f"c{n:04d}"
        a, b = old["results"][case_id], new["results"][case_id]
        assert set(a) == set(b), case_id
        fields = [field for field in a if a[field] != b[field]]
        if fields:
            assert fields == ["normalize"], case_id
            changed[case_id] = (a["normalize"], b["normalize"])
    assert changed == OLD_INPUTS_CHANGED
    assert (old["tags"], old["scripts"]) == (new["tags"], new["scripts"])


#: The new inputs, c1319-c1351, with their keys at 0.10.0.
NEW_INPUTS = [
    ("No'kis", "nokis"), ("qon'i'r", "qonir"),
    ("Jańalıqlar", "janaliqlar"), ("Jan'ali'qlar", "janaliqlar"), ("Жаңалықлар", "janaliqlar"),
    ("Tiykarǵı", "tiykargi"), ("Tiykarg'i'", "tiykargi"), ("Тийкарғы", "tiykargi"), ("Tiykarģı", "tiykargi"),
    ("Qońırat", "qonirat"), ("Qon'i'rat", "qonirat"), ("Қоңырат", "qonirat"),
    ("Taxtakópir", "taxtakopir"), ("Taxtako'pir", "taxtakopir"), ("Тахтакөпир", "taxtakopir"),
    ("LATÍN JAZÍWÍNA", "latin jaziwina"),
    ("José", "jose"), ("Işık", "ishik"), ("İzmir", "izmir"), ("Kraków", "krakow"), ("Łódź", "lodz"),
    ("Zürich", "zurich"), ("café", "cafe"), ("Ñandú", "nandu"), ("Øresund", "oresund"), ("Straße", "strasse"),
    ("Ærø", "aero"), ("Đorđević", "dordevic"), ("Þór", "thor"), ("Azərbaycan", "azarbaycan"),
    ("Өскемен", "oskemen"), ("Өзгөн", "ozgon"), ("ґанок", "ganok"),
]
#: The new inputs that 0.9.0 gives the same key: the Karakalpak of 1995, whose
#: apostrophes it dropped too, and a Cyrillic word of letters Uzbek text has (ы).
SAME_AT_0_9_0 = {"No'kis", "qon'i'r", "Jan'ali'qlar", "Tiykarg'i'", "Тийкарғы", "Qon'i'rat", "Taxtako'pir"}


def test_the_new_golden_inputs():
    cases = [case for case in _golden("inputs.json")["cases"] if int(case["id"][1:]) > 1318]
    assert [case["id"] for case in cases] == [f"c{n}" for n in range(1319, 1352)]
    assert [case["text"] for case in cases] == [text for text, _ in NEW_INPUTS]
    assert all(len(case["tags"]) == 2 and case["tags"][0] == "normalize-letters" for case in cases)


def test_the_new_inputs_differ_from_0_9_0_in_normalize_only():
    old, new = _golden("golden-0.9.0.json")["results"], _golden("golden-0.10.0.json")["results"]
    same = set()
    for n, (text, key) in enumerate(NEW_INPUTS, start=1319):
        a, b = old[f"c{n}"], new[f"c{n}"]
        assert b["normalize"] == key, text
        assert {field for field in a if a[field] != b[field]} <= {"normalize"}, text
        if a["normalize"] == key:
            same.add(text)
    assert same == SAME_AT_0_9_0
