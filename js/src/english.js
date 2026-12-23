// English passages in Uzbek text (0.11.0). A port of
// src/akademtranslit/english.py; the docstrings there are the documentation.
//
// As in russian.js, the passages are found in UTF-16 offsets, which convert()
// cuts the text with (englishSpansUnits); englishSpans() gives them in code
// points, as Python does. Where Python looks at a character that may be
// outside the BMP, it is read here as a code point.

import { CYRILLIC_WORD, wordClass, words } from "./rules.js";
import { LINE_ENDS, SENTENCE_ENDS, quotes, stripped, withQuotes } from "./russian.js";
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

/** The limits of english.py, with the same names. */
export const MIN_WORDS = 3;
export const MIN_SIGNS = 3;
export const WORDS_PER_SIGN = 4;
export const SIGNS_PER_DOUBT = 5;

const STRONG = new Set(STRONG_WORDS);
const LINKING = new Set(LINKING_WORDS);
const HELPERS = new Set(HELPER_WORDS);
const UZBEK_FUNCTION = new Set(UZBEK_WORDS);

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

// What read() finds.
const ENGLISH = "english";
const UZBEK = "uzbek";
const SHORT = "short";
const OTHER = "other";

/** The code point of ``text`` at the UTF-16 offset ``i``, as a string. */
const at = (text, i) => String.fromCodePoint(text.codePointAt(i));

/**
 * The passages of ``text`` that look English, as [start, end] pairs in code
 * points, in order (see english.py, english_spans): sentences, and quotes and
 * brackets in a sentence, of three words or more with enough English function
 * words and no sign of Uzbek. A heuristic, not language identification.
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
      stretch(text, first, start + match.index, spans);
      first = start + match.index + match[0].length;
    }
  }
  stretch(text, first, end, spans);
}

/** Adds to ``spans`` the English passages of text[start:end], which has no Cyrillic word. */
function stretch(text, start, end, spans) {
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
    found.push([a, b, inner, read(text, outside)]);
  }
  const kinds = joined(found.map(([, , , kind]) => kind));
  const add = (a, b) => {
    for (const span of stripped(text, a, b)) spans.push(span);
  };
  found.forEach(([a, b, inner], n) => {
    if (kinds[n] === ENGLISH) {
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
      for (const [o, c] of inner) if (read(text, [[o + 1, c]]) === ENGLISH) add(o + 1, c);
    }
  });
}

/** ``kinds``, of the sentences of a line, with each run of SHORT between two ENGLISH made ENGLISH (_joined). */
function joined(kinds) {
  const out = [...kinds];
  let last = null;
  kinds.forEach((kind, i) => {
    if (kind === ENGLISH) {
      if (last !== null) out.fill(ENGLISH, last, i);
      last = i;
    } else if (kind !== SHORT) {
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

/** True if ``word`` has a sign that it is Uzbek; ``capitals``: every word of the passage is in capitals (_uzbek). */
function uzbek(word, capitals) {
  const lower = word.toLowerCase();
  if (UZBEK_FUNCTION.has(lower)) return capitals || !NOT_WORDS.has(word);
  if (!(capitals || isLowerText(at(word, 0)))) return UZBEK_NAME_END_RE.test(lower);
  return UZBEK_END_RE.test(lower) || UZBEK_MARK_RE.test(lower) || UZBEK_LETTER_RE.test(lower);
}

/** What the parts [start, end] of ``text``, read together, are: ENGLISH, UZBEK, SHORT or OTHER (_read). */
function read(text, parts) {
  const found = [];
  for (const [a, b] of parts) for (const match of words(text.slice(a, b))) found.push(match[0]);
  const count = found.length;
  // A word in capitals among others that are not is an abbreviation, not a
  // function word: WHO, IT, US.
  const capitals = found.every(isUpperText);
  if (found.some((word) => uzbek(word, capitals))) return UZBEK;
  if (count < MIN_WORDS) return SHORT;
  const strong = new Set();
  let [signs, linking, spelled, doubts] = [0, 0, 0, 0];
  let first = null;
  let last = null;
  found.forEach((word, n) => {
    const lower = word.toLowerCase();
    const plain = capitals || cpLength(word) === 1 || !isUpperText(word);
    if (plain && STRONG.has(lower)) {
      strong.add(lower);
    } else if (plain && LINKING.has(lower)) {
      linking += 1;
    } else if (plain && HELPERS.has(lower)) {
      // Only counts beside the others.
    } else if (ENGLISH_SPELLING_RE.test(lower)) {
      spelled += 1;
    } else {
      if ((capitals || isLowerText(at(word, 0))) && DOUBT_RE.test(lower)) doubts += 1;
      return;
    }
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
    const functions = signs - spelled;
    enough = strong.size > 1 || (signs >= MIN_SIGNS && (functions > 1 || signs * 3 > count * 2));
  } else {
    enough = linking > 0 && spelled > 0 && signs * 2 > count;
  }
  return enough ? ENGLISH : OTHER;
}
