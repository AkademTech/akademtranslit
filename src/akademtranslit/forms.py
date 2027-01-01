"""The forms of a word: which words of a list one word may be a form of (0.12.0).

Uzbek adds suffixes to a stem, one after another and in a fixed order:
``universitet`` + ``lar`` + ``i`` + ``dan``. :func:`stems` reads a word from
its end by a closed grammar of those suffixes and gives the words of a list
that they may follow; :func:`is_form` asks it of two words.

    >>> stems("universitetlari", {"universitet", "kitob"})
    ['universitet']
    >>> stems("oʻqiyman", {"oʻqimoq"})
    ['oʻqimoq']
    >>> is_form("vazirligining", "vazirlik"), is_form("gulxan", "gul")
    (True, False)

The caller gives the list: the library ships none. A verb is in it as its
``-moq`` word (``oʻqimoq``). The result says what the letters allow, not what
the word means in its text: ``otlar`` is a form of ``ot`` whether it is a
horse or a noun.

Two levels. By default only the suffixes that change a word are read: the
plural, the possessives, the cases, the predicate, the comparative, and every
form of a verb, its voices, participles and nouns of action with them, and
since 0.13.0 the verbs that are written in one word with it (``topolmadi``,
``kelaveradi``, ``topgandi``, ``borarkan``), in their literary spelling: not
``topvordi``, nor ``oʻqiolmadi``; since 0.14.0 the plural of address too
(``yozasizlar``, ``yozdingizlar``), and since 0.15.0 the defective verb
(``edi``, ``ekan``, ``emish``, ``emas``, ``esa``, with their persons) as forms
of ``emoq``; since 0.17.0 the wish (``borgim``, ``chiqqisi``, ``teggim``),
which only a verb has, and more of what closes a form
(``borsamikan``, ``borgandirsan``, ``yozganmishsan``, ``borgachgina``,
``ketsaydikan``, ``kimdirga``); since 0.18.0 ``-ki`` after an imperative
(``aytingki``, ``bilingizki``). The imperative without a suffix is not read:
``yoz`` is also the summer, and ``yozma`` mostly an adjective. Nor is a misspelt
form, so that a word can be checked: not ``yozayapman`` for ``yozyapman``, nor
``boʻlsada`` for ``boʻlsa-da``, nor ``chiqgim`` for ``chiqqim``, nor ``tekkim``
for ``teggim``.

With ``derived=True`` also those that make a new word (``aql`` -> ``aqlli``,
``bogʻ`` -> ``bogʻdor``). They follow a misspelt word as easily as a right one
(``xam`` + ``kor``), so they are for linking words, not for checking them. Three
misspellings are known and not read (0.16.0): ``boshlik`` where the list has
``boshliq``, ``metallli`` for ``metalli``, and ``yozmoqli``.

This is not the search key: :func:`~akademtranslit.normalize` does not read
suffixes, and nothing here changes it.
"""

from __future__ import annotations

import re
import unicodedata

from .rules import (
    CYRILLIC_WORD,
    LATIN_2026_WORD,
    O_FORM_WORD,
    canonicalize_marks,
    convert_cyrillic_word,
    latin_2026_word_to_1995,
    word_class,
)
from .tables import APOSTROPHE_VARIANTS

__all__ = ["is_form", "stems"]

#: The longest word that is read, in characters: a longer one is a form of
#: itself only.
MAX_WORD = 64

# The grammar: a line is a state, then what may follow in it, as
# suffix>state. a/b is a suffix after a consonant and after a vowel (oʻ is
# one), "-" where it does not follow; G is k after k, q after q and g after
# anything else. A name with @ stands for the suffixes of the line of that
# name. Where the text ends in a state of ENDS, it is a form.
#
# The JavaScript port has the same text (js/src/forms.js); a test compares
# them.
GRAMMAR = """
@possessive im/m>Q ing/ng>Q i/si>Q imiz/miz>Q ingiz/ngiz>Q
@case ning>K ni>K niki>B Ga>C da>D dan>C Gacha>C
@tail dir>E dirlar>E mi>M Gina>F dek>E day>E chalik>E man>E san>E miz>E
@person man>S san>S miz>S siz>S sizlar>S
@past m>S ng>S k>S ngiz>S ngizlar>S nglar>S lar>S mi>E ki>E oq/yoq>E
@before im/m>MQ ing/ng>MQ i/si>MQ imiz/miz>MQ ingiz/ngiz>MQ
@voice il/l in/n ish/sh tir/t dir/-
@tense ib/b>IB ayotgan/yotgan>PT ayotib/yotib>PR ayotir/yotir>PR yap>YP di>DI Gan>PT sa>SA sin>SI ar/r>AR mas>MS
@joint ol/yol>OL aver/yver>VR uvdi/->DI movdi>DI Gulik>E gusida>D
@was midi>DI mikan>EK mikin>E

N roq>R rogʻ>L lar>P @possessive @case @tail
R lar>P @case @tail siz>E
L @possessive
P @possessive @case @tail siz>E cha>E
GI lar>P @possessive @case @tail siz>E cha>E
VN lar>P @possessive @case @tail siz>E cha>E
Q @case @tail siz>E cha>E
K @tail siz>E
C @tail siz>E oq/yoq>E
D gi>GI lik>GI lig>L @tail siz>E oq/yoq>E
B lar>P @case @tail
F @possessive @case dir>E mi>M
M man>E san>E miz>E siz>E sizlar>E kan>E kin>E
E

U lar>P ning>K ni>K niki>B nga>C nda>D ndan>C ngacha>C nday>A ndek>E ncha>A nchalik>E dir>E mi>M gina>F ningcha>E
PC ningcha>E
KD dir>KE
KE lar>KF @case
KF @case
A lar>P @possessive @case @tail oq/yoq>E
T gi>GI
I ki>GI
J qi>GI
O oq/yoq>E
H ki>E
IP ki>E
Y yim>Q ying>Q yimiz>Q yingiz>Q
X yi>Q
Z i>Q

1 inchi/nchi>GI ta>2 tacha>E lab>E larcha>E
2 lar>P @possessive @case @tail
3 ov>4 ovlon>4 ala>4
4 @possessive @case @tail

V @voice>W ma>G @form @joint mas>MS moqchi>PR movchi/->VN Gani>E Gali>E
W @voice>W2 ma>G @form @joint mas>MS moqchi>PR movchi/->VN Gani>E Gali>E Gi>WG
W2 ma>G @form @joint mas>MS moqchi>PR movchi/->VN Gani>E Gali>E Gi>WG
WI Gi>WG
WG m>E ng>E si>E miz>E ngiz>E lar>WL
WL i>E
G @form -/yver>VM
OL ma>NO a>AO ish>OS @tense
OS ma>NO a>AO @tense
NO y>AY yin>E @tense
VR ish>VS ma>G2 @form mas>MS
VS ma>G2 @form mas>MS
VM ish>G2 @form
G2 @form
@form ib/b>IB a/y>AY ayotgan/yotgan>PT ayotib/yotib>PR ayotir/yotir>PR yap>YP aylik/ylik>E ay/->E ayin/yin>E di>DI \
Gan>PT sa>SA sin>SI ing/ng>IP ingiz/ngiz>IP inglar/nglar>IP Gin>E uvchi/->VN uv/->VN ish/sh>VN moq>B mogʻ>L moqda>PR \
ar/r>AR Gach>GC Gun>GU Gudek>E ajak/yajak>PR Gay>PR gusi>PR gʻusi>PR
AY di>AD digan>PT @person
AO di>AD digan>PT @person
AD lar>S mi>E mikan>E mikin>E ki>E oq/yoq>E
DI @past mikan>E mikin>E
SA m>S ng>S k>S ngiz>S ngizlar>S nglar>S lar>S mi>E mikan>E mikin>E ki>E gina>E ydi>SD
SD @past mikan>E mikin>E kan>E
SI lar>S mi>E mikan>E mikin>E ki>E
IB @person di>S dilar>S mi>E oq>E
AR di>DI kan>EK mish>EI @was @person lar>S dir>S mi>E ki>E
MS dan>O2 di>DI kan>EK mish>EI @was lik>GI lig>L @before @person lar>S dir>S mi>E ki>E
EK @person lar>S
MQ dan>E
PR @person mish>EI lar>S dir>S mi>E ki>E
PT di>DI akan>EK mish>EI dir>DR @was lik>GI lig>L lar>P @possessive @case @tail siz>E sizlar>E ki>E cha>E
DR man>E san>E miz>E siz>E sizlar>E
YP @person ti>YT
YT lar>S mi>E mikan>E mikin>E ki>E
GU cha>E Ga>E Gacha>E lar>GL @possessive>GQ
GL @possessive>GQ
GQ cha>E Ga>E Gacha>E
O2 oq>E
GC oq>E Gina>E
S mi>E mikan>E mikin>E ki>E
OV v>VN vchi>VN vdi>DI
DE yil>W yin>W yish>VN yish>W
DY ya>E
MY iki>B
EM di>DI kan>EN mish>EI mas>ES sa>EA
EN lik>GI lig>L @possessive @person lar>S mi>E ki>E
EI @person lar>S
ES lik>GI lig>L di>DI kan>EK @was @person lar>S dir>E mi>E misan>E misiz>E ki>E
EA m>E ng>E k>E ngiz>E lar>E
CG giz>W
CQ qiz>W
CK kaz>W
CY qaz>W
CI ir>W
CA ar>W
CS sat>W
"""

# With derived=True: what may follow a noun besides, what may follow the nouns
# of a verb and what a verb makes. N2 is the noun that they make.
DERIVED = """
@make lik>N2 lig>L chi>N2 li>N2 siz>N2 chan>N2 chil>N2 mand>N2 simon>N2 iy/viy>N2 dosh>N2 kor>N2 dor>N2 zor>N2 \
xona>N2 bon>N2 boz>N2 kash>N2 parvar>N2 parast>N2 shunos>N2 furush>N2 noma>N2 goh>N2 la>V lash>V lan>V lo>OV
N @make cha>N2 jon>N2
N2 @make cha>N2 roq>R rogʻ>L lar>P @possessive @case @tail
VN @make
V Gich>N2 uvchan/->N2
W Gich>N2 uvchan/->N2
W2 Gich>N2 uvchan/->N2
OV vchan>N2
"""

# The states where a word may end.
ENDS = frozenset("R P GI VN Q K C D B F M E A 2 4 IB AY AD DI SA SD SI AR MS EK VR VM PR PT YT O2 GC S EN EI ES EA IP N2".split())

# --- closed classes: each a list, not a rule -----------------------------------
#
# Where a class comes from the counts of evaluation/lexuz-2026-12, the
# evidence is a spelling found 20 times or more and ten times as often as its
# rival; every word was read by hand.

#: u, bu, shu, oʻsha: an n before the cases (unga, shunda, bunday).
PRONOUNS = frozenset(("u", "bu", "shu", "oʻsha"))

#: men, sen: the n of -niki falls in with theirs, meniki (0.13.0).
MY_PRONOUNS = frozenset(("men", "sen"))

#: biz, siz: bizningcha, as we see it (0.17.0). meningcha is read without a
#: list, and uningcha with PRONOUNS.
OUR_PRONOUNS = frozenset(("biz", "siz"))

#: Pronouns that -dir makes indefinite, and the cases follow it: kimdirga,
#: nimadirni (0.17.0). After any other word -dir is the last suffix.
SOME_PRONOUNS = frozenset(("kim", "nima", "qaysi"))

#: Nouns whose last vowel goes before a possessive: shahar, shahrim.
DROPPED = {
    "bagʻir": "bagʻr", "boʻyin": "boʻyn", "burun": "burn", "egin": "egn", "koʻngil": "koʻngl",
    "ogʻiz": "ogʻz", "oʻgʻil": "oʻgʻl", "oʻrin": "oʻrn", "qorin": "qorn", "qoʻyin": "qoʻyn",
    "shahar": "shahr", "singil": "singl", "yarim": "yarm",
}

#: Words that take y before a possessive: obroʻyim. Those of the first list
#: take it in the third person too, obroʻyi, and mavzu does not, mavzusi.
Y_WORDS = frozenset(("parvo", "obroʻ", "mavqe", "avzo"))
Y_MAVZU = "mavzu"

#: Words that take -i after their vowel too: manbai, nuqtai nazar.
I_WORDS = frozenset(("manba", "nuqta", "tarjima"))

#: Words of two syllables or more that keep their k or q before a possessive
#: (huquqi), as a word of one syllable does (haqi) and one that ends in two
#: consonants (ocherki). Any other changes it: vazirligi, qishlogʻi.
KEEPS = frozenset(("axloq", "huquq", "idrok", "ishtirok", "ishtiyoq", "ittifoq", "ravnaq"))
#: Words that a longer one may end in, with the same: texnoparki, eksimbanki.
KEEPS_END = ("bank", "park", "blok")
#: Words of one syllable that change it: begi, yoʻgʻi.
CHANGES = frozenset(("bek", "yoʻq"))

#: Words of time and place that take -gi themselves, and those that take -ki
#: and -qi.
GI_WORDS = frozenset((
    "avval", "bahor", "bugun", "burun", "buyon", "erta", "hafta", "hozir", "ilgari", "indin", "kecha", "kechqurun",
    "keyin", "kun", "kunduz", "kuz", "oldin", "oqshom", "oxir", "oy", "qadim", "soʻng", "tong", "tun", "yil", "yoz",
    "yuqori",
))
KI_WORDS = frozenset(("chet", "dastlab", "ertalab", "ich", "kech", "ost", "past", "qish", "ust"))
QI_WORDS = frozenset(("sirt", "tash"))

#: Adverbs that take -oq, -yoq themselves (bilanoq); after a suffix it may
#: follow any word. (On any bare word it would read quloq as qul + oq.)
OQ_WORDS = frozenset((
    "avval", "bilan", "bugun", "darhol", "erta", "ertaga", "hozir", "ilgari", "kecha", "keyin", "oldin",
))
#: Predicates that take -ki themselves (maʼlumki), as every finite verb does.
#: (On any bare word it would read kulki as kul + ki.)
THAT_WORDS = frozenset(("aniq", "iborat", "joiz", "kerak", "lozim", "maʼlum", "mumkin", "ravshan", "tabiiy", "zarur"))

#: The numerals: beshinchi, beshta, yuztacha, minglab; and those that take
#: -ov, -ala, without their last vowel (ikkov, uchala).
NUMERALS = frozenset((
    "bir", "ikki", "uch", "toʻrt", "besh", "olti", "yetti", "sakkiz", "toʻqqiz", "oʻn", "yigirma", "oʻttiz", "qirq",
    "ellik", "oltmish", "yetmish", "sakson", "toʻqson", "yuz", "ming", "million", "milliard", "trillion",
))
COLLECTIVES = {
    "ikk": "ikki", "uch": "uch", "toʻrt": "toʻrt", "besh": "besh", "olt": "olti", "yett": "yetti",
    "sakkiz": "sakkiz", "toʻqqiz": "toʻqqiz", "oʻn": "oʻn",
}
#: bir + ta.
BITTA = "bitta"

#: Verbs with a causative of their own (oʻtkazmoq, tushirmoq, koʻrsatmoq):
#: the stem and the states of its suffixes.
CAUSATIVES = {
    "bit": ("CI", "CK"), "chiq": ("CA",), "kech": ("CI",), "koʻch": ("CI",), "koʻr": ("CS", "CG"), "osh": ("CI",),
    "oʻch": ("CI",), "oʻt": ("CK",), "pish": ("CI",), "qayt": ("CA",), "qoch": ("CI",), "qot": ("CI",),
    "tush": ("CI",), "uch": ("CI",), "yet": ("CK",), "yot": ("CQ",), "yur": ("CG",), "yut": ("CY",),
}
#: Nouns that end in -moq as the verbs of a list do: tomoq is not to + moq.
NOUNS_IN_MOQ = frozenset(("barmoq", "irmoq", "qamoq", "qaymoq", "qumoq", "salmoq", "tarmoq", "tomoq", "yamoq"))
#: Nouns in -moq that are no verbs, or the word of a verb too: they take -li
#: with derived=True (ilmoqli), as those above do and yozmoq does not (0.16.0).
MOQ_NOUNS = frozenset((
    "argʻumoq", "boshmoq", "chaqmoq", "ilmoq", "maymoq", "paxmoq", "qalmoq", "qarmoq", "quymoq", "sirtmoq", "soʻqmoq",
    "toʻqmoq", "tumoq",
))
#: And the words that end in one of these: muzqaymoqli. Not tarmoq: koʻtarmoq
#: is a verb.
MOQ_NOUNS_END = ("barmoq", "qaymoq", "tomoq")
#: demoq and yemoq: deyilgan, yeyish.
DE_YE = frozenset(("de", "ye"))
#: The defective verb: edi, ekan, emish, emas and esa are all it has (0.15.0).
EMOQ = "emoq"

#: The particles that are written with a hyphen: sen-chi, oldi-yu.
HYPHENATED = ("chi", "a", "ya", "ku", "u", "yu", "da")

#: The letters that a noun must have for the diminutive -cha to follow it
#: (kitobcha; not kul + cha, bar + cha).
CHA_LETTERS = 4

_VOWELS = "aeiou"
_TURNED = "\u02bb"
_MARKS = "\u02bb\u02bc"
_POSSESSIVES = frozenset(("im", "ing", "i", "imiz", "ingiz"))

_VERB = "moq"


def _parse(text: str) -> dict:
    """``text`` as ``{state: ((after a consonant, after a vowel, next
    state), ...)}``, the names with ``@`` replaced; the suffixes of two lines
    of one state are its suffixes."""
    groups, states = {}, {}

    def read(items):
        out = []
        for item in items:
            name, _, after = item.partition(">")
            if name.startswith("@"):
                out.extend((a, b, after or then) for a, b, then in groups[name])
                continue
            a, slash, b = name.partition("/")
            b = b if slash else a
            out.append((None if a == "-" else a, None if b == "-" else b, after))
        return tuple(out)

    lines = [line.split() for line in text.split("\n") if line]
    # The groups first: a state may use one that stands below it.
    for name, *items in lines:
        if name.startswith("@"):
            groups[name] = read(items)
    for name, *items in lines:
        if not name.startswith("@"):
            states[name] = states.get(name, ()) + read(items)
    return states


_STATES: list = []


def _states(derived: bool) -> dict:
    """The table of :data:`GRAMMAR`, or of it and :data:`DERIVED`; both are
    made at the first call."""
    if not _STATES:
        _STATES.extend((_parse(GRAMMAR), _parse(GRAMMAR + DERIVED)))
    return _STATES[1 if derived else 0]


def _key(word: str) -> str:
    """``word`` as the lists have it: lowercase, NFC, the marks of the
    library, in ``latin_1995``; each part of a hyphenated word is read in its
    own orthography."""
    word = canonicalize_marks(unicodedata.normalize("NFC", word.lower()))
    return "-".join(_part_key(part) for part in word.split("-"))


def _part_key(part: str) -> str:
    kind = word_class(part)
    if kind == CYRILLIC_WORD:
        return convert_cyrillic_word(part)
    if kind in (LATIN_2026_WORD, O_FORM_WORD):
        return latin_2026_word_to_1995(part)
    return part


# The end of an abbreviation in K or Q, before a g in lowercase: DNKga, and
# MJtKga and YuChQga, with small letters in them. Not the first letter of a part.
_SPELT_RE = re.compile("(?<=[^-])[KQКҚ](?=[gг])")


def _spelt(word: str, key: str) -> int:
    """Where in ``key``, that of ``word``, an abbreviation in ``K`` or ``Q``
    ends that a ``g`` follows (``DNKga``), or 0. Only the capital shows it: in
    ``dnkga`` and ``DNKGA`` it cannot be told from a word."""
    word = unicodedata.normalize("NFC", word)
    found = _SPELT_RE.search(word)
    head = _key(word[:found.end()]) if found else ""
    return len(head) if key.startswith(head) else 0


def _two_capitals(word: str, key: str) -> int:
    """Where in ``key``, that of ``word``, an abbreviation of two letters ends
    (``PQda``, ``GʻKda``), or 0: two capitals, and only small letters after them
    (0.16.0)."""
    word = unicodedata.normalize("NFC", word)
    at = 0
    for _ in range(2):
        if not word[at:at + 1].isupper():
            return 0
        at += 2 if word[at] in "OG" and word[at + 1:at + 2] in APOSTROPHE_VARIANTS else 1
    if not word[at:].replace("-", "").islower():
        return 0
    head = _key(word[:at])
    return len(head) if key.startswith(head) else 0


def _letters(word: str) -> int:
    return sum(ch not in _MARKS for ch in word)


def _vowel_at(word: str, end: int) -> bool:
    """``word[:end]`` ends in a vowel (``oʻ`` is one)."""
    return word[end - 1:end] in _VOWELS or word[max(0, end - 2):end] == "o" + _TURNED


def _softens(head: str) -> bool:
    """A noun that ends in ``k`` or ``q`` changes it to ``g`` or ``gʻ``
    before a possessive."""
    if head in CHANGES:
        return True
    last = head[head.rfind("-") + 1:]
    return (_vowel_at(head, len(head) - 1) and sum(ch in _VOWELS for ch in last) > 1 and last not in KEEPS
            and not last.endswith(KEEPS_END))


class _Reader:
    """The suffixes of one word: which of its ends a state of the grammar
    reads. What it has read it does not read again, so the time for a word
    grows with its length. ``spelt``: where an abbreviation in ``k`` or ``q``
    ends (:func:`_spelt`), or 0; ``two``: where one of two letters does
    (:func:`_two_capitals`), or 0."""

    __slots__ = ("word", "states", "seen", "spelt", "two")

    def __init__(self, word: str, states: dict, spelt: int = 0, two: int = 0) -> None:
        self.two = two
        self.word = word
        self.states = states
        self.seen: dict = {}
        self.spelt = spelt

    def reads(self, at: int, state: str) -> bool:
        """``word[at:]`` is suffixes, from ``state`` on, that lead to a state
        where a word may end."""
        if at == len(self.word):
            return state in ENDS
        key = (at, state)
        found = self.seen.get(key)
        if found is None:
            # What ends in k or q here is a suffix (-lik, -roq): it takes a
            # possessive as -lig, -rogʻ, which have a place of their own.
            found = self.seen[key] = self.follows(at, state, self.word[at - 1] in "kq")
        return found

    def follows(self, at: int, state: str, no_possessive: bool = False, without: tuple = ()) -> bool:
        """As :meth:`reads`, without the memory: the first suffix after a
        word may have limits that depend on the word. ``without``: suffixes
        that the word does not take."""
        word = self.word
        vowel = _vowel_at(word, at)
        before = word[at - 1:at]
        iy = word[max(0, at - 2):at] == "iy"
        for consonant_spelling, vowel_spelling, after in self.states[state]:
            piece = vowel_spelling if vowel else consonant_spelling
            if piece is None:
                continue
            if after in ("Q", "GQ", "MQ") and consonant_spelling in _POSSESSIVES:
                if no_possessive:
                    continue
                if iy and piece == "i":  # dohiysi
                    piece = "si"
            elif piece[0] == "G":
                # DNK is read de-en-ka, and takes -ga; it is written with -ka too.
                spelt = at == self.spelt and word.startswith("g", at)
                piece = (before if before in "kq" and not spelt else "g") + piece[1:]
            elif piece in without:
                continue
            if word.startswith(piece, at) and self.reads(at + len(piece), after):
                return True
        return False


def _heads(word: str, words, derived: bool, least: int = 0, spelt: int = 0, two: int = 0) -> list:
    """The words of ``words`` that ``word``, a key, is a form of, each as
    ``(its letters in word, the word)``: the longest first."""
    found = [(len(word), word)] if word in words else []
    if len(word) > MAX_WORD:
        return found
    reader = _Reader(word, _states(derived), spelt, two)
    for at in range(len(word) - 1, 0, -1):
        head = word[:at]
        if word[at] in _MARKS or _letters(head) < least:
            continue
        for stem in _stems_at(reader, head, at, words, derived):
            found.append((at, stem))
    if word.startswith(BITTA) and least < 4 and "bir" in words and reader.reads(5, "2"):
        found.append((5, "bir"))
    found.extend(_neighbours(reader, words, derived, least, found))
    if len(found) < 2:
        return found
    # The same word may be found at two places: ending in -moq, it is a word
    # of its own and the stem of a verb.
    once, out = set(), []
    for at, stem in sorted(found, key=lambda item: -item[0]):
        if stem not in once:
            once.add(stem)
            out.append((at, stem))
    return out


def _neighbours(reader: _Reader, words, derived: bool, least: int, found: list) -> list:
    """The words of ``words`` in ``-ni`` that ``-ng`` or ``-ngiz`` follows in the
    word of ``reader``, ``qoʻshningiz`` of ``qoʻshni`` (0.19.0), with their ends.

    The same letters are ``-ning`` or ``-ing`` after a shorter word: in a list
    that has ``kitobni`` and ``kuni`` beside ``kitob`` and ``kun``,
    ``kitobning`` and ``kuningiz`` are forms of the shorter ones. So such a word
    is given only where the list has no other for it; and where the letters may
    be ``-ning`` (``qoʻshning``, not ``qoʻshningiz`` or ``qoʻshningni``), not for
    a word that the list has itself either."""
    word, out = reader.word, []
    if any(stem != word for _, stem in found):
        return out
    at = word.rfind("ning") + 2
    while at > 1:
        head = word[:at]
        if (head in words and _letters(head) >= least and not (found and reader.reads(at + 2, "K"))
                and _noun(reader, head, at, words, derived)):
            out.append((at, head))
        at = word.rfind("ning", 0, at + 1) + 2
    return out


def _stems_at(reader: _Reader, head: str, at: int, words, derived: bool):
    """The words of ``words`` that end at ``at`` in the word of ``reader``,
    as ``head`` or in the spelling that a suffix gives them; not one in ``-ni``
    before ``-ng``, for which see :func:`_neighbours`."""
    if head in words and not (head.endswith("ni") and reader.word.startswith("ng", at)):
        if _noun(reader, head, at, words, derived):
            yield head
    last = head[-1]
    if last == "g" or last == _TURNED and head[-2:-1] == "g":  # vazirligi, qishlogʻi
        whole = head[:-1] + "k" if last == "g" else head[:-2] + "q"
        if whole in words and _softens(whole) and reader.reads(at, "L"):
            yield whole
    for whole, short in DROPPED.items():  # shahri
        if head == short and whole in words and reader.reads(at, "L"):
            yield whole
    if head in COLLECTIVES and COLLECTIVES[head] in words and reader.reads(at, "3"):  # ikkov
        yield COLLECTIVES[head]
    if head == EMOQ[0] and EMOQ in words and reader.reads(at, "EM"):  # edi
        yield EMOQ
    if _letters(head) < 2:
        return
    stem = head + _VERB
    if stem in words and stem not in NOUNS_IN_MOQ and _verb(reader, head, at):
        yield stem
    if reader.word.startswith("v", at) and last in "ou":  # saylovchi, oʻquvchi
        stem = head[:-1] + ("a" if last == "o" else "i") + _VERB
        if stem in words and reader.reads(at, "OV"):
            yield stem


def _not_taken(head: str, words) -> tuple:
    """The suffixes of :data:`DERIVED` that ``head`` does not take as they are
    written, since the word would be misspelt (0.16.0): ``-lik`` where ``words``
    has the word in ``-liq`` and not one in ``-lik`` (``boshlik`` for
    ``boshliq``); a third ``l`` (``metallli`` for ``metalli``); and ``-li`` after
    the ``-moq`` of a verb (``yozmoqli``)."""
    out = ()
    if head + "liq" in words and head + "lik" not in words:
        out += ("lik", "lig")
    if head.endswith("ll"):
        out += ("li",)
    if head.endswith(_VERB):
        last = head[head.rfind("-") + 1:]
        if last not in NOUNS_IN_MOQ and last not in MOQ_NOUNS and not last.endswith(MOQ_NOUNS_END):
            out += ("li",)
    return out


def _noun(reader: _Reader, head: str, at: int, words, derived: bool) -> bool:
    if head in PRONOUNS:
        return reader.reads(at, "U")
    letters = _letters(head)
    if letters < 2 or letters == 2 and head[0] not in _VOWELS and at != reader.two:
        return False  # ha + m, ta + yoq; not ot + lar, PQ + da
    word = reader.word
    if head.endswith("ll") and word.startswith("ar", at) and reader.reads(at + 2, "P"):  # metallar
        return True
    if head.endswith("da") and word.startswith("gi", at) and reader.reads(at, "D"):  # haqidagi
        return True
    for name, state in _CLASSES:
        if head in name and reader.reads(at, state):
            return True
    without = ("cha",) if letters < CHA_LETTERS else ()
    if derived:
        if head.endswith("ll") and word.startswith("i", at) and reader.reads(at + 1, "N2"):  # metallilar
            return True
        without += _not_taken(head, words)
    no_possessive = head in DROPPED or head in Y_WORDS or head[-1] in "kq" and _softens(head)
    return reader.follows(at, "N", no_possessive, without)


# The closed classes that add suffixes, with the state of each.
_CLASSES = (
    (GI_WORDS, "T"),
    (KI_WORDS, "I"),
    (QI_WORDS, "J"),
    (OQ_WORDS, "O"),
    (THAT_WORDS, "H"),
    (NUMERALS, "1"),
    (Y_WORDS, "X"),
    (Y_WORDS | {Y_MAVZU}, "Y"),
    (I_WORDS, "Z"),
    (MY_PRONOUNS, "MY"),
    (OUR_PRONOUNS, "PC"),
    (SOME_PRONOUNS, "KD"),
)


def _verb(reader: _Reader, head: str, at: int) -> bool:
    if head in DE_YE and reader.reads(at, "DE") or head == "de" and reader.reads(at, "DY"):  # deyilgan, deya
        return True
    for state in CAUSATIVES.get(head, ()):
        if reader.reads(at, state):
            return True
    if reader.reads(at, "WI"):  # borgim, chiqqim, teggim
        return True
    # Without the memory: a verb in -k takes -ib as it is (chiqib).
    return reader.follows(at, "V")


def _checked(word, name: str) -> str:
    if not isinstance(word, str):
        raise TypeError(f"{name} must be a str, not {type(word).__name__}")
    return _key(word)


def stems(word: str, words, *, derived: bool = False) -> list:
    """The words of ``words`` that ``word`` may be a form of, the longest
    stem first; ``word`` itself, if ``words`` has it, comes before them.

    ``words`` is anything that answers ``in``: a
    :class:`~akademtranslit.WordList`, a set, a dict. Its words are in
    lowercase ``latin_1995`` with the marks of the library
    (:func:`~akademtranslit.spelling.normalize_word`), a verb as its ``-moq``
    word. ``word`` may be in any of the three orthographies.

    >>> words = {"kitob", "vazirlik", "shahar", "saylamoq", "metall", "yozmoq", "aql"}
    >>> stems("Китобларимиздан", words), stems("vazirligi", words), stems("şahrimiz", words)
    (['kitob'], ['vazirlik'], ['shahar'])
    >>> stems("saylovchilarning", words), stems("metallar", words), stems("yozilmagan", words)
    (['saylamoq'], ['metall'], ['yozmoq'])
    >>> stems("ishlar", {"ish", "ishlamoq"})
    ['ishlamoq', 'ish']
    >>> stems("aqlli", words), stems("aqlli", words, derived=True)
    ([], ['aql'])

    A verb must be in ``words`` as its ``-moq`` word: the stem alone is read
    as a noun, and the forms of the verb are not found.

    >>> stems("bordik", {"bormoq"}), stems("bordik", {"bor"})
    (['bormoq'], [])

    An abbreviation that ends in ``K`` or ``Q`` takes ``-ga`` as well as ``-ka``
    and ``-qa``, since its letters are read by their names (0.15.0). That letter
    has to be a capital in ``word``, and the ``g`` after it a small one.

    >>> stems("DNKga", {"dnk"}), stems("DNKka", {"dnk"}), stems("dnkga", {"dnk"})
    (['dnk'], ['dnk'], [])

    A word of two letters that begins with a consonant is no stem (``ta`` in
    ``tayoq``), but an abbreviation of two capitals is, before a suffix in small
    letters (0.16.0).

    >>> stems("PQda", {"pq"}), stems("ПҚнинг", {"pq"}), stems("pqda", {"pq"})
    (['pq'], ['pq'], [])

    ``-ng`` and ``-ngiz`` follow a word in ``-ni`` too (0.19.0). Where the
    letters may be ``-ning`` after a shorter word of the list, that word is
    given and not the one in ``-ni``.

    >>> words = {"qoʻshni", "qoʻsh"}
    >>> stems("qoʻshningiz", words), stems("qoʻshning", words), stems("qoʻshning", {"qoʻshni"})
    (['qoʻshni'], ['qoʻsh'], ['qoʻshni'])

    A particle written with a hyphen is left out (``keldi-ku``); one that the
    rules write with a hyphen is not read without it. A word of more than
    :data:`MAX_WORD` characters is a form of itself only.
    """
    key = _checked(word, "word")
    if isinstance(words, str) or not hasattr(words, "__contains__"):
        raise TypeError(f"words must be a collection of words, not {type(words).__name__}")
    spelt, two = _spelt(word, key), _two_capitals(word, key)
    out = [stem for _, stem in _heads(key, words, derived, 0, spelt, two)]
    head, hyphen, particle = key.rpartition("-")
    if hyphen and particle in HYPHENATED:
        out.extend(stem for _, stem in _heads(head, words, derived, 0, spelt, two) if stem not in out)
    return out


def is_form(word: str, stem: str, *, derived: bool = False) -> bool:
    """``word`` may be a form of ``stem``: of itself, too. Both may be in any
    of the three orthographies; a verb is given as its ``-moq`` word.

    >>> is_form("universitetlarida", "университет"), is_form("yozdim", "yozmoq")
    (True, True)
    >>> is_form("otash", "ot"), is_form("boshqa", "bosh"), is_form("kulcha", "kul")
    (False, False, False)
    """
    key = _checked(stem, "stem")
    return key in stems(word, {key}, derived=derived)
