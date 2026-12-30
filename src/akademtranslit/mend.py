"""Text copied from a PDF, mended (0.18.0).

A PDF keeps the places of glyphs, not words, so what is copied from it comes
with marks that stand apart from their letters, words cut at the end of a line
and glyphs for two letters. :func:`~akademtranslit.convert` converts such a
text as it is: ``O ‘zbekiston`` becomes ``О ‘збекистон``. :func:`mend` repairs it
first:

    >>> mend("O ‘zbekiston bo ‘yicha ma ’lumot")
    'Oʻzbekiston boʻyicha maʼlumot'
    >>> mend("Olimlar bu masa-\\nlani uzoq o‘ rgandi.")
    'Olimlar bu masalani uzoq oʻrgandi.'

:func:`mend_detailed` says what was done, and where. What is mended, by the
kinds of :data:`KINDS`:

``character``
    A glyph for two or three letters (``ﬁ`` -> ``fi``), and a character that
    does not show: U+200B, U+FEFF and U+00AD, the soft hyphen.
``mark``
    A mark apart from its letter: before it (``bo ‘yicha``, ``ma ’lumot``), after
    it (``o‘ rganish``) or on both sides (``so ‘ zning``). It is written as the
    library writes it, ``ʻ`` after ``o`` and ``g`` and ``ʼ`` elsewhere, or ``ö``
    and ``ğ`` in a text of ``latin_2026``; the other marks of the text stay. In
    Cyrillic, ``ъ`` (``ма ълумот``).
``hyphen``
    A word divided at the end of a line, by ``-``, U+2010 or a soft hyphen:
    joined (``masa-`` / ``lani``). Where the hyphen belongs to the word it
    stays, and only the line is joined (``kecha-`` / ``kunduz``, ``2020-`` /
    ``yilda``, ``keldi-`` / ``ku``). A pair is known by its class, by the
    suffix of its first word or from a list (:func:`_stays`).
``inner-hyphen``
    The same within a line, with a space for the end of the line (``tad-
    qiqot``): only when ``words`` knows the whole word, since ``Avgust-
    sentabr`` looks the same. A soft hyphen there needs no ``words``.
``line``
    With ``lines=True``: a line that ends inside a paragraph.

**When in doubt, the text stays as it is.** A quote is not a mark (``Kino
‘zamonaviy’ uslubda``), ``gʻ`` ends many words (``Togʻ yoʻli``), and a word
divided where Uzbek does not divide words is left alone. URLs, e-mail
addresses, code and the other protected spans of ``convert`` are not touched,
nor the passages of :func:`~akademtranslit.english_spans` and
:func:`~akademtranslit.russian_spans`.

A text with none of this comes back byte for byte, a mended text does not
change again, and the time grows with the length of the text.

The steps, each on the text the one before it made (:func:`_round`): the
characters (:func:`_characters`), the marks (:func:`_marks`), then the hyphens
(:func:`_hyphens`) and the lines (:func:`_lines`). What one round puts together
may show the next what to do, so there are rounds until nothing changes, at
most :data:`ROUNDS`. The changes of all of them are put together as changes of
the text that was given (:func:`_composed`).
"""

from __future__ import annotations

import re

from .english import english_spans
from .hyphenation import _VOWELS, cuts, may_open
from .protect import _settings, _spans
from .rules import (
    QUOTE_MARKS,
    QUOTE_PAIRS,
    UZBEK_LATIN_LETTERS,
    _FOREIGN_LETTER_RE,
    canonicalize_marks,
    cyrillic_word_to_latin_1995,
    is_roman_numeral,
    latin_2026_word_to_1995,
    word_class,
)
from .russian import russian_spans
from .spelling import WordList, _Record
from .tables import APOSTROPHE_VARIANTS, TURNED_COMMA, TUTUQ

__all__ = ["Mended", "mend", "mend_detailed"]

CHARACTER = "character"
MARK = "mark"
HYPHEN = "hyphen"
INNER_HYPHEN = "inner-hyphen"
LINE = "line"

#: What :class:`Mended` may have as its ``kind``.
KINDS = (CHARACTER, MARK, HYPHEN, INNER_HYPHEN, LINE)

#: How many times the steps are done at most. A copied page takes one, and one
#: more finds nothing left.
ROUNDS = 5
#: The longest word that is put together, in characters: a longer run of
#: letters stays as it is.
MAX_WORD = 64
#: The most divisions one word may have.
MAX_DIVISIONS = 8

# --- characters -------------------------------------------------------------------------

#: The glyphs for two and three letters that are written as letters.
LIGATURES = {"\ufb00": "ff", "\ufb01": "fi", "\ufb02": "fl", "\ufb03": "ffi", "\ufb04": "ffl"}

SOFT_HYPHEN = "\u00ad"
_CHARACTER_RE = re.compile("[\u00ad\u200b\ufeff\ufb00-\ufb04]")

_MARKS = frozenset(APOSTROPHE_VARIANTS)
_CYRILLIC = frozenset(map(chr, [*range(0x400, 0x482), *range(0x48A, 0x530)]))
#: The letters a word is made of: Uzbek Latin in the two alphabets, Cyrillic.
_LETTERS = UZBEK_LATIN_LETTERS | _CYRILLIC
_DIGITS = frozenset("0123456789")
_SPACES = frozenset(" \u00a0")

# The ends of a line; \r\n is one.
_NEWLINE = "(?:\r\n|\r(?!\n)|[\n\x0b\u2028])"
_NEWLINE_RE = re.compile(_NEWLINE)
_NEWLINES = frozenset("\r\n\x0b\u2028")
_BLANKS = "[ \t\u00a0]*"

# --- marks --------------------------------------------------------------------------------

_MARK_RE = re.compile("[" + re.escape("".join(APOSTROPHE_VARIANTS)) + "]")
_SIGN_RE = re.compile("[ъЪ]")
_VOWEL_LETTERS = frozenset("aeiou")

#: What stands before the ``ʼ`` in the words that have one, up to the mark:
#: ``ma|ʼlumot``, ``san|ʼat``. Beginnings of words, a closed class: 99.9 % of
#: the words with ``ʼ`` in ``evaluation/lexuz-2026-12`` have one of them.
BEFORE_TUTUQ = frozenset((
    "a ba da e fa fe la ma me mo mu na ne nu qa ra sa sha she shu su ta va ya "
    "iste suiiste noma umumta umume "
    "an hay in jur juz mas mash qal qat qit qur san shar sun sur tab"
).split())
# Those of them that are words too, or the names of letters and suffixes
# (va, shu, na): only in the words with ʼ that begin with them.
_ALSO_WORDS = frozenset("a an as da in is na ne qa san shu va ya tab qat".split())
_AFTER_WORDS_RE = re.compile(
    "a\u02bc(?:lo|zo|yon|mol|zam)|an\u02bcana|da\u02bcv|in\u02bc(?:om|ikos|eks)|na\u02bc(?:mat|muna|ra|sha)"
    "|ne\u02bc(?:mat|mon)|qa\u02bcr|san\u02bcat|shu\u02bc(?:ba|la|ur)|va\u02bc(?:da|z)|ya\u02bc(?:ni|juj)"
    "|tab\u02bciy|qat\u02bci|as\u02bc(?:ad|hob)|is\u02bchoq"
)
# The words that end in ʼ: the mark there closes no quote.
_ENDS_IN_TUTUQ = frozenset("daf jam jome man mavze mavqe naf qat raf shuro tab tama tobe".split())
# A syllable that ends in o and is not a word, and the beginnings of the words
# with a second oʻ or gʻ.
_BEFORE_O_RE = re.compile("(?:(?:sh|ch|g\u02bb|[a-z])?o|noto|qorako|qizilo|temiryo|avtoyo|makkajo|teleko)")
#: The word that ends in ``oʻ``.
ENDS_IN_O = "obro"
# Words that end in g, not in gʻ.
_ENDS_IN_G_RE = re.compile("(?!yoping).*ing|.*(?:olog|gog)|(?:kata|dia|ana|b)log|barg|.?eng|so\u02bbng|t[ao]ng|rang|jang|ong")
# What follows oʻ and gʻ where they are named as letters, whole and as it begins.
_AFTER_LETTERS = frozenset("va yoki ham hamda esa bilan kabi deb uchun gʻ".split())
_NAMES_LETTERS = ("harf", "tovush", "unli", "undosh", "belgi", "yoz", "deyil", "lotin", "kirill")

# What _quotes looks for: the marks of quotes, the end of a sentence and an
# empty line.
_QUOTE_SCAN_RE = re.compile(
    "[" + re.escape("".join(sorted(QUOTE_MARKS))) + "]|[.!?\u2026](?=[ \t\r\n\u00a0])|" + f"{_NEWLINE}{_BLANKS}(?={_NEWLINE})"
)
_BEFORE_QUOTE = frozenset(" \t\r\n\u00a0([{«“„\"-–—/")
#: What a closing quote may close: the other way round from QUOTE_PAIRS.
_OPENED_BY = {mark: "".join([o for o, closing in QUOTE_PAIRS.items() if mark in closing]) for mark in QUOTE_PAIRS}

_LETTER_2026_RE = re.compile("[\u00e7\u00c7\u011f\u011e\u00f6\u00d6\u015f\u015e]")
_LETTER_1995_RE = re.compile("[oOgG][" + re.escape("".join(APOSTROPHE_VARIANTS)) + "][a-zA-Z]")
_ONE_LETTER = {"o": "\u00f6", "O": "\u00d6", "g": "\u011f", "G": "\u011e"}

# --- hyphens ------------------------------------------------------------------------------

_DIGRAPH_RE = re.compile("sh|ch|[og]\u02bb")
_HYPHENS = frozenset("-\u2010\u00ad")
_BREAK_RE = re.compile(f"[-\u2010\u00ad](?:{_BLANKS}({_NEWLINE}){_BLANKS}|[ \u00a0])")

#: The pairs of words whose hyphen stays, with any suffix after the second:
#: ``ota-`` / ``onalar``. A closed list of frequent ones that no rule of
#: :func:`_pair_by_rule` finds; for others give ``words``.
PAIRS = (
    # people
    "ota-ona ota-bobo ota-oʻgʻil ona-bola ona-qiz bobo-buvi aka-uka aka-singil opa-singil opa-uka togʻa-jiyan amaki-jiyan "
    "er-xotin xotin-qiz oʻgʻil-qiz qiz-yigit yigit-qiz kelin-kuyov quda-anda bola-chaqa nabira-chevara avlod-ajdod "
    "ajdod-avlod qarindosh-urugʻ qavm-qarindosh xesh-aqrabo urugʻ-aymoq qoʻni-qoʻshni yor-doʻst yor-birodar doʻst-yor "
    "doʻst-birodar doʻst-dushman el-yurt el-xalq mehmon-izlom ustoz-shogird ustoz-murabbiy usta-shogird yosh-qari "
    "yosh-yalang erkak-ayol ayol-erkak bolalar-oʻsmirlar talaba-yoshlar professor-oʻqituvchi trener-oʻqituvchi "
    "general-mayor general-leytenant general-polkovnik al-xorazmiy al-buxoriy al-farobiy al-fargʻoniy "
    # the house, food and things
    "uy-joy hovli-joy turar-joy idish-tovoq qozon-tovoq kosa-tovoq qoshiq-sanchqi koʻrpa-toʻshak kiyim-kechak kiyim-bosh "
    "ust-bosh usti-bosh asbob-uskuna asbob-anjom jihoz-anjom daftar-kitob daftar-qalam kitob-daftar qogʻoz-qalam "
    "oltin-kumush oziq-ovqat nooziq-ovqat non-tuz non-choy osh-non osh-suv choy-non choy-qand qand-qurs goʻsht-yogʻ "
    "goʻsht-sut sut-qatiq un-yogʻ yogʻ-moy sabzi-piyoz meva-cheva meva-sabzavot qovun-tarvuz don-dun don-dukkak "
    "yem-xashak dori-darmon oʻq-dori qurol-yarogʻ qurol-aslaha bino-inshoot xom-ashyo uy-muzey uy-roʻzgʻor "
    "muzey-qoʻriqxona kreslo-aravacha ip-kalava lak-boʻyoq xat-xabar shtrix-kod "
    # nature and the body
    "yer-suv yer-osmon osmon-yer yer-mulk suv-havo ob-havo atrof-muhit togʻ-tosh togʻ-kon bogʻ-rogʻ bogʻ-dala dala-dasht "
    "choʻl-biyobon oʻt-oʻlan dov-daraxt gul-chechak qurt-qumursqa qoʻy-echki ot-ulov chang-toʻzon chang-gʻubor loy-balchiq "
    "qum-shagʻal qum-tosh tosh-shagʻal qor-yomgʻir yomgʻir-qor sel-toshqin oy-yulduz "
    "qoʻl-oyoq oyoq-qoʻl bosh-koʻz bosh-oyoq bosh-miya yurak-qon yurak-tomir qon-tomir qon-qarindosh koʻz-quloq "
    "quloq-burun oʻpka-yurak asab-ruhiy nerv-mushak asab-mushak suyak-mushak suyak-boʻgʻim jigar-buyrak teri-tanosil "
    "oshqozon-ichak daraxt-buta tuproq-iqlim "
    # work and money
    "ish-harakat ish-kuch hisob-kitob hisobvaraq-faktura mol-mulk mol-hol mol-qoʻy pul-mablagʻ narx-navo kirim-chiqim "
    "daromad-xarajat daromad-buromad sarf-xarajat foyda-zarar zarar-foyda foyda-ziyon import-eksport eksport-import "
    "oldi-sotdi oldi-berdi oldi-qochdi bordi-keldi bordi-boʻldi kirdi-chiqdi kasb-hunar kasb-kor chora-tadbir "
    "tartib-intizom tartib-taomil tartib-qoida qonun-qoida huquq-majburiyat huquq-tartibot maqsad-vazifa "
    "taklif-mulohaza arz-shikoyat savol-javob ogʻzaki-yozma yozuv-chizuv taʼlim-tarbiya maktab-internat maktab-gimnaziya "
    "tajriba-sinov reja-jadval reja-grafik biznes-reja media-reja toʻlov-kontrakt toʻlov-shartnoma targʻibot-tashviqot "
    "yoʻl-transport yoʻl-yoʻriq yoʻl-qurilish yigʻim-terim qoʻllab-quvvat asrab-avayla oʻrta-maxsus kredit-modul "
    "seminar-trening master-klass press-klub press-reliz press-konferensiya fors-major talon-toroj jinoyat-protsessual "
    "nazorat-kassa kripto-aktiv kripto-birja tovar-moddiy tovar-xom apparat-dasturiy fan-texnika "
    "togʻ-metallurgiya kon-metallurgiya neft-gaz neft-kimyo gaz-kimyo gaz-kondensat kimyo-texnologiya temir-beton "
    "paxta-toʻqimachilik gʻalla-paxta charm-poyabzal tikuv-trikotaj yuk-yoʻlovchi avtomobil-transport bank-moliya "
    "kredit-moliya soliq-bojxona audit-konsalting sud-tergov sud-huquq sud-ekspert sud-tibbiy "
    "davlat-xususiy "
    # the mind and the heart
    "ilm-fan ilm-maʼrifat ilm-hikmat bilim-koʻnikma aql-idrok aql-hush aql-farosat aql-zakovat ong-tafakkur fikr-mulohaza "
    "fikr-xayol oʻy-xayol oʻy-fikr orzu-umid orzu-havas orzu-istak baxt-saodat baxt-iqbol shod-xurram "
    "oʻyin-kulgi gʻam-tashvish gʻam-gʻussa gʻam-alam dard-alam dard-hasrat azob-uqubat jabr-zulm jabr-sitam mehr-oqibat "
    "mehr-muhabbat mehr-shafqat mehr-muruvvat mehr-saxovat hurmat-ehtirom izzat-hurmat izzat-ikrom obroʻ-eʼtibor "
    "qadr-qimmat shon-sharaf shon-shuhrat or-nomus odob-axloq xulq-atvor xulq-odob urf-odat rasm-rusum toʻy-hasham "
    "toʻy-maʼraka toʻy-tomosha kuch-quvvat kuch-qudrat kuch-gʻayrat gʻayrat-shijoat xatti-harakat saʼy-harakat shart-sharoit "
    "mazmun-mohiyat maʼno-mazmun maʼno-mohiyat sir-asror xavf-xatar shubha-gumon xato-kamchilik yutuq-kamchilik "
    "gap-soʻz soʻz-gap bahs-munozara imo-ishora hiyla-nayrang shovqin-suron urush-janjal janjal-toʻpolon ahvol-ruhiya "
    "hol-ahvol sihat-salomat ism-sharif ismi-sharif nom-nishon "
    # what sort, how and when
    "katta-kichik baland-past past-baland uzoq-yaqin issiq-sovuq achchiq-chuchuk yaxshi-yomon oson-qiyin ogʻir-yengil "
    "boy-kambagʻal toʻgʻri-notoʻgʻri rost-yolgʻon yolgʻon-yashiq bor-yoʻq oz-koʻp ozmi-koʻp kam-koʻst past-past "
    "tinch-omon tinch-totuv ahil-inoq ahil-totuv inoq-ahil eson-omon omon-eson sogʻ-salomat sogʻ-omon toza-ozoda "
    "aniq-ravshan ochiq-oydin ochiq-oshkor yakka-yolgʻiz uzil-kesil uzuq-yuluq ola-bula egri-bugri qingʻir-qiyshiq rang-barang "
    "turli-tuman qarama-qarshi mayda-chuyda chala-chulpa chala-yarim yarim-yorti pala-partish apil-tapil "
    "shosha-pisha asta-sekin sekin-asta birin-ketin oldin-ketin oldinma-ketin kecha-kunduz kunduz-kecha kecha-bugun "
    "bugun-erta erta-indin erta-kech kun-tun tun-kun qishin-yozin ora-sira onda-sonda unda-bunda ana-mana yon-atrof "
    "qishloq-shahar shahar-qishloq koʻcha-koʻy xilma-xil biror-bir folklor-etnografik"
)


def _pairs() -> dict:
    """:data:`PAIRS` by their first words: what the second begins with, also
    before a suffix that turns its ``k`` and ``q`` into ``g`` and ``gʻ``."""
    out = {}
    for pair in PAIRS.split():
        first, second = pair.split("-")
        out[first] = out.get(first, ()) + (second,)
        if second[-1] in "kq":  # kichik, kichigi; tovoq, tovogʻi
            out[first] += (second[:-1] + ("g" if second[-1] == "k" else "g\u02bb"),)
    return out


_PAIRS = _pairs()

#: Classes of words: two of one class are a pair (``yanvar-`` / ``fevralda``,
#: ``shimoli-`` / ``sharqiy``, ``oʻzbek-`` / ``rus``, ``uch-`` / ``toʻrtta``).
CLASSES = tuple(tuple(names.split()) for names in (
    "yanvar fevral mart aprel may iyun iyul avgust sentabr sentyabr oktabr oktyabr noyabr dekabr",
    "dushanba seshanba chorshanba payshanba juma shanba yakshanba",
    "bahor yoz kuz qish",
    "shimol shimoli shimoliy janub janubi janubiy sharq sharqiy gʻarb gʻarbiy",
    "bir ikki uch toʻrt besh olti yetti sakkiz toʻqqiz oʻn yigirma oʻttiz qirq ellik oltmish yetmish sakson toʻqson yuz ming",
    "oq qora qizil yashil sariq koʻk",
    "oʻzbek rus ingliz nemis fransuz ispan italyan arab fors turk moʻgʻul qozoq qirgʻiz tojik turkman qoraqalpoq tatar uygʻur "
    "xitoy koreys yapon hind lotin yunon",
))

# The suffixes that a line may begin with after a hyphen that divides a word,
# in latin_1995: those of a noun, one after another, and those of a verb. None
# begins with a vowel, since a word is not divided before one.
_NOUN_ENDS = (
    "(?:lar(?:aro|cha)?)?(?:si|im|ing|imiz|ingiz|i|m|ng|miz|ngiz)?(?:ning|niki|ni|[gkq]a(?:cha)?|da(?:n|gi)?|dek|day)?"
    "(?:man|san|miz|siz|dir)?(?:lar)?(?:mi|ki|chi|gina|mikan|mikin|yoq|oq)?"
)
_VERB_ENDS = (
    "(?:ma)?(?:(?:di|sa)(?:m|ng|k|ngiz|lar)?"
    "|(?:[gkq]an|[ay]?(?:digan|yotgan)|mas|moq|mog\u02bb|[iu]?sh|uv|[ou]?vchi)(?:li[kg])?" + _NOUN_ENDS
    + "|moq(?:da|chi)(?:man|san|miz|siz|lar)?|yap(?:ti|man|san|miz|siz)?(?:lar)?|yoti[br]"
    "|sin(?:lar)?|i?b|ng(?:iz|lar)?|[gkq]a(?:ch|ni|li)|[gkq]un(?:cha|ga(?:cha)?|icha|iga)|gudek|gin"
    "|(?:a|y)(?:di(?:lar)?|man|san|miz|siz|lik)?|(?:a|i)?r(?:lar)?|may(?:di|man|san|miz|siz)?(?:lar)?)(?:mi|ki|chi)?"
)
#: One or more suffixes, whole: ``ilmiy-`` / ``lik``, ``kelish-`` / ``tirish``.
_SUFFIXES_RE = re.compile(
    "(?:roq|(?:li|siz|dor|dosh|simon|chi|cha|viy|[gkq]i)?(?:li[kgq]\u02bb?)?" + _NOUN_ENDS + ")"
    "|(?:l(?:a(?:n|sh|t)?|o)|tir|dir|[gkq]az|[gkq]iz|sat)(?:tir|il|in|ish|t)*" + _VERB_ENDS
    + "|(?:man|san|miz|siz|di|digan)(?:lar)?|kin|kan|lab|(?:ma|lama|siya|ta|don|tali[kg]|tirma|tirgich|movchili[kg])" + _NOUN_ENDS
    + "|(?:li)?ligicha|" + _VERB_ENDS
)
# Those that only follow a vowel (oʻqi-tilgan, chiqa-rish, texnologi-yalar), and
# the last letter of a word before its suffixes (hujjatla-rini).
_SUFFIXES_AFTER_VOWEL_RE = re.compile(
    "(?:t|r|l|n|sh)(?:tir|il|in|ish|t)*" + _VERB_ENDS + "|ya(?:t|viy)?" + _NOUN_ENDS
    + "|(?:sh|ch|g\u02bb|[^aeiou])i(?:m|ng|miz|ngiz)?(?:ning|ni|ga|da(?:n|gi)?|siz|dir)?"
)
# The second parts of compounds that are written together: mehmonxona,
# huquqshunos, savdogar.
_SECOND_PARTS_RE = re.compile(
    "(?:xona|noma|shunos|go\u02bby|boz|do\u02bbz|kash|paz|soz|parvar|parast|furush|kor|gar|gir|bon|dor|zor|baxsh|bop|poya|navis"
    "|xo\u02bbr|iston|obod|tepa|goh|saroy|qoq|bardosh|buzar|vara(?:q|g\u02bb)|meyster|oldi|langar|tejam|sevar|rang|mijoz|sifat|talab|tushdi).*"
)
# Adjectives in -iy of five letters or fewer that begin no longer word.
_SHORT_ADJECTIVES = frozenset("ilmiy diniy ruhiy asliy aqliy".split())
# Halves of a word that end as a first word does: xomashyo, osoyishtalik.
_NOT_FIRST = frozenset("xomash osoyish strik konflik videofik polik".split())
# Words that stand first in many pairs, and in a word of its own only before a
# suffix or a second part: oʻquv-metodik, but oʻquvchi; savdo-sotiq, but savdogar.
FIRST_WORDS = frozenset(
    "agrar axborot o\u02bbquv savdo moliya sanoat qurilish loyiha arxitektura konsert transport normativ kommunal tijorat "
    "veb energetika yoqilg\u02bbi".split()
)
_VERBAL_NOUN_RE = re.compile(".{2,}[ia]sh(?:" + _NOUN_ENDS + ")")
_IK_IY_RE = re.compile(".{3,}(?:i[ky]|ig)(?:li[kg])?(?:" + _NOUN_ENDS + ")")

_VERB = "di(?:m|ng|k|ngiz|lar)|(?:[^aeious\u02bb]|.ma)sa(?:m|ng|k|ngiz|lar)?|yapti(?:lar)?"
_PAST = f"(?:[^aeioud]|.a)di|(?:o\u02bbq|to\u02bbq|tan)idi|{_VERB}"
#: How a verb ends before each of these particles (``latin_1995``): in the past
#: (``keldi-da``) or the conditional (``boʻlsa-chi``), and before ``-chi`` in the
#: imperative (``boring-chi``). There the hyphen stays; after a noun they are
#: suffixes, or parts of the word (``maktab-`` / ``da``, ``ish-`` / ``chi``).
VERBS_BEFORE = {
    "da": _PAST,
    "yu": _PAST,
    "u": f"{_PAST}|gan",
    "a": f"{_PAST}|gan",
    "ya": f"[^aeioudnr]di|{_VERB}",
    "chi": f"{_PAST}|ing(?:iz|lar)?|aylik|sin(?:lar)?",
}
_VERBS_BEFORE_RE = {particle: re.compile(f".+(?:{ends})") for particle, ends in VERBS_BEFORE.items()}
#: Verbs that have no ending in the imperative: ``kel-chi``.
IMPERATIVES = frozenset(
    "ayt ber bor boʻl eshit kel ket koʻr kut och oʻqi oʻyla qara qil qoʻy tingla tur yoz yur".split()
)
#: Nouns that end as a verb does: ``bandi-`` / ``da``.
NOT_VERBS = (
    "(?:old|omad|qand|.*(?:band|fond|stend|brend|trend|raund|jild|yezd|farzand|vard|dard|mard|ahd|qasd|naqd"
    "|qayd|dend|maqsad|sanad|adad|daromad|kamomad|chiqind|yig\u02bbind|cho\u02bbkind|qirind|oqind))i(?:lar)?"
    "|.*(?:xo|qa|o)dim|siydik"
)
_NOT_VERB_RE = re.compile(NOT_VERBS)
# Halves of a word, not words that are written twice: marmar, zilzila, tantana.
_NOT_TWICE = frozenset("mar bar kus pur qich shar tan vas zil".split())
# Words of one or two letters that are written twice: ich-ichidan, uy-uyiga.
_TWICE = frozenset("o\u02bbz oz uy ich".split())
# Words and parts of words that the next is written together with, besides
# _PREFIXES: umummilliy, televideniye.
_FIRST_PARTS = frozenset(
    "umum butun tele teleradio inter multi milli poli para anti texno tetra xush aero avia amino angio dermato fito immuno "
    "info kardio kiber post serebro surdo ultra g\u02bbayri yig\u02bbma qora yakka plast kimyo agrokimyo".split()
)
# The intensive of an adjective, with a hyphen for the end of its line: qop-qora,
# yam-yashil; not qopqoq.
_INTENSIVE_RE = re.compile("(?!qop-qo(?:q|g\u02bb))(?:((?:sh|ch|g\u02bb|[^aeiou\u02bb])?(?:o\u02bb|[aeiou]))p{1,2}a?-\\1|yam-ya|kum-ku).*")
# Two words with one ending: siyosiy-huquqiy, inglizcha-oʻzbekcha, kelgan-ketgan,
# ertami-kechmi, yigʻib-terib.
_ALIKE_RE = re.compile(".{3,}(iy|cha)-.{3,}\\1(?:lar|lik|ga|da|dan|ni|ning)*|.{2,}(gan|mi|ib)-.{2,}\\2(?:lar|ga|da|dagi|dan|ni|ning)*")
# What follows a hyphen that stands for the end of the next word: ilmiy- va
# oʻquv jarayoni.
_AFTER_HANGING = frozenset(("va", "yoki", "hamda"))
# Where va ends a word: chorva, surnames (Karimova, not Mikro- va makro-).
_BEFORE_VA = frozenset("chor kala konser muqo rezer sho\u02bbr suvoqo".split())
_SURNAME_RE = re.compile(".*(?:o|[iy]e)")
_PREFIXES = frozenset(
    "agro audio avto bio elektro etno evro foto geo gidro kino makro mikro mono moto nano neyro pnevmo psixo radio "
    "sotsio termo video yevro".split()
)

# --- lines ----------------------------------------------------------------------------------

#: The shortest line that is taken for one that goes on, in characters.
MIN_LINE = 20
#: The longest line of a page. Where one is longer, the lines are paragraphs and
#: are not joined.
MAX_LINE = 160
_ITEM_RE = re.compile(
    "[-\u2010-\u2015*\u2022\u2023\u25a0-\u25ff\u2713-\u2718\u00b7\u00a7\u2116\uf0b7]"
    "|\\(?[0-9]{1,3}(?:\\.[0-9]{1,3})*[.)]|[0-9]{1,3}(?:\\.[0-9]{1,3})+[ \t\u00a0]"
    "|\\(?(?:[A-Za-z\u0400-\u045f]|[IVXivx]{1,5})\\)|[IVX]{1,5}\\."
)
_NUMBER_RE = re.compile("[0-9 \u00a0.\u2013-]*")
_SENTENCE_END_RE = re.compile("[.!?\u2026][\"'»”’)\\]]{0,3}$")
_TABLE_RE = re.compile("\t|[ \u00a0]{3}")
_GREETINGS = ("hurmatli ", "qadrli ", "aziz ", "assalomu ", "ҳурматли ", "қадрли ", "азиз ", "ассалому ")
_CLOSINGS = ("hurmat bilan", "ehtirom bilan", "ҳурмат билан", "эҳтиром билан")


# --- the functions ----------------------------------------------------------------------------


class Mended(_Record):
    """One change of :func:`mend_detailed`: ``text[start:end]``, which is
    ``old``, becomes ``new``; ``kind`` is one of :data:`KINDS`."""

    __slots__ = ("start", "end", "old", "new", "kind")

    start: int
    end: int
    old: str
    new: str
    kind: str

    def __init__(self, start: int, end: int, old: str, new: str, kind: str) -> None:
        super().__init__(start, end, old, new, kind)


def mend(text: str, *, lines: bool = False, words=None) -> str:
    """``text``, copied from a PDF, with its marks, words and letters put
    together again (0.18.0). Mend first, then convert.

    >>> mend("Bu to ‘g ‘ri qaror edi.")
    'Bu toʻgʻri qaror edi.'
    >>> mend("Suv kecha-\\nkunduz oqdi, ish-\\nlar bitdi.")
    'Suv kecha-kunduz oqdi, ishlar bitdi.'

    With ``lines=True`` the lines of a paragraph are joined too. An empty line,
    the items of a list, a heading, a greeting and a signature keep their
    lines. How long the lines are, the signs at their ends and the capital
    letters say which end inside a paragraph.

    >>> mend("Bugungi kunda taʼlim sohasida katta\\noʻzgarishlar boʻlmoqda.", lines=True)
    'Bugungi kunda taʼlim sohasida katta oʻzgarishlar boʻlmoqda.'

    ``words`` tells which words there are, where the letters do not: a
    :class:`~akademtranslit.WordList`, a function that takes a word and is true
    for one that it knows, or anything with ``in``. It is asked about a word in
    lowercase with the marks of the library, as the text writes it and then in
    ``latin_1995``. With it, words divided within a line are joined too, and at
    the end of a line two words that it knows are a pair.

    >>> mend("Bu tad- qiqot yangi.", words=WordList(["tadqiqot"]))
    'Bu tadqiqot yangi.'
    >>> mend("qarz-\\nhavola", words={"qarz", "havola"})
    'qarz-havola'

    :raises TypeError: ``text`` is not a ``str``, or ``words`` cannot be asked.
    """
    return _applied(text, _changes(text, lines, words))


def mend_detailed(text: str, *, lines: bool = False, words=None) -> list:
    """What :func:`mend` changes, as :class:`Mended` records in the order of
    the text (0.18.0). They do not overlap, and with each ``old`` replaced by its
    ``new`` the text is that of :func:`mend`.

    >>> mend_detailed("Loyiha bo ‘yicha")
    [Mended(start=8, end=11, old='o ‘', new='oʻ', kind='mark')]
    """
    return [Mended(start, end, text[start:end], new, kind) for start, end, new, kind in _changes(text, lines, words)]


def _changes(text: str, lines: bool = False, words=None, settings=None) -> list:
    """The changes of :func:`mend`: ``(start, end, new, kind)``, in order. The
    terms of ``settings``, a :class:`~akademtranslit.Protect`, stay too."""
    if not isinstance(text, str):
        raise TypeError(f"text must be a str, not {type(text).__name__}")
    known = _asker(words)
    out = []
    for _ in range(ROUNDS):
        changes = _round(text, lines, known, settings)
        if not changes:
            break
        out = _composed(out, changes)
        text = _applied(text, changes)
    return out


def _round(text: str, lines: bool, known, settings) -> list:
    """The changes of one round. What is closed is looked for only in a text
    that would change without it."""
    first = _characters(text)
    clean = _applied(text, first)
    then = _steps(clean, bytearray(len(clean)), lines, known)
    if not (first or then):
        return []
    closed = _closed(clean, settings)
    if not any(closed):
        return _composed(first, then)
    kept = _outside(first, closed)
    if len(kept) != len(first):  # https://example.com/oﬁs
        first = kept
        clean = _applied(text, first)
        closed = _closed(clean, settings)
    return _composed(first, _steps(clean, closed, lines, known))


def _steps(text: str, closed: bytearray, lines: bool, known) -> list:
    """The changes of a round after those of the characters."""
    first = _marks(text, closed, known)
    text = _applied(text, first)
    closed = _moved(closed, first)
    then, joined = _hyphens(text, closed, known)
    if lines:
        then = sorted(then + _lines(text, closed, joined))
    return _composed(first, then)


def _asker(words):
    """A function that says whether ``words`` knows a word, or ``None``."""
    if words is None:
        return None
    if isinstance(words, WordList):
        ask = words.known
    elif callable(words):
        ask = words
    elif hasattr(words, "__contains__") and not isinstance(words, (str, bytes)):
        ask = words.__contains__
    else:
        raise TypeError(f"words must be a WordList, a function or a set of words, not {type(words).__name__}")

    def known(word: str) -> bool:
        word = canonicalize_marks(word.lower())
        if ask(word):
            return True
        latin = _latin(word)
        return latin != word and bool(ask(latin))

    return known


# --- changes -------------------------------------------------------------------------------------


def _applied(text: str, changes: list) -> str:
    """``text`` with ``changes`` made."""
    if not changes:
        return text
    out, done = [], 0
    for start, end, new, _ in changes:
        out += (text[done:start], new)
        done = end
    out.append(text[done:])
    return "".join(out)


def _composed(first: list, then: list) -> list:
    """``first``, changes of a text, and ``then``, changes of the text that
    ``first`` makes, as changes of the text. Two that overlap are one, of the
    kind of the later."""
    if not first or not then:
        return first or then
    out = []
    shift = 0  # what to add to a place in the new text for the place in the old
    n = 0
    for start, end, new, kind in then:
        while n < len(first):
            a, b, letters, _ = first[n]
            if a - shift + len(letters) > start:
                break
            out.append(first[n])
            shift += b - a - len(letters)
            n += 1
        old_start = start + shift
        while n < len(first):
            a, b, letters, _ = first[n]
            at = a - shift
            if at >= end:
                break
            if at < start:  # its first letters stay
                new = letters[:start - at] + new
                old_start = a
            if at + len(letters) > end:  # its last letters, too
                new += letters[end - at:]
                end = at + len(letters)
            shift += b - a - len(letters)
            n += 1
        out.append((old_start, end + shift, new, kind))
    return out + first[n:]


def _moved(closed: bytearray, changes: list) -> bytearray:
    """``closed`` for the text that ``changes`` make: what is new is open."""
    if not changes:
        return closed
    out, done = bytearray(), 0
    for start, end, new, _ in changes:
        out += closed[done:start]
        out += bytes(len(new))
        done = end
    return out + closed[done:]


def _outside(changes: list, closed: bytearray) -> list:
    """Those of ``changes`` that are not inside a closed part of the text that
    they make."""
    out, shift = [], 0
    for change in changes:
        start, end, new, _ = change
        at = start - shift
        shift += end - start - len(new)
        if new:
            inside = closed[at]
        else:
            inside = 0 < at < len(closed) and closed[at - 1] == closed[at] != 0
        if not inside:
            out.append(change)
    return out


def _closed(text: str, settings) -> bytearray:
    """What of ``text`` stays as it is: for each character, not 0 if it is in a
    protected span or an English or Russian passage."""
    closed = bytearray(len(text))
    n = 1
    spans = _spans(text, _settings(True))
    if settings is not None and settings.terms:
        spans += _spans(text, settings)
    for a, b, kind in spans:
        if kind is not None:
            closed[a:b] = bytes((n,)) * (b - a)
            n = 3 - n  # two spans side by side are two
    for a, b in english_spans(text) + russian_spans(text):
        closed[a:b] = b"\x03" * (b - a)
    return closed


# --- characters ------------------------------------------------------------------------------------


def _characters(text: str) -> list:
    """The changes of glyphs and of what does not show. A soft hyphen where a
    word is divided stays for :func:`_hyphens`."""
    out = []
    for match in _CHARACTER_RE.finditer(text):
        at = match.start()
        ch = match.group()
        if ch == SOFT_HYPHEN and at and _in_a_word(text[at - 1]):
            divided = _BREAK_RE.match(text, at)
            if divided is not None and _in_a_word(text[divided.end():divided.end() + 1]):
                continue
        out.append((at, at + 1, LIGATURES.get(ch, ""), CHARACTER))
    return out


# --- words ---------------------------------------------------------------------------------------------


def _in_a_word(ch: str) -> bool:
    return ch in _LETTERS or ch in _MARKS or ch in _DIGITS


def _start_of(text: str, end: int) -> int:
    """Where the letters that end at ``end`` begin, with the marks after them;
    a word longer than MAX_WORD is not looked at to its beginning."""
    at = end
    least = max(0, end - MAX_WORD - 1)
    while at > least:
        ch = text[at - 1]
        if ch not in _LETTERS and not (ch in _MARKS and at > 1 and text[at - 2] in _LETTERS):
            break
        at -= 1
    return at


def _end_of(text: str, start: int) -> int:
    """Where the letters that begin at ``start`` end, with the marks between
    them and the one after an ``o`` or a ``g`` at the end."""
    at = start
    most = min(len(text), start + MAX_WORD + 1)
    while at < most:
        ch = text[at]
        if ch not in _LETTERS and not (
            ch in _MARKS and at > start and text[at - 1] in _LETTERS
            and (text[at - 1] in "oOgG" or text[at + 1:at + 2] in _LETTERS)
        ):
            break
        at += 1
    return at


def _goes_on(ch: str) -> bool:
    """``ch``, beside a run of letters, makes it a part of something else: a
    digit, or a letter that Uzbek does not have."""
    return ch.isalnum() and ch not in _MARKS or ch == "_"


def _latin(word: str) -> str:
    """``word`` in lowercase ``latin_1995``, with the marks of the library."""
    word = canonicalize_marks(word.lower())
    if not _CYRILLIC.isdisjoint(word):
        return cyrillic_word_to_latin_1995(word)
    if _LETTER_2026_RE.search(word):
        return latin_2026_word_to_1995(word)
    return word


def _capitals(word: str) -> bool:
    """``word`` is in capitals."""
    return word == word.upper()


def _one_case(left: str, right: str) -> bool:
    """``left`` and ``right`` may be two parts of one word by their capitals:
    ``O`` + ``zbekiston``, ``MA`` + ``LUMOT``, not ``Bu`` + ``Navoiy``."""
    if right[0] == right[0].lower():
        return len(left) < 2 or not _capitals(left)
    return _capitals(left) and _capitals(right) and (len(left) > 1 or len(right) > 1 or left in "OG")


# --- marks --------------------------------------------------------------------------------------------------


class _Apart:
    """A mark with a space beside it: ``left``, the letters before it from
    ``start`` to ``at``, and ``right``, those after it from ``then``, as the
    text writes them; ``before`` and ``after`` say where the space is."""

    __slots__ = ("start", "at", "then", "before", "after", "left", "right")


def _apart(text: str, closed: bytearray, mark: int):
    """The :class:`_Apart` of the mark at ``mark``, or ``None``."""
    before = mark > 1 and text[mark - 1] in _SPACES
    after = text[mark + 1:mark + 2] in _SPACES
    if not (before or after):
        return None
    it = _Apart()
    it.before = before
    it.after = after
    it.at = at = mark - 1 if before else mark
    if at == 0 or text[at - 1] not in _LETTERS or closed[at - 1]:
        return None
    it.start = _start_of(text, at)
    if it.start and _goes_on(text[it.start - 1]):
        return None
    it.then = then = mark + 2 if after else mark + 1
    it.left = text[it.start:at]
    it.right = ""
    if then < len(text) and text[then] in _LETTERS and not closed[then]:
        end = _end_of(text, then)
        if end < len(text) and _goes_on(text[end]):
            return None
        it.right = text[then:end]
    elif then < len(text) and (_goes_on(text[then]) or text[then] in _MARKS):
        return None
    return it


def _marks(text: str, closed: bytearray, known) -> list:
    """The changes of the marks that stand apart from their letters."""
    apart = {}
    for match in _MARK_RE.finditer(text):
        mark = match.start()
        if closed[mark]:
            continue
        it = _apart(text, closed, mark)
        if it is not None and _CYRILLIC.isdisjoint(it.left + it.right) and not _FOREIGN_LETTER_RE.search(it.left + it.right):
            apart[mark] = it
    out = _signs(text, closed) if _SIGN_RE.search(text) else []
    if not apart:
        return out
    quotes = _quotes(text, closed, apart)
    new = _LETTER_2026_RE.search(text) is not None and _LETTER_1995_RE.search(text) is None
    word = ""  # the word that the last change put together, up to its right part
    whole = ""  # with that part
    goes_on = -1  # where that part begins
    letters = []  # the changes of oʻ and gʻ in it
    for mark, it in apart.items():
        chained = it.start == goes_on
        left = word + it.left if chained else it.left
        if len(left) + len(it.right) > MAX_WORD:
            continue
        join = _mark_joins(text[mark], it, _latin(left), mark in quotes, known)
        if join == BOTH and not _one_case(left, it.right):
            join = NEITHER
        if join == NEITHER:
            continue
        if not chained:
            _in_2026(out, letters, new or _LETTER_2026_RE.search(whole) is not None)
            letters = []
        letter = left[-1]
        sign = TUTUQ
        if letter in "oOgG":
            sign = TURNED_COMMA
            letters.append(len(out))
        out.append((it.at - 1, it.then if join == BOTH else mark + 1, letter + sign, MARK))
        word = left + sign
        whole = word + it.right
        goes_on = it.then if join == BOTH else -1
    _in_2026(out, letters, new or _LETTER_2026_RE.search(whole) is not None)
    return sorted(out)


def _in_2026(changes: list, letters: list, new: bool) -> None:
    """With ``new``, the changes at ``letters`` write ``ö`` and ``ğ``."""
    if new:
        for n in letters:
            start, end, letter, kind = changes[n]
            changes[n] = (start, end, _ONE_LETTER[letter[0]], kind)


# What _mark_joins says of a mark: nothing changes; it goes to the letter
# before it; that, and the letters after it follow.
NEITHER, LEFT, BOTH = 0, 1, 2


def _is_part(left: str, right: str) -> bool:
    """``left``, before a mark, is a part of a word and no word: ``bo``,
    ``toʻg``, ``ma``. ``right`` is what is after the mark."""
    if not _mark_between(left, right):
        return False
    if left[-1] == "o":
        return _BEFORE_O_RE.fullmatch(left) is not None
    if left[-1] == "g":
        return left == "g" or left.endswith("o\u02bbg") and right.startswith("ri")
    if left in _ALSO_WORDS:
        return _AFTER_WORDS_RE.match(left + TUTUQ + right) is not None
    return left in BEFORE_TUTUQ


def _mark_between(left: str, right: str) -> bool:
    """A mark may stand between these letters. No vowel follows ``oʻ``, no
    consonant a ``gʻ`` that begins a word, and ``ʼ`` parts a vowel and a
    consonant (but ``asʼhob``): so it is in ``evaluation/lexuz-2026-12``."""
    vowel = right[:1] in _VOWEL_LETTERS
    if left[-1] == "g":
        return vowel or left != "g"
    return right != "" and (vowel != (left[-1] in _VOWEL_LETTERS) or left in ("as", "is") and right[0] == "h")


def _mark_joins(mark: str, it: _Apart, left: str, quote: bool, known) -> int:
    """What the mark of ``it`` joins. ``left`` is what is before it, in
    ``latin_1995``, with the parts that are joined already."""
    right = _latin(it.right)
    last = left[-1]
    if not "a" <= last <= "z":  # ö and ğ have their mark
        return NEITHER
    in_g = last == "g" and _ENDS_IN_G_RE.fullmatch(left) is None or left == ENDS_IN_O
    if not right:  # before a sign or the end: togʻ, obroʻ
        return LEFT if in_g and it.before and not quote and mark in "\u2018\u02bb" else NEITHER
    if known is not None and known(left + (TURNED_COMMA if last in "og" else TUTUQ) + right):
        if it.after and not it.before or not (known(left) and known(right)):
            return BOTH
    if quote:
        return NEITHER
    if left in ("o", "g") and (
        right in _AFTER_LETTERS or right.startswith(_NAMES_LETTERS) or not _mark_between(left, right)
    ):
        return LEFT if it.before and it.after else NEITHER
    if not _mark_between(left, right):
        return LEFT if in_g and it.before and it.after and mark in "\u2018\u02bb" else NEITHER
    if _is_part(left, right):
        return BOTH
    if it.before and not it.after:
        if known is not None and known(left) and known(right):
            return NEITHER
        if last == "o" or in_g:
            return BOTH
        return BOTH if last != "g" and mark in "\u2019\u02bc" else NEITHER
    if last == "o" and _VOWEL_LETTERS.isdisjoint(right):  # semizo ‘ t: no word is without a vowel
        return BOTH
    if mark in "\u2018\u02bb":
        if it.before:
            return LEFT if in_g else NEITHER
        if last == "o" and left != ENDS_IN_O:
            return BOTH
    return NEITHER


def _signs(text: str, closed: bytearray) -> list:
    """The changes of ``ъ`` apart from its letters."""
    out = []
    for match in _SIGN_RE.finditer(text):
        mark = match.start()
        if closed[mark]:
            continue
        it = _apart(text, closed, mark)
        if it is None or not it.right or it.right[0] in "ъЪ" or not _CYRILLIC.issuperset(it.left + it.right):
            continue
        if not _one_case(it.left, it.right):
            continue
        # No word begins with ъ; and what ends in it is a part of a word.
        if it.after and not _is_part(_latin(it.left), _latin(it.right)):
            continue
        out.append((it.at, it.then, text[mark], MARK))
    return out


def _quotes(text: str, closed: bytearray, apart: dict) -> set:
    """The marks that open or close a quote: ``Kino ‘zamonaviy’ uslubda``.

    A mark that opens stands before a letter and after a space or a sign, and
    one that closes after a letter or a sign and before no letter. A closing
    one closes the nearest that is open and that it pairs with
    (:data:`~akademtranslit.rules.QUOTE_PAIRS`), in the paragraph; one after a
    part of a word (``bo ‘yicha``) only in the sentence, only when no other is
    open, and not after ``o`` or ``g``."""
    out = set()
    open_marks = {}  # (the mark, after a part of a word): [(offset, sentence)]
    sentence = 0
    for match in _QUOTE_SCAN_RE.finditer(text):
        mark = match.start()
        ch = text[mark]
        if ch not in QUOTE_MARKS:
            sentence += 1
            if ch in _NEWLINES:
                open_marks = {}
            continue
        if closed[mark]:
            continue
        it = apart.get(mark)
        if it is not None and not it.right:
            it = None
        after = text[mark + 1:mark + 2]
        if after and _in_a_word(after):
            if after not in _DIGITS and (mark == 0 or text[mark - 1] in _BEFORE_QUOTE):
                part = it is not None and not _divided_before(text, it.start) and _is_part(_latin(it.left), _latin(it.right))
                open_marks.setdefault((ch, part), []).append((mark, sentence))
            continue
        if mark == 0 or text[mark - 1] in " \t\u00a0" or text[mark - 1] in _NEWLINES:
            continue
        for part in _may_close(text, mark, it):
            found = None
            for opening in _OPENED_BY[ch]:
                some = open_marks.get((opening, part))
                if some and (not part or some[-1][1] == sentence) and (found is None or some[-1] > found[-1]):
                    found = some
            if found is not None:
                out.update((found.pop()[0], mark))
                break
    return out


def _divided_before(text: str, start: int) -> bool:
    """The letters from ``start`` follow a hyphen at the end of a line: they
    may be the end of a word (``ki-`` / ``no``)."""
    return start > 1 and text[start - 1] in _NEWLINES and text[start - 2] in _HYPHENS


def _may_close(text: str, mark: int, it) -> tuple:
    """What the mark at ``mark``, after no space and before no letter, may
    close: quotes after a word, ``False``, and after a part of a word, ``True``.
    The mark of a letter closes nothing: ``bogʻ``, ``manʼ``, ``o‘ rganish``."""
    if text[mark - 1] not in _LETTERS:
        return False, True
    start = _start_of(text, mark)
    left = _latin(text[start:mark])
    if start and text[start - 1] in QUOTE_MARKS:  # ‘Navroʻz’
        return (False,)
    if left in _ENDS_IN_TUTUQ or it is not None and _is_part(left, _latin(it.right)):
        return ()
    if left[-1] in "og":
        return (False,) if text[mark] in "'`\u2019" else ()
    return False, True


# --- hyphens -----------------------------------------------------------------------------------------------


# What _stays says of a hyphen at the end of a line: a word is divided there;
# the hyphen is the word's own; nothing changes.
DIVISION, STAYS, LEAVE = 0, 1, 2


def _hyphens(text: str, closed: bytearray, known) -> tuple:
    """The changes of the hyphens at the ends of lines and before spaces, and
    where the newlines are that they take away."""
    out, joined = [], set()
    group = []  # the divisions one after another: (start, at, end, newline)
    for match in _BREAK_RE.finditer(text):
        at, end = match.span()
        newline = match.start(1)
        if newline < 0 and known is None and text[at] != SOFT_HYPHEN:
            continue
        if at == 0 or end >= len(text) or closed[at - 1] or closed[at] or closed[end]:
            continue
        if newline >= 0 and _ITEM_RE.match(text, end):
            continue
        before, then = text[at - 1], text[end]
        if before in _DIGITS or then in _DIGITS:
            if newline >= 0 and _in_a_word(before) and _in_a_word(then) and then not in _MARKS:
                out.append((at, end, _hard(text[at]), HYPHEN))
                joined.add(newline)
            continue
        if then not in _LETTERS:
            continue
        start = _start_of(text, at)
        if start == at:
            continue
        if group and group[-1][2] != start:
            _divided(text, group, known, out, joined)
            group = []
        group.append((start, at, end, newline))
    if group:
        _divided(text, group, known, out, joined)
    return sorted(out), joined


def _hard(hyphen: str) -> str:
    """The hyphen to write for ``hyphen`` where it stays."""
    return "-" if hyphen == SOFT_HYPHEN else hyphen


def _divided(text: str, group: list, known, out: list, joined: set) -> None:
    """The changes of ``group``, divisions with letters between them only."""
    first = group[0][0]
    if len(group) > MAX_DIVISIONS or first and _goes_on(text[first - 1]):
        return
    last = _end_of(text, group[-1][2])
    if last < len(text) and _goes_on(text[last]):
        return
    pieces = [text[start:at] for start, at, _, _ in group] + [text[group[-1][2]:last]]
    whole = "".join(pieces)
    if len(whole) > MAX_WORD or _FOREIGN_LETTER_RE.search(whole):
        return

    def change(n: int, new: str) -> None:
        _, at, end, newline = group[n]
        out.append((at, end, new, INNER_HYPHEN if newline < 0 else HYPHEN))
        if newline >= 0:
            joined.add(newline)

    if not (_CYRILLIC.issuperset(whole) or _CYRILLIC.isdisjoint(whole)):
        if len(group) == 1 and group[0][3] >= 0 and is_roman_numeral(pieces[0], following=_latin(pieces[1])):
            change(0, _hard(text[group[0][1]]))  # XX-асрда
        return

    # Runs of pieces, (first, after the last), without the inner hyphens that
    # words does not know; what it knows is one piece.
    runs, n = [[(0, 1)]], 0
    while n < len(group):
        if group[n][3] >= 0 or text[group[n][1]] == SOFT_HYPHEN:
            runs[-1].append((n + 1, n + 2))
            n += 1
            continue
        since = runs[-1][-1][0]
        if _one_case("".join(pieces[since:n + 1]), pieces[n + 1]):
            for stop in range(len(pieces), n + 1, -1):
                if known("".join(pieces[since:stop])):
                    break
            else:
                stop = 0
        else:
            stop = 0
        if stop:
            for k in range(n, stop - 1):
                change(k, "")
            runs[-1][-1] = (since, stop)
            n = stop - 1
        else:
            runs.append([(n + 1, n + 2)])
            n += 1
    for run in runs:
        _divided_at_lines(text, ["".join(pieces[a:b]) for a, b in run], [b - 1 for _, b in run[:-1]], group, known, change)


def _divided_at_lines(text: str, pieces: list, breaks: list, group: list, known, change) -> None:
    """The changes of the divisions ``breaks`` between ``pieces``. Those of one
    word are all made or none is: what is left must read the same again."""
    parts, waiting = [pieces[0]], []
    for i, n in enumerate([*breaks, None]):
        verdict = LEAVE
        if n is not None:
            verdict = DIVISION if group[n][3] < 0 else _stays("".join(parts), "".join(pieces[i + 1:]), pieces[i + 1], known)
            if verdict == DIVISION:
                waiting.append(n)
                parts.append(pieces[i + 1])
                continue
        if waiting:
            sure = {k for k, m in enumerate(waiting) if group[m][3] < 0}
            if len(sure) == len(waiting) or known is not None and known("".join(parts)) or _fits(parts, sure):
                for m in waiting:
                    change(m, "")
        if verdict == STAYS:
            change(n, _hard(text[group[n][1]]))
        if n is not None:
            parts, waiting = [pieces[i + 1]], []


def _stays(left: str, right: str, piece: str, known) -> int:
    """What the hyphen between ``left`` and ``right`` is. ``piece`` is what of
    ``right`` is on the next line."""
    a, b = _latin(left), _latin(right)
    one_word = False
    if known is not None:
        one_word, two_words = known(left + right), known(f"{left}-{right}")
        if one_word and two_words:  # The list has both and says nothing.
            one_word, known = False, None
        elif two_words:
            return STAYS
    letters = _letters(a)
    if _hangs(left, a, b) and not one_word:
        return LEAVE
    if a in _PAIRS and b.startswith(_PAIRS[a]):
        return STAYS
    if b.startswith(a) and (letters > 2 and a not in _NOT_TWICE or a in _TWICE):
        return STAYS
    if not one_word and _pair_by_rule(a, b):
        return STAYS
    if a.endswith("ma") and len(a) > 3 and b.startswith(a[:-2]):  # yuzma-yuz
        return STAYS
    if a.endswith("dan") and len(a) > 4 and b.startswith(a[:-3]) or a == "o\u02bbzini" and b == "o\u02bbzi":  # kundan-kunga
        return STAYS
    if piece[0] != piece[0].lower():
        if len(left) > 1 and _capitals(left) and _capitals(right):
            return DIVISION if one_word else LEAVE
        return STAYS
    if _capitals(left) and a != "o\u02bb":
        return STAYS if is_roman_numeral(left, following=b) else LEAVE
    if letters < 2 and a != "o\u02bb":
        return LEAVE
    if b == "ku":
        return STAYS
    if b in _VERBS_BEFORE_RE:
        if _VERBS_BEFORE_RE[b].fullmatch(a) and not _NOT_VERB_RE.fullmatch(a) or b == "chi" and a in IMPERATIVES:
            return STAYS
        if b in ("a", "u", "yu"):
            return LEAVE
    if one_word:
        return DIVISION
    if _ALIKE_RE.fullmatch(f"{a}-{b}") or _INTENSIVE_RE.fullmatch(f"{a}-{b}"):
        return STAYS
    if known is not None and _known_pair(a, b) and known(left) and known(right):
        return STAYS
    return DIVISION


def _letters(word: str) -> int:
    """How many letters ``word``, in ``latin_1995``, has: ``sh`` is one."""
    return len(_DIGRAPH_RE.sub("-", word))


def _is_a_part(a: str, b: str) -> bool:
    """``b``, what is after a hyphen, is the end of the word that ``a`` begins
    and no word of a pair: suffixes, or the second part of a compound."""
    return (
        _SUFFIXES_RE.fullmatch(b) is not None or _SECOND_PARTS_RE.fullmatch(b) is not None
        or a[-1] in _VOWEL_LETTERS and _SUFFIXES_AFTER_VOWEL_RE.fullmatch(b) is not None
    )


def _known_pair(a: str, b: str) -> bool:
    """Two words that ``words`` knows, and it does not know them as one, are a
    pair. A list has ``si``, ``dan`` and ``gan`` too, which are suffixes here
    (``maqola-`` / ``si``), and may lack a word: short halves (``ol-`` /
    ``din``) say nothing, nor does a part that is written together with any word
    (``umum-`` / ``milliy``)."""
    if min(_letters(a), _letters(b)) < 4 or _letters(a) + _letters(b) < 9:
        return False
    if a[-1] in _VOWEL_LETTERS and b[0] in _VOWEL_LETTERS:  # insho-ot
        return False
    return not (_is_a_part(a, b) or a in _PREFIXES or a in _FIRST_PARTS)


def _pair_by_rule(a: str, b: str) -> bool:
    """``a`` and ``b`` are a pair by what they are: two words of one class
    (:data:`CLASSES`); a whole word by its suffix (``-iy``, ``-ik``, ``-lik``,
    ``-chi``, ``-iya``, ``-ish``) or by :data:`FIRST_WORDS`, and what is no
    suffix; two nouns of actions (``olish-`` / ``sotish``)."""
    for names in CLASSES:
        if a in names and b.startswith(names):
            return True
    if a in _NOT_FIRST or _is_a_part(a, b):
        return False
    letters, after = _letters(a), _letters(b)
    if a in _SHORT_ADJECTIVES or a in FIRST_WORDS or letters > 5 and a.endswith(("iy", "lik")):
        return after > 2
    if letters > 5 and a.endswith("chi") or letters > 6 and a.endswith("iya"):
        return after > 3
    if a.endswith("ik"):
        return letters > 4 and (after > 4 or _IK_IY_RE.fullmatch(b) is not None)
    if a.endswith(("ish", "ash")):
        return letters > 4 and after > 4 or letters > 3 and _VERBAL_NOUN_RE.fullmatch(b) is not None
    return False


def _hangs(left: str, a: str, b: str) -> bool:
    """The hyphen after ``left`` stands for the end of the next word: ``ilmiy-
    va oʻquv``. ``a`` and ``b``, what is after it, are in ``latin_1995``."""
    if b not in _AFTER_HANGING:
        return False
    if b != "va":
        return True
    if len(a) < 4 or a in _BEFORE_VA:
        return False
    return not (left[0] != left[0].lower() and _SURNAME_RE.fullmatch(a) and a not in _PREFIXES)


def _fits(pieces: list, sure: set) -> bool:
    """A word may be divided into ``pieces`` at the ends of lines: between its
    syllables (:func:`~akademtranslit.hyphenation.cuts`), or where the letters
    do not tell, at a place where a syllable may begin. The pieces in ``sure``
    are parted from the next for sure."""
    word = "".join(pieces)
    places, sounds = cuts(word, word_class(word), True)
    if not places:
        return False
    vowels = [at for at, some in enumerate(sounds) for sound in some if sound in _VOWELS]
    at = 0
    for n, piece in enumerate(pieces):
        letters = sum(ch not in _MARKS for ch in piece)
        if letters < 2 and not (n == 0 and _latin(piece) == "o\u02bb"):
            return False
        at += len(piece)
        if n == len(pieces) - 1 or n in sure:
            continue
        for i, place in enumerate(places):
            if vowels[i] < at <= vowels[i + 1]:
                break
        else:
            return False
        if place is None:
            opening = [sound for some in sounds[at:vowels[i + 1] + 1] for sound in some if sound not in _VOWELS]
            if not sounds[at] or not opening or len(opening) > 2 or len(opening) == 2 and not may_open(*opening):
                return False
        elif place != at:
            return False
    return True


# --- lines ----------------------------------------------------------------------------------------------------


# What _next_line says: the lines are joined already; the next one begins with
# a small letter; with a capital, a digit or a sign; the line ends here.
JOINED, SMALL, LARGE, ENDS = 0, 1, 2, 3


def _lines(text: str, closed: bytearray, joined: set) -> list:
    """The changes of the lines that end inside a paragraph. ``joined`` are the
    newlines that :func:`_hyphens` takes away."""
    out = []
    # The lines of the text: where one begins, and its text begins and ends.
    lines, start = [], 0
    ends = [match.span() for match in _NEWLINE_RE.finditer(text)]
    for a, b in [*ends, (len(text), len(text))]:
        first, last = start, a
        while first < last and text[first] in " \t\u00a0":
            first += 1
        while last > first and text[last - 1] in " \t\u00a0":
            last -= 1
        lines.append((start, first, last))
        start = b
    # A paragraph is what is between two empty lines.
    n = 0
    while n < len(lines):
        stop = n
        while stop < len(lines) and lines[stop][1] < lines[stop][2]:
            stop += 1
        _paragraph(text, closed, joined, lines[n:stop], ends[n:stop], out)
        n = stop + 1
    return out


def _paragraph(text: str, closed: bytearray, joined: set, lines: list, ends: list, out: list) -> None:
    """:func:`_lines` for the lines of one paragraph."""
    if len(lines) < 2 or max(last - begins for _, begins, last in lines) > MAX_LINE:
        return
    goes_on = [
        JOINED if ends[n][0] in joined else _next_line(text, closed, ends[n][0], lines[n], lines[n + 1])
        for n in range(len(lines) - 1)
    ]
    # How long a line is that surely goes on.
    wide = max([last - start for (start, _, last), kind in zip(lines, goes_on) if kind in (JOINED, SMALL)], default=0)
    head = -1  # where the line that is put together begins
    length = 0
    for n, kind in enumerate(goes_on):
        start, begins, last = lines[n]
        if head < 0:
            head = begins
        length += last - begins
        if kind == JOINED:
            continue
        if kind != ENDS and not _greets(text, head, last):
            if kind == SMALL:
                join = length >= MIN_LINE
            else:
                # The last line of a paragraph is seldom as long as the others.
                full = _SENTENCE_END_RE.search(text, max(begins, last - 4), last) is not None
                join = wide >= 2 * MIN_LINE and (last - start) * 20 >= wide * (18 if full else 15)
            if join:
                out.append((last, lines[n + 1][1], " ", LINE))
                length += 1
                continue
        head = -1
        length = 0


def _next_line(text: str, closed: bytearray, newline: int, line: tuple, following: tuple) -> int:
    """How ``line`` goes on into the ``following``."""
    _, begins, last = line
    next_start, next_begins, next_last = following
    if closed[newline] or closed[last - 1] == 3 or closed[next_begins] == 3:
        return ENDS
    if next_begins - next_start > 1 or text[next_start] == "\t" or text[last - 1] in ":;":
        return ENDS
    if _TABLE_RE.search(text, begins, last) or _TABLE_RE.search(text, next_begins, next_last):
        return ENDS
    if _ITEM_RE.match(text, next_begins, next_last) or _NUMBER_RE.fullmatch(text, next_begins, next_last):
        return ENDS
    if text[next_begins:next_begins + 20].lower().startswith(_CLOSINGS):
        return ENDS
    if last - 1 > begins and text[last - 1] in _HYPHENS and _in_a_word(text[last - 2]):
        # A hyphen that _hyphens left: only ilmiy- va oʻquv is one line.
        left = text[_start_of(text, last - 1):last - 1]
        if not left or not _hangs(left, _latin(left), _latin(text[next_begins:_end_of(text, next_begins)])):
            return ENDS
    at = next_begins
    while at < next_last - 1 and at < next_begins + 3 and text[at] in "(«“„\"‘'":
        at += 1
    return SMALL if text[at] in _LETTERS and text[at] == text[at].lower() else LARGE


def _greets(text: str, head: int, last: int) -> bool:
    """The line from ``head`` to ``last`` is a greeting or a signature."""
    begins = text[head:head + 20].lower()
    return begins.startswith(_CLOSINGS) or begins.startswith(_GREETINGS) and text[last - 1] in "!,"
