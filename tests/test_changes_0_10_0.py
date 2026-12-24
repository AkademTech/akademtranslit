"""Changes in 0.10.0.

A. ``normalize``: a letter that Uzbek does not have becomes the ASCII letter
   nearest to it, where 0.9.0 left a gap (Cyrillic) or a space that split the
   word (Latin): ``Nókis`` was ``n kis`` and ``Нөкис``
   ``nkis``, and both are ``nokis`` now.

   * Latin: NFKD takes the diacritics off, and ``normalize._LATIN_LETTERS``
     has the letters it does not take apart (``ı ø æ œ ß đ ð þ ł ħ ŋ ĸ ŧ ə``,
     and those of Latin Extended-B and IPA Extensions that an alphabet writes:
     ``ɓ ɗ ƙ ɛ ɔ ʒ``...). The letters of the 2026 alphabet, and their other
     input forms, are read as Uzbek before that, as they were: ``ş`` is
     ``sh``, ``ç`` ``ch``.
   * Cyrillic: the letters of every living alphabet. One that is a letter and
     a mark is that letter (Chuvash ``ӑ``, Altai ``ӧ``), the others are in
     ``normalize._CYRILLIC_LETTERS`` (``ә ң ӕ ҕ``). The historic letters are
     dropped as before; ``ў`` is the Uzbek letter, ``o``, in any text.
   * A combining mark that no letter takes (the stress of ``то́шкент``, the dot
     that ``İ`` has in lower case) goes, and does not split the word; so do
     the signs of romanization and of stress, and the letters of the glottal
     stop and of ayn (``normalize._SIGNS``: ``Qurʾān``, ``Qurʔān``, ``p′yer``).

   A Karakalpak word has one key in the Latin alphabet of 2016, in the one of
   1995 (with apostrophes) and in Cyrillic. ``fold_cyrillic`` and every other
   function are as they were, and so are the keys of Uzbek words.

B. ``validate``: a word with ``İ`` (U+0130) is not ``decomposed``. ``İ`` in
   lower case is ``i`` and a combining dot, so the suggestion came out as
   ``I`` and the dot, and differed from the word, which is in NFC.

C. The golden file: on c0001-c1318, 0.10.0 differs from 0.9.0 in
   ``normalize`` only, and only on 18 inputs: the 17 Karakalpak ones,
   c0936-c0952, and c1188, with a Cyrillic ``Ӧ``. 56 new inputs, c1319-c1374:
   46 tagged ``normalize-letters`` (Karakalpak words in the three alphabets,
   foreign names and words, Cyrillic of other languages, three signs of
   romanization) and 10 tagged ``normalize-signs`` (the other signs).

``js/test/changes-0.10.0.test.js`` has the same tables for the JavaScript
port.
"""

from __future__ import annotations

import importlib
import json
import unicodedata
from pathlib import Path

import pytest

from akademtranslit import (
    convert,
    fold_cyrillic,
    fold_homoglyphs,
    migration_report,
    normalize,
    normalize_apostrophes,
    validate,
    validate_counts,
)
from akademtranslit.tables import APOSTROPHE_VARIANTS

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
    # Latin Extended-B and IPA Extensions.
    ("Ɓamako", "bamako"),
    ("bɔgɔlanfini", "bogolanfini"),  # Bambara
    ("Eʋegbe", "evegbe"),  # Ewe
    ("Fɔ̀ngbè", "fongbe"),  # Fon: ɔ and a grave accent do not compose
    ("sääʹmǩiõll", "saamkioll"),  # Skolt Sami
    ("ǯ Ǯ ʒ Ʒ", "z z z z"),  # NFKD makes ǯ an ʒ, which is in the table
    ("Oƣuz", "oguz"),  # the Turkic Latin alphabets of the 1930s
    ("Ⱪǝxⱪǝr", "kexker"),  # the Uyghur one of 1965-1982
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
    ("чӑваш", "chavash"),  # Chuvash
    ("Ҫӗнӗ Шупашкар", "sene shupashkar"),
    ("јаҥы кӧл", "jani kol"),  # Altai
    ("чӱрек", "churek"),  # Khakas
    ("өңнүк", "onnuk"),  # Tuvan
    ("Аҕа дойду", "aga doydu"),  # Yakut
    ("күһүн", "kuhun"),
    ("ӱжара", "ujara"),  # Meadow Mari
    ("ӹлӹмӓш", "ilimash"),  # Hill Mari
    ("кӧч", "koch"),  # Komi
    ("ӟеч ӝыт", "zech jit"),  # Udmurt
    ("ӵукна", "chukna"),
    ("Хөвсгөл", "xovsgol"),  # Mongolian
    ("Улаан-Үдэ", "ulaan ude"),  # Buryat
    ("җирһл", "jirhl"),  # Kalmyk
    ("Дзӕуджыхъӕу", "dzaeudjixaeu"),  # Ossetian
    ("Аԥсны", "apsni"),  # Abkhaz
    ("Аҧсны", "apsni"),
    ("Аҟәа", "aqaa"),
    ("Гәдоуҭа", "gadouta"),
    ("ѕвезда", "dzvezda"),  # Macedonian
    ("куќа", "kuka"),
    ("Соьлжа-ГӀала", "solja gala"),  # Chechen
    ("мацӀ", "mats"),  # Avar
    ("Ҝәнҹә", "ganja"),  # Azerbaijani
    ("ӂер", "jer"),  # Moldovan
    ("ԝәлат", "walat"),  # Kurdish
    ("ӄораӈы", "qorani"),  # Chukchi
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


def test_a_look_alike_is_read_as_the_letter_it_is():
    """A Cyrillic ѕ typed for s is the Macedonian letter; fold_homoglyphs, run
    first, writes the s (README)."""
    assert normalize("To" + chr(0x0455) + "hkent") == "todzhkent"
    assert normalize(fold_homoglyphs("To" + chr(0x0455) + "hkent")) == "toshkent"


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


#: The signs that are letters to Unicode: the half rings, the reversed comma,
#: the glottal stops and the reversed ones, in both cases where they have two,
#: the modifier primes and the stress lines. U+02B9 MODIFIER LETTER PRIME is an
#: apostrophe variant, so it went before 0.10.0 too.
SIGNS = "\u02be\u02bf\u02bd\u02c0\u02c1\u0294\u0295\u0241\u0242\u02b9\u02ba\u02c8\u02cc"
#: PRIME and DOUBLE PRIME, which are punctuation.
PRIMES = "\u2032\u2033"
TRIPLE_PRIME = "\u2034"

# (text, key).
SIGN_WORDS = [
    ("Qurʔān", "quran"), ("Qurʽān", "quran"), ("Qurˀān", "quran"), ("Qurˁān", "quran"),
    ("Saʕīd", "said"),
    ("p′yer", "pyer"),
    ("ob″yekt", "obyekt"),
    ("5′10″", "510"),  # as 5'10 is
    ("ɂa", "a"), ("aɂa", "aa"), ("Ɂa", "a"), ("AɁA", "aa"),
    ("ʔalif va ʕayn", "alif va ayn"),
    ("5′ 10″ va 3‴", "5 10 va 3"),
]


@pytest.mark.parametrize("text, key", SIGN_WORDS)
def test_a_sign_of_romanization_does_not_split_a_word(text, key):
    assert normalize(text) == normalize(text.upper()) == normalize(text.lower()) == key
    assert normalize(key) == key


@pytest.mark.parametrize("word, key", [("shahar", "shahar"), ("шаҳар", "shahar"), ("Kitobxon", "kitobxon"), ("КИТОБХОН", "kitobxon")])
def test_a_sign_at_each_place_of_a_word(word, key):
    """Before the first letter, between any two and after the last: the word is
    one, and only the sign is gone."""
    for sign in SIGNS + PRIMES + TRIPLE_PRIME:
        for i in range(len(word) + 1):
            text = word[:i] + sign + word[i:]
            assert normalize(text) == key, (text, ascii(sign))
            assert normalize(f"bir {text} bor") == f"bir {key} bor", (text, ascii(sign))


def test_the_primes_are_one_sign_each_number_of_times():
    """NFKC makes ″ two ′, ‴ three and ⁗ four. They are punctuation, so between
    the letters of a Cyrillic word they act as two ASCII apostrophes do, not as
    one ʼ: the е after them is read as at the start of a word, ye, which is how
    a word with ъ or ь there is read."""
    for place in ("_", "_olim_", "Qur_on", "Қур_он", "_салом_", "_Ер", "ма_ед", "ма_цал", "ис_ҳоқ", "_ _", "об_ект"):
        keys = {normalize(place.replace("_", prime)) for prime in ("′", "″", "′′", "‴", "′′′", "⁗", "′′′′", "''")}
        assert len(keys) == 1, (place, keys)
    assert normalize("об″ект") == normalize("объект") == normalize("ob″yekt") == "obyekt"
    assert normalize("П′ер") == normalize("Пьер") == normalize("P′yer") == "pyer"
    assert normalize("ма′ед") == "mayed"
    assert normalize("маʼед") == normalize("маʔед") == "maed"


def test_what_nfkc_makes_a_sign_goes_too():
    """U+02E4 MODIFIER LETTER SMALL REVERSED GLOTTAL STOP is ʕ in NFKC."""
    assert unicodedata.normalize("NFKC", "\u02e4") == "\u0295"
    assert normalize("t\u02e4ab") == "tab"


def test_a_sign_goes_as_an_apostrophe_does():
    assert set(SIGNS + PRIMES) == tables._SIGNS | {"\u02b9"}
    assert not tables._SIGNS & tables._MARKS
    assert normalize("Qurʾān") == "quran"
    assert normalize("ʿAlī") == "ali"
    assert normalize("Pʹyer") == "pyer"
    assert normalize("obʺekt") == "obekt"
    assert normalize("ˈToshˌkent") == "toshkent"
    for sign in SIGNS:
        # Alone, at each place of a word, in both scripts: what ʼ gives.
        for text in ("_", "_olim_", "Qur_on", "Қур_он", "_салом_", "_Ер", "ма_ед", "ма_цал", "ис_ҳоқ", "_ _"):
            assert normalize(text.replace("_", sign)) == normalize(text.replace("_", "ʼ")), (text, ascii(sign))
        assert normalize(f"Қур{sign}он") == normalize("Қуръон") == "quron"


def test_the_signs_are_as_they_were_in_every_other_function():
    """Only U+02B9 is an apostrophe variant: the conversion reads it as ʼ, and
    leaves the signs of normalize() as they are."""
    assert set(SIGNS + PRIMES) & set(APOSTROPHE_VARIANTS) == {"\u02b9"}
    assert convert("ma\u02b9no", "latin_1995", "latin_1995") == normalize_apostrophes("ma\u02b9no") == "maʼno"
    for sign in tables._SIGNS:
        text = f"ma{sign}no"
        assert convert(text, "latin_1995", "latin_1995") == normalize_apostrophes(text) == text


# --- A: every letter, as a property -----------------------------------------------------------

#: Latin-1 Supplement, Latin Extended-A and Extended-B, Latin Extended Additional.
LATIN_BLOCKS = ((0x0080, 0x00FF), (0x0100, 0x017F), (0x0180, 0x024F), (0x1E00, 0x1EFF))

#: NFKC writes these as l and a middle dot, which is a space in the key.
WITH_A_SIGN = "Ŀŀ"

#: Latin Extended-B and IPA Extensions: the blocks of which the table has the
#: letters with a capital.
TABLE_BLOCKS = ((0x0180, 0x024F), (0x0250, 0x02AF))

#: But not these, with no one ASCII letter near them: tone letters, ezh
#: reversed, hwair, yogh, turned letters. They are a space, as before. ƛ and ɤ
#: have a capital since Unicode 16 (Python 3.14, Node). The glottal stop ɂ is a
#: sign (SIGNS): it gives nothing.
NO_ASCII_LETTER = "ƅƨƽƹƕȝɒɥɯʇʌʞƛɤ"
CLICKS = "ǀǁǂǃ"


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
    assert (len(LATIN_LETTERS), len(TABLE_LETTERS)) == (510, 128)
    for ch in LATIN_LETTERS + TABLE_LETTERS:
        key = normalize(ch)
        assert key and key.isascii() and key.isalpha() and key == key.lower(), ch
        assert normalize(ch.upper()) == normalize(ch.lower()) == key, ch
        assert normalize(unicodedata.normalize("NFD", ch)) == key, ch
        if ch not in WITH_A_SIGN:
            assert normalize(f"x{ch}x") == f"x{key}x", ch


def test_every_letter_that_an_alphabet_writes_is_kept():
    """Latin Extended-B and IPA Extensions: each letter with a capital is one
    word with the letters beside it, but the ones of NO_ASCII_LETTER; the
    glottal stop is one of SIGNS."""
    kept = 0
    for first, last in TABLE_BLOCKS:
        for ch in map(chr, range(first, last + 1)):
            if ch.lower() == ch.upper() or ch.lower() in NO_ASCII_LETTER:
                continue
            if ch in SIGNS:
                assert normalize(f"x{ch}x") == "xx", ch
                continue
            key = normalize(f"x{ch}x")
            assert key.isascii() and key.isalpha() and len(key) > 2, ch
            kept += 1
    assert kept == 205
    for ch in NO_ASCII_LETTER + CLICKS:
        assert normalize(f"x{ch}x") == "x x", ch


def test_the_tables_hold_what_nothing_else_folds():
    for ch, base in tables._LATIN_LETTERS.items():
        assert ch == ch.lower() and base.isascii() and base.isalpha(), ch
        assert unicodedata.normalize("NFKD", ch) == ch
        assert ch not in tables._LATIN_2026_FOLD
    for ch, base in tables._CYRILLIC_LETTERS.items():
        assert ch == ch.lower() and base.isascii() and base.isalpha(), ch
        assert unicodedata.normalize("NFD", ch) == ch
        assert ch not in tables._CYRILLIC_FOLD


#: The alphabets whose letters the key keeps, in lower case. ҧ is the older form
#: of the Abkhaz ԥ.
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
    "Macedonian": "абвгдѓежзѕијклљмнњопрстќуфхцчџш",
    "Chuvash": "аӑбвгдеёӗжзийклмнопрсҫтуӳфхцчшщъыьэюя",
    "Altai": "абвгдјеёжзийклмнҥоӧпрстуӱфхцчшщъыьэюя",
    "Khakas": "абвгғдеёжзиійклмнңоӧпрстуӱфхцчӌшщъыьэюя",
    "Tuvan": "абвгдеёжзийклмнңоөпрстуүфхцчшщъыьэюя",
    "Yakut": "абвгҕдеёжзийклмнҥоөпрсһтуүфхцчшщъыьэюя",
    "Meadow Mari": "абвгдеёжзийклмнҥоӧпрстуӱфхцчшщъыьэюя",
    "Hill Mari": "аӓбвгдеёжзийклмноӧпрстуӱфхцчшщъыӹьэюя",
    "Komi": "абвгдеёжзиійклмноӧпрстуфхцчшщъыьэюя",
    "Udmurt": "абвгдеёжӝзӟиӥйклмноӧпрстуфхцчӵшщъыьэюя",
    "Mongolian": "абвгдеёжзийклмноөпрстуүфхцчшщъыьэюя",
    "Buryat": "абвгдеёжзийклмноөпрстуүфхһцчшщъыьэюя",
    "Kalmyk": "аәбвгһдеёжҗзийклмнңоөпрстуүфхцчшщъыьэюя",
    "Ossetian": "аӕбвгдеёжзийклмнопрстуфхцчшщъыьэюя",
    "Chechen": "абвгдеёжзийклмнопрстуфхцчшщъыьэюяӏ",
    "Abkhaz": "абвгӷдежзӡикқҟлмнопԥҧрстҭуфхҳцҵчҷҽҿшыҩџьә",
    "Azerbaijani": "абвгғдеәжзиыјкҝлмноөпрстуүфхһчҹш",
    "Moldovan": "абвгдежӂзийклмнопрстуфхцчшыьэюя",
    "Gagauz": "аӓбвгдеёжӂзийклмноӧпрстуӱфхцчшщъыьэюя",
    "Kurdish": "абвгдеәжзийклмноӧпрстуфхһчшщьэԛԝ",
}

#: Letters of smaller alphabets, not the alphabets: Juhuri, and the languages of
#: Siberia, the Far East and the North.
OTHER_CYRILLIC_LETTERS = "ԧ" "ӄӈӊԩӎҏӆԓԯҋԑӻӽӿ" "ӛӫӭ"

#: Signs: they give nothing, and do not split the word.
CYRILLIC_SIGNS = "ъьӏҍ"

#: What the key still drops: the letters of Church Slavonic and of Russian
#: before 1918, and those of alphabets of the 19th century and the 1920s (Komi,
#: Mordvin, Aleut, Chuvash, Ossetian).
HISTORIC = "ѡѣѥѧѩѫѭѯѱѳѵѷѹѻѽѿҁ" "ԁԃԅԇԉԋԍԏ" "ԕԗԙ" "ԟ" "ԡԣ" "ԫԭ"


@pytest.mark.parametrize("name", CYRILLIC_ALPHABETS)
def test_the_letters_of_an_alphabet_are_kept(name):
    assert len(set(CYRILLIC_ALPHABETS[name])) == len(CYRILLIC_ALPHABETS[name])
    for ch in CYRILLIC_ALPHABETS[name] + OTHER_CYRILLIC_LETTERS:
        for letter in (ch, ch.upper()):
            assert bool(normalize(letter)) == (ch not in CYRILLIC_SIGNS), letter
            assert " " not in normalize(f"x{letter}x"), letter


def test_a_letter_with_a_mark_is_the_letter():
    """ӑ is а and a breve. Not the letters that the Uzbek rules or
    _CYRILLIC_FOLD read whole: й is y, not i."""
    bases = tables._cyrillic_bases()
    assert "".join(sorted(bases)) == "ѐѝѷӂӑӓӗӛӝӟӣӥӧӫӭӯӱӳӵӹ"
    for ch, base in bases.items():
        assert normalize(f"x{ch}x") == normalize(f"x{ch.upper()}x") == normalize(f"x{base}x"), ch
    assert [normalize(ch) for ch in "йёўїѓќ"] == ["y", "yo", "o", "i", "g", "k"]


def test_the_cyrillic_table_is_the_letters_of_those_alphabets():
    letters = set("".join(CYRILLIC_ALPHABETS.values()) + OTHER_CYRILLIC_LETTERS)
    assert set(tables._CYRILLIC_LETTERS) == (
        letters - set(tables._CYRILLIC_FOLD) - set(tables._cyrillic_bases()) - set(CYRILLIC_SIGNS)
    )


def test_the_historic_cyrillic_letters_are_dropped_as_before():
    """c0327: aѫb. The whole list of what U+0400-U+052F has and the key has not."""
    dropped = {
        ch.lower() for ch in map(chr, range(0x0400, 0x0530)) if ch.isalpha() and normalize(f"a{ch}b") == "ab"
    }
    assert dropped == set(HISTORIC) | set(CYRILLIC_SIGNS)


def test_fold_cyrillic_is_as_it_was():
    """normalize() folds the new letters by itself; fold_cyrillic() still drops them."""
    for ch in tables._CYRILLIC_LETTERS:
        assert fold_cyrillic(f"a{ch}b") == "ab", ch
    assert fold_cyrillic("нөкис") == "nkis"


# --- B: validate and İ ------------------------------------------------------------------------

DOT = "\u0307"  # COMBINING DOT ABOVE


@pytest.mark.parametrize("orthography", ["latin_1995", "latin_2026"])
def test_a_word_with_a_dotted_capital_i_is_not_decomposed(orthography):
    for text in ("İzmir", "İ", "İSTANBUL", "İZMİR", "Antalya va İzmir", "TiKİ"):
        assert unicodedata.normalize("NFC", text) == text
        assert validate(text, orthography) == [], text
        assert validate_counts(text, orthography) == {}, text
    # The tutuq belgisi of such a word is right: it was a wrong-mark.
    assert validate("İsmaʼil", orthography) == []


def test_a_word_with_a_dotted_capital_i_keeps_its_other_findings():
    """Their suggestion is in NFC too: it had I and the dot."""
    assert validate("I" + DOT + "zmir", "latin_2026") == [(0, 2, "decomposed", "İ")]
    assert validate("İsmo'il", "latin_1995") == [(0, 7, "mark-form", "İsmoʻil")]
    assert validate("İsma'il", "latin_1995") == [(0, 7, "mark-form", "İsmaʼil")]
    assert validate("İshoq", "latin_2026") == [(0, 5, "digraph", "İşoq")]
    assert validate("İşoq", "latin_1995") == [(0, 4, "latin-2026-word", "İshoq")]
    # KELVIN SIGN: NFC does change this word.
    assert validate(chr(0x212A) + "İLO", "latin_2026") == [(0, 4, "decomposed", "KİLO")]


def test_the_migration_report_of_a_dotted_capital_i():
    report = migration_report("İzmir")
    assert (report["check"], report["changed"], report["round_trip"], report["result"]) == ([], 0, True, "İzmir")


# --- C: the golden file -----------------------------------------------------------------------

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
    "c1188": ("zbekiston", "ozbekiston"),  # Ӧzbekiston, with a Cyrillic Ӧ
}


def _golden(name: str) -> dict:
    return json.loads((REPO / "golden" / name).read_bytes().decode("utf-8"))


def test_golden_0_10_0_is_0_9_0_but_for_18_keys():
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


#: The new inputs, c1319-c1374, with their keys at 0.10.0.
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
    ("чӑваш", "chavash"), ("јаҥы кӧл", "jani kol"), ("Аҕа дойду", "aga doydu"), ("Дзӕуджыхъӕу", "dzaeudjixaeu"),
    ("Аԥсны", "apsni"), ("ѕвезда", "dzvezda"), ("Соьлжа-ГӀала", "solja gala"), ("Хөвсгөл", "xovsgol"),
    ("Qurʾān", "quran"), ("ʿAlī", "ali"), ("Pʹyer", "pyer"), ("Ɓamako", "bamako"), ("bɔgɔlanfini", "bogolanfini"),
    # normalize-signs: each sign in a word.
    ("Qurʔān", "quran"), ("maʕnā", "mana"), ("Qurʽān", "quran"), ("Qurˀān", "quran"), ("Qurˁān", "quran"),
    ("p′yer", "pyer"), ("ob″yekt", "obyekt"), ("AɁA", "aa"), ("aɂa", "aa"), ("5′10″", "510"),
]
#: The new inputs that 0.9.0 gives the same key: the Karakalpak of 1995, whose
#: apostrophes it dropped too, a Cyrillic word of letters Uzbek text has (ы),
#: the palochka, which it dropped, and U+02B9, an apostrophe variant.
SAME_AT_0_9_0 = {
    "No'kis", "qon'i'r", "Jan'ali'qlar", "Tiykarg'i'", "Тийкарғы", "Qon'i'rat", "Taxtako'pir",
    "Соьлжа-ГӀала", "Pʹyer",
}


def test_the_new_golden_inputs():
    cases = [case for case in _golden("inputs.json")["cases"] if 1318 < int(case["id"][1:]) < 1375]
    assert [case["id"] for case in cases] == [f"c{n}" for n in range(1319, 1375)]
    assert [case["text"] for case in cases] == [text for text, _ in NEW_INPUTS]
    assert all(len(case["tags"]) == 2 for case in cases)
    assert [case["tags"][0] for case in cases] == ["normalize-letters"] * 46 + ["normalize-signs"] * 10


def test_the_new_inputs_differ_from_0_9_0_in_normalize_and_validate_only():
    """validate on İzmir (c1337) only, and there the finding is gone."""
    old, new = _golden("golden-0.9.0.json")["results"], _golden("golden-0.10.0.json")["results"]
    same = set()
    for n, (text, key) in enumerate(NEW_INPUTS, start=1319):
        a, b = old[f"c{n}"], new[f"c{n}"]
        assert b["normalize"] == key, text
        others = {field: (a[field], b[field]) for field in a if a[field] != b[field] and field != "normalize"}
        assert others == ({
            "validate_latin_1995": ([[0, 5, "decomposed", "I" + DOT + "zmir"]], []),
            "validate_latin_2026": ([[0, 5, "decomposed", "I" + DOT + "zmir"]], []),
        } if text == "İzmir" else {}), text
        if a["normalize"] == key:
            same.add(text)
    assert same == SAME_AT_0_9_0
