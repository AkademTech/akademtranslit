// English passages and words in Uzbek text (0.11.0; single words, 0.18.0). A
// port of src/akademtranslit/english.py; the docstrings there are the
// documentation.
//
// As in russian.js, the passages are found in UTF-16 offsets, which convert()
// cuts the text with (englishSpansUnits); englishSpans() gives them in code
// points, as Python does. Where Python looks at a character that may be
// outside the BMP, it is read here as a code point.

import { ABBREVIATIONS as LISTED_IN_CAPITALS, NAMES as NAME_LIST, WORDS } from "./english-words.js";
import { CYRILLIC_WORD, stemSuffixes, wordClass, words } from "./rules.js";
import { LINE_ENDS, SENTENCE_ENDS, quotes, stripped, withQuotes } from "./russian.js";
import { APOSTROPHE_VARIANTS } from "./tables.js";
import {
  LETTER,
  codePointIndexer,
  cpLength,
  isAlnum,
  isAlpha,
  isLowerText,
  isSpace,
  isUpperText,
  requireString,
} from "./unicode.js";

/** ``list``, words separated by spaces, sorted by code point: Python's frozenset, in the order of the fixtures. */
const sorted = (list) => Object.freeze(list.split(" ").sort((a, b) => (a < b ? -1 : a > b ? 1 : 0)));

/** The English function words that are no Uzbek word (STRONG_WORDS). */
export const STRONG_WORDS = sorted(
  "the for with from that this which are was were by have has been their its between these those such than into " +
    "about under other when where who will would can could should might must each both during through after before " +
    "while because however therefore how what there they she our your had does",
);

/** The two most frequent ones that Uzbek texts have too (LINKING_WORDS). */
export const LINKING_WORDS = sorted("of and");

/** English function words that only count beside the others (HELPER_WORDS). */
export const HELPER_WORDS = sorted(
  "over but may not in is to on it or he his do a an as at be if no so up most us me we you her my did all any some " +
    "more one two new then them only also being",
);

/** Uzbek function words that are no English word (UZBEK_WORDS). */
export const UZBEK_WORDS = sorted(
  "va bilan uchun u\u{E7}un hamda yoki ushbu u\u{15F}bu bir bu mazkur kerak emas mumkin yil edi esa lekin ammo kabi " +
    "keyin har uning ular shuningdek \u{15F}uningdek barcha bar\u{E7}a degan deb",
);

/** English words of names of organisations, addresses and documents (NAME_WORDS; 0.12.0). */
export const NAME_WORDS = sorted(
  "limited liability company corporation llc inc jsc enterprise association foundation organization " +
    "organisation council commission committee ministry department division branch authority agency institute " +
    "university college academy school faculty hospital society federation chamber headquarters joint venture " +
    "partnership development trade business affairs internal national international government republic museum " +
    "airport center centre union board state customs foreign training management engineering languages teachers " +
    "supreme registered street road avenue lane square boulevard building floor apartment suite room district " +
    "town village county province address postal united kingdom states north south east uzbekistan tashkent " +
    "samarkand bukhara fergana karakalpakstan contract agreement certificate license licence invoice report " +
    "statement application request approval approved annual number date name surname signature signed stamp page " +
    "annex appendix rules decree resolution minutes attorney issued valid amount goods terms confidential notice " +
    "rights reserved keywords director manager chief deputy head chairman president secretary accountant minister " +
    "officer engineer private european asian fund telephone textile sales administration tourism children",
);

/** Those of them that name a street (STREET_WORDS). */
export const STREET_WORDS = sorted("street road avenue lane square boulevard");

/** The limits of english.py, with the same names. */
export const MIN_WORDS = 3;
export const MIN_SIGNS = 3;
export const WORDS_PER_SIGN = 4;
export const SIGNS_PER_DOUBT = 5;

const STRONG = new Set(STRONG_WORDS);
const LINKING = new Set(LINKING_WORDS);
const HELPERS = new Set(HELPER_WORDS);
const UZBEK_FUNCTION = new Set(UZBEK_WORDS);
const NAMES = new Set(NAME_WORDS);
const STREETS = new Set(STREET_WORDS);

// The signs of english.py: read in a word in lowercase.
const ENGLISH_SPELLING_RE = /w|c(?!h)|th|ph|ght|tion|ou|[b-df-hj-np-tv-xz]y$/u;
const UZBEK_END_RE = new RegExp(
  `${LETTER}(?:lar(?:i|ni|ga|da|dan|ning)|dagi|[rs]ini|igi|sida|[iln]gan|[alnr]di|[ay]pti|iy|iya` +
    "|li\\u015Fi|lishi|inchi|in\\u00E7i|qa|lsin|lik|moq)$",
  "u",
);
const UZBEK_NAME_END_RE = new RegExp(
  `${LETTER}(?:lar(?:i|ni|ga|da|dan|ning)|dagi|igi|sida|[ln]gan|li\\u015Fi|lishi|inchi|in\\u00E7i|lsin|moq)$`,
  "u",
);
const UZBEK_MARK_RE = new RegExp(
  `[og][\\u02BB\\u2018\`]|${LETTER}['\\u2019\\u02BC](?!(?:s|t|d|m|ll|ve|re|clock)?$)`,
  "u",
);
const UZBEK_LETTER_RE = /q(?!u|$)|[\u015F\u00E7\u011F\u00F6]/u;
const DOUBT_RE = new RegExp(`${LETTER}{2}(?:[b-df-hj-np-tv-xz]i|ga|da|dan)$|^x${LETTER}`, "u");
// In a name, a sign of Uzbek in a capitalized word too: Yangi, Samarqand.
const UZBEK_SIGNS = [UZBEK_END_RE, UZBEK_MARK_RE, UZBEK_LETTER_RE, DOUBT_RE];
const NOT_WORDS = new Set(["VA", "BU", "ESA", "DEB", "HAR"]);

// The quotes a passage may be in, and brackets.
const QUOTE_PAIRS = new Map([
  ["\u{AB}", "\u{BB}"],
  ["\u{201E}", "\u{201C}"],
  ["\u{201C}", "\u{201D}"],
  ['"', '"'],
  ["(", ")"],
  ["[", "]"],
]);

const ABBREVIATIONS = new Set(
  (
    "al cf ch co corp dept dr ed eds eq etc fig figs inc jr ltd mr mrs ms no nos p pp prof ref refs sec sr st univ " +
    "vol vols vs"
  ).split(" "),
);
const LONGEST_ABBREVIATION = Math.max(...[...ABBREVIATIONS].map((word) => word.length));
const GOES_ON = new Set([",", ";", ":", "/", "-", "\u{2010}", "\u{2011}", "\u{2012}", "\u{2013}", "\u{2014}"]);

const LATIN_RE = /[A-Za-z]/u;
const DIGIT_RE = /[0-9]/u;

// The end of an ordinal, after its number: 3rd floor.
const ORDINALS = new Set(["st", "nd", "rd", "th"]);

// What read() finds.
const ENGLISH = "english";
const NAME = "name";
const UZBEK = "uzbek";
const SHORT = "short";
const OTHER = "other";

// --- the words of the list (0.18.0) ---------------------------------------------------------------

/** The words, names and abbreviations of english-words.js (LISTED_WORDS, LISTED_NAMES, LISTED_ABBREVIATIONS). */
export const LISTED_WORDS = sorted(WORDS);
export const LISTED_NAMES = sorted(NAME_LIST);
export const LISTED_ABBREVIATIONS = sorted(LISTED_IN_CAPITALS);

/** The regular endings that a listed word may have (ENGLISH_ENDINGS). */
export const ENGLISH_ENDINGS = Object.freeze(
  "s es ed ing ings er ers able ly less ful ness ment ments".split(" "),
);

/** The regular forms that are Uzbek words too: sharing, your ball (NOT_ENGLISH_FORMS). */
export const NOT_ENGLISH_FORMS = sorted(
  "changing choking choring drencher shaking shaming sharing shining shoning shoring",
);

/** The listed word that Uzbek has taken: a sign in a passage, not kept on its own (ONLY_IN_PASSAGES). */
export const ONLY_IN_PASSAGES = sorted("short");

/** How long a listed word is that takes an Uzbek suffix with no mark between them. */
export const MIN_LETTERS_BEFORE_SUFFIX = 5;

const LISTED = new Set(LISTED_WORDS);
const NAMED = new Set(LISTED_NAMES);
const IN_CAPITALS = new Set(LISTED_ABBREVIATIONS);
const NOT_FORMS = new Set(NOT_ENGLISH_FORMS);
const longest = (list) => Math.max(...list.map((word) => word.length));
const LONGEST_LISTED = longest([...LISTED_WORDS, ...LISTED_NAMES]) + longest(ENGLISH_ENDINGS);

// Each of them has sh or ch: a text with neither has none of them.
const SH_CH_RE = /[Ss][Hh]|[Cc][Hh]/u;
// Marshall orollari, the islands and the country, has an Uzbek name.
const ISLANDS_RE = /[ \t\r\n\u00A0]+[Oo][Rr][Oo][Ll]/uy;
const ANY_MARK_RE = new RegExp(`[${APOSTROPHE_VARIANTS.join("")}]`, "u");
const DOUBLES_RE = /^[^aeiou]+[aeiou][bdgklmnprt]$/u;
const HISS_RE = /(?:s|x|z|sh|ch|o)$/u;

// The first four letters of each listed word and of its regular forms: a word that begins with none is not listed.
// Only the last letter of a word changes before an ending, so those of a longer word are its own (_BEGINNINGS).
const BEGINNINGS = new Set();
for (const listed of [...LISTED_WORDS, ...LISTED_NAMES, ...LISTED_ABBREVIATIONS]) {
  const word = listed.toLowerCase();
  BEGINNINGS.add(word.slice(0, 4));
  if (word.length > 4) continue;
  for (const stem of [word, word.slice(0, -1), word.slice(0, -1) + "i", word + word.at(-1)]) {
    for (const ending of ENGLISH_ENDINGS) BEGINNINGS.add((stem + ending).slice(0, 4));
  }
}

/** A suffix of latin_2026 as latin_1995 has it: Englishça. */
const in1995 = (suffix) => suffix.replaceAll("\u{15F}", "sh").replaceAll("\u{E7}", "ch");

/** An Uzbek suffix after an English word, -cha before the others too: Englishcha (_AFTER_MARK_RE). */
const afterMark = (suffix) => stemSuffixes(suffix, 0) || (suffix.startsWith("cha") && stemSuffixes(suffix, 3));

/** True if ``word``, letters with no mark, is a word of the list or a regular form of one (_listed). */
function isListed(word) {
  if (word.length > LONGEST_LISTED) return false;
  const lower = word.toLowerCase();
  if (LISTED.has(lower) || isEnglishForm(lower)) return true;
  if (NAMED.has(lower)) return isUpperText(word[0]) && (isLowerText(word.slice(1)) || isUpperText(word));
  return IN_CAPITALS.has(word);
}

/** True if ``word``, in lowercase, is a word of the list with one of ENGLISH_ENDINGS (_is_english_form). */
function isEnglishForm(word) {
  if (NOT_FORMS.has(word)) return false;
  for (const ending of ENGLISH_ENDINGS) {
    if (!word.endsWith(ending)) continue;
    const stem = word.slice(0, -ending.length);
    const known = LISTED.has(stem);
    if (stem.endsWith("i") && ending[0] !== "i" && ending !== "s" && LISTED.has(stem.slice(0, -1) + "y")) return true;
    if (ending === "es") {
      if (known && HISS_RE.test(stem)) return true;
    } else if ("eia".includes(ending[0])) {
      if (LISTED.has(stem + "e") || (known && !DOUBLES_RE.test(stem))) return true;
      const single = stem.slice(0, -1);
      if (stem.length > 1 && stem.at(-2) === stem.at(-1) && LISTED.has(single) && DOUBLES_RE.test(single)) return true;
    } else if (known) {
      return true;
    }
  }
  return false;
}

/** How many units of ``word``, one word of a text, are an English word of the list; 0: none (_english_part). */
function englishPart(word) {
  const mark = word.search(ANY_MARK_RE);
  if (mark >= 0) {
    // Photoshopʼni; Michael's is English to its end.
    const head = englishPart(word.slice(0, mark));
    if (head < mark) return head;
    const rest = in1995(word.slice(mark + 1));
    if (rest.toLowerCase() === "s") return word.length;
    // SHAʼN is an Uzbek word in capitals, not SHA and a suffix.
    return head >= MIN_LETTERS_BEFORE_SUFFIX || afterMark(rest) ? head : 0;
  }
  if (!BEGINNINGS.has(word.slice(0, 4).toLowerCase()) || !SH_CH_RE.test(word)) return 0;
  if (isListed(word)) return word.length;
  for (let n = Math.min(word.length - 1, LONGEST_LISTED); n >= MIN_LETTERS_BEFORE_SUFFIX; n--) {
    if (!isLowerText(word.slice(n)) || !isListed(word.slice(0, n))) continue;
    // Not -i and -chi: torchi is a player of the tor, not torch + i.
    const suffix = in1995(word.slice(n));
    if (suffix.length > 1 && !suffix.startsWith("i") && !suffix.startsWith("chi") && afterMark(suffix)) return n;
  }
  return 0;
}

/** Adds to ``spans`` each English word of the list in text[start:end], without its Uzbek suffix (_listed_words). */
function listedWords(text, start, end, spans) {
  const piece = text.slice(start, end);
  if (!SH_CH_RE.test(piece)) return;
  for (const match of words(piece)) {
    const n = englishPart(match[0]);
    const lower = match[0].slice(0, n).toLowerCase();
    if (!n || ONLY_IN_PASSAGES.includes(lower)) continue;
    const first = start + match.index;
    ISLANDS_RE.lastIndex = first + match[0].length;
    if (NAMED.has(lower) && ISLANDS_RE.test(text)) continue;
    spans.push([first, first + n]);
  }
}

// --- the passages ---------------------------------------------------------------------------------

/** The code point of ``text`` at the UTF-16 offset ``i``, as a string. */
const at = (text, i) => String.fromCodePoint(text.codePointAt(i));

/**
 * The passages of ``text`` that look English, as [start, end] pairs in code
 * points, in order (see english.py, english_spans): sentences, and quotes and
 * brackets in a sentence, of three words or more with enough English function
 * words and no sign of Uzbek; and names and addresses with words of NAME_WORDS
 * (0.12.0); and, outside them, each English word of a list, without its Uzbek
 * suffix (0.18.0). A heuristic, not language identification.
 */
export function englishSpans(text) {
  requireString(text, "text", "englishSpans");
  const spans = englishSpansUnits(text);
  if (!spans.length) return [];
  const cp = codePointIndexer(text);
  return spans.map(([a, b]) => [cp(a), cp(b)]);
}

/** englishSpans() in UTF-16 offsets, for convert()'s skipEnglish. */
export function englishSpansUnits(text) {
  const found = passages(text);
  if (!SH_CH_RE.test(text)) return found;
  const spans = [];
  let last = 0;
  for (const [a, b] of found) {
    listedWords(text, last, a, spans);
    spans.push([a, b]);
    last = b;
  }
  listedWords(text, last, text.length, spans);
  return spans;
}

/** The passages of englishSpansUnits(), without the single words: what mend() leaves as it is (_passages). */
export function passages(text) {
  const spans = [];
  if (!LATIN_RE.test(text)) return spans;
  let start = 0;
  for (let i = 0; i < text.length; i++) {
    if (LINE_ENDS.has(text[i])) {
      line(text, start, i, spans);
      start = i + 1;
    }
  }
  line(text, start, text.length, spans);
  return spans;
}

/** Adds to ``spans`` the English passages of the line text[start:end]: those of each part between two Cyrillic words. */
function line(text, start, end, spans) {
  const piece = text.slice(start, end);
  if (!LATIN_RE.test(piece)) return;
  let first = start;
  for (const match of words(piece)) {
    if (wordClass(match[0]) === CYRILLIC_WORD) {
      stretch(text, first, start + match.index, spans, false);
      first = start + match.index + match[0].length;
    }
  }
  stretch(text, first, end, spans, first === start);
}

/**
 * Adds to ``spans`` the English passages of text[start:end], which has no
 * Cyrillic word; ``whole``: it is a line, not a part of one.
 */
function stretch(text, start, end, spans, whole) {
  if (!LATIN_RE.test(text.slice(start, end))) return;
  const quoted = quotes(text, start, end, QUOTE_PAIRS);
  const found = [];
  for (const [a, b, inner] of withQuotes(sentences(text, start, end, new Map(quoted)), quoted)) {
    const outside = [];
    let last = a;
    for (const [o, c] of inner) {
      outside.push([last, o + 1]);
      last = c;
    }
    outside.push([last, b]);
    found.push([a, b, inner, read(text, outside, whole ? 2 : 0)]);
  }
  const kinds = joined(found.map(([, , , kind]) => kind));
  const add = (a, b) => {
    for (const span of stripped(text, a, b)) spans.push(span);
  };
  found.forEach(([a, b, inner], n) => {
    if (kinds[n] === ENGLISH || kinds[n] === NAME) {
      // The sentence, but for a quote with a sign of Uzbek.
      let last = a;
      for (const [o, c] of inner) {
        if (read(text, [[o + 1, c]]) === UZBEK) {
          add(last, o + 1);
          last = c;
        }
      }
      add(last, b);
    } else {
      let last = a;
      for (const [o, c] of inner) {
        runs(text, last, o, spans);
        const kind = read(text, [[o + 1, c]], MIN_WORDS);
        if (kind === ENGLISH || kind === NAME) add(o + 1, c);
        else runs(text, o + 1, c, spans);
        last = c + 1;
      }
      runs(text, last, b, spans);
    }
  });
}

/**
 * Adds to ``spans`` the English passages of text[start:end], a part of a
 * sentence that is not English, with no quotes around them, where both ends
 * are clear (0.18.0; _runs).
 */
function runs(text, start, end, spans) {
  const piece = text.slice(start, end);
  const found = words(piece);
  if (found.length < MIN_WORDS) return;
  const capitals = found.every((match) => isUpperText(match[0]));
  const signs = found.map((match) => signOf(match[0], capitals));
  // A passage has two of them at least (passageOf).
  if (signs.filter((sign) => sign === IS_STRONG || sign === IS_LISTED).length < 2) return;
  let run = []; // [word, start, sign], one word after another with only a space between
  const close = () => {
    const span = passageOf(run);
    if (span !== null) spans.push([start + span[0], start + span[1]]);
    run = [];
  };
  for (const [n, match] of found.entries()) {
    const word = match[0];
    const sign = signs[n];
    if (run.length) {
      const [before, from] = run.at(-1);
      const between = piece.slice(from + before.length, match.index);
      if (!between || !Array.from(between).every(isSpace)) close();
    }
    if (sign === null) {
      // An Uzbek word, or an English one with an Uzbek suffix, ends it.
      const lower = word.toLowerCase();
      if (englishPart(word) || UZBEK_FUNCTION.has(lower) || UZBEK_SIGNS.some((looks) => looks.test(lower))) {
        close();
        continue;
      }
    }
    run.push([word, match.index, sign]);
  }
  close();
}

/** [start, end] of the English passage in ``run``, words with the sign of English of each, or null (_run). */
function passageOf(run) {
  const capital = (n) => isUpperText(at(run[n][0], 0));
  const first = run.findIndex(([, , sign], n) => SURE_SIGNS.has(sign) || (sign !== null && capital(n)));
  if (first < 0 || !SURE_SIGNS.has(run.at(-1)[2]) || run.length - first < MIN_WORDS) return null;
  // A word before it: U The guide, not Save the Children.
  if (first && cpLength(run[first - 1][0]) > 1 && (capital(first - 1) || !capital(first))) return null;
  const inside = run.slice(first);
  const signs = inside.filter(([, , sign]) => sign !== null);
  const strong = new Set(signs.filter(([, , sign]) => sign === IS_STRONG).map(([word]) => word.toLowerCase())).size;
  const listed = signs.filter(([, , sign]) => sign === IS_LISTED).length;
  const enough = strong > 1 || (strong && listed) || (listed > 1 && signs.length === inside.length);
  if (!enough || signs.length * 2 < inside.length) return null;
  const [word, from] = run.at(-1);
  return [run[first][1], from + word.length];
}

/**
 * ``kinds``, of the sentences of a line, with each run of SHORT between two
 * ENGLISH made ENGLISH; a NAME may be among them (_joined).
 */
function joined(kinds) {
  const out = [...kinds];
  let last = null;
  kinds.forEach((kind, i) => {
    if (kind === ENGLISH) {
      if (last !== null) out.fill(ENGLISH, last, i);
      last = i;
    } else if (kind !== SHORT && kind !== NAME) {
      last = null;
    }
  });
  return out;
}

/** [start, end] of each sentence of text[start:end]; ``closes`` has the quotes, open -> close (_sentences). */
function sentences(text, start, end, closes) {
  const out = [];
  let first = start;
  let i = start;
  while (i < end) {
    if (closes.has(i)) {
      i = closes.get(i) + 1;
      continue;
    }
    if (SENTENCE_ENDS.has(text[i])) {
      const mark = i;
      while (i < end && SENTENCE_ENDS.has(text[i])) i += 1;
      if (i === end || !(isAlnum(at(text, i)) || goesOn(text, first, mark, i, end))) {
        out.push([first, i]);
        first = i;
      }
      continue;
    }
    i += 1;
  }
  if (first < end) out.push([first, end]);
  return out;
}

/** True if the sentence from ``first`` goes on after the marks text[mark:after] (_goes_on). */
function goesOn(text, first, mark, after, end) {
  if (text.slice(mark, after) !== ".") return false;
  let k = mark;
  let letters = 0;
  while (k > first && letters <= LONGEST_ABBREVIATION) {
    // The character before k: two units when it is outside the BMP.
    const before = k - 2 >= first && text.codePointAt(k - 2) > 0xffff ? k - 2 : k - 1;
    if (!isAlpha(at(text, before))) break;
    k = before;
    letters += 1;
  }
  if (letters === 1 || ABBREVIATIONS.has(text.slice(k, mark).toLowerCase())) return true;
  while (after < end && isSpace(text[after])) after += 1;
  return after < end && (GOES_ON.has(text[after]) || isLowerText(at(text, after)));
}

// The signs of English that a word is (_sign), and those that begin and end a
// passage in an Uzbek sentence.
const IS_STRONG = "strong";
const IS_LINKING = "linking";
const IS_HELPER = "helper";
const IS_LISTED = "listed";
const IS_SPELLED = "spelled";
const SURE_SIGNS = new Set([IS_STRONG, IS_LISTED, IS_SPELLED]);

/** The sign of English that ``word`` is, or null (_sign). */
function signOf(word, capitals) {
  const lower = word.toLowerCase();
  if (capitals || cpLength(word) === 1 || !isUpperText(word)) {
    if (STRONG.has(lower)) return IS_STRONG;
    if (LINKING.has(lower)) return IS_LINKING;
    if (HELPERS.has(lower)) return IS_HELPER;
  }
  if (englishPart(word) === word.length) return IS_LISTED;
  return ENGLISH_SPELLING_RE.test(lower) ? IS_SPELLED : null;
}

/** True if ``word`` has a sign that it is Uzbek; ``capitals``: every word of the passage is in capitals (_uzbek). */
function uzbek(word, capitals) {
  const lower = word.toLowerCase();
  if (UZBEK_FUNCTION.has(lower)) return capitals || !NOT_WORDS.has(word);
  if (!(capitals || isLowerText(at(word, 0)))) return UZBEK_NAME_END_RE.test(lower);
  return UZBEK_END_RE.test(lower) || UZBEK_MARK_RE.test(lower) || UZBEK_LETTER_RE.test(lower);
}

/**
 * What the parts [start, end] of ``text``, read together, are: ENGLISH, NAME (a
 * name of ``least`` words or more, when that is not 0), UZBEK, SHORT or OTHER
 * (_read).
 */
function read(text, parts, least = 0) {
  const found = [];
  const ordinals = new Set();
  for (const [a, b] of parts) {
    for (const match of words(text.slice(a, b))) {
      // 3rd: the letters after a number are the end of an ordinal.
      if (ORDINALS.has(match[0].toLowerCase()) && DIGIT_RE.test(text.slice(Math.max(a + match.index - 1, 0), a + match.index))) {
        ordinals.add(found.length);
      }
      found.push(match[0]);
    }
  }
  // A word in capitals among others that are not is an abbreviation, not a
  // function word: WHO, IT, US.
  const capitals = found.every(isUpperText);
  if (found.some((word) => uzbek(word, capitals))) return UZBEK;
  const kind = sentenceKind(found, capitals);
  if (kind !== ENGLISH && least && found.length > 1) {
    const number = parts.some(([a, b]) => DIGIT_RE.test(text.slice(a, b)));
    if (isName(found, capitals, ordinals, number, least)) return NAME;
  }
  return kind;
}

/** True if ``found``, words with no sign of Uzbek, are an English name or an address (_name). */
function isName(found, capitals, ordinals, number, least) {
  let [count, signs, names, listed, loose] = [0, 0, 0, 0, 0];
  let street = false;
  let lastIsLoose = false;
  let looksUzbek = false;
  for (const [n, word] of found.entries()) {
    const lower = word.toLowerCase();
    const sign = signOf(word, capitals);
    if (sign === IS_LISTED) listed += 1;
    lastIsLoose = false;
    if (NAMES.has(lower)) {
      names += 1;
      street ||= STREETS.has(lower);
    } else if (ordinals.has(n) || sign !== null) {
      // A sign of English.
    } else if (cpLength(word) === 1) {
      continue; // an initial, or a letter of P.O.
    } else {
      count += 1;
      looksUzbek ||= UZBEK_SIGNS.some((sign) => sign.test(lower));
      if (!capitals && isLowerText(at(word, 0))) {
        loose += 1;
        lastIsLoose = true;
      }
      continue;
    }
    count += 1;
    signs += 1;
  }
  const onlyHelps = (word) => LINKING.has(word.toLowerCase()) || HELPERS.has(word.toLowerCase());
  // Purchase history, in quotes too.
  if (listed && signs === 2 && count === 2 && found.length === 2 && !found.some(onlyHelps)) return true;
  if (!names || lastIsLoose || loose * 4 > count) return false;
  if (street && number && count > 1) return true;
  return !looksUzbek && count >= least && (count > 2 ? signs * 2 > count : signs === 2 && count === 2);
}

/** Whether ``found``, words with no sign of Uzbek, are English by their function words (_sentence). */
function sentenceKind(found, capitals) {
  const count = found.length;
  if (count < MIN_WORDS) return SHORT;
  const strong = new Set();
  let [signs, linking, spelled, listed, doubts] = [0, 0, 0, 0, 0];
  let first = null;
  let last = null;
  found.forEach((word, n) => {
    const sign = signOf(word, capitals);
    if (sign === null) {
      if ((capitals || isLowerText(at(word, 0))) && DOUBT_RE.test(word.toLowerCase())) doubts += 1;
      return;
    }
    if (sign === IS_STRONG) strong.add(word.toLowerCase());
    else if (sign === IS_LINKING) linking += 1;
    else if (sign === IS_LISTED) listed += 1;
    else if (sign === IS_SPELLED) spelled += 1;
    signs += 1;
    first ??= n;
    last = n;
  });
  if (signs * WORDS_PER_SIGN < count || signs <= doubts * SIGNS_PER_DOUBT) return OTHER;
  // The signs are all in one part of it: a name in a sentence that is not.
  if ((last - first + 1) * 2 < count) return OTHER;
  let enough;
  if (strong.size) {
    // One function word may be of a name: Word for Mac.
    const functions = signs - listed - spelled;
    enough =
      strong.size > 1 ||
      (signs >= MIN_SIGNS && (functions > 1 || signs * 3 > count * 2)) ||
      (listed > 0 && signs * 2 >= count);
  } else {
    enough = (linking > 0 && listed + spelled > 0 && signs * 2 > count) || (listed > 1 && signs === count);
  }
  return enough ? ENGLISH : OTHER;
}
