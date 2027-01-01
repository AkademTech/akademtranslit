// The forms of a word: which words of a list one word may be a form of (0.12.0).
// A port of src/akademtranslit/forms.py; see the docstrings and the comments
// there. The grammar is the same text, and a test compares it and the lists.

import {
  canonicalizeMarks,
  convertCyrillicWord,
  CYRILLIC_WORD,
  LATIN_2026_WORD,
  latin2026WordTo1995,
  O_FORM_WORD,
  wordClass,
} from "./rules.js";
import { APOSTROPHE_VARIANTS } from "./tables.js";
import { cpLength, isLowerText, isUpper, readOptions, requireString, typeName } from "./unicode.js";

/** The longest word that is read, in characters. */
export const MAX_WORD = 64;

// A line is a state, then what may follow in it, as suffix>state; a/b is a
// suffix after a consonant and after a vowel, G is k after k, q after q and g
// after anything else, a name with @ stands for the line of that name.
export const GRAMMAR = `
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
`;

// With derived: what may follow besides.
export const DERIVED = `
@make lik>N2 lig>L chi>N2 li>N2 siz>N2 chan>N2 chil>N2 mand>N2 simon>N2 iy/viy>N2 dosh>N2 kor>N2 dor>N2 zor>N2 \
xona>N2 bon>N2 boz>N2 kash>N2 parvar>N2 parast>N2 shunos>N2 furush>N2 noma>N2 goh>N2 la>V lash>V lan>V lo>OV
N @make cha>N2 jon>N2
N2 @make cha>N2 roq>R rogʻ>L lar>P @possessive @case @tail
VN @make
V Gich>N2 uvchan/->N2
W Gich>N2 uvchan/->N2
W2 Gich>N2 uvchan/->N2
OV vchan>N2
`;

// The closed classes: what each is, and why, is in forms.py.
const ENDS = new Set([
  "2", "4", "A", "AD", "AR", "AY", "B", "C", "D", "DI", "E", "EA", "EI", "EK", "EN", "ES", "F", "GC", "GI", "IB", "IP", "K", "M", "MS",
  "N2", "O2", "P", "PR", "PT", "Q", "R", "S", "SA", "SD", "SI", "VM", "VN", "VR", "YT",
]);
const PRONOUNS = new Set([
  "bu", "oʻsha", "shu", "u",
]);
const MY_PRONOUNS = new Set([
  "men", "sen",
]);
const OUR_PRONOUNS = new Set([
  "biz", "siz",
]);
const SOME_PRONOUNS = new Set([
  "kim", "nima", "qaysi",
]);
const Y_WORDS = new Set([
  "avzo", "mavqe", "obroʻ", "parvo",
]);
const I_WORDS = new Set([
  "manba", "nuqta", "tarjima",
]);
const KEEPS = new Set([
  "axloq", "huquq", "idrok", "ishtirok", "ishtiyoq", "ittifoq", "ravnaq",
]);
const CHANGES = new Set([
  "bek", "yoʻq",
]);
const GI_WORDS = new Set([
  "avval", "bahor", "bugun", "burun", "buyon", "erta", "hafta", "hozir", "ilgari", "indin",
  "kecha", "kechqurun", "keyin", "kun", "kunduz", "kuz", "oldin", "oqshom", "oxir", "oy", "qadim",
  "soʻng", "tong", "tun", "yil", "yoz", "yuqori",
]);
const KI_WORDS = new Set([
  "chet", "dastlab", "ertalab", "ich", "kech", "ost", "past", "qish", "ust",
]);
const QI_WORDS = new Set([
  "sirt", "tash",
]);
const OQ_WORDS = new Set([
  "avval", "bilan", "bugun", "darhol", "erta", "ertaga", "hozir", "ilgari", "kecha", "keyin",
  "oldin",
]);
const THAT_WORDS = new Set([
  "aniq", "iborat", "joiz", "kerak", "lozim", "maʼlum", "mumkin", "ravshan", "tabiiy", "zarur",
]);
const NUMERALS = new Set([
  "besh", "bir", "ellik", "ikki", "milliard", "million", "ming", "olti", "oltmish", "oʻn",
  "oʻttiz", "qirq", "sakkiz", "sakson", "toʻqqiz", "toʻqson", "toʻrt", "trillion", "uch",
  "yetmish", "yetti", "yigirma", "yuz",
]);
const NOUNS_IN_MOQ = new Set([
  "barmoq", "irmoq", "qamoq", "qaymoq", "qumoq", "salmoq", "tarmoq", "tomoq", "yamoq",
]);
const MOQ_NOUNS = new Set([
  "argʻumoq", "boshmoq", "chaqmoq", "ilmoq", "maymoq", "paxmoq", "qalmoq", "qarmoq", "quymoq",
  "sirtmoq", "soʻqmoq", "toʻqmoq", "tumoq",
]);
const MOQ_NOUNS_END = ["barmoq", "qaymoq", "tomoq"];
const DE_YE = new Set([
  "de", "ye",
]);
const DROPPED = new Map([
  ["bagʻir", "bagʻr"], ["boʻyin", "boʻyn"], ["burun", "burn"], ["egin", "egn"],
  ["koʻngil", "koʻngl"], ["ogʻiz", "ogʻz"], ["oʻgʻil", "oʻgʻl"], ["oʻrin", "oʻrn"],
  ["qorin", "qorn"], ["qoʻyin", "qoʻyn"], ["shahar", "shahr"], ["singil", "singl"],
  ["yarim", "yarm"],
]);
const COLLECTIVES = new Map([
  ["ikk", "ikki"], ["uch", "uch"], ["toʻrt", "toʻrt"], ["besh", "besh"], ["olt", "olti"],
  ["yett", "yetti"], ["sakkiz", "sakkiz"], ["toʻqqiz", "toʻqqiz"], ["oʻn", "oʻn"],
]);
const CAUSATIVES = new Map([
  ["bit", ["CI", "CK"]], ["chiq", ["CA"]], ["kech", ["CI"]], ["koʻch", ["CI"]],
  ["koʻr", ["CS", "CG"]], ["osh", ["CI"]], ["oʻch", ["CI"]], ["oʻt", ["CK"]], ["pish", ["CI"]],
  ["qayt", ["CA"]], ["qoch", ["CI"]], ["qot", ["CI"]], ["tush", ["CI"]], ["uch", ["CI"]],
  ["yet", ["CK"]], ["yot", ["CQ"]], ["yur", ["CG"]], ["yut", ["CY"]],
]);
const KEEPS_END = ["bank", "park", "blok"];
const HYPHENATED = ["chi", "a", "ya", "ku", "u", "yu", "da"];
const Y_MAVZU = "mavzu";
const BITTA = "bitta";
const EMOQ = "emoq";
const CHA_LETTERS = 4;

// The end of an abbreviation in K or Q, before a g in lowercase: DNKga, and
// MJtKga and YuChQga, with small letters in them. Not the first letter of a part.
const SPELT_RE = /(?<=[^-])[KQКҚ](?=[gг])/u;

const VOWELS = new Set("aeiou");
const TURNED = "\u02bb";
const MARKS = new Set(["\u02bb", "\u02bc"]);
const POSSESSIVES = new Set(["im", "ing", "i", "imiz", "ingiz"]);
const VERB = "moq";

/** The closed classes that add suffixes, with the state of each. */
const CLASSES = [
  [GI_WORDS, "T"],
  [KI_WORDS, "I"],
  [QI_WORDS, "J"],
  [OQ_WORDS, "O"],
  [THAT_WORDS, "H"],
  [NUMERALS, "1"],
  [Y_WORDS, "X"],
  [new Set([...Y_WORDS, Y_MAVZU]), "Y"],
  [I_WORDS, "Z"],
  [MY_PRONOUNS, "MY"],
  [OUR_PRONOUNS, "PC"],
  [SOME_PRONOUNS, "KD"],
];

/** The lists, for the test that compares them with Python's. */
export const CLOSED = {
  BITTA,
  CAUSATIVES,
  CHANGES,
  CHA_LETTERS,
  COLLECTIVES,
  DE_YE,
  DROPPED,
  EMOQ,
  ENDS,
  GI_WORDS,
  HYPHENATED,
  I_WORDS,
  KEEPS,
  KEEPS_END,
  KI_WORDS,
  MOQ_NOUNS,
  MOQ_NOUNS_END,
  MY_PRONOUNS,
  NOUNS_IN_MOQ,
  NUMERALS,
  OQ_WORDS,
  OUR_PRONOUNS,
  PRONOUNS,
  QI_WORDS,
  SOME_PRONOUNS,
  THAT_WORDS,
  Y_MAVZU,
  Y_WORDS,
};

/** A grammar as a map of its states: [after a consonant, after a vowel, next state] for each suffix. */
function parse(text) {
  const groups = new Map();
  const states = new Map();
  const read = (items) =>
    items.flatMap((item) => {
      const [name, after = ""] = item.split(">");
      if (name.startsWith("@")) return groups.get(name).map(([a, b, then]) => [a, b, after || then]);
      const [a, b = a] = name.split("/");
      return [[a === "-" ? null : a, b === "-" ? null : b, after]];
    });
  const lines = text.split("\n").filter(Boolean).map((line) => line.split(" "));
  for (const [name, ...items] of lines) if (name.startsWith("@")) groups.set(name, read(items));
  for (const [name, ...items] of lines) {
    if (!name.startsWith("@")) states.set(name, [...(states.get(name) ?? []), ...read(items)]);
  }
  return states;
}

let tables;

function statesOf(derived) {
  tables ??= [parse(GRAMMAR), parse(GRAMMAR + DERIVED)];
  return tables[derived ? 1 : 0];
}

function partKey(part) {
  const kind = wordClass(part);
  if (kind === CYRILLIC_WORD) return convertCyrillicWord(part);
  if (kind === LATIN_2026_WORD || kind === O_FORM_WORD) return latin2026WordTo1995(part);
  return part;
}

/** The word as the lists have it: lowercase, NFC, the marks of the library, in latin_1995. */
function keyOf(word) {
  return canonicalizeMarks(word.toLowerCase().normalize("NFC")).split("-").map(partKey).join("-");
}

/** Where in ``key``, that of ``word``, an abbreviation in K or Q ends that a g follows (DNKga), or 0. */
function speltEnd(word, key) {
  word = word.normalize("NFC");
  const found = SPELT_RE.exec(word);
  const head = found === null ? "" : keyOf(word.slice(0, found.index + found[0].length));
  return key.startsWith(head) ? head.length : 0;
}

/** Where in ``key``, that of ``word``, an abbreviation of two capitals ends, before small letters only (PQda, GʻKda), or 0. */
function twoCapitalsEnd(word, key) {
  const chars = [...word.normalize("NFC")];
  let at = 0;
  for (let n = 0; n < 2; n += 1) {
    if (at >= chars.length || !isUpper(chars[at])) return 0;
    at += "OG".includes(chars[at]) && APOSTROPHE_VARIANTS.includes(chars[at + 1]) ? 2 : 1;
  }
  if (!isLowerText(chars.slice(at).join("").replaceAll("-", ""))) return 0;
  const head = keyOf(chars.slice(0, at).join(""));
  return key.startsWith(head) ? head.length : 0;
}

function letters(word) {
  let n = 0;
  for (const ch of word) if (!MARKS.has(ch)) n += 1;
  return n;
}

/** word.slice(0, end) ends in a vowel (o with its mark is one). */
function vowelAt(word, end) {
  return VOWELS.has(word[end - 1]) || (word[end - 1] === TURNED && word[end - 2] === "o");
}

/** A noun that ends in k or q changes it to g or g with its mark before a possessive. */
function softens(head) {
  if (CHANGES.has(head)) return true;
  const last = head.slice(head.lastIndexOf("-") + 1);
  return (
    vowelAt(head, head.length - 1) &&
    [...last].filter((ch) => VOWELS.has(ch)).length > 1 &&
    !KEEPS.has(last) &&
    !KEEPS_END.some((end) => last.endsWith(end))
  );
}

/** The suffixes of one word. What it has read it does not read again. ``spelt``, ``two``: see speltEnd(), twoCapitalsEnd(). */
class Reader {
  constructor(word, states, spelt, two) {
    this.two = two;
    this.word = word;
    this.states = states;
    this.spelt = spelt;
    this.seen = new Map();
  }

  /** The rest of the word from ``at`` is suffixes, from ``state`` on, that lead to a state where a word may end. */
  reads(at, state) {
    if (at === this.word.length) return ENDS.has(state);
    const key = `${at} ${state}`;
    let found = this.seen.get(key);
    if (found === undefined) {
      const before = this.word[at - 1];
      found = this.follows(at, state, before === "k" || before === "q");
      this.seen.set(key, found);
    }
    return found;
  }

  /**
   * As reads(), without the memory: the first suffix after a word may have limits that depend on the word.
   * ``without``: suffixes that the word does not take.
   */
  follows(at, state, noPossessive = false, without = []) {
    const { word } = this;
    const vowel = vowelAt(word, at);
    const before = word[at - 1];
    const iy = before === "y" && word[at - 2] === "i";
    for (const [consonantSpelling, vowelSpelling, after] of this.states.get(state)) {
      let piece = vowel ? vowelSpelling : consonantSpelling;
      if (piece === null) continue;
      if ((after === "Q" || after === "GQ" || after === "MQ") && POSSESSIVES.has(consonantSpelling)) {
        if (noPossessive) continue;
        if (iy && piece === "i") piece = "si";
      } else if (piece[0] === "G") {
        // DNK is read de-en-ka, and takes -ga; it is written with -ka too.
        const spelt = at === this.spelt && word[at] === "g";
        piece = ((before === "k" || before === "q") && !spelt ? before : "g") + piece.slice(1);
      } else if (without.includes(piece)) {
        continue;
      }
      if (word.startsWith(piece, at) && this.reads(at + piece.length, after)) return true;
    }
    return false;
  }
}

/** The suffixes of DERIVED that ``head`` does not take as they are written: boshlik, metallli, yozmoqli (0.16.0). */
function notTaken(head, words) {
  const out = [];
  if (words.has(`${head}liq`) && !words.has(`${head}lik`)) out.push("lik", "lig");
  if (head.endsWith("ll")) out.push("li");
  if (head.endsWith(VERB)) {
    const last = head.slice(head.lastIndexOf("-") + 1);
    if (!NOUNS_IN_MOQ.has(last) && !MOQ_NOUNS.has(last) && !MOQ_NOUNS_END.some((end) => last.endsWith(end))) out.push("li");
  }
  return out;
}

function isNoun(reader, head, at, words, derived) {
  if (PRONOUNS.has(head)) return reader.reads(at, "U");
  const size = letters(head);
  if (size < 2 || (size === 2 && !VOWELS.has(head[0]) && at !== reader.two)) return false;
  const { word } = reader;
  if (head.endsWith("ll") && word.startsWith("ar", at) && reader.reads(at + 2, "P")) return true;
  if (head.endsWith("da") && word.startsWith("gi", at) && reader.reads(at, "D")) return true;
  for (const [names, state] of CLASSES) if (names.has(head) && reader.reads(at, state)) return true;
  const without = size < CHA_LETTERS ? ["cha"] : [];
  if (derived) {
    if (head.endsWith("ll") && word[at] === "i" && reader.reads(at + 1, "N2")) return true; // metallilar
    without.push(...notTaken(head, words));
  }
  const last = head.at(-1);
  const noPossessive = DROPPED.has(head) || Y_WORDS.has(head) || ((last === "k" || last === "q") && softens(head));
  return reader.follows(at, "N", noPossessive, without);
}

function isVerb(reader, head, at) {
  if ((DE_YE.has(head) && reader.reads(at, "DE")) || (head === "de" && reader.reads(at, "DY"))) return true;
  if ((CAUSATIVES.get(head) ?? []).some((state) => reader.reads(at, state))) return true;
  if (reader.reads(at, "WI")) return true; // borgim, chiqqim, teggim
  return reader.follows(at, "V");
}

/** The words of ``words`` that end at ``at`` in the word of ``reader``. */
function stemsAt(reader, head, at, words, derived) {
  const out = [];
  // One in -ni before -ng: see neighbours().
  if (words.has(head) && !(head.endsWith("ni") && reader.word.startsWith("ng", at)) && isNoun(reader, head, at, words, derived)) {
    out.push(head);
  }
  const last = head.at(-1);
  if (last === "g" || (last === TURNED && head.at(-2) === "g")) {
    const whole = last === "g" ? `${head.slice(0, -1)}k` : `${head.slice(0, -2)}q`;
    if (words.has(whole) && softens(whole) && reader.reads(at, "L")) out.push(whole);
  }
  for (const [whole, short] of DROPPED) {
    if (head === short && words.has(whole) && reader.reads(at, "L")) out.push(whole);
  }
  const numeral = COLLECTIVES.get(head);
  if (numeral !== undefined && words.has(numeral) && reader.reads(at, "3")) out.push(numeral);
  if (head === EMOQ[0] && words.has(EMOQ) && reader.reads(at, "EM")) out.push(EMOQ);
  if (letters(head) < 2) return out;
  let stem = head + VERB;
  if (words.has(stem) && !NOUNS_IN_MOQ.has(stem) && isVerb(reader, head, at)) out.push(stem);
  if (reader.word[at] === "v" && (last === "o" || last === "u")) {
    stem = head.slice(0, -1) + (last === "o" ? "a" : "i") + VERB;
    if (words.has(stem) && reader.reads(at, "OV")) out.push(stem);
  }
  return out;
}

/**
 * The words of ``words`` in -ni that -ng or -ngiz follows in the word of ``reader``, ``qoʻshningiz`` of ``qoʻshni``
 * (0.19.0): only where the list has no other, since the letters are -ning or -ing after a shorter word too.
 */
function neighbours(reader, words, derived, found) {
  const { word } = reader;
  const out = [];
  if (found.some((stem) => stem !== word)) return out;
  for (let start = word.lastIndexOf("ning"); start >= 0; start = start === 0 ? -1 : word.lastIndexOf("ning", start - 1)) {
    const at = start + 2;
    const head = word.slice(0, at);
    if (words.has(head) && !(found.length && reader.reads(at + 2, "K")) && isNoun(reader, head, at, words, derived)) out.push(head);
  }
  return out;
}

/** The words of ``words`` that ``word``, a key, is a form of: the longest first. */
function headsOf(word, words, derived, spelt, two) {
  const found = words.has(word) ? [word] : [];
  if (cpLength(word) > MAX_WORD) return found;
  const reader = new Reader(word, statesOf(derived), spelt, two);
  const bitta = word.startsWith(BITTA) && words.has("bir") && reader.reads(5, "2");
  for (let at = word.length - 1; at > 0; at -= 1) {
    if (!MARKS.has(word[at])) found.push(...stemsAt(reader, word.slice(0, at), at, words, derived));
    if (at === 5 && bitta) found.push("bir");
  }
  if (bitta && word.length === 5) found.push("bir");
  found.push(...neighbours(reader, words, derived, found));
  return [...new Set(found)];
}

/** What ``words`` may be: a Set, a Map, or anything with has(). */
function checkedWords(words) {
  if (words === null || typeof words !== "object" || typeof words.has !== "function") {
    throw new TypeError(`stems(): words must have a has() method, as a Set does, not ${typeName(words)}`);
  }
  return words;
}

function find(word, words, derived) {
  const key = keyOf(word);
  const spelt = speltEnd(word, key);
  const two = twoCapitalsEnd(word, key);
  const out = headsOf(key, words, derived, spelt, two);
  const at = key.lastIndexOf("-");
  if (at >= 0 && HYPHENATED.includes(key.slice(at + 1))) out.push(...headsOf(key.slice(0, at), words, derived, spelt, two));
  return [...new Set(out)];
}

/** The words of ``words`` that ``word`` may be a form of, the longest stem first (Python's stems). */
export function stems(word, words, options) {
  const { derived = false } = readOptions(options, ["derived"], "stems");
  return find(requireString(word, "word", "stems"), checkedWords(words), derived);
}

/** True if ``word`` may be a form of ``stem``, or is it (Python's is_form). */
export function isForm(word, stem, options) {
  const { derived = false } = readOptions(options, ["derived"], "isForm");
  const key = keyOf(requireString(stem, "stem", "isForm"));
  return find(requireString(word, "word", "isForm"), new Set([key]), derived).includes(key);
}
