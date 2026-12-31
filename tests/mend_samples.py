"""Texts for the tests of ``akademtranslit.mend``: tests/test_mend.py and, through
js/tools/make-fixtures.py, js/test/mend.test.js. Not a test file itself.

``evaluation/mend-2026-12/`` has whole sentences; these are the borders of the
rules, in as few words as show one."""

from __future__ import annotations

import random
from pathlib import Path

FOLDER = Path(__file__).resolve().parent.parent / "evaluation" / "mend-2026-12"


def damaged() -> list:
    """The rows of tiklash.tsv: (the text, what it was, the group)."""
    rows = (FOLDER / "tiklash.tsv").read_text(encoding="utf-8").split("\n")[1:]
    return [tuple(cell.replace("\\n", "\n") for cell in row.split("\t")) for row in rows if row]


def pairs() -> list:
    """The rows of juftlar.tsv: (a word at the end of a line, what it is, the group)."""
    rows = (FOLDER / "juftlar.tsv").read_text(encoding="utf-8").split("\n")[1:]
    return [tuple(cell.replace("\\n", "\n") for cell in row.split("\t")) for row in rows if row]


def with_known() -> list:
    """The rows of sozlar.tsv: (a word at the end of a line, what ``words`` knows, what it is)."""
    rows = (FOLDER / "sozlar.tsv").read_text(encoding="utf-8").split("\n")[1:]
    cells = [row.replace("\\n", "\n").split("\t") for row in rows if row]
    return [(text, frozenset(words.split()), right) for text, words, right in cells]


def untouched() -> list:
    """The lines of tegilmasin.txt."""
    return [line for line in (FOLDER / "tegilmasin.txt").read_text(encoding="utf-8").split("\n") if line]


def right_words() -> list:
    """The words of the right column of tiklash.tsv: what ``words`` is for its
    ``ichki`` rows."""
    out = {word.strip(".,!?;:«»()").lower() for _, right, _ in damaged() for word in right.split()}
    return sorted(out - {""})


# (the text, what mend() makes of it)
MARKS = [
    # before the mark
    ("noto ‘g ‘ri", "notoʻgʻri"), ("Bog ‘ ichida", "Bogʻ ichida"), ("mablag ‘lar", "mablagʻlar"), ("tarmog ‘i", "tarmogʻi"),
    ("tog ‘.", "togʻ."), ("obro ‘, or", "obroʻ, or"), ("obro ‘li odam", "obroʻli odam"), ("bo ’lib", "boʻlib"),
    ("bo ´sh", "boʻsh"), ("bo\u00a0‘yicha", "boʻyicha"), ("(bo ‘yicha)", "(boʻyicha)"), ("oʻng to ‘rt", "oʻng toʻrt"),
    ("Qur ’on", "Qurʼon"), ("me ’mor", "meʼmor"), ("jam ’iyat", "jamʼiyat"), ("va ’da", "vaʼda"), ("va ‘da", "vaʼda"),
    ("shu ’ba", "shuʼba"), ("in ’om", "inʼom"), ("Is ’hoqov", "Isʼhoqov"), ("as ’hob", "asʼhob"), ("qat ’iyan", "qatʼiyan"),
    ("ma ´lumot", "maʼlumot"),
    # after it, and on both sides
    ("noto‘ g‘ ri", "notoʻgʻri"), ("so‘ m", "soʻm"), ("gulkoʻ rpa", "gulkoʻrpa"), ("semizo‘ t", "semizoʻt"), ("san’ at", "sanʼat"),
    ("e’ tibor", "eʼtibor"), ("qat’ iy", "qatʼiy"), ("ma ` lumot", "maʼlumot"), ("o’ zi", "oʻzi"), ("o ' zi", "oʻzi"),
    # capitals
    ("TO ‘G ‘RI YO ‘L", "TOʻGʻRI YOʻL"), ("KO ‘P", "KOʻP"), ("O ‘Z", "OʻZ"), ("G‘ OYA", "GʻOYA"), ("MA’ LUMOT", "MAʼLUMOT"),
    # quotes beside them
    ("‘Bu o ‘zgarish yaxshi’ dedi u.", "‘Bu oʻzgarish yaxshi’ dedi u."),
    ("U o ‘zining ‘yangi’ uyini ko ‘rdi.", "U oʻzining ‘yangi’ uyini koʻrdi."), ("«Bo ‘ladi», dedi.", "«Boʻladi», dedi."),
    ("Kitob ‘Oq kema’ bo ‘yicha.", "Kitob ‘Oq kema’ boʻyicha."), ("o ‘ va g ‘ harflari", "oʻ va gʻ harflari"),
    # the other alphabets
    ("Böyük o ‘zgariş", "Böyük özgariş"), ("Özbekiston o‘ rgandi", "Özbekiston örgandi"), ("tog ‘da qiş", "toğda qiş"),
    ("об ъект", "объект"), ("маъ лумот", "маълумот"), ("ма ъ лумот", "маълумот"), ("МА ЪЛУМОТ", "МАЪЛУМОТ"),
    ("санъ ат", "санъат"), ("қатъ ий", "қатъий"),
]

CHARACTERS = [
    ("Tosh\u200bkent\ufeff", "Toshkent"), ("\ufeffKitob", "Kitob"), ("e\ufb00ekt, e\ufb03ka, \ufb04", "effekt, effika, ffl"),
    ("tad\u00adqi\u00ad\u00adqot", "tadqiqot"), ("so\u200b ‘z", "soʻz"),
]

# Texts that come back as they are.
KEPT = [
    # quotes
    "Kitobi ‘yaxshi edi.", "Eng ‘yaxshi’ film", "Eng ‘yaxshi", "va ‘yangi", "shu ‘yangi", "man’ etildi", "‘va’, ‘bo’, ‘ma’", "’90 yillar ’80",
    # letters and their names
    "oʻ va gʻ harflari", "oʻ unlisi", "gʻ undoshi", "Oʻ harfi", "o‘-o‘ deb",
    # words that end in a mark, and one that is written
    "obro‘ topdi", "Togʻ tepa", "Yigʻ in", "bo`lib", "mavqe’ va mavzu’ haqida", "ma'no va so‘z",
    # other languages, code, addresses
    "O ’Connor", "D ’Artagnan", "don ’t", "it ’s", "let ’s go", "rock ’n’ roll", "the boys ’ room", "Она сказала ‘ да ’",
    "https://aka.uz/bo ‘yicha", "bo ‘yicha@mail.uz", "x = 'a' + 'b'", "o\ufb01s@example.com", "<a title=\"bo ‘yicha\">","a1o ‘zi", "coo ‘yicha",
    # Cyrillic
    "объ ект", "мўъ жиза",
    # nothing at all
    "", " ", "\n", "‘", "ʻ ʻ ʻ", "-\n", "- - -", "\u00a0‘\u00a0",
]

# At the end of a line, where | is: (the text, what it becomes).
BREAKS = [
    ("ki-|tob", "kitob"), ("yan-|gi", "yangi"), ("ya-|ngi", "yangi"), ("ilm-|dan", "ilmdan"), ("res-|publika", "respublika"),
    ("respub-|lika", "respublika"), ("ish-|chi", "ishchi"), ("maktab-|da", "maktabda"), ("boʻl-|gan", "boʻlgan"), ("bo‘-|lib", "bo‘lib"),
    ("oʻ-|qituvchi", "oʻqituvchi"), ("sanʼ-|at", "sanʼat"), ("maʼ-|lumot", "maʼlumot"), ("rasmiy-|lashtirish", "rasmiylashtirish"),
    ("tex-|nika", "texnika"), ("texni-|ka", "texnika"), ("ingliz-|cha", "inglizcha"), ("masa-|la-|lar", "masalalar"),
    ("ota-|ona-|lar", "ota-onalar"), ("ki-| tob", "kitob"), ("ki- |tob", "kitob"), ("to ‘gʻ-|ri", "toʻgʻri"),
    ("масъ-|ул", "масъул"), ("мили-|ция", "милиция"), ("техно-|ло-|гия", "технология"), ("böl-|gan", "bölgan"),
    ("ki\u00ad|tob", "kitob"), ("ki\u2010|tob", "kitob"),
    # the hyphen stays: twice the same, pairs, particles after a verb
    ("bir-|birini", "bir-birini"), ("oʻz-|oʻzini", "oʻz-oʻzini"), ("uy-|uy", "uy-uy"), ("yuzma-|yuz", "yuzma-yuz"),
    ("mar-|mar", "marmar"), ("zil-|zila", "zilzila"), ("tan-|tana", "tantana"), ("qop-|qora", "qop-qora"), ("qop-|qoq", "qopqoq"),
    ("yam-|yashil", "yam-yashil"), ("katta-|kichigi", "katta-kichigi"), ("ilmiy-|amaliy", "ilmiy-amaliy"),
    ("siyosiy-|huquqiy", "siyosiy-huquqiy"), ("inglizcha-|oʻzbekcha", "inglizcha-oʻzbekcha"), ("ota\u00ad|onalar", "ota-onalar"),
    ("ota\u2010|ona", "ota\u2010ona"), ("Ота-|оналар", "Ота-оналар"), ("тез-|тез", "тез-тез"),
    ("aytdi-|ku", "aytdi-ku"), ("kitob-|ku", "kitob-ku"), ("keldi-|da", "keldi-da"), ("boʻlsa-|da", "boʻlsa-da"),
    ("keldi-|chi", "keldi-chi"), ("kel-|chi", "kel-chi"), ("boring-|chi", "boring-chi"), ("keldi-|yu", "keldi-yu"),
    ("keldi-|u", "keldi-u"), ("kelgan-|a", "kelgan-a"), ("keldi-|ya", "keldi-ya"), ("келди-|да", "келди-да"),
    # two words of one class, and one of them with a suffix (0.18.0)
    ("yanvar-|fevralda", "yanvar-fevralda"), ("iyul-|dagi", "iyuldagi"), ("shimoli-|sharqiy", "shimoli-sharqiy"),
    ("oʻzbek-|ingliz", "oʻzbek-ingliz"), ("oʻzbek-|chaga", "oʻzbekchaga"), ("ikki-|uchta", "ikki-uchta"), ("oq-|qora", "oq-qora"),
    ("oltin-|chi", "oltinchi"), ("сентябрь-|октябрда", "сентябрь-октябрда"),
    # a word that is whole by its suffix, and a suffix after it
    ("tibbiy-|biologik", "tibbiy-biologik"), ("moddiy-|texnika", "moddiy-texnika"), ("rasmiy-|lashtirilayotgan", "rasmiylashtirilayotgan"),
    ("milliy-|ligi", "milliyligi"), ("fizik-|kimyoviy", "fizik-kimyoviy"), ("texnik-|larga", "texniklarga"), ("polik-|linika", "poliklinika"),
    ("oʻquvchi-|yoshlar", "oʻquvchi-yoshlar"), ("ishchi-|larning", "ishchilarning"), ("sanitariya-|gigiyena", "sanitariya-gigiyena"),
    ("muhandislik-|qurilish", "muhandislik-qurilish"), ("oʻquv-|metodik", "oʻquv-metodik"), ("oʻquv-|chilar", "oʻquvchilar"),
    ("savdo-|sotiqda", "savdo-sotiqda"), ("savdo-|garlar", "savdogarlar"), ("xomash-|yosi", "xomashyosi"), ("тиббий-|биологик", "тиббий-биологик"),
    # two nouns of actions, and one word
    ("olish-|sotishni", "olish-sotishni"), ("borish-|kelish", "borish-kelish"), ("kelish-|tirish", "kelishtirish"),
    ("almash-|tirilgan", "almashtirilgan"), ("olish-|ning", "olishning"), ("yopish-|qoq", "yopishqoq"),
    # one ending, one beginning
    ("kelgan-|ketganlar", "kelgan-ketganlar"), ("ertami-|kechmi", "ertami-kechmi"), ("yigʻib-|terib", "yigʻib-terib"),
    ("kundan-|kunga", "kundan-kunga"), ("toʻgʻridan-|toʻgʻri", "toʻgʻridan-toʻgʻri"), ("ich-|ichidan", "ich-ichidan"), ("oʻzini-|oʻzi", "oʻzini-oʻzi"),
    ("qon-|tomirlarning", "qon-tomirlarning"), ("ustun-|dan", "ustundan"),
    # nouns that end as a verb does
    ("bandi-|da", "bandida"), ("oldi-|da", "oldida"), ("hududi-|da", "hududida"), ("farzandi-|da", "farzandida"), ("stipendi-|ya", "stipendiya"),
    # numbers and capitals
    ("2020-|yil", "2020-yil"), ("2020-|2021", "2020-2021"), ("COVID-|19", "COVID-19"), ("COVID-19-|ga", "COVID-19-ga"), ("5-|ta", "5-ta"),
    ("XX-|asr", "XX-asr"), ("I-|bob", "I-bob"), ("XX-|аср", "XX-аср"), ("Toshkent-|Samarqand", "Toshkent-Samarqand"),
    # va
    ("chor-|va", "chorva"), ("Karimo-|va", "Karimova"),
    # left alone: no place to divide a word, or no telling
    ("kit-|ob", "kit-|ob"), ("il-|mdan", "il-|mdan"), ("san-|ʼat", "san-|ʼat"), ("mas-|ʼul", "mas-|ʼul"), ("дар-|ё", "дар-|ё"),
    ("kitob-|yu", "kitob-|yu"), ("yaxshi-|yu", "yaxshi-|yu"), ("kitob-|u", "kitob-|u"), ("mudofa-|a", "mudofa-|a"), ("a-|ka", "a-|ka"),
    ("RESPUBLI-|KASI", "RESPUBLI-|KASI"), ("AQSH-|da", "AQSH-|da"), ("A-|vitamin", "A-|vitamin"),
    ("ilmiy-|va oʻquv", "ilmiy-|va oʻquv"), ("Mikro-|va makro", "Mikro-|va makro"), ("ish-|yoki", "ish-|yoki"),
    ("kitob -|yaxshi", "kitob -|yaxshi"), ("5-|a) band", "5-|a) band"), ("web-|sayt", "web-|sayt"), ("ХХ-|аср", "ХХ-|аср"),
    ("https://aka-|uz", "https://aka-|uz"), ("info-|yaxshi@mail.uz", "info-|yaxshi@mail.uz"), ("won-|derful", "won-|derful"),
    ("ki-||tob", "ki-||tob"), ("ki-|1. tob", "ki-|1. tob"),
]

LONG = "Shahar chetidagi yangi bogʻda bu yil birinchi marta "
# With lines=True: (the text, what it becomes).
LINES = [
    (LONG + "\nolma yigʻib olindi.", LONG.rstrip() + " olma yigʻib olindi."),
    (LONG + "\r\nolma yigʻib olindi.", LONG.rstrip() + " olma yigʻib olindi."),
    (LONG + "\n  olma yigʻib olindi.", LONG + "\n  olma yigʻib olindi."),  # indented: another paragraph
    (LONG + "\n olma yigʻib olindi.", LONG.rstrip() + " olma yigʻib olindi."),
    (LONG + "\n\nolma yigʻib olindi.", LONG + "\n\nolma yigʻib olindi."),
    (LONG + "hosil koʻp boʻldi va\nolma, nok hamda shaftoli hosili yigʻib olindi, deb xabar berdi fermer\nKarimov.",
     LONG + "hosil koʻp boʻldi va olma, nok hamda shaftoli hosili yigʻib olindi, deb xabar berdi fermer Karimov."),
    # a word divided at the end of a line, and one that a mark parts
    (LONG + "ki-\ntob va bo ‘yicha\nyozildi.", LONG + "kitob va boʻyicha yozildi."),
    # a hyphen for the end of the next word
    (LONG + "ilmiy-\nva oʻquv ishlari.", LONG + "ilmiy- va oʻquv ishlari."),
    # headings, lists, letters
    ("Kirish\nBugun havo yaxshi boʻldi.", "Kirish\nBugun havo yaxshi boʻldi."),
    ("1-bob. Suv\nbu yerda", "1-bob. Suv\nbu yerda"),
    (LONG + ":\nolma\nnok", LONG + ":\nolma\nnok"),
    (LONG + "\n• olma\n• nok", LONG + "\n• olma\n• nok"),
    (LONG + "\na) olma\nb) nok", LONG + "\na) olma\nb) nok"),
    ("Hurmatli Nodir aka va barcha hamkasblar!\nertaga yigʻilish boʻladi.", "Hurmatli Nodir aka va barcha hamkasblar!\nertaga yigʻilish boʻladi."),
    ("Taklifingizni kutib qolamiz, albatta yozing\nHurmat bilan, Nodir", "Taklifingizni kutib qolamiz, albatta yozing\nHurmat bilan, Nodir"),
    ("Toshkent shahri, Navoiy koʻchasi, 1-uy\n100011", "Toshkent shahri, Navoiy koʻchasi, 1-uy\n100011"),
    ("Yil\tHosil\tNarx va boshqa ustunlar\nbugun\tkoʻp\tarzon", "Yil\tHosil\tNarx va boshqa ustunlar\nbugun\tkoʻp\tarzon"),
    # lines longer than those of a page are paragraphs
    (LONG * 4 + "\n" + LONG + "\nolma.", LONG * 4 + "\n" + LONG + "\nolma."),
    # other languages
    ("The teachers are in the room and they are reading\nthe books of the library.", "The teachers are in the room and they are reading\nthe books of the library."),
]

#: What ``words`` knows in WITH_WORDS.
WORDS = ("tadqiqot", "kitob", "daftar", "oʻzbek", "ingliz", "boshqa", "bosh", "qa", "maktabda", "ota", "ona", "avto", "yangi", "sanʼat", "kitobi", "dagi",
         "da", "xona", "yer", "dunyo-qarash", "ishchan", "ish-chan", "ilgʻor", "yosh")
# With words: (the text, what it becomes).
WITH_WORDS = [
    ("tad- qiqot", "tadqiqot"), ("Tad- qiqot", "Tadqiqot"), ("mak- tabda", "maktabda"), ("mak-\ntab- da", "maktabda"),
    ("tad- qi- qot", "tadqiqot"), ("тад- қиқот", "тадқиқот"), ("bosh- qa", "boshqa"), ("kit-\nob", "kitob"), ("KI-\nTOB", "KITOB"),
    ("Avgust- sentabr", "Avgust- sentabr"), ("kitob- daftar", "kitob- daftar"), ("ota- ona", "ota- ona"), ("Ilmiy- va oʻquv", "Ilmiy- va oʻquv"),
    ("kitob-\ndaftar", "kitob-daftar"), ("oʻzbek-\ningliz", "oʻzbek-ingliz"), ("Avto ‘yangi narxda", "Avto ‘yangi narxda"),
    ("kitobi ’dagi", "kitobi ’dagi"), ("sanʼ- at", "sanʼat"), ("2020- yil", "2020- yil"),
    # what they know is no pair when the second is a suffix, a second part, or
    # the halves are short (0.18.0)
    ("kitob-\nda", "kitobda"), ("daftar-\nxona", "daftarxona"), ("ona-\nyer", "onayer"),
    # they know the pair itself, or both spellings
    ("dunyo-\nqarash", "dunyo-qarash"), ("ish-\nchan", "ishchan"), ("ilgʻor-\nyosh", "ilgʻoryosh"),
]


def at_lines(pairs=BREAKS) -> list:
    return [(text.replace("|", "\n"), right.replace("|", "\n")) for text, right in pairs]


# --- random texts ---------------------------------------------------------------------------------

_PIECES = (
    "o O g G bo to ko qo so mo noto qorako kino avto obro a ma san mas ta e jur qat tab va shu na tog bog yig yong eng peda "
    "zbek zim yicha lumot at uliyat ri lar li dagi ich in i t z q ildirak oya unchalar rganish chada masa lani tad qiqot "
    "rivojlan tirish maktab da keldi ku chi yu u bandi tez ota ona onalar kecha kunduz ilmiy siyosiy yan gi qay ta dan "
    "ма ълумот маъ лумот объ ект об техно логия Ота оналар böl im Ma KO P TO RI MA LUMOT Bu bu harfi yoki "
    "ъ w c é \U0001d400 \U0001f600 5 XX 2020 1. a) — • \ufb01 \ufb03 https://example.com/o teachers"
).split()
_LINKS = (
    [" ‘", "‘ ", " ‘ ", " ’", "’ ", " ’ ", " ʻ", "ʻ ", " ʻ ", " '", "' ", " ' ", " ʼ", "ʼ ", "‘", "’", "ʻ", "'"]
    + [" "] * 8 + ["-\n"] * 5 + ["\u00ad\n", "\u2010\n", "-\r\n", "-\n ", "- ", "- ", "\u00ad ", "\u00ad", "\n", "\n", "\n\n", "\u200b"]
    + [". ", ", ", ".\n", ": ", " — ", " ъ", "ъ ", " ъ ", "\t", "\u00a0"]
)


def random_texts(count: int, seed: int) -> list:
    """Parts of words with marks, hyphens and line ends between them."""
    rng = random.Random(seed)
    return ["".join(rng.choice(_PIECES) + rng.choice(_LINKS) for _ in range(rng.randint(2, 16))) for _ in range(count)]


def whole_texts(words: list, count: int, seed: int) -> list:
    """Texts of whole ``words``, with signs between them: nothing to mend."""
    rng = random.Random(seed)
    signs = [" "] * 12 + [", ", ". ", ": ", " — ", "; ", ".\n", "\n"]
    out = []
    for _ in range(count):
        mark = rng.choice("ʻ‘'’")
        out.append("".join(
            word.replace("ʻ", mark).replace("ʼ", rng.choice("ʼ’'")) + rng.choice(signs) for word in rng.choices(words, k=rng.randint(1, 30))
        ))
    return out
