"""Spelling suggestions (0.5.0): akademtranslit.spelling.

The list of words is a small one written for the tests; the library ships
none.
"""

from __future__ import annotations

import pytest

from akademtranslit import (
    Budget,
    Change,
    Mistakes,
    Protect,
    Suggestion,
    WordList,
    apply_spelling,
    cyrillic_spelling,
    spelling,
    suggest_marks,
    suggest_near,
    suggest_spelling,
    suggest_x_h,
)
from timing import linear

WORDS = WordList([
    "patsiyent", "nitroglitserin", "braxiotsefal", "aʼzo", "taʼqib", "taʼmirlash", "maʼlumot", "reyestr",
    "poeziya", "duel", "statut", "status", "kitob",
])


def suggestions(text: str, words: WordList = WORDS, **options) -> dict:
    return {item.word: item.suggestions for item in suggest_spelling(text, words, **options)}


# --- WordList --------------------------------------------------------------------------


def test_word_list():
    words = WordList(["Kitob", "a'zo", "aʼzo", "O'zbek", "oddiy soʻz", "", "  daftar  "])
    assert len(words) == 4 and words.skipped == 1
    assert list(words) == ["aʼzo", "daftar", "kitob", "oʻzbek"]
    assert "KITOB" in words and "a’zo" in words and "oʻzbek" in words
    assert "oddiy soʻz" not in words and 5 not in words
    assert repr(words) == "<WordList: 4 words>"


def test_word_list_from_a_file(tmp_path):
    # The caller opens the file; the library reads the lines it is given.
    path = tmp_path / "words.txt"
    path.write_text("# a comment\nkitob\n\nTaʼqib\r\nikki soʻz\n  \n#\n", encoding="utf-8")
    with open(path, encoding="utf-8") as f:
        words = WordList.from_file(f)
    assert list(words) == ["kitob", "taʼqib"] and words.skipped == 1
    # Any lines will do: a list, a generator, io.StringIO.
    import io

    assert list(WordList.from_file(["kitob\n", "# x\n", "Daftar"])) == ["daftar", "kitob"]
    assert list(WordList.from_file(line for line in ("kitob",))) == ["kitob"]
    assert list(WordList.from_file(io.StringIO("kitob\ntaʼqib\n"))) == ["kitob", "taʼqib"]


def test_word_list_from_a_file_takes_no_path(tmp_path):
    path = tmp_path / "words.txt"
    path.write_text("kitob\n", encoding="utf-8")
    for given in (path, str(path), b"words.txt"):
        with pytest.raises(TypeError, match="not a path"):
            WordList.from_file(given)
    # A file opened in binary mode gives bytes, not words.
    with open(path, "rb") as f, pytest.raises(TypeError):
        WordList.from_file(f)


def test_word_lists_together():
    a, b = WordList(["kitob", "ikki soʻz"]), WordList(["daftar"])
    assert list(a | b) == list(WordList.union(a, b)) == list(a.union(b)) == ["daftar", "kitob"]
    assert (a | b).skipped == 1
    assert len(WordList.union(a, b, WordList(["qalam"]))) == 3


def test_word_list_takes_strings():
    with pytest.raises(TypeError):
        WordList("kitob")
    with pytest.raises(TypeError):
        WordList(["kitob", 1])
    with pytest.raises(TypeError):
        suggest_spelling("kitob", ["kitob"])


@pytest.mark.parametrize("word, known", [
    ("kitob", True),
    ("Kitoblar", True),
    ("kitoblarimizdan", True),
    ("kitobcha", False),  # cha is no suffix here
    ("aʼzolar", True),
    ("a'zolar", True),
    ("azolar", False),
    ("statusi", True),
    ("kit", False),
])
def test_known(word, known):
    assert WORDS.known(word) is known


# --- suggest_spelling -------------------------------------------------------------------


@pytest.mark.parametrize("word, suggested, rules", [
    ("patsient", "patsiyent", ("ye",)),
    ("patsientga", "patsiyentga", ("ye",)),
    ("nitrogliserin", "nitroglitserin", ("ts",)),
    ("braxiosefal", "braxiotsefal", ("ts",)),
    ("reestri", "reyestri", ("ye",)),
    ("taqib", "taʼqib", ("tutuq",)),
    ("azolar", "aʼzolar", ("tutuq",)),
    ("azolarning", "aʼzolarning", ("tutuq",)),
    ("Patsient", "Patsiyent", ("ye",)),
    ("PATSIENT", "PATSIYENT", ("ye",)),
])
def test_a_suggestion(word, suggested, rules):
    found = suggest_spelling(word, WORDS)
    assert found == [Suggestion(0, len(word), word, (suggested,), rules)]


@pytest.mark.parametrize("word", ["poeziya", "duel", "kitoblar", "statusi", "azo"])
def test_no_suggestion(word):
    assert suggest_spelling(word, WORDS) == []


def test_a_short_word_and_the_tutuq():
    # azo has three letters: the tutuq is tried only from tutuq_min_length.
    assert suggestions("azo") == {}
    assert suggestions("azo", tutuq_min_length=3) == {"azo": ("aʼzo",)}
    assert suggestions("taqib", tutuq_min_length=6) == {}


def test_a_fix_in_a_suffix_is_not_suggested():
    # Without status in the list, statusi is unknown; statutsi would be statut + si,
    # the fix ts in the suffix.
    assert suggestions("statusi", WordList(["statut", "kitob"])) == {}
    assert suggestions("statuslari", WordList(["statut"])) == {}


def test_what_is_not_checked():
    text = "https://x.uz/patsient patsient@x.uz 2patsient patsient2 пациент şahar patsient Patsientchi wpatsient"
    found = suggest_spelling(text, WORDS)
    # Only the free word, and Patsientchi -> Patsiyentchi.
    assert [(item.word, item.suggestions) for item in found] == [
        ("patsient", ("patsiyent",)),
        ("Patsientchi", ("Patsiyentchi",)),
    ]
    # A term is protected; so, with protect=True, is a token.
    assert suggestions("patsient", protect=Protect(terms=("patsient",))) == {}
    assert suggestions("https://x.uz/patsient", protect=False) == {"patsient": ("patsiyent",)}


def test_a_word_with_a_letter_uzbek_does_not_have_is_not_checked():
    # The sign conversion keeps a word by (rules.foreign_word): c, w, and any
    # other Latin letter that Uzbek does not have.
    words = WordList(["pátsiyent", "patsiyent"])
    assert suggestions("pátsient Nókis patsient", words) == {"patsient": ("patsiyent",)}


def test_the_parts_of_a_hyphenated_word():
    found = suggest_spelling("patsient-taqib", WORDS)
    assert [(item.start, item.end, item.suggestions) for item in found] == [(0, 8, ("patsiyent",)), (9, 14, ("taʼqib",))]


def test_two_suggestions_and_two_fixes():
    words = WordList(["bayes", "baets", "taʼsiyer"])
    assert suggestions("baes", words) == {"baes": ("baets", "bayes")}
    assert suggest_spelling("baes", words)[0].rules == ("ts", "ye")
    # Two fixes in one word: tutuq and ye.
    assert suggest_spelling("tasier", words) == [Suggestion(0, 6, "tasier", ("taʼsiyer",), ("tutuq", "ye"))]


def test_suggestions_are_frozen_and_the_same_every_time():
    text = "Patsientga taqib, azolar va baes; PATSIENT"
    words = WORDS | WordList(["bayes", "baets"])
    first = suggest_spelling(text, words)
    assert first == suggest_spelling(text, words)
    assert [item.start for item in first] == sorted(item.start for item in first)
    with pytest.raises(AttributeError):
        first[0].word = "x"
    with pytest.raises(AttributeError):
        del first[0].word


@pytest.mark.parametrize("record, fields", [
    (Suggestion(0, 8, "patsient", ("patsiyent",), ("ye",)), ("start", "end", "word", "suggestions", "rules")),
    (Change(0, 8, "patsient", "patsiyent", "ye"), ("start", "end", "old", "new", "rule")),
])
def test_suggestion_and_change_are_records(record, fields):
    """As a frozen dataclass: fields by position or by name, ==, hash, repr,
    pickle and copy; immutable; no __dict__."""
    import copy
    import pickle

    cls = type(record)
    values = tuple(getattr(record, name) for name in fields)
    assert cls(**dict(zip(fields, values))) == record == cls(*values)
    assert record != cls(*values[:-1], "other") and record != values
    assert hash(record) == hash(cls(*values)) and len({record, cls(*values)}) == 1
    assert repr(record) == f"{cls.__name__}(" + ", ".join(f"{n}={v!r}" for n, v in zip(fields, values)) + ")"
    assert pickle.loads(pickle.dumps(record)) == record
    assert copy.copy(record) == record and copy.deepcopy(record) == record
    assert cls.__match_args__ == fields
    assert not hasattr(record, "__dict__")
    with pytest.raises(AttributeError):
        record.start = 1
    with pytest.raises(TypeError):
        cls(*values[:-1])
    assert Suggestion(0, 1, "a", ("b",), ("ye",)) != Change(0, 1, "a", "b", "ye")


# --- apply_spelling ---------------------------------------------------------------------


def test_apply_spelling():
    text = "Patsientga taqib, azolar va baes; PATSIENT. Kitob."
    words = WORDS | WordList(["bayes", "baets"])
    fixed, changes = apply_spelling(text, words)
    assert fixed == "Patsiyentga taʼqib, aʼzolar va baes; PATSIYENT. Kitob."
    assert changes == [
        Change(0, 10, "Patsientga", "Patsiyentga", "ye"),
        Change(11, 16, "taqib", "taʼqib", "tutuq"),
        Change(18, 24, "azolar", "aʼzolar", "tutuq"),
        Change(34, 42, "PATSIENT", "PATSIYENT", "ye"),
    ]
    # Each change is at its place in the text as given.
    assert all(text[c.start:c.end] == c.old for c in changes)
    assert apply_spelling(text, words) == (fixed, changes)


def test_apply_spelling_leaves_protected_spans_and_foreign_words():
    text = "https://x.uz/patsient wpatsient patsient"
    assert apply_spelling(text, WORDS)[0] == "https://x.uz/patsient wpatsient patsiyent"
    assert apply_spelling("", WORDS) == ("", [])
    assert apply_spelling("tasier", WordList(["taʼsiyer"])) == (
        "taʼsiyer", [Change(0, 6, "tasier", "taʼsiyer", "tutuq+ye")]
    )


def test_a_word_longer_than_any_of_the_list():
    """A suggestion needs a word of the list and its suffixes: a word longer
    than the longest and :data:`spelling.MAX_SUFFIXES` is not checked
    (0.12.0). The longest here is ``nitroglitserin``, 14 letters."""
    longest = 14 + spelling.MAX_SUFFIXES
    for times, checked in ((longest - 13) // 3, True), ((longest - 13) // 3 + 1, False):
        word = "nitrogliserin" + "siz" * times
        assert (len(word) <= longest) == checked
        assert suggestions(word) == ({word: ("nitroglitserin" + "siz" * times,)} if checked else {})
        assert apply_spelling(word, WORDS)[0] == ("nitroglitserin" + "siz" * times if checked else word)
    # The longest of two lists together, and an empty list.
    word = "patsient" + "siz" * 13
    assert suggestions(word, WordList(["patsiyent"])) == {word: ("patsiyent" + "siz" * 13,)}
    longer = "patsient" + "siz" * 15
    assert suggestions(longer, WordList(["patsiyent"])) == {}
    for words in (WordList(["patsiyent"]) | WordList(["a" * 20]), WordList(["a" * 20]).union(WordList(), WordList(["patsiyent"]))):
        assert suggestions(longer, words) == {longer: ("patsiyent" + "siz" * 15,)}
    assert suggest_spelling("patsient", WordList()) == [] == suggest_spelling("patsient", WordList() | WordList())
    # known() reads a word of any length.
    assert WORDS.known("kitob" + "siz" * 1000) and not WORDS.known("kitob" + "siz" * 1000 + "x")


def test_a_long_word_takes_linear_time():
    """A "word" of 100,000 letters took 20 s and 8 GB: each two of its fixes
    were tried."""

    def both(text):
        assert suggest_spelling(text, WORDS) == []
        assert not WORDS.known(text)

    for piece in ("a", "ae", "as", "nitrogliserin", "kitob", "chilik"):
        linear(lambda n: (piece * n)[:n], both, 50_000)


# --- mistakes (0.14.0) --------------------------------------------------------------------

MISTAKES = {
    "kitop": "kitob", "xol": "hol", "qishlok": "qishloq", "vazirliq": "vazirlik", "xechqachon": "hech qachon",
    "oʻqmoq": "oʻqimoq", "uzbekiston": "O'zbekiston", "xam": "ham", "Tugri": "toʻgʻri", "status": "status",
}


@pytest.mark.parametrize("word, right", [
    ("kitop", "kitob"), ("kitoplar", "kitoblar"), ("Kitoplar", "Kitoblar"), ("KITOPNING", "KITOBNING"),
    ("kitopi", "kitobi"), ("tugri", "toʻgʻri"), ("tugrisi", "toʻgʻrisi"),
    ("xamda", "hamda"), ("xolda", "holda"),
    # k, q and g after the right stem are not those after the wrong one
    ("qishlokdan", "qishloqdan"), ("qishlokka", "qishloqqa"), ("qishlogim", "qishlogʻim"),
    ("vazirliqqa", "vazirlikka"), ("vazirligʻi", "vazirligi"),
    # a verb, as its -moq word
    ("oʻqmoq", "oʻqimoq"), ("oʻqdi", "oʻqidi"), ("o'qmadingiz", "oʻqimadingiz"),
    # the capitals and the spaces of the table
    ("uzbekiston", "Oʻzbekiston"), ("uzbekistonda", "Oʻzbekistonda"), ("UZBEKISTONDA", "OʻZBEKISTONDA"),
    ("Xechqachon", "Hech qachon"),
])
def test_a_mistake_of_the_table(word, right):
    found = suggest_spelling(word, WORDS, mistakes=MISTAKES)
    assert found == [Suggestion(0, len(word), word, (right,), ("mistake",))]
    assert apply_spelling(word, WORDS, mistakes=MISTAKES) == (right, [Change(0, len(word), word, right, "mistake")])


def test_a_word_that_is_no_mistake():
    """A known word is one only if it is in the table itself; suffixes that make another
    word, and those that do not fit the right stem, are not read."""
    for word in ("kitob", "kitopxona", "oʻqib", "status", "statusi", "xama", "китоп", "kitöp"):
        assert suggest_spelling(word, WORDS, mistakes=MISTAKES) == [], word
    words = WORDS | WordList(["xoli", "bormoq"])
    assert suggestions("xoli xolni", words, mistakes=MISTAKES) == {"xolni": ("holni",)}
    assert suggestions("bordi", words, mistakes={"bor": "bo'r"}) == {}  # a form of bormoq
    assert suggestions("kitob", words, mistakes={"kitob": "daftar"}) == {"kitob": ("daftar",)}


def test_the_table_comes_before_the_fixes():
    assert suggestions("patsient taqib", mistakes={"patsient": "bemor"}) == {"patsient": ("bemor",), "taqib": ("taʼqib",)}
    text = "Kitoplar https://x.uz/kitop taqib-kitop 2kitop"
    assert apply_spelling(text, WORDS, mistakes=MISTAKES)[0] == "Kitoblar https://x.uz/kitop taʼqib-kitob 2kitop"
    for nothing in (None, {}):
        assert suggest_spelling(text, WORDS, mistakes=nothing) == suggest_spelling(text, WORDS)


def test_what_a_table_may_be():
    for mistakes in ("kitop", ["kitop"], {("kitop", "kitob")}, {"kitop": 1}, {1: "kitob"}, {"kitop": None}):
        with pytest.raises(TypeError, match="mistakes"):
            suggest_spelling("kitop", WORDS, mistakes=mistakes)
    for mistakes in ({"": "kitob"}, {"kitop": ""}, {"kitop": " "}):
        with pytest.raises(ValueError, match="empty"):
            suggest_spelling("kitop", WORDS, mistakes=mistakes)


# --- suggest_near (0.14.0) ------------------------------------------------------------------

NEAR = WordList([
    "hafta", "mutaxassis", "kutubxona", "yetkazmoq", "milliy", "universitet", "ijtimoiy", "kelmoq", "boʻlmoq", "kitob",
    "toʻgʻri", "shahar", "sanʼat", "qishloq", "patsiyent", "nitroglitserin", "taʼqib", "bahor", "xona", "obuna", "sud", "suv",
    "sut", "metall", "daftar", "keng",
])


@pytest.mark.parametrize("word, right", [
    ("xafta", "hafta"), ("Xaftada", "Haftada"), ("XAFTA", "HAFTA"), ("shaxarda", "shaharda"), ("shaxri", "shahri"),
    ("mutaxasis", "mutaxassis"), ("kutubxonna", "kutubxona"), ("etkazib", "yetkazib"), ("ijtimoi", "ijtimoiy"),
    ("patsient", "patsiyent"), ("nitrogliserin", "nitroglitserin"), ("taqib", "taʼqib"), ("sanat", "sanʼat"), ("obʼuna", "obuna"),
    ("kelyabdi", "kelyapti"), ("kelayapti", "kelyapti"), ("boʻmadi", "boʻlmadi"),
    ("kitop", "kitob"), ("kishloq", "qishloq"), ("toʻgri", "toʻgʻri"), ("to'g'iri", "toʻgʻri"), ("ken", "keng"),
    ("universtet", "universitet"), ("ijtimoy", "ijtimoiy"),
    ("daaftar", "daftar"), ("dafttar", "daftar"), ("dfatar", "daftar"), ("dafatr", "daftar"),
])
def test_a_near_spelling(word, right):
    assert suggest_near(word, NEAR, most=1) == [right]


def test_near_spellings_in_order():
    """By the kind of the mistake; of one kind, a word of the list before one with suffixes."""
    words = WordList(["hola", "xolla", "xala", "xoa", "xol"])
    assert suggest_near("xola", words, most=4) == ["hola", "xolla", "xala", "xoa"]
    assert suggest_near("xola", words) == ["hola", "xolla", "xala"]
    # masal + ga is tried before masalaga, and has more letters in its suffixes
    assert suggest_near("masalka", WordList(["masal", "masalqa"])) == ["masalqa", "masalga"]
    # Not near: a consonant that is missing, two mistakes, letters of another sound.
    for word in ("kitoga", "xattob", "sub", "kitodga"):
        assert suggest_near(word, NEAR) == [], word


def test_a_form_of_a_short_stem_is_known():
    """dedi is right with demoq in the list, and is suggested for nothing."""
    words = WordList(["demoq", "yemoq", "ot", "dekan", "didi", "oʻt", "tedi"])
    for word in ("dedi", "degan", "yeydi", "otlar", "Otlarga"):
        assert suggest_near(word, words) == [], word
    for word in ("ddedi", "dedii"):
        assert suggest_near(word, WordList(["demoq"])) == []
    assert suggestions("dedi", words, mistakes={"de": "da"}) == {}


def test_how_many():
    words = WordList(["kal", "qol", "gal", "qil", "qal"])
    every = suggest_near("kol", words, most=9)
    assert set(every) == {"qol", "kal"}
    assert suggest_near("kol", words, most=1) == every[:1] and suggest_near("kol", words) == every
    for most in (0, -1):
        with pytest.raises(ValueError):
            suggest_near("kol", words, most=most)
    for most in ("1", 1.0, None, True):
        with pytest.raises(TypeError):
            suggest_near("kol", words, most=most)


@pytest.mark.parametrize("word", [
    "hafta", "Haftalarda", "keldi", "keladi",  # known, the last two as forms of kelmoq
    "хафта", "xaftağa", "wafta", "xaftá", "xafta2", "xafta-xafta", "xafta kuni", "https://xafta.uz", "", "ʼ", " ", "-", "x", "b",
    "xafta" * 13,
])
def test_what_has_no_near_spelling(word):
    budget = Budget(1000)
    assert suggest_near(word, NEAR, budget=budget) == [] and budget.left == 1000


def test_a_budget_for_a_text():
    budget = Budget(100_000)
    alone = {}
    for word in ("xafta", "kitop", "kompyuter", "universtet"):
        before = budget.left
        assert suggest_near(word, NEAR, budget=budget) == suggest_near(word, NEAR)
        alone[word] = before - budget.left
    assert all(0 < spent < 120 for spent in alone.values())
    # Enough for a word and no more; one less, and it has no suggestion, nor has the next.
    for word, spent in alone.items():
        budget = Budget(spent)
        assert suggest_near(word, NEAR, budget=budget) == suggest_near(word, NEAR) and budget.left == 0
        budget = Budget(spent - 1)
        assert suggest_near(word, NEAR, budget=budget) == [] and budget.left == 0
        assert suggest_near("xafta", NEAR, budget=budget) == []
    # A number is for the one word.
    assert suggest_near("kitop", NEAR, budget=alone["kitop"]) == ["kitob"]
    assert suggest_near("kitop", NEAR, budget=alone["kitop"] - 1) == [] == suggest_near("kitop", NEAR, budget=0)
    assert repr(Budget(5)) == "Budget(5)"
    for left in ("5", 5.0, None, True):
        with pytest.raises(TypeError):
            Budget(left)
        if left is not None:
            with pytest.raises(TypeError):
                suggest_near("xafta", NEAR, budget=left)
    with pytest.raises(ValueError):
        Budget(-1)


def test_what_suggest_near_takes():
    for word in (None, 5, b"xafta"):
        with pytest.raises(TypeError, match="word must be a str"):
            suggest_near(word, NEAR)
    for words in (["hafta"], {"hafta"}, None):
        with pytest.raises(TypeError, match="must be a WordList"):
            suggest_near("xafta", words)


def test_the_spellings_that_are_tried():
    """Each once, not the word, and one mistake away; their number grows with the word's length."""
    for word in ("xafta", "mutaxasis", "oʻqituvchi", "gʻoʻza", "ʼa", "aa", "sanʼat", "shchsh", "a" * 64, "gʻ" * 32, "xh" * 32, "bcd" * 21):
        kinds = spelling._near(word)
        every = [one for kind in kinds for one in kind]
        assert len(kinds) == 4 and len(set(every)) == len(every) and word not in every and "" not in every
        assert all(abs(len(one) - len(word)) <= 2 for one in every)
        assert len(every) <= 14 * len(word) + 10


# --- the tutuq at any place, a table read once, marks and x for h (0.15.0) ----------------------

TUTUQS = WordList(["meʼyor", "taʼyin", "hayʼat", "sanʼat", "qalʼa", "juzʼiy", "masʼul", "sherʼiy", "taʼqib", "mavzuʼ", "asʼhob", "eʼlon"])


@pytest.mark.parametrize("word", list(TUTUQS))
def test_a_tutuq_left_out_at_any_place(word):
    for suffix in ("", "lar", "ning"):
        for wrong, right in ((word.replace("ʼ", "") + suffix, word + suffix), (word.replace("ʼ", "").upper(), word.upper())):
            assert suggest_near(wrong, TUTUQS)[:1] == [right]


def test_mistakes_read_once():
    table = dict(MISTAKES)
    ready = Mistakes(table)
    text = "Kitoplar qishlokka, tugrisi xolda; uzbekistonda oʻqdi"
    found = suggest_spelling(text, WORDS, mistakes=ready)
    assert found == suggest_spelling(text, WORDS, mistakes=table) and len(found) == 6
    assert apply_spelling(text, WORDS, mistakes=ready)[0] == "Kitoblar qishloqqa, toʻgʻrisi holda; Oʻzbekistonda oʻqidi"
    table["sinof"] = "sinov"
    assert suggest_spelling("sinof", WORDS, mistakes=ready) == [] and len(suggest_spelling("sinof", WORDS, mistakes=table)) == 1
    # A word that is its own right spelling is no mistake.
    assert len(ready) == len(MISTAKES) - 1 and repr(ready) == f"<Mistakes: {len(MISTAKES) - 1} words>"
    assert len(Mistakes({})) == 0 and suggest_spelling("Kitoplar", WORDS, mistakes=Mistakes({})) == []


def test_what_mistakes_takes():
    for table in (None, [("a", "b")], "kitop", {"kitop": 1}, {1: "kitob"}, Mistakes({"a": "b"})):
        with pytest.raises(TypeError, match="mistakes"):
            Mistakes(table)
    for table in ({"": "a"}, {"a": " "}):
        with pytest.raises(ValueError, match="empty"):
            Mistakes(table)


@pytest.mark.parametrize("word, right", [
    # the stem has another end before a suffix than in the table
    ("kitopi", "kitobi"), ("kitopim", "kitobim"), ("yurak", None), ("yuragi", "yuragi"), ("yurogi", "yuragi"), ("yurokka", "yurakka"),
    ("qishlogi", "qishlogʻi"), ("qishloki", "qishlogʻi"), ("qishloqi", None),
    ("xuquqi", "huquqi"), ("xuqugʻi", "huquqi"), ("xuquqqa", "huquqqa"),
    ("shaxri", "shahri"), ("shaxrimizda", "shahrimizda"), ("shaxarda", "shaharda"), ("ogli", "oʻgʻli"), ("ogilga", "oʻgʻilga"),
    ("Shaxrisabzda", "Shahrisabzda"),
])
def test_the_end_of_a_mistaken_stem(word, right):
    table = {"kitop": "kitob", "yurok": "yurak", "qishlok": "qishloq", "xuquq": "huquq", "shaxar": "shahar", "ogil": "oʻgʻil",
             "shaxrisabz": "Shahrisabz"}
    found = suggest_spelling(word, WordList(["yurak"]), mistakes=table)
    assert [one.suggestions for one in found] == ([(right,)] if right not in (None, word) else [])


MARKED = WordList([
    "toʻgʻri", "oʻzbek", "oʻquvchi", "oʻqimoq", "qishloq", "ogʻil", "oʻgʻil", "boʻlmoq", "yozmoq", "kitob", "huquq", "shahar", "bosh", "togʻ",
    "ota", "yoʻl", "yulmoq", "ortiq", "asʼhob", "haq", "yaxshi", "xohlamoq", "rahmat", "xursand", "maxsus", "choʻl", "oʻz", "oʻtmoq", "nusxa",
])


@pytest.mark.parametrize("word, found", [
    ("togri", ["toʻgʻri"]), ("toʻgri", ["toʻgʻri"]), ("to'gri", ["toʻgʻri"]), ("togʻri", ["toʻgʻri"]), ("ozbek", ["oʻzbek"]),
    ("Ozbeklarning", ["Oʻzbeklarning"]), ("OZBEK", ["OʻZBEK"]), ("oquvchilar", ["oʻquvchilar"]), ("oqidi", ["oʻqidi"]), ("boldi", ["boʻldi"]),
    ("qishlogi", ["qishlogʻi"]), ("togrirogi", ["toʻgʻrirogʻi"]), ("yozmogi", ["yozmogʻi"]), ("ogli", ["oʻgʻli"]), ("chol", ["choʻl"]),
    # both fit: the fewest marks first
    ("ogil", ["ogʻil", "oʻgʻil"]),
    # known, or no such word; a mark that is there stays
    ("toʻgʻri", []), ("ota", []), ("otalar", []), ("togʻlar", []), ("tokri", []), ("oʻrtiq", []), ("bosh", []), ("boʻsh", []),
    ("укувчи", ["ўқувчи"]), ("узбек", ["ўзбек"]), ("УЗБЕК", ["ЎЗБЕК"]), ("Узбеклар", ["Ўзбеклар"]), ("тугри", ["тўғри"]), ("тўгри", ["тўғри"]),
    ("кишлок", ["қишлоқ"]), ("кишлокка", ["қишлоққа"]), ("кишлоги", ["қишлоғи"]), ("тугрирок", ["тўғрироқ"]), ("ёзмокчи", ["ёзмоқчи"]),
    ("хукукий", []), ("хукук", ["ҳуқуқ"]), ("шахар", ["шаҳар"]), ("асхоб", ["асҳоб"]), ("хак", ["ҳақ"]), ("яхши", []), ("рахмат", ["раҳмат"]),
    # йу is no ю: йўл without its mark
    ("йул", ["йўл"]), ("йулда", ["йўлда"]), ("юлмоқ", []), ("юлмок", ["юлмоқ"]),
    # a stem of two letters
    ("узи", ["ўзи"]), ("узимизда", ["ўзимизда"]), ("ozlari", ["oʻzlari"]), ("утди", ["ўтди"]),
    # not one word of latin_1995 or of Cyrillic
    ("", []), ("o", []), ("у", []), ("töğri", []), ("togri-togri", []), ("togri2", []), ("togri bor", []), ("tоgri", []), ("тугрі", []),
    ("a" * 65, []), ("togri\u00ad", []),
])
def test_marks_left_out(word, found):
    assert suggest_marks(word, MARKED) == found
    for right in found:
        assert suggest_marks(right, MARKED) == []


@pytest.mark.parametrize("word, found", [
    ("raxmat", ["rahmat"]), ("Raxmatlar", ["Rahmatlar"]), ("RAXMAT", ["RAHMAT"]), ("hursand", ["xursand"]), ("shaxar", ["shahar"]), ("shaxri", ["shahri"]),
    ("xuquq", ["huquq"]), ("xuquqi", ["huquqi"]), ("mahsus", ["maxsus"]), ("hohladi", ["xohladi"]), ("xoxladi", ["xohladi"]), ("hoxladi", ["xohladi"]),
    ("asxob", ["asʼhob"]), ("yahshi", ["yaxshi"]),
    ("рахмат", ["раҳмат"]), ("ҳурсанд", ["хурсанд"]), ("Шахар", ["Шаҳар"]), ("ҳоҳлади", ["хоҳлади"]), ("яҳши", ["яхши"]),
    # known, or no such word; sh and ch have no h of their own
    ("rahmat", []), ("xursand", []), ("bosx", []), ("bosh", []), ("cxoʻl", []), ("nusha", []), ("togri", []), ("тугри", []), ("kitob", []), ("raxmad", []),
    ("", []), ("x", []), ("raxmat-raxmat", []), ("raxmat1", []), ("raxmаt", []), ("x" * 65, []),
])
def test_x_and_h(word, found):
    assert suggest_x_h(word, MARKED) == found
    for right in found:
        assert suggest_x_h(right, MARKED) == []


def test_the_longest_stem_first_and_how_many():
    words = WordList(["soʻgʻ", "soʻgon", "sogʻo", "sogʻon", "soʻgʻon"])
    assert suggest_marks("sogon", words) == ["sogʻon", "soʻgon", "soʻgʻon"]
    assert suggest_marks("sogon", words, most=1) == ["sogʻon"] and len(suggest_marks("sogon", words, most=9)) == 3
    words = WordList(["ogʻ", "ogʻa", "oʻgay", "oʻgʻay"])
    assert suggest_marks("ogalar", words) == ["ogʻalar"]
    # A stem of the list with a suffix comes after a word of the list, however many marks each has.
    assert suggest_marks("bogi", WordList(["bogʻ", "boʻgʻi"])) == ["boʻgʻi", "bogʻi"]


@pytest.mark.parametrize("function", [suggest_marks, suggest_x_h])
def test_the_arguments_of_the_two(function):
    for word in (None, 5, b"togri"):
        with pytest.raises(TypeError, match="word must be a str"):
            function(word, MARKED)
    for words in (["toʻgʻri"], None):
        with pytest.raises(TypeError, match="must be a WordList"):
            function("togri", words)
    for most in (True, "3", 1.5):
        with pytest.raises(TypeError):
            function("togri", MARKED, most=most)
    with pytest.raises(ValueError):
        function("togri", MARKED, most=0)
    with pytest.raises(ValueError):
        function("togri", MARKED, budget=-1)
    assert function("togri", WordList()) == []


def test_the_budget_of_the_two():
    """One spelling or a few for a word, however many of its letters may be wrong."""
    for function, word, found in ((suggest_marks, "togri", ["toʻgʻri"]), (suggest_marks, "укувчи", ["ўқувчи"]), (suggest_x_h, "xoxladi", ["xohladi"])):
        budget = Budget(100)
        assert function(word, MARKED, budget=budget) == found
        spent = 100 - budget.left
        assert 0 < spent < 10
        assert function(word, MARKED, budget=spent) == found and function(word, MARKED, budget=spent - 1) == []
        assert function(word, MARKED, budget=0) == []
        # A word that is known, or that cannot be read, costs nothing.
        assert function("kitob", MARKED, budget=budget) == function("x1", MARKED, budget=budget) == []
        assert budget.left == 100 - spent
    # 24 letters, each of which may be wrong: 2 ** 24 spellings, and a list with the like of them.
    like = WordList(["goʻ" * n for n in range(1, 13)] + ["gʻo" * n for n in range(1, 13)] + ["xa" * n for n in range(1, 13)] + ["ha" * n for n in range(1, 13)])
    for words in (MARKED, like):
        for word in ("go" * 12, "og" * 12, "xa" * 12, "hx" * 12, "кугх" * 6, "ху" * 12):
            for function in (suggest_marks, suggest_x_h):
                budget = Budget(200)
                function(word, words, budget=budget)
                assert budget.left > 100


@pytest.mark.parametrize("function", [suggest_marks, suggest_x_h])
@pytest.mark.parametrize("piece", ["go", "og", "xh", "h", "togri", "shax", "lar", "gi", "rogi", "кугх", "ук", "рок", "мок", "йу"])
def test_the_two_are_linear(function, piece):
    """A word of 64 letters against one of 8, and a text that is one long word."""
    function("togri", MARKED), function("тугри", MARKED)  # the tables of the list

    def run(words):
        for word in words:
            function(word, MARKED)

    linear(lambda n: [(piece * n)[:n]] * 100, run, 32)
    linear(lambda n: [(piece * n)[:n]], run, 50_000)


# --- cyrillic_spelling (0.14.0) ---------------------------------------------------------------


@pytest.mark.parametrize("word, right", [
    ("албом", "альбом"), ("албомлар", "альбомлар"), ("Албомлар", "Альбомлар"), ("култура", "культура"), ("компютер", "компьютер"),
    ("нефт", "нефть"), ("статя", "статья"), ("модел", "модель"),
    ("аксия", "акция"), ("консертда", "концертда"), ("сирк", "цирк"), ("сентнер", "центнер"),
    ("патсиент", "пациент"), ("милитсия", "милиция"), ("Операция", None), ("оператсия", "операция"),
    # right as they are
    ("альбом", None), ("акция", None), ("китоб", None), ("нефтни", None), ("кетса", None), ("ҳаётсиз", None), ("объект", None), ("сана", None),
    ("мўъжиза", None), ("маъно", None), ("эълон", None), ("сентябрда", None),
    # an abbreviation, a heading, too short, not a word in Cyrillic
    ("АТС", None), ("АТСнинг", None), ("АЛБОМ", None), ("ат", None), ("", None), ("albom", None), ("албoм", None), ("албом-китоб", None),
    ("албом ", None), ("албом1", None), ("їдпатсиент", None),
    # тс inside a word of less than five letters (0.15.0); at the start it is ц
    ("атс", None), ("квтс", None), ("тсех", "цех"), ("Тсехлар", "Цехлар"), ("тсирк", "цирк"),
    # Russian, and what the letters do not tell
    ("производятся", None), ("Братск", None), ("гигантская", None), ("отсутствие", None), ("соответствия", None),
    ("електр", None), ("обьект", None), ("подезд", None),
    # misspelt in Latin too, which the table has since 0.15.0
    ("обект", "объект"), ("субектлар", "субъектлар"), ("ресепт", "рецепт"), ("сезди", None), ("сездирмоқ", None),
])
def test_cyrillic_spelling(word, right):
    assert cyrillic_spelling(word) == right
    if right is not None:
        assert cyrillic_spelling(right) is None


def test_cyrillic_spelling_adds_letters_only():
    """On all the words of the table of stems with those letters left out."""
    from akademtranslit import to_cyrillic
    from akademtranslit.lexicon_data import ENTRIES

    done = 0
    for entry in ENTRIES.splitlines():
        right = to_cyrillic(entry.split()[0].rstrip("+"))
        for wrong in {right.replace("ь", ""), right.replace("ц", "с"), right.replace("ц", "тс")}:
            found = cyrillic_spelling(wrong)
            if found is None:
                continue
            done += 1
            assert len(wrong) >= 3 and spelling._as_said(found) == spelling._as_said(wrong)
            assert all(found.count(letter) >= wrong.count(letter) for letter in "ьъцэ")
    assert done > 1000


def test_cyrillic_spelling_takes_a_str():
    for word in (None, 5, b"xafta"):
        with pytest.raises(TypeError):
            cyrillic_spelling(word)


# --- the time (0.14.0) --------------------------------------------------------------------------


@pytest.mark.parametrize("piece", ["a", "xh", "ʼ", "gʻ", "sh", "yabdi", "ayap", "kitop", "lar", "siz", "ingizlar"])
def test_the_new_functions_are_linear(piece):
    """A long word is not looked into; and a text of many words takes as long as its words."""
    mistakes = dict(MISTAKES, **{"a": "b"})

    def both(text):
        assert suggest_near(text, NEAR) == []
        suggest_spelling(text, NEAR, mistakes=mistakes)
        apply_spelling(text[:60] + " " + text, NEAR, mistakes=mistakes)

    linear(lambda n: (piece * n)[:n], both, 50_000)


@pytest.mark.parametrize("piece", ["албом", "тс", "ь", "ц", "аксия", "е", "ъь", "лар"])
def test_cyrillic_spelling_is_linear(piece):
    linear(lambda n: (piece * n)[:n], cyrillic_spelling, 20_000)


def test_the_module_and_the_package_export_the_same_names():
    import akademtranslit

    for name in spelling.__all__:
        assert getattr(akademtranslit, name) is getattr(spelling, name)
        assert name in akademtranslit.__all__
