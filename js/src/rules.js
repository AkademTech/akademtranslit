// Context-dependent transliteration rules and the word-level engine. A port of
// src/akademtranslit/rules.py; the module docstring there describes the seven
// positional rules (е, e, ц, ts, с before ҳ, ъ, ь).

import {
  APOSTROPHE_VARIANTS,
  CYRILLIC,
  CYRILLIC_FIRST,
  CYRILLIC_LAST,
  CYRILLIC_TO_LATIN_1995,
  CYRILLIC_VOWELS,
  DEGREES,
  KEPT_ABBREVIATIONS,
  KEPT_WORDS,
  LATIN_1995,
  LATIN_1995_ALPHABET,
  LATIN_1995_TO_2026_STEPS,
  LATIN_2026,
  LATIN_1995_TO_CYRILLIC,
  LATIN_2026_ALPHABET,
  LATIN_2026_INPUT_ALIASES,
  LATIN_2026_TO_1995_STEPS,
  LATIN_VOWELS,
  MIXED_CASE_NAMES,
  RUSSIAN_BEGINNINGS,
  RUSSIAN_E_NAMES,
  RUSSIAN_E_SPELLINGS,
  RUSSIAN_NAMES,
  RUSSIAN_SOFT_NAMES,
  TECHNICAL_ABBREVIATIONS,
  TECHNICAL_NAMES,
  TS_LOANWORD_STEMS,
  TS_SHORT_WORDS,
  TURNED_COMMA,
  TUTUQ,
  UNITS,
  UNITS_BESIDE_A_NUMBER,
  UZBEK_ABBREVIATIONS,
} from "./tables.js";
import {
  LETTER,
  W_BODY,
  cpLength,
  escapeRegExp,
  hasCase,
  isAlpha,
  isLatinLetter,
  isLowerText,
  isSpace,
  isUpper,
  isUpperText,
  repr,
  typeName,
} from "./unicode.js";

// --- tokenisation ------------------------------------------------------------

/** The apostrophe marks, as a RegExp class. */
export const APOS_CLASS = "[" + escapeRegExp(APOSTROPHE_VARIANTS.join("")) + "]";

// A run is a run of letters, optionally joined by apostrophe-like marks, and
// optionally ending in one -- but only after o or g. After o or g two marks
// join too: mo''jiza is moʻʼjiza (0.6.1). Python's [^\W\d_] is LETTER (see
// unicode.js): letters and the numbers that are not digits. ʻ ʼ ʹ are letters
// (Lm), so a run may begin with them: the word is the run without the quote
// marks around it (wordSpan, 0.6.1).
const WORD_SOURCE =
  `${LETTER}+(?:(?:(?<=[oOgG])${APOS_CLASS}{2}|${APOS_CLASS})${LETTER}+)*(?:(?<=[oOgG])${APOS_CLASS})?`;

// The runs of 0.6.0, one mark between letters, for normalize() (mapRuns).
const RUN_0_6_0_RE = new RegExp(`${LETTER}+(?:${APOS_CLASS}${LETTER}+)*(?:(?<=[oOgG])${APOS_CLASS})?`, "gu");

/** A new global RegExp for runs; each caller keeps its own (lastIndex is state). */
export function wordRegExp() {
  return new RegExp(WORD_SOURCE, "gu");
}

const WORD_RE = wordRegExp();
const MARKS = new Set(APOSTROPHE_VARIANTS);
const TURNED_COMMA_AFTER = new Set("og");

/**
 * Where the word is in ``run``, a run of wordRegExp(): [start, end], UTF-16
 * offsets (see rules.py, _word_span). The marks before its first letter are
 * quotes; as many as open the run close it at the end, each the same mark as
 * the one that opens it, outermost first; a run of marks only is a word. The
 * marks are one UTF-16 unit each.
 */
function wordSpan(run) {
  const size = run.length;
  let start = 0;
  while (start < size && MARKS.has(run[start])) start++;
  if (start === size) return [0, size];
  let end = size;
  while (size - end < start && end - 1 > start && run[end - 1] === run[size - end]) end--;
  return [start, end];
}

/** The marks that open and close a quote around a word (0.8.0): ' ‘ ’ ʻ ʼ and the grave accent; not ´ or ʹ. */
export const QUOTE_MARKS = new Set(["'", "\u{2018}", "\u{2019}", "\u{2BB}", "\u{2BC}", "`"]);

const PUNCTUATION_RE = /^\p{P}$/u;

/** The code point that ends at the UTF-16 offset ``end`` of ``text`` (end > 0). */
function codePointBefore(text, end) {
  const low = text.charCodeAt(end - 1);
  if (low >= 0xdc00 && low <= 0xdfff && end >= 2) {
    const high = text.charCodeAt(end - 2);
    if (high >= 0xd800 && high <= 0xdbff) return text.slice(end - 2, end);
  }
  return text[end - 1];
}

/**
 * The quotes that close a quote each of QUOTE_MARKS opens (0.9.0; see
 * rules.py, QUOTE_PAIRS): ' by ' or ’, ‘ by ’ or ', ’ by ’, ` by ` or ',
 * ʻ by ʻ and ʼ by ʼ.
 */
export const QUOTE_PAIRS = new Map([
  ["'", "'\u{2019}"],
  ["\u{2018}", "\u{2019}'"],
  ["\u{2019}", "\u{2019}"],
  ["`", "`'"],
  ["\u{2BB}", "\u{2BB}"],
  ["\u{2BC}", "\u{2BC}"],
]);

// What may come before a quote that opens, besides a space: an opening
// bracket (Ps) or an opening quotation mark (Pi, 0.9.0).
const OPENING_QUOTE_RE = /^[\p{Ps}\p{Pi}]$/u;

/** The code point that begins at the UTF-16 offset ``i`` of ``text``. */
function codePointAt(text, i) {
  return String.fromCodePoint(text.codePointAt(i));
}

/**
 * True if the last character of the word text.slice(start, end) is a quote
 * that closes, not the mark of oʻ or gʻ (see rules.py, _closing_quote;
 * 0.8.0, paired on its line since 0.9.0): one of QUOTE_MARKS after o or g,
 * before the end of the line, a space or punctuation that is not a mark,
 * that closes the quote a quote mark opens before it on its line (closers).
 * The text is text.slice(pos, endpos); offsets are UTF-16, the marks one
 * unit each. To ask about many words of one text, closingQuotes() pairs
 * its quotes once.
 */
export function closingQuote(text, start, end, pos = 0, endpos = text.length) {
  return closingQuotes(text, pos, endpos)(start, end);
}

/**
 * closingQuote() for the words of text.slice(pos, endpos): a function of
 * (start, end). The quotes are paired the first time a word may end in one,
 * and once (see rules.py, _closing_quotes).
 */
export function closingQuotes(text, pos = 0, endpos = text.length) {
  let found = null;
  return (start, end) => {
    if (end - start < 2 || !QUOTE_MARKS.has(text[end - 1]) || !"oOgG".includes(text[end - 2])) return false;
    if (found === null) found = closers(text, pos, endpos);
    return found.has(end - 1);
  };
}

/** A letter that is not one of the apostrophe marks (rules.py, _is_letter). */
function isWordLetter(ch) {
  return isAlpha(ch) && !MARKS.has(ch);
}

/**
 * True if what follows the quote mark at ``mark`` lets it close a quote
 * (0.8.0): ``end``, the end of its line, a space, or punctuation that is not
 * one of the apostrophe marks (rules.py, _can_close).
 */
function canClose(text, mark, end) {
  if (mark + 1 >= end) return true;
  const after = codePointAt(text, mark + 1);
  return !MARKS.has(after) && (isSpace(after) || PUNCTUATION_RE.test(after));
}

/**
 * The UTF-16 offsets of the quotes that close a quote in
 * text.slice(pos, endpos) after o or g, each line on its own (\n and the
 * edges of the text end one), as a Set (see rules.py, _closers, 0.9.0).
 */
function closers(text, pos, endpos) {
  const found = new Set();
  const marks = [];
  for (let k = pos; k < endpos; k++) if (QUOTE_MARKS.has(text[k])) marks.push(k);
  let i = 0;
  while (i < marks.length) {
    const start = Math.max(pos, text.lastIndexOf("\n", marks[i] - 1) + 1);
    let end = text.indexOf("\n", marks[i]);
    if (end < 0 || end > endpos) end = endpos;
    let j = i;
    while (j < marks.length && marks[j] < end) j++;
    const line = marks.slice(i, j);
    const starts = line.filter(
      (k) =>
        k + 1 < end &&
        isWordLetter(codePointAt(text, k + 1)) &&
        (k === start || !isWordLetter(codePointBefore(text, k))),
    );
    for (const [n, opening] of starts.entries()) {
      if (opening > start) {
        const before = codePointBefore(text, opening);
        // No quote opens here, but the quote before ends at it.
        if (!(isSpace(before) || OPENING_QUOTE_RE.test(before))) continue;
      }
      const stop = n + 1 < starts.length ? starts[n + 1] : end;
      const closer = closerOf(text, opening, stop, end, line);
      if (closer !== null) found.add(closer);
    }
    i = j;
  }
  return found;
}

/**
 * The offset of the quote after o or g that closes the quote opened at
 * ``opening``, looked for in text.slice(opening, stop) on a line that ends
 * at ``end``, or null; ``marks`` are the offsets of the quote marks of the
 * line, in order (see rules.py, _closer, for the rule).
 */
function closerOf(text, opening, stop, end, marks) {
  // The end of the first word: letters, and one mark between two letters.
  let k = opening + 1;
  while (k < stop) {
    const ch = codePointAt(text, k);
    if (isWordLetter(ch)) {
      k += ch.length;
    } else if (MARKS.has(ch) && k + 1 < stop && isWordLetter(codePointAt(text, k + 1))) {
      k += 1;
    } else {
      break;
    }
  }
  const firstEnd = k;
  const pairs = QUOTE_PAIRS.get(text[opening]);
  const either = [];
  for (let index = firstAbove(marks, opening + 1); index < marks.length && marks[index] < stop; index++) {
    const mark = marks[index];
    if (isSpace(codePointBefore(text, mark)) || !canClose(text, mark, end)) continue;
    if ("oOgG".includes(text[mark - 1])) {
      // The same ʻ or ʼ around a word closes it as 0.6.1 reads it (wordSpan).
      if (mark === firstEnd && text[mark] === text[opening] && LETTER_MARKS.has(text[mark])) return mark;
      either.push(mark);
    } else if (pairs.includes(text[mark])) {
      return null;
    }
  }
  const paired = either.filter((mark) => pairs.includes(text[mark]));
  if (paired.length > 0) return paired.at(-1);
  if (either.length > 0 && either[0] === firstEnd) return either[0];
  return null;
}

/** The index of the first of ``sorted``, numbers in order, greater than ``value``. */
function firstAbove(sorted, value) {
  let lo = 0;
  let hi = sorted.length;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (sorted[mid] <= value) lo = mid + 1;
    else hi = mid;
  }
  return lo;
}

// How Cyrillic writes a quote that closes a word when it is ʻ U+02BB or ʼ
// U+02BC: by the mark that opens the word; after ʻ or ʼ it stays (0.9.0; see
// rules.py, CYRILLIC_CLOSING_MARKS).
export const CYRILLIC_CLOSING_MARKS = new Map([
  ["'", "'"],
  ["`", "`"],
  ["\u{2018}", "\u{2019}"],
  ["\u{2019}", "\u{2019}"],
]);
const LETTER_MARKS = new Set(["\u{2BB}", "\u{2BC}"]);

/**
 * The quote ``closing``, which closingQuote() read as closing a word that
 * ``opening`` opens, as Cyrillic writes it (0.9.0): 'bogʻ -> 'бог', ‘maʼnoʻ
 * -> ‘маъно’ (see rules.py, cyrillic_closing_mark).
 */
export function cyrillicClosingMark(opening, closing) {
  if (!LETTER_MARKS.has(closing)) return closing;
  return CYRILLIC_CLOSING_MARKS.get(opening) ?? closing;
}

/**
 * The words of ``text``, in order, as matchAll() gives matches: [word] with
 * ``index`` (see rules.py, _words). With ``closing``, a quote that closes the
 * word after o or g is not part of it either (closingQuote, 0.8.0).
 */
export function words(text, closing = false) {
  const out = [];
  const closes = closing ? closingQuotes(text) : null;
  for (const run of text.matchAll(WORD_RE)) {
    let [start, end] = wordSpan(run[0]);
    if (closing && closes(run.index + start, run.index + end)) end -= 1;
    if (start === 0 && end === run[0].length) {
      out.push(run);
    } else {
      const match = [run[0].slice(start, end)];
      match.index = run.index + start;
      out.push(match);
    }
  }
  return out;
}

/**
 * ``text`` with each word replaced by ``func(word)``; the quote marks around
 * it are kept, or dropped with ``quotes`` false (see rules.py, _sub_words).
 * ``closing`` is as for words().
 */
export function replaceWords(text, func, quotes = true, closing = false) {
  const closes = closing ? closingQuotes(text) : null;
  return text.replace(WORD_RE, (run, offset) => {
    let [start, end] = wordSpan(run);
    if (closing && closes(offset + start, offset + end)) end -= 1;
    const word = func(run.slice(start, end));
    return quotes ? run.slice(0, start) + word + run.slice(end) : word;
  });
}

/** Rewrite every apostrophe variant to its canonical character. */
export function canonicalizeMarks(wordLower) {
  // Code points, as Python iterates: the mark looks at the character before it.
  let out = "";
  let prev = "";
  for (const ch of wordLower) {
    if (MARKS.has(ch)) {
      prev = TURNED_COMMA_AFTER.has(prev) ? TURNED_COMMA : TUTUQ;
    } else {
      prev = ch;
    }
    out += prev;
  }
  return out;
}

// --- case --------------------------------------------------------------------

const UPPER = "U";
const LOWER = "L";
const NO_CASE = "-";

/**
 * The case of each code point of ``chars`` (an array of code points), as a
 * string of U, L and - (no case). An h after a capital S or C is a capital if
 * the word has another capital: Sh and Ch are one letter in latin_1995.
 */
export function caseMask(chars) {
  const mask = [];
  let capitals = 0;
  for (const ch of chars) {
    if (!hasCase(ch)) {
      mask.push(NO_CASE);
    } else if (isUpper(ch)) {
      mask.push(UPPER);
      capitals++;
    } else {
      mask.push(LOWER);
    }
  }
  if (capitals > 1) {
    for (let i = 1; i < chars.length; i++) {
      if (chars[i] === "h" && (chars[i - 1] === "S" || chars[i - 1] === "C")) mask[i] = UPPER;
    }
  }
  return mask.join("");
}

/** Where the letter units of a word start, as code point indices. */
export function unitStarts(mask) {
  const starts = [0];
  let previous = NO_CASE;
  let capitals = 0;
  for (let i = 0; i < mask.length; i++) {
    const c = mask[i];
    if (c === NO_CASE) continue;
    if (c === UPPER && previous === LOWER) {
      starts.push(i);
    } else if (c === LOWER && capitals >= 2) {
      starts.push(i);
    }
    capitals = c === UPPER ? capitals + 1 : 0;
    previous = c;
  }
  return starts;
}

/** True if the case of ``chars`` is not all lowercase, all caps or an initial capital. */
function irregular(chars) {
  const cased = [];
  for (const ch of chars) if (hasCase(ch)) cased.push(isUpper(ch));
  return cased.slice(1).some(Boolean) && !cased.every(Boolean);
}

/** ``result`` with the case of ``source``, code point by code point. */
function copyCase(chars, result) {
  let out = "";
  let upper = false;
  const news = Array.from(result);
  const n = Math.min(chars.length, news.length);
  for (let i = 0; i < n; i++) {
    if (hasCase(chars[i])) upper = isUpper(chars[i]);
    out += upper ? news[i].toUpperCase() : news[i].toLowerCase();
  }
  return out;
}

/** Restore the casing of ``source`` onto ``result`` (see rules.py, apply_case). */
export function applyCase(source, result) {
  const chars = Array.from(source);
  return applyCaseMasked(chars, result, caseMask(chars));
}

function applyCaseMasked(chars, result, mask) {
  const cased = mask.replaceAll(NO_CASE, "");
  if (!cased || !result) return result;
  // Lengths in code points, as Python's len().
  if (cpLength(result) === chars.length && irregular(chars)) return copyCase(chars, result);
  if (cased.length > 1 && !cased.includes(LOWER)) return result.toUpperCase();
  if (cased[0] === UPPER) {
    // The first code point with case, which need not be the first (0.6.1).
    let i = 0;
    for (const ch of result) {
      if (hasCase(ch)) return result.slice(0, i) + ch.toUpperCase() + result.slice(i + ch.length);
      i += ch.length;
    }
  }
  return result;
}

/** Apply ``transform`` to each word of ``text``, preserving everything else and the quote marks around a word. */
export function mapWords(text, transform) {
  return replaceWords(text, (word) => mapWord(word, transform));
}

/** mapWords() with a transform chosen for each word. */
export function mapWordsBy(text, transformFor) {
  return replaceWords(text, (word) => mapWord(word, transformFor(word)));
}

/** mapWords() as 0.6.0 had it, each run of 0.6.0 a word, for normalize() (see rules.py, _map_runs). */
export function mapRuns(text, transform) {
  return text.replace(RUN_0_6_0_RE, (run) => mapWord(run, transform));
}

/** Apply ``transform`` to one word, as mapWords() does to each. */
export function mapWord(source, transform) {
  const lower = source.toLowerCase();
  if (lower === source) return transform(canonicalizeMarks(lower));
  const chars = Array.from(source);
  const mask = caseMask(chars);
  const starts = unitStarts(mask);
  if (starts.length === 1) {
    return applyCaseMasked(chars, transform(canonicalizeMarks(lower)), mask);
  }
  // Each unit is cased by its own letters: the h of Ter|Sh has no other
  // capital beside it in Sh.
  let out = "";
  for (let k = 0; k < starts.length; k++) {
    const unit = chars.slice(starts[k], k + 1 < starts.length ? starts[k + 1] : chars.length).join("");
    out += applyCase(unit, transform(canonicalizeMarks(unit.toLowerCase())));
  }
  return out;
}

// --- the orthography a word shows ---------------------------------------------

export const CYRILLIC_WORD = "C";
export const LATIN_2026_WORD = "N";
export const LATIN_1995_WORD = "O";
export const O_FORM_WORD = "D";
export const SH_CH_WORD = "W";
export const PLAIN_WORD = "-";

/** Any code point in CYRILLIC_FIRST..CYRILLIC_LAST, as a RegExp class. */
export const CYRILLIC_CLASS =
  `[\\u{${CYRILLIC_FIRST.toString(16)}}-\\u{${CYRILLIC_LAST.toString(16)}}]`;

const CYRILLIC_RE = new RegExp(CYRILLIC_CLASS, "u");
const LATIN_2026_LETTERS_RE = new RegExp("[şçğö\\u0219]", "u"); // and s with comma below
const O_FORMS_RE = /[ōǒ]/u;
const OI = "o" + TURNED_COMMA;
const GI = "g" + TURNED_COMMA;

/** Which orthography one word shows, as one of six classes (see rules.py). */
export function wordClass(word) {
  word = canonicalizeMarks(word.toLowerCase());
  if (CYRILLIC_RE.test(word)) return CYRILLIC_WORD;
  if (LATIN_2026_LETTERS_RE.test(word)) return LATIN_2026_WORD;
  if (word.includes(OI) || word.includes(GI)) return LATIN_1995_WORD;
  if (O_FORMS_RE.test(word)) return O_FORM_WORD;
  if (word.includes("sh") || word.includes("ch")) return SH_CH_WORD;
  return PLAIN_WORD;
}

// --- Cyrillic -> latin_1995 --------------------------------------------------

const CYRILLIC_CONSONANTS = new Set("бвгджзйклмнпрстфхцчшщқғҳ");
const CYRILLIC_IOTATED = new Set("еёюя");

// The month names whose я latin_1995 writes as a, and where the я is.
const CYRILLIC_MONTHS_WITH_A = [["сентябр", 4], ["октябр", 3]];

// мавқе with the third-person possessive (мавқеи -> mavqeyi), and where the и is.
const CYRILLIC_MAVQE_YI = ["мавқеи", 5];

// What may follow a ц that is still read as at the end of a word: nothing,
// or Uzbek suffixes only. Sticky and anchored at the end: Python's
// fullmatch(word, pos), without copying the rest of the word.
const FINAL_TS_SUFFIXES_RE = /(?:лар(?:и|им|инг|имиз|ингиз)?)?(?:нинг|ни|га|да|дан|даги|гача)?$/uy;

/** True if only Uzbek suffixes, or nothing, follow word[at - 1]. */
function finalTs(word, at) {
  FINAL_TS_SUFFIXES_RE.lastIndex = at;
  return FINAL_TS_SUFFIXES_RE.test(word);
}

/**
 * Convert one lowercase Cyrillic word to latin_1995, by the positional rules,
 * as 0.3.1 had them. normalize() reads Cyrillic with it; convert() uses
 * convertCyrillicWord() (see rules.py).
 */
export function cyrillicWordToLatin1995(word) {
  return cyrillicWord(word, false);
}

/** Convert one lowercase Cyrillic word to latin_1995, as convert() does (see rules.py). */
export function convertCyrillicWord(word) {
  return cyrillicWord(word, true);
}

/** What convertCyrillicWord() writes for each character of ``word`` (0.13.0): "" for one that latin_1995 does not write. */
export function cyrillicLettersToLatin1995(word) {
  return cyrillicLetters(word, true);
}

const cyrillicWord = (word, whole) => cyrillicLetters(word, whole).join("");

/**
 * The functions above: ``whole`` adds the rules for whole words.
 *
 * Iterates UTF-16 units. That gives Python's result: every rule compares a
 * character with Cyrillic letters, which are all in the BMP, so half of a
 * surrogate pair matches none of them, just as the whole astral character does
 * not, and both halves are copied through. A month name is in the BMP, so its
 * я is at the same index as in Python.
 */
function cyrillicLetters(word, whole) {
  let a = -1;
  let yi = -1;
  if (whole) {
    for (const [stem, at] of CYRILLIC_MONTHS_WITH_A) if (word.startsWith(stem)) a = at;
    if (word.startsWith(CYRILLIC_MAVQE_YI[0])) yi = CYRILLIC_MAVQE_YI[1];
  }
  const out = [];
  const n = word.length;
  for (let i = 0; i < n; i++) {
    const ch = word[i];
    const prev = i ? word[i - 1] : "";
    const nxt = i + 1 < n ? word[i + 1] : "";
    if (i === a) {
      // The я of сентябр, октябр: sentabr, oktabr.
      out.push("a");
    } else if (i === yi) {
      // The possessive of мавқе: mavqeyi.
      out.push("yi");
    } else if (ch === "е") {
      const initialOrAfterVowel = i === 0 || CYRILLIC_VOWELS.has(prev) || prev === "ъ" || prev === "ь";
      out.push(initialOrAfterVowel ? "ye" : "e");
    } else if (whole && ch === "ц" && nxt === "ц") {
      // A double ц is written as one (0.15.0): пицца -> pitsa. The t of its ts
      // is the first ц, the s the last.
      out.push(i > 0 && CYRILLIC_VOWELS.has(prev) && !finalTs(word, i + 2) ? "t" : "");
    } else if (ch === "ц") {
      // At the end of the word, before Uzbek suffixes only: s (марганец ->
      // marganes). Otherwise ts only after a vowel; word-initially and after
      // a consonant, s.
      if (whole && finalTs(word, i + 1)) out.push("s");
      else out.push(i > 0 && CYRILLIC_VOWELS.has(prev) ? "ts" : "s");
    } else if (ch === "с" && nxt === "ҳ") {
      out.push("s" + TUTUQ);
    } else if (ch === "ъ" && (prev === "ў" || (CYRILLIC_CONSONANTS.has(prev) && CYRILLIC_IOTATED.has(nxt)))) {
      // No mark here in 1995: объект -> obyekt, мўъжиза -> moʻjiza.
      out.push("");
    } else if (ch === "ь" && nxt === "о") {
      out.push("y");
    } else {
      out.push(CYRILLIC_TO_LATIN_1995.get(ch) ?? ch);
    }
  }
  return out;
}

// --- latin_1995 -> Cyrillic --------------------------------------------------

const TS_SUFFIXES = [
  "sa", "sak", "sam", "sang", "sangiz", "salar",
  "sin", "sinlar",
  "siz", "sizlik",
  "sevar",
];

const TS_FOLLOWERS = [
  "lik", "ligi", "lar", "roq",
  "ga", "ka", "da", "dan", "ni", "ning",
  "man", "san", "miz", "siz", "dir",
  "mi", "chi",
  "gina", "kina", "yu", "u", "ku", "yoq", "mikan",
];

// The suffixes of a noun, and then a person or a particle, each in its place
// (see rules.py, _TS_NOUN).
const TS_NOUN =
  "(?:roq(?:qa)?)?(?:lik(?:ka(?:cha)?)?|lig(?=i))?(?:gina|kina)?(?:lar)?(?:i|im|ing|imiz|ingiz)?" +
  "(?:niki)?(?:ning|ni|ga|da|dan|dagi|gacha|cha|chalik|dek|day)?";
const TS_PERSON = "(?:man|san|miz|siz(?:lar)?|dir(?:lar)?|mi|chi|gina|kina)?";

// After siz, simon, soz and sifat: those, and the suffixes of a verb made
// with lan or lash (see rules.py, _TS_ADJECTIVE; 0.4.1, 0.16.0).
const TS_ADJECTIVE =
  "(?:siz|simon|soz|sifat(?:li)?)" +
  "(?:(?:lan|lash)(?:tir)?(?:il)?(?:ma)?" +
  "(?:ish|uv(?:chi)?|gan|gach|ib|adi(?:gan)?|a(?:man|san|miz|siz)|di(?:m|ng|k|ngiz)?" +
  "|moq|mas(?:dan)?|may|sa|sin|ar|ayotgan|yapti)?)?" + TS_NOUN + TS_PERSON;

// The verbs in -sira- and their nouns in -sirov (see rules.py, _TS_VERB;
// 0.16.0).
const TS_VERB =
  "sira(?:t(?:tir)?|sh(?:tir)?|n(?:tir)?|l(?:tir)?)?(?:il|ish)?(?:ma)?(?:a?y(?:ver|ol)(?:ma)?)?" +
  "(?:moq(?:da|chi|qa)?|mogʻ(?=i)|i?b|a?y(?:otgan|otib|otir|ap|lik|in|ajak|digan)?|a(?:digan|jak)?" +
  "|gan|gach|gin|gun|gudek|gulik|gali|gay|gʻ?usi|sa|sin|i?sh|a?r|mas|i?ng(?:iz)?|uv(?:chi(?:si)?)?)?" + TS_NOUN +
  "(?:y?di|ti|a?kan)?(?:m|ng|k|ngiz|man|san|miz|siz|dir)?(?:lar)?(?:mi|chi|gina|ki|mikan|midi|yoq|oq)?" +
  "|sirov(?:chi(?:si)?)?" + TS_NOUN + TS_PERSON;

// The conditional and the imperative with their persons and past, and the person
// -san of a noun, then particles (see rules.py, _TS_FORMS; 0.16.0, 0.17.0).
const TS_PARTICLES = "da|ki|kim|mi|chi|ku|yu|u|mikan|mikin|gina|oq|yoq";
const TS_FORMS =
  "(?:sa(?:ydi(?:m|k|ng|ngiz|nglar|ngizlar|lar|kan)?|(?:m|k|ng|ngiz|nglar|ngizlar|lar|laringiz)(?:di)?)?|san(?:lar)?)" +
  "(?:y?am|" + TS_PARTICLES + ")*" +
  "|sin(?:lar)?(?:di|ikin)?(?:am|" + TS_PARTICLES + ")*";

// The second word of a compound: tijoratsaroy, oziqovqatsanoat (0.17.0).
const TS_COMPOUND = "(?:saroy|(?:sut)?sanoat)" + TS_NOUN + TS_PERSON;

// Names of substances in -tsin that read as a verb and its -sin (0.17.0).
const TS_BEFORE_IN = ["indometa", "amina", "karbeto", "melano", "pentazo", "tetrade"];

// fullmatch: anchored at both ends.
const TS_SUFFIX_RE = new RegExp(
  "^(?:(?:" + TS_SUFFIXES.join("|") + ")(?:" + TS_FOLLOWERS.join("|") + ")*|" +
  TS_FORMS + "|" + TS_ADJECTIVE + "|" + TS_VERB + "|" + TS_COMPOUND + ")$",
  "u",
);

const VOWELS_AND_Y = new Set([...LATIN_VOWELS, "y"]);
const VOWELS_BEFORE_E = new Set("aeiou");

/** True if the ts at word[i] is т + с rather than the letter ц (see rules.py). */
function tsSplits(word, i) {
  const rest = word.slice(i + 1);
  if (rest.startsWith("sh") || rest.startsWith("s" + TUTUQ + "h")) return true;
  if (i === 0) return false;
  if (word.slice(i + 2, i + 3) === "i" && VOWELS_AND_Y.has(word.slice(i + 3, i + 4))) return false;
  const stem = word.slice(0, i);
  if (
    word.startsWith("in", i + 2) &&
    (stem.endsWith("mi") || stem.endsWith("rubi") || stem === "gli" || stem === "oksito" || stem === "rifampi")
  ) {
    return false;
  }
  if (word.startsWith("in", i + 2) && (stem.endsWith("floksa") || stem.endsWith("ley") || stem === "amika")) {
    return false;
  }
  if (stem === "ak") return false;
  if (TS_LOANWORD_STEMS.includes(word.slice(0, i + 2))) return false;
  if (stem === "pa" && word.startsWith("an", i + 2)) return false;
  if (word.startsWith("ina", i + 2) && (stem.endsWith("medi") || stem.endsWith("vak"))) return false;
  if (word.startsWith("in", i + 2) && TS_BEFORE_IN.some((end) => stem.endsWith(end))) return false;
  return TS_SUFFIX_RE.test(rest);
}

// The table as one sticky alternation, in its order: at each position the
// first source that matches wins, as in Python's loop over the table.
const LATIN_1995_TABLE_RE = new RegExp(
  LATIN_1995_TO_CYRILLIC.map(([source]) => escapeRegExp(source)).join("|"),
  "uy",
);
const LATIN_1995_TABLE = new Map(LATIN_1995_TO_CYRILLIC);

// The month names whose a Cyrillic writes as я, and where the a is.
const LATIN_MONTHS_WITH_YA = [["sentabr", 4], ["oktabr", 3]];

// mavqe with the third-person possessive, -yi (mavqeyi -> мавқеи), and where the yi is.
const LATIN_MAVQE_YI = ["mavqeyi", 5];

// Uzbek suffixes as they follow a stem in latin_1995 (see rules.py,
// STEM_SUFFIXES; chilik is chi and lik). Sticky and anchored at the end:
// Python's fullmatch(word, pos).
const STEM_DERIVED = "(?:lik|ligi|li|siz|chi|dor|lash(?:tir(?:il)?)?(?:ish|uv|gan)?)*";
const stemNoun = (own) =>
  "(?:lar)?" +
  `(?:${own})?` + // a possessive
  "(?:ning|ni|ga|da|dan|gacha|dagi|niki|dek|day)?" +
  "(?:mi|dir|gina)?";
const STEM_OWN = "i|si|im|ing|imiz|ingiz|miz|ngiz";
const STEM_SUFFIXES_RE = new RegExp(STEM_DERIVED + stemNoun(STEM_OWN) + "$", "uy");

// A verb made of the stem with -la-, and its forms: dietalab, plazmalanish (0.17.1).
const STEM_VERB =
  "la(?:(?:n|sh|t)(?:tir)?(?:il)?)?(?:ma)?" +
  "(?:i?b|i?sh|u?v(?:chi)?|gan|gach|guncha|gin|moq(?:da|chi)?|mas(?:dan)?" +
  "|a?y(?:di(?:gan)?|otgan|otir|apti|ap|man|san|miz|siz)?|a(?:di(?:gan)?|man|san|miz|siz)|a?r" +
  "|di(?:m|ng|k|ngiz)?|sa(?:m|ng|k|ngiz)?|sin|ng(?:iz)?)?";

// STEM_SUFFIXES, the forms of that verb, -m and -ng after a vowel, and one particle (see
// rules.py, STEM_ENDINGS; 0.17.1).
const STEM_ENDINGS_RE = new RegExp(
  STEM_DERIVED + "(?:" + STEM_VERB + ")?" + stemNoun(STEM_OWN + "|(?<=[aeiou])(?:m|ng)") + "(?:ku|ki|yu|chi|mikan|mikin)?$",
  "uy",
);

/** True if only suffixes (STEM_SUFFIXES), or nothing, follow word.slice(0, at). */
export function stemSuffixes(word, at) {
  STEM_SUFFIXES_RE.lastIndex = at;
  return STEM_SUFFIXES_RE.test(word);
}

/** True if only what may close a word after a stem (STEM_ENDINGS), or nothing, follows word.slice(0, at). */
export function stemEndings(word, at) {
  STEM_ENDINGS_RE.lastIndex = at;
  return STEM_ENDINGS_RE.test(word);
}

// After a stem in the table: the stem takes suffixes only.
const SUFFIXES_ONLY = "+";

/**
 * Convert one lowercase latin_1995 word to Cyrillic (sentabr, oktabr with any
 * suffix: сентябр, октябр; mavqeyi with any suffix: мавқеи; see rules.py).
 *
 * Iterates UTF-16 units; as in cyrillicWordToLatin1995(), every comparison is
 * with ASCII letters or the two marks, so the result is Python's.
 */
export function latin1995WordToCyrillic(word) {
  return latin1995Letters(word).join("");
}

/**
 * Convert one lowercase latin_1995 word to Cyrillic with ``lexicon``, a
 * Lexicon: the longest stem of the table that the word begins with, and that
 * ends where a letter ends, as the table has it (alone, or before a suffix);
 * the rest of the word as latin1995WordToCyrillic() writes it in the whole
 * word (see rules.py, lexicon_word_to_cyrillic).
 */
export function lexiconWordToCyrillic(word, lexicon) {
  const [head, letters] = lexiconParts(word, lexicon);
  return head + letters.join("");
}

/**
 * How lexiconWordToCyrillic() writes ``word``, a lowercase latin_1995 word,
 * with ``lexicon`` (or null, as latin1995WordToCyrillic() does): [head,
 * letters, starts, used]. ``head`` is what the table writes (the stem, or a
 * compound's prefix and stem) or ""; ``letters`` the Cyrillic of each letter
 * the rules write after it; ``starts`` where each of those letters begins in
 * ``word`` (UTF-16 units); ``used`` whether the table was used (0.9.0, for
 * convertDetailed; see rules.py, _lexicon_parts). The root of a family
 * (0.17.0) is one item of ``letters``, with one start.
 */
export function lexiconParts(word, lexicon) {
  const all = [];
  const out = latin1995Letters(word, all);
  if (lexicon === null) return ["", out, all, false];
  const [head, letters, starts, used] = stemParts(word, out, all, lexicon);
  let index = null;
  let done = 0;
  const items = [];
  const begins = [];
  for (const [begin, end, cyrillic] of lexicon.findFamilies(word, starts.length ? starts[0] : word.length)) {
    if (index === null) {
      index = new Map(starts.map((start, k) => [start, k]));
      index.set(word.length, starts.length);
    }
    const first = index.get(begin);
    const next = index.get(end);
    if (first === undefined || next === undefined) continue;
    for (; done < first; done++) {
      items.push(letters[done]);
      begins.push(starts[done]);
    }
    items.push(cyrillic);
    begins.push(begin);
    done = next;
  }
  if (done === 0) return [head, letters, starts, used];
  for (; done < letters.length; done++) {
    items.push(letters[done]);
    begins.push(starts[done]);
  }
  return [head, items, begins, true];
}

/** lexiconParts() without the families: ``out`` and ``starts`` are the rules' for ``word`` (see rules.py, _stem_parts). */
function stemParts(word, out, starts, lexicon) {
  const found = lexicon.find(word, starts);
  if (lexicon.prefixes.length) {
    const compound = compoundParts(word, starts, found, lexicon);
    if (compound !== null) return compound;
  }
  if (found === null) return ["", out, starts, false];
  const [letters, stem] = found;
  return [stem, out.slice(letters), starts.slice(letters), true];
}

// The letters that the rest of a compound must have after its prefix (0.5.0).
const COMPOUND_REST_LETTERS = 4;

// The two marks, which the letters of a compound's rest do not count.
const MARKS_NOT_LETTERS = new Set([TURNED_COMMA, TUTUQ]);

/**
 * ``word`` as a prefix of ``lexicon`` and a rest that begins with one of its
 * stems, in Cyrillic, or null (0.5.0; see rules.py, _compound_to_cyrillic):
 * the longest prefix that the word begins with, ending where a letter ends,
 * when no longer stem of the table begins the word and the rest, of four
 * letters or more, begins with a stem of the table. The prefix is the
 * table's (alone) if it is a stem of the table, the rules' otherwise. As
 * stemParts() gives it: [head, letters, starts, true], the prefix and the
 * stem, then the rest's letters by the rules and where each begins in
 * ``word`` (see rules.py, _compound_parts).
 */
function compoundParts(word, starts, found, lexicon) {
  const longest = found === null ? 0 : found[0] < starts.length ? starts[found[0]] : word.length;
  for (const prefix of lexicon.prefixesOf(word)) {
    const end = prefix.length;
    if (longest > end) return null;
    if (end >= word.length || !starts.includes(end)) continue;
    const rest = word.slice(end);
    let letters = 0;
    for (const ch of rest) if (!MARKS_NOT_LETTERS.has(ch)) letters += 1;
    if (letters < COMPOUND_REST_LETTERS) continue;
    const restStarts = [];
    const restOut = latin1995Letters(rest, restStarts);
    const restFound = lexicon.find(rest, restStarts);
    if (restFound === null) continue;
    const entry = lexicon.get(prefix);
    const head = entry !== null ? entry[0] : latin1995WordToCyrillic(prefix);
    return [
      head + restFound[1],
      restOut.slice(restFound[0]),
      restStarts.slice(restFound[0]).map((start) => end + start),
      true,
    ];
  }
  return null;
}

/**
 * The Cyrillic of each letter of ``word``, a lowercase latin_1995 word, in
 * order; ``starts``, an array or null, gets the index in ``word`` where each
 * letter begins. Iterates UTF-16 units; as in cyrillicWordToLatin1995(),
 * every comparison is with ASCII letters or the two marks, so the result is
 * Python's.
 */
function latin1995Letters(word, starts = null) {
  const out = [];
  let i = 0;
  const n = word.length;
  let ya = -1;
  for (const [stem, at] of LATIN_MONTHS_WITH_YA) if (word.startsWith(stem)) ya = at;
  const yi = word.startsWith(LATIN_MAVQE_YI[0]) ? LATIN_MAVQE_YI[1] : -1;
  while (i < n) {
    // Each pass adds one item to out: the letter that begins at i.
    if (starts !== null) starts.push(i);
    if (i === ya) {
      // The a of sentabr, oktabr: сентябр, октябр.
      out.push("я");
      i += 1;
      continue;
    }
    if (i === yi) {
      // The possessive of mavqe: мавқеи.
      out.push("и");
      i += 2;
      continue;
    }
    if (word.startsWith("ye", i)) {
      out.push("е");
      i += 2;
      continue;
    }
    if (word[i] === "e") {
      const afterAVowel = i > 0 && VOWELS_BEFORE_E.has(word[i - 1]) && !word.startsWith("v", i + 1);
      out.push(i === 0 || afterAVowel ? "э" : "е");
      i += 1;
      continue;
    }
    if (word.startsWith("ts", i) && tsSplits(word, i)) {
      out.push("т");
      i += 1;
      continue;
    }
    LATIN_1995_TABLE_RE.lastIndex = i;
    const m = LATIN_1995_TABLE_RE.exec(word);
    if (m !== null) {
      out.push(LATIN_1995_TABLE.get(m[0]));
      i += m[0].length;
    } else {
      // Not Uzbek-Latin (a digit, a borrowed w/c, a stray glyph) -- keep it.
      out.push(word[i]);
      i += 1;
    }
  }
  return out;
}

// The words of a name and what separates them: one space or one hyphen (0.8.0).
const NAME_PARTS_RE = /([ -])/u;
const NAME_WORD_RE = new RegExp(`^${LETTER}+$`, "u");

/** [words, separators] of a name (see lexicon.py, _name_parts). */
function nameParts(name, what) {
  const parts = name.split(NAME_PARTS_RE);
  const words = parts.filter((_, i) => i % 2 === 0);
  const separators = parts.filter((_, i) => i % 2 === 1);
  if (!words.every((word) => NAME_WORD_RE.test(word))) {
    throw new RangeError(
      `a name's ${what} must be words of letters joined by one space or hyphen, not ${repr(name)}`,
    );
  }
  return [words, separators];
}

/**
 * The names argument of Lexicon as frozen arrays, the forms of nameForms() by
 * their first UTF-16 unit, the names of more words first: as the names are
 * written, and as latin_2026 writes them (0.9.0); and the last words of
 * nameBeforeSuffix() by the Cyrillic of a form (0.15.0; see lexicon.py,
 * _read_names).
 */
function readNames(names) {
  if (typeof names === "string" || names === null || typeof names?.[Symbol.iterator] !== "function") {
    throw new TypeError("names takes a sequence of [latin, cyrillic] pairs, not one string");
  }
  const given = [];
  const forms = new Map();
  const forms2026 = new Map();
  const beforeSuffix = new Map();
  for (const name of names) {
    if (!Array.isArray(name) || ![2, 3].includes(name.length) || !name.every((s) => typeof s === "string")) {
      throw new TypeError(`a name must be a pair of strings, [latin, cyrillic], or three, not ${repr(name)}`);
    }
    const [latin, cyrillic, before] = name;
    const [words, separators] = nameParts(latin, "Latin");
    const [cyrillicWords, cyrillicSeparators] = nameParts(cyrillic, "Cyrillic");
    if (cyrillicSeparators.length !== separators.length || cyrillicSeparators.some((s, i) => s !== separators[i])) {
      throw new RangeError(`${repr(cyrillic)} must have the words and separators of ${repr(latin)}`);
    }
    if (before !== undefined && before + "ь" !== cyrillic) {
      throw new RangeError(`before a suffix ${repr(cyrillic)} may only lose the ь that ends it, not be ${repr(before)}`);
    }
    given.push(Object.freeze([...name]));
    // The words as latin_2026 writes them, Polsha -> Polşa (0.9.0).
    const words2026 = words.map((word) => mapWord(word, latin1995WordTo2026));
    const cases = [[(w) => w, false], [(w) => w.toUpperCase(), true]];
    if (isLowerText(latin)) cases.splice(1, 0, [(w) => w[0].toUpperCase() + w.slice(1), false]);
    for (const [inCase, capitals] of cases) {
      const inCyrillic = cyrillicWords.map(inCase);
      if (before !== undefined) beforeSuffix.set(inCyrillic.join(" "), inCyrillic.at(-1).slice(0, -1));
      for (const [spelled, byFirst] of [
        [words, forms],
        [words2026, forms2026],
      ]) {
        const form = [spelled.map(inCase), separators, inCyrillic, capitals];
        const first = form[0][0][0];
        if (!byFirst.has(first)) byFirst.set(first, []);
        byFirst.get(first).push(Object.freeze(form));
      }
    }
  }
  for (const byFirst of [forms, forms2026]) {
    for (const group of byFirst.values()) group.sort((a, b) => b[0].length - a[0].length);
  }
  return [Object.freeze(given), forms, forms2026, beforeSuffix];
}

// In the pattern of a family (0.17.0): only suffixes, or nothing, up to the end of the word.
const ONLY_SUFFIXES = "~";

/**
 * The families argument of Lexicon as a frozen array, and two regular
 * expressions: any of the roots, and the families with a group for each. null
 * for both if there are none (0.17.0; see lexicon.py, _read_families).
 */
function readFamilies(families) {
  if (typeof families === "string" || families === null || typeof families?.[Symbol.iterator] !== "function") {
    throw new TypeError("families takes a sequence of [before, root, after, cyrillic], not one string");
  }
  const given = [];
  for (const family of families) {
    if (!Array.isArray(family) || family.length !== 4 || !family.every((s) => typeof s === "string") || !family[1] || !family[3]) {
      throw new TypeError(`a family must be four strings, [before, root, after, cyrillic], not ${repr(family)}`);
    }
    const [before, root, after] = family;
    // An alternative that matches the empty string: exec() then has one item for each group, and the match.
    if (new RegExp(`${before}${root}${after}|`, "u").exec("").length > 1) {
      throw new RangeError(`a family may have no capturing group: ${repr(family)}`);
    }
    if (new RegExp(`^(?:${root})`, "u").test("")) throw new RangeError(`a family's root may not be empty: ${repr(family)}`);
    given.push(Object.freeze([...family]));
  }
  Object.freeze(given);
  if (!given.length) return [given, null, null];
  const suffixes = `(?:${STEM_ENDINGS_RE.source})`; // it ends in $
  const patterns = given.map(([before, root, after]) => `(${before}${root}${after.split(ONLY_SUFFIXES).join(suffixes)})`);
  return [given, new RegExp(given.map(([, root]) => root).join("|"), "gu"), new RegExp(patterns.join("|"), "uy")];
}

/**
 * A table of latin_1995 stems and their Cyrillic: the exceptions table for
 * Latin -> Cyrillic (see src/akademtranslit/lexicon.py). ``entries`` has one
 * stem a line: the stem, its Cyrillic alone and, if it differs, its Cyrillic
 * before a suffix, separated by one space; a + after the stem marks one that
 * takes suffixes only. ``source`` names the data it was made from.
 * ``prefixes`` (0.5.0), an array of lowercase latin_1995 strings, are the
 * first parts of compound words, after which a stem of the table is found
 * too (fotoobyektiv -> фото + объектив; see lexiconWordToCyrillic()); none
 * by default. ``names`` (0.8.0), [latin, cyrillic] pairs, are proper names
 * found whole, as written or in capitals, before the stems (Botsvana ->
 * Ботсвана); none by default. A name in lowercase is found in any case, and a
 * third string is its Cyrillic before a suffix (Marsel -> Марсель, Marselga ->
 * Марселга; 0.15.0). ``families`` (0.17.0), [before, root, after, cyrillic]
 * each, are roots of terms that findFamilies() finds inside a word too: the
 * first three are the source of a regular expression with no capturing group,
 * the root and, in lookarounds or "", what must stand around it; ~ in
 * ``after`` is only suffixes, or nothing, up to the end of the word. None by
 * default. The one made from lex.uz is ``lexicon`` in ./lexicon.js, with 49
 * prefixes, 25 official names (4 in 0.8.0), KNOWN_NAMES (0.15.0) and the
 * families of terms (0.17.0), which index.js does not import.
 */
export class Lexicon {
  #stems;
  #suffixesOnly;
  #shortest;
  #longest;
  #prefixes;
  #byStart;
  #names;
  #nameForms;
  #nameForms2026;
  #nameBefore;
  #families;
  #rootsRe;
  #familiesRe;

  constructor(entries, source = "", prefixes = [], names = [], families = []) {
    if (typeof entries !== "string") throw new TypeError("Lexicon entries must be a string");
    if (typeof prefixes === "string" || prefixes === null || typeof prefixes[Symbol.iterator] !== "function") {
      throw new TypeError("Lexicon prefixes must be an array of strings");
    }
    const given = [...prefixes];
    for (const prefix of given) {
      if (typeof prefix !== "string" || !prefix) throw new TypeError("a Lexicon prefix must be a non-empty string");
    }
    const stems = new Map();
    const suffixesOnly = new Set();
    for (const line of entries.split("\n")) {
      if (!line) continue;
      let [stem, alone, before] = line.split(" ");
      if (stem.endsWith(SUFFIXES_ONLY)) {
        stem = stem.slice(0, -1);
        suffixesOnly.add(stem);
      }
      stems.set(stem, [alone, before ?? alone]);
    }
    const lengths = [...stems.keys()].map((stem) => stem.length);
    this.#stems = stems;
    this.#suffixesOnly = suffixesOnly;
    this.#shortest = lengths.length ? Math.min(...lengths) : 0;
    this.#longest = lengths.length ? Math.max(...lengths) : 0;
    this.source = String(source);
    this.#prefixes = Object.freeze(given);
    // By their first character, the longest first in each group, then by
    // code point, as Python sorts them (lexicon.py, _by_start).
    const byStart = new Map();
    for (const prefix of [...new Set(given)].sort((a, b) => b.length - a.length || comparePython(a, b))) {
      if (!byStart.has(prefix[0])) byStart.set(prefix[0], []);
      byStart.get(prefix[0]).push(prefix);
    }
    this.#byStart = byStart;
    [this.#names, this.#nameForms, this.#nameForms2026, this.#nameBefore] = readNames(names);
    [this.#families, this.#rootsRe, this.#familiesRe] = readFamilies(families);
    Object.freeze(this);
  }

  /** The families of terms, as given: frozen [before, root, after, cyrillic] (0.17.0). */
  get families() {
    return this.#families;
  }

  /**
   * The families of the table in ``word``, a lowercase latin_1995 word, from
   * the index ``at`` on (0.17.0): [begin, end, cyrillic] for each root found,
   * from left to right, none over another (see lexicon.py, find_families).
   */
  findFamilies(word, at = 0) {
    const out = [];
    if (this.#rootsRe === null) return out;
    // Few words have a root at all, so that is asked first, and what stands
    // around it only where there is one.
    this.#rootsRe.lastIndex = at;
    for (let root; (root = this.#rootsRe.exec(word)) !== null; ) {
      this.#familiesRe.lastIndex = root.index;
      const m = this.#familiesRe.exec(word);
      if (m === null) {
        this.#rootsRe.lastIndex = root.index + 1;
        continue;
      }
      const end = root.index + m[0].length;
      out.push([root.index, end, this.#families[m.indexOf(m[0], 1) - 1][3]]);
      this.#rootsRe.lastIndex = end;
    }
    return out;
  }

  /** The number of stems. */
  get size() {
    return this.#stems.size;
  }

  /** The proper names, as given: frozen [latin, cyrillic] pairs (0.8.0), or three strings (0.15.0). */
  get names() {
    return this.#names;
  }

  /**
   * The forms of the names that begin with ``first`` (one UTF-16 unit), the
   * names of more words first: [words, separators, cyrillic, capitals], for
   * each name as it is written and in capitals (see lexicon.py, name_forms; 0.8.0).
   * ``script`` (0.9.0) is "latin_1995", the default, or "latin_2026" for the
   * names as latin_2026 writes them (Polşa, ŞVEYSARIYA).
   */
  nameForms(first, script = LATIN_1995) {
    if (script === LATIN_2026) return this.#nameForms2026.get(first) ?? [];
    if (script === LATIN_1995) return this.#nameForms.get(first) ?? [];
    throw new RangeError(`script must be 'latin_1995' or 'latin_2026', not ${repr(script)}`);
  }

  /** The last word of ``cyrillic``, the Cyrillic of one of nameForms(), before a suffix (0.15.0). */
  nameBeforeSuffix(cyrillic) {
    return this.#nameBefore.get(cyrillic.join(" ")) ?? cyrillic.at(-1);
  }

  /** The first parts of compound words, as given (0.5.0); frozen. */
  get prefixes() {
    return this.#prefixes;
  }

  /** The prefixes that ``word`` begins with, the longest first (0.5.0). */
  prefixesOf(word) {
    return (this.#byStart.get(word[0]) ?? []).filter((prefix) => word.startsWith(prefix));
  }

  /** [alone, beforeSuffix], the Cyrillic of ``stem``, or null. */
  get(stem) {
    const entry = this.#stems.get(stem);
    return entry === undefined ? null : [...entry];
  }

  /** Every entry as [stem, alone, beforeSuffix, suffixesOnly], in the order of the stems (code points). */
  items() {
    return [...this.#stems.keys()]
      .sort(comparePython)
      .map((stem) => [stem, ...this.#stems.get(stem), this.#suffixesOnly.has(stem)]);
  }

  /**
   * The longest stem of the table that ``word`` begins with and that ends
   * where a letter of ``word`` ends, as [letters, cyrillic], or null; a stem
   * that takes suffixes only counts when only suffixes, or nothing, follow it.
   * ``starts`` holds the index where each letter begins (see lexicon.py, find).
   */
  find(word, starts) {
    const length = word.length;
    for (let letters = starts.length; letters > 0; letters--) {
      const end = letters < starts.length ? starts[letters] : length;
      if (end < this.#shortest) break;
      if (end > this.#longest) continue;
      const stem = word.slice(0, end);
      const entry = this.#stems.get(stem);
      if (entry === undefined) continue;
      if (end !== length && this.#suffixesOnly.has(stem) && !stemEndings(word, end)) continue;
      return [letters, end === length ? entry[0] : entry[1]];
    }
    return null;
  }
}

/**
 * The Lexicon that the option ``lexicon`` of convert(), toCyrillic() and
 * validate() names, or null: undefined (the default), null and false are
 * none. Python's lexicon=True is the table of ./lexicon.js, which the caller
 * imports and passes: index.js does not load it.
 */
export function resolveLexicon(lexicon, where) {
  if (lexicon === undefined || lexicon === null || lexicon === false) return null;
  if (lexicon instanceof Lexicon) return lexicon;
  if (lexicon === true) {
    throw new TypeError(`${where}(): lexicon must be the table itself: import { lexicon } from "akademtranslit/lexicon"`);
  }
  throw new TypeError(`${where}(): lexicon must be a Lexicon, not ${typeName(lexicon)}`);
}

/** Python's order of two strings: by code point, not by UTF-16 unit. */
function comparePython(a, b) {
  const x = Array.from(a);
  const y = Array.from(b);
  for (let i = 0; i < Math.min(x.length, y.length); i++) {
    const d = x[i].codePointAt(0) - y[i].codePointAt(0);
    if (d) return d;
  }
  return x.length - y.length;
}

// --- latin_1995 <-> latin_2026 -----------------------------------------------

/** Convert one lowercase latin_1995 word to latin_2026. */
export function latin1995WordTo2026(word) {
  for (const [source, target] of LATIN_1995_TO_2026_STEPS) word = word.replaceAll(source, target);
  return word;
}

/** Write the other input forms of ö and ş in one lowercase word as those letters. */
export function latin2026CanonicalWord(word) {
  for (const [source, target] of LATIN_2026_INPUT_ALIASES) word = word.replaceAll(source, target);
  return word;
}

/** Convert one lowercase latin_2026 word to latin_1995. */
export function latin2026WordTo1995(word) {
  word = latin2026CanonicalWord(word);
  for (const [source, target] of LATIN_2026_TO_1995_STEPS) word = word.replaceAll(source, target);
  return word;
}

// --- whole words -----------------------------------------------------------------
//
// Rules that need the word as it was written, before mapWord() lowercases it
// and splits it into letter units. convert() applies them.

/** A Roman numeral, 1 to 3999, in capitals (fullmatch: anchored at both ends). */
export const ROMAN_NUMERAL_RE = /^M{0,3}(?:CM|CD|D?C{0,3})(?:XC|XL|L?X{0,3})(?:IX|IV|V?I{0,3})$/u;

// The letters that can be a numeral on their own; L, C, D and M alone are
// letters wherever they stand (see rules.py, _ROMAN_ONE_LETTER).
const ROMAN_ONE_LETTER = new Set("IVX");

// The words that make one letter before them a numeral, in latin_1995 and,
// written by the table, in latin_2026 (see rules.py, _ROMAN_COUNTED).
const ROMAN_COUNTED_1995 = [
  "asr", "ming", "bob", "qism", "jild", "tom", "sinf", "kurs", "boʻlim", "guruh", "chorak",
  "bosqich", "daraja", "toifa", "qurultoy", "syezd", "sessiya", "chaqiriq", "jahon",
  "kvartal", "semestr", "smena", "kitob", "kategoriya", "oʻrin", "yarim", "yarmi", "xalqaro",
  "respublika", "konferensiya", "kongress", "anjuman", "simpozium",
  "tip", "trimestr", "davr", "faza", "juft", // 0.4.1
];
export const ROMAN_COUNTED = [...new Set([...ROMAN_COUNTED_1995, ...ROMAN_COUNTED_1995.map(latin1995WordTo2026)])];

// The words that make one letter before them a letter whatever else would
// make it a numeral, in latin_1995 and latin_2026 (see rules.py,
// _ROMAN_LETTER_WORDS).
const ROMAN_LETTER_WORDS_1995 = ["harf", "tovush"];
const ROMAN_LETTER_WORDS = [
  ...new Set([...ROMAN_LETTER_WORDS_1995, ...ROMAN_LETTER_WORDS_1995.map(latin1995WordTo2026)]),
];

/**
 * True if ``following``, the word after one letter, begins in any case with
 * harf or tovush (tovuş): the letter is a letter (see rules.py, _names_a_letter).
 */
export function namesALetter(following) {
  const word = latin2026CanonicalWord(canonicalizeMarks(following.toLowerCase()));
  return ROMAN_LETTER_WORDS.some((start) => word.startsWith(start));
}

/**
 * True if ``word``, followed by the character ``after``, can be a member of a
 * series of numerals: two letters or more, or one I, V or X with no "." after
 * it (see rules.py, _roman_series_member).
 */
export function romanSeriesMember(word, after = "") {
  if (!word || !ROMAN_NUMERAL_RE.test(word)) return false;
  return word.length > 1 || (ROMAN_ONE_LETTER.has(word) && after !== ".");
}

/**
 * True if ``word``, followed by the character ``after`` (or ""), is a Roman
 * numeral on its own, which conversion from Latin to Cyrillic keeps (see
 * rules.py). ``previous`` and ``following`` are the words beside it, or "".
 * Two letters or more are a numeral anywhere. One L, C, D or M is a letter.
 * One I, V or X is a letter before a word in ROMAN_LETTER_WORDS; a numeral
 * before a word in ROMAN_COUNTED, or after a word of two letters or more that
 * begins with a capital and not before ".". convert() also reads a series.
 */
export function isRomanNumeral(word, after = "", previous = "", following = "") {
  if (!word || !ROMAN_NUMERAL_RE.test(word)) return false;
  if (word.length > 1) return true;
  if (!ROMAN_ONE_LETTER.has(word)) return false;
  if (namesALetter(following)) return false;
  following = latin2026CanonicalWord(canonicalizeMarks(following.toLowerCase()));
  if (ROMAN_COUNTED.some((start) => following.startsWith(start))) return true;
  // Code points, as Python counts them; the first one, as str.isupper sees it.
  const chars = Array.from(previous);
  const letters = chars.filter((ch) => !MARKS.has(ch)).length;
  return after !== "." && chars.length > 0 && isUpper(chars[0]) && letters >= 2;
}

// A letter that Uzbek Latin does not have among a-z: w, and c that is not the c of ch.
export const FOREIGN_LETTER_RE = /[wW]|[cC](?![hH])/u;
const ASCII_ONLY_RE = /^[\u0000-\u007f]*$/u;

const bothCases = (letters) => [...letters].flatMap((letter) => [letter, letter.toUpperCase()]);

/**
 * The Latin letters of Uzbek (0.5.0), in both cases: a-z, the letters of the
 * 2026 alphabet (ğ ö ş ç) and their other input forms (LATIN_2026_INPUT_ALIASES).
 * As rules.py's UZBEK_LATIN_LETTERS.
 */
export const UZBEK_LATIN_LETTERS = Object.freeze(
  new Set([
    ...bothCases("abcdefghijklmnopqrstuvwxyz"),
    ...bothCases(LATIN_2026_ALPHABET),
    ...bothCases(LATIN_2026_INPUT_ALIASES.map(([alias]) => alias)),
  ]),
);

/**
 * True if ``word`` has a Latin letter that neither Latin orthography of Uzbek
 * has (0.5.0): a w, a c that is not before h, in either case, or any other
 * Latin letter (isLatinLetter: its Unicode name begins with LATIN) that is not
 * in UZBEK_LATIN_LETTERS (á ó ú ń ı é ü ß ñ...). Such a word, read as Latin,
 * comes out of convert() as it is. See rules.py, foreign_word.
 */
export function foreignWord(word) {
  if (FOREIGN_LETTER_RE.test(word)) return true;
  if (ASCII_ONLY_RE.test(word)) return false;
  for (const ch of word) if (!UZBEK_LATIN_LETTERS.has(ch) && isLatinLetter(ch)) return true;
  return false;
}

/**
 * The letters of UZBEK_LATIN_LETTERS that the 1995 Latin alphabet has not
 * (0.9.0): the 2026 letters ö ğ ş ç and their other input forms, in both cases.
 * As rules.py's NOT_LATIN_1995_LETTERS.
 */
export const NOT_LATIN_1995_LETTERS = Object.freeze(
  new Set([
    ...bothCases(LATIN_2026_ALPHABET.filter((letter) => !LATIN_1995_ALPHABET.includes(letter))),
    ...bothCases(LATIN_2026_INPUT_ALIASES.map(([alias]) => alias)),
  ]),
);

/**
 * True if ``word`` has a letter of NOT_LATIN_1995_LETTERS. Read from
 * latin_1995 (not "auto"), such a word is foreign and comes out of convert()
 * as it is, whatever the target (0.9.0): Iași, Şiret, Tōkyō, Köln. See
 * rules.py, foreign_in_latin_1995.
 */
export function foreignInLatin1995(word) {
  for (const ch of word) if (NOT_LATIN_1995_LETTERS.has(ch)) return true;
  return false;
}

// A run of I, V and X that may be a Roman numeral, and the lowercase letters after it.
const ROMAN_SUFFIX_RE = /^([IVX]{2,})([a-z]+)$/u;

/**
 * [numeral, suffix] when ``word`` is a Roman numeral of two letters or more,
 * of I, V and X only (up to 39), followed directly by a suffix (lowercase
 * letters that STEM_SUFFIXES matches whole), null otherwise (0.5.0):
 * IIIda -> IIIда; DXXga, MIXda are words. See rules.py, roman_numeral_suffix.
 */
export function romanNumeralSuffix(word) {
  const m = ROMAN_SUFFIX_RE.exec(word);
  if (m === null || !isRomanNumeral(m[1]) || !stemSuffixes(m[2], 0)) return null;
  return [m[1], m[2]];
}

// --- the names of people (convertName(), 0.12.0) ----------------------------------

const ENDS_ALPHANUMERIC = /[\p{L}\p{N}]$/u;

/**
 * The words of a name: [between, match] for each, where ``between`` is the text
 * since the word before, and at the end [rest, null]. The marks right before a
 * word are dropped, and the quotes that close around that one word; marks
 * after a letter or a digit stay (see rules.py, name_words).
 */
export function nameWords(text, closing) {
  const out = [];
  let last = 0;
  for (const match of words(text, closing)) {
    const start = match.index;
    if ([...match[0]].every((ch) => MARKS.has(ch))) continue;
    let first = start;
    while (first > last && MARKS.has(text[first - 1])) first -= 1;
    if (first && !MARKS.has(text[first - 1]) && ENDS_ALPHANUMERIC.test(codePointBefore(text, first))) first = start;
    out.push([text.slice(last, first), match]);
    last = start + match[0].length;
    for (let i = start - 1; i >= first; i--) {
      if (last === text.length || !(QUOTE_PAIRS.get(text[i]) ?? text[i]).includes(text[last])) break;
      last += 1;
    }
  }
  out.push([text.slice(last), null]);
  return out;
}

// See rules.py: the case endings that a name may have, the end of a surname or
// patronymic before which Russian writes ь, and the ь of -lsk-, -lshansk- and
// -lshevsk-, in Cyrillic.
const NAME_ENDING = "(?:lar)?(?:ning|ni|[gk]a|dan?)?";
const NAME_ENDING_RE = new RegExp(`^${NAME_ENDING}$`, "u");
const SOFT_ENDING_RE = new RegExp(
  `(?:(?:[bdfgjklmnprstvxz]|[sc]h)(?=yev)|[bv](?=yov))(ye(?:v(?:a|ich|na)?)${NAME_ENDING}|yova?${NAME_ENDING})$`,
  "u",
);
const SOFT_L = [["лск", "льск"], ["лшанск", "льшанск"], ["лшевск", "льшевск"]];

/**
 * latin1995WordToCyrillic() for a word of a name, with what Russian names have
 * and their Latin spelling does not show: Е of RUSSIAN_E_NAMES, with y before
 * it or not, and (0.13.0) the ь of RUSSIAN_NAMES and RUSSIAN_BEGINNINGS,
 * before -yev after a consonant and -yov after v and b, and in -lsk-. See
 * rules.py, name_word_to_cyrillic.
 */
export function nameWordToCyrillic(word) {
  for (const [name, spelling] of RUSSIAN_NAMES) {
    if (word.startsWith(name) && NAME_ENDING_RE.test(word.slice(name.length))) {
      return spelling + latin1995WordToCyrillic(word.slice(name.length));
    }
  }
  let cyrillic = latin1995WordToCyrillic(word);
  let spellings = RUSSIAN_BEGINNINGS;
  const from = word.startsWith("ye") ? 1 : 0;
  if (RUSSIAN_E_NAMES.some((name) => word.startsWith(name, from))) {
    cyrillic = ("е" + cyrillic.slice(1)).replaceAll("еэ", "ее");
    spellings = RUSSIAN_E_SPELLINGS;
  }
  const listed = spellings.find(([byLetters]) => cyrillic.startsWith(byLetters));
  if (listed !== undefined) cyrillic = listed[1] + cyrillic.slice(listed[0].length);
  const ending = SOFT_ENDING_RE.exec(word);
  // A vowel before it: Lyev is Лев.
  if (ending !== null && /[aeiou]/u.test(word.slice(0, word.length - ending[1].length))) {
    const at = cyrillic.length - latin1995WordToCyrillic(ending[1]).length;
    cyrillic = cyrillic.slice(0, at) + "ь" + cyrillic.slice(at);
  }
  for (const [byLetters, spelling] of SOFT_L) cyrillic = cyrillic.replaceAll(byLetters, spelling);
  return cyrillic;
}

/**
 * monthSoftSign() for a word of a name: the names of RUSSIAN_SOFT_NAMES get
 * their ь too, alone and not before a suffix (0.13.0).
 */
export function nameSoftSign(word, cyrillic) {
  if (RUSSIAN_SOFT_NAMES.includes(cyrillic.toLowerCase())) return cyrillic + (isUpper(cyrillic.at(-1)) ? "Ь" : "ь");
  return monthSoftSign(word, cyrillic);
}

/**
 * [degree, suffix] when ``word`` is one of DEGREES, alone (the suffix is "")
 * or with a case ending, null otherwise (0.13.0).
 */
export function nameDegree(word) {
  for (const degree of DEGREES) {
    if (word.startsWith(degree) && NAME_ENDING_RE.test(word.slice(degree.length))) return [degree, word.slice(degree.length)];
  }
  return null;
}

/**
 * [numeral, suffix] when ``word`` is a Roman numeral in a name, alone (the
 * suffix is "") or with an Uzbek suffix, null otherwise: two letters or more,
 * I, V and X only, since one letter is an initial and LI, DI are names.
 */
export function nameNumeral(word) {
  if (/^[IVX]{2,}$/u.test(word) && isRomanNumeral(word)) return [word, ""];
  return romanNumeralSuffix(word);
}

// See rules.py: a word that begins with one of TECHNICAL_ABBREVIATIONS, the
// longest first, the marks after it, and the rest of the word.
const TECHNICAL = new Set(TECHNICAL_ABBREVIATIONS);
const anyOf = (names) => "(?:" + [...names].sort((a, b) => b.length - a.length).join("|") + ")";
const LETTERS_ONLY = /^[A-Za-z]+$/u;
const beginsWith = (names) => new RegExp(`^(${anyOf(names)})(${APOS_CLASS}*)(.*)$`, "su");
const TECHNICAL_RE = beginsWith(TECHNICAL_ABBREVIATIONS.filter((name) => LETTERS_ONLY.test(name)));
// MP3 and MP4: the word is MP, and the digits follow it.
const TECHNICAL_BEFORE_DIGITS = new Set(
  TECHNICAL_ABBREVIATIONS.filter((name) => /[0-9]$/u.test(name)).map((name) => name.replace(/[0-9]+$/u, "")),
);
const DIGITS_AT_RE = /[0-9]+/uy;
// In capitals with a suffix in capitals, these are Uzbek words too: ROMLAR, RAMI.
const TECHNICAL_OR_UZBEK = ["ROM", "RAM"];
const SMALL_LETTERS_RE = /^[a-z]+$/u;

// Any two capitals or more, the marks after them and the rest of the word: an
// abbreviation with a c or a w, CRMga, is read by its letters (0.19.0).
const CAPITALS_RE = new RegExp(`^([A-Z]{2,})(${APOS_CLASS}*)([^A-Z].*)$`, "su");

// The same for TECHNICAL_NAMES of one word, and MIXED_CASE_NAMES. Wi-Fi is two:
// Fi is one only after Wi and a hyphen.
const ONE_WORD_NAMES = TECHNICAL_NAMES.filter((name) => LETTERS_ONLY.test(name));
const MIXED_CASE = new Set(MIXED_CASE_NAMES);
const NAME_RE = beginsWith(new Set([...ONE_WORD_NAMES, ...MIXED_CASE_NAMES]));
// The same names all in capitals, in a heading (0.19.0): GOOGLE, WI-FI.
const CAPITALS_NAME_RE = beginsWith(ONE_WORD_NAMES.map((name) => name.toUpperCase()));
const NAME_ENDS = new Map(
  TECHNICAL_NAMES.filter((name) => name.includes("-"))
    .flatMap((name) => [name, name.toUpperCase()])
    .map((name) => name.split("-"))
    .map(([first, end]) => [end, first]),
);
const NAME_END_RE = beginsWith(NAME_ENDS.keys());

// A part in capitals beside an abbreviation (TCP/IP, PDF/A), and one with a suffix.
const PART_RE = /^[A-Z]{1,4}$/u;
const PART_WITH_SUFFIX_RE = new RegExp(`^([A-Z]{2,4})(${APOS_CLASS}*)(.+)$`, "su");

// What joins the two, and the text before the part: a whole word that is one of the list.
export const HYPHENS = "\\-\\u2010\\u2011";
/** The sign of a degree before C or F, and a space after it: 20 °C, 20° C (0.18.0). */
export const AFTER_DEGREE_RE = /\u00b0[ \u00a0]?$/u;
const JOINT_AT_END_RE = new RegExp(`[/${HYPHENS}]$`, "u");
const NOT_IN_A_WORD = `(?:^|[^${W_BODY}${escapeRegExp(APOSTROPHE_VARIANTS.join(""))}])`;
const AFTER_TECHNICAL_RE = new RegExp(`${NOT_IN_A_WORD}${anyOf(TECHNICAL)}[/${HYPHENS}]$`, "u");
const AFTER_NAME_RE = new Map(
  [...NAME_ENDS].map(([end, first]) => [end, new RegExp(`${NOT_IN_A_WORD}${first}[${HYPHENS}]$`, "u")]),
);

// KEPT_ABBREVIATIONS and the words of KEPT_WORDS (0.19.0), and mail after e and
// a hyphen: see rules.py.
const cased = (word) => [word, word[0].toUpperCase() + word.slice(1), word.toUpperCase()];
const KEPT_FORMS = KEPT_WORDS.filter((word) => LETTERS_ONLY.test(word)).flatMap(cased);
const MAIL_FORMS = cased("mail");
const MAIL = `(${MAIL_FORMS.join("|")})(${APOS_CLASS}*)`;
const KEPT_RE = new RegExp(`^(${[...KEPT_ABBREVIATIONS, ...KEPT_FORMS].join("|")})(${APOS_CLASS}*)(.*)$`, "su");
const MAIL_RE = new RegExp(`^${MAIL}(.*)$`, "su");
const AFTER_E_RE = new RegExp(`${NOT_IN_A_WORD}[eE\u0435\u0415][${HYPHENS}]$`, "u");
const BEFORE_MAIL_RE = new RegExp(`[${HYPHENS}]${MAIL}(${LETTER}*)`, "uy");
const KEPT_BEFORE_CAPITALS = new Set(["ID", "QR", "HR", "USA", "GPT", "SEO", "LED"]);
const VOWELS_IN_CAPITALS = new Set("AEIOUАЕИОУЭЮЯЁ");
const GRADE_RE = new RegExp(`[${HYPHENS}][0-9]{2,3}(?![0-9])`, "uy"); // AI-95 is petrol

// How the words begin that technicalAbbreviation() keeps and that have a small
// letter first: e-mail, online, iPhone. Most words of a text begin otherwise.
const SMALL_BEGINNINGS = new Set(
  ["e", ...MAIL_FORMS, ...KEPT_FORMS, ...MIXED_CASE_NAMES].filter((form) => /^[a-z]/u.test(form)).map((form) => form.slice(0, 2)),
);

// UNITS (0.19.0): orthography -> how it writes a unit -> the same in the other script.
const UNITS_OF = {
  [CYRILLIC]: new Map(UNITS.map(([latin, cyrillic]) => [cyrillic, latin])),
  [LATIN_1995]: new Map(UNITS),
  [LATIN_2026]: new Map(UNITS),
};
const UNIT_RE = Object.fromEntries(Object.entries(UNITS_OF).map(([script, units]) => [script, beginsWith(units.keys())]));
const UNIT_BEGINNINGS = Object.fromEntries(
  Object.entries(UNITS_OF).map(([script, units]) => [script, new Set([...units.keys()].map((unit) => unit.slice(0, 2)))]),
);
const UNIT_SPACE = "[ \u00a0\u2009\u202f]";
const AFTER_NUMBER_RE = new RegExp(
  `[0-9]${UNIT_SPACE}?(?:(?:ming|mln|mlrd|trln|million|milliard|trillion` +
    `|минг|млн|млрд|трлн|миллион|миллиард|триллион)\\.?${UNIT_SPACE})?(?:${LETTER}{1,5}[²³]?[/·⋅*])?$`,
  "u",
);
// The units that need a number, in both scripts, and where one stands alone
// without it: see rules.py.
const BESIDE_A_NUMBER = new Set(UNITS.filter(([latin]) => UNITS_BESIDE_A_NUMBER.includes(latin)).flat());
const BEFORE_ALONE_RE = new RegExp(`(?:,${UNIT_SPACE}?|[(\\[])$`, "u");
const AFTER_ALONE_RE = new RegExp(`${UNIT_SPACE}?(?:$|[\\r\\n\\t)\\],;:|]|\\.(?:$|[\\r\\n]))`, "uy");

/** How much of the text before a word is read, in UTF-16 units: see rules.py, _REACH. */
export const REACH = 24;

/** ``kept`` and the marks after it, as the library writes them: ʼ, and ʻ after G. */
const withMarks = (kept, marks) =>
  marks ? kept + canonicalizeMarks(kept.toLowerCase() + marks).slice(kept.length) : kept;

/** ``suffix``, in either alphabet and any case, in lowercase latin_1995. */
function inLatin1995(suffix, script) {
  const lower = canonicalizeMarks(suffix.toLowerCase());
  if (CYRILLIC_RE.test(lower)) return convertCyrillicWord(lower);
  return script === LATIN_2026 ? latin2026WordTo1995(lower) : lower;
}

/** True if STEM_SUFFIXES matches the whole of ``suffix``, in either alphabet and in any case. */
const isSuffix = (suffix, script) => stemSuffixes(inLatin1995(suffix, script), 0);

/** ``suffix`` with ga for the ka that Uzbek writes after a k and the qa after a q: TikTokka. */
function afterKOrQ(head, suffix) {
  const two = suffix.slice(0, 2);
  return (two === "ka" || two === "qa") && suffix[0] === head.slice(-1).toLowerCase() ? "g" + suffix.slice(1) : suffix;
}

/** True if ``suffix``, in lowercase latin_1995, is an Uzbek suffix after ``name`` (0.19.0). */
export const suffixOfName = (name, suffix) => stemSuffixes(afterKOrQ(name, suffix), 0);

/**
 * True if ``suffix``, in lowercase in either alphabet, may close a word after
 * the abbreviation ``head`` (0.19.0): PDFlashtirildi, CRMga, PDFdagilar. See
 * rules.py, _is_ending.
 */
function isEnding(head, suffix, script) {
  const lower = afterKOrQ(head, inLatin1995(suffix, script));
  if (stemEndings(lower, 0)) return true;
  const at = lower.indexOf("dagi");
  return at >= 0 && stemSuffixes(lower.slice(0, at + 4), 0) && stemSuffixes(lower.slice(at + 4), 0);
}

/**
 * [kept, suffix] of a match of a name, the marks and the rest, or null if the
 * rest is no suffix in lowercase or, with ``capitals``, in capitals.
 */
function nameAndSuffix([, kept, marks, suffix], script, capitals = false) {
  if (suffix) {
    if (!(isLowerText(suffix) || (capitals && isUpperText(suffix)))) return null;
    if (!suffixOfName(kept, inLatin1995(suffix, script))) return null;
  }
  return [MIXED_CASE.has(kept) ? kept + (marks && TUTUQ) : withMarks(kept, marks), suffix];
}

/**
 * [kept, suffix] when conversion keeps ``word``, read in ``script``, or the
 * start of it, as it is, null otherwise (0.12.0): one of
 * TECHNICAL_ABBREVIATIONS, TECHNICAL_NAMES or MIXED_CASE_NAMES, alone or with a
 * suffix after it (PDFga -> PDFга, iPhoneni -> iPhoneни), any other
 * abbreviation with a c or a w before a suffix (CRMga -> CRMга; 0.19.0), or a
 * part in capitals beside an abbreviation (TCP/IP, PDF/A). ``word`` is the end
 * of ``text.slice(0, end)``; what follows it is read for MP3 and MP4, and what
 * comes before it, in ``text`` and before that in ``before``, for TCP/IP and
 * Wi-Fi. See rules.py, technical_abbreviation.
 */
export function technicalAbbreviation(word, script, text = "", end = 0, before = "") {
  const small = !(word[0] >= "A" && word[0] <= "Z");
  if (small && !SMALL_BEGINNINGS.has(word.slice(0, 2))) return null;
  const found = keptWord(word, script, text, end, before);
  if (found !== null) return found;
  if (isUpperText(word.slice(0, 3))) {
    if (TECHNICAL_BEFORE_DIGITS.has(word)) {
      DIGITS_AT_RE.lastIndex = end;
      const digits = DIGITS_AT_RE.exec(text);
      if (digits !== null && TECHNICAL.has(word + digits[0])) return [word, ""];
    }
    const m = TECHNICAL_RE.exec(word);
    if (m !== null) {
      const [, name, marks, suffix] = m;
      if (suffix === "s") return [word, ""];
      if (suffix === "") return [withMarks(name, marks), ""];
      if (isLowerText(suffix)) {
        // HTTPd: letters that are no Uzbek ending keep the word whole (0.19.0).
        // An ending in 1995 spelling is one in 2026 text too: PDFlashtirish.
        const whole =
          SMALL_LETTERS_RE.test(suffix) && !isEnding(name, suffix, script) && !isEnding(name, suffix, LATIN_1995);
        return whole ? [withMarks(name, marks) + suffix, ""] : [withMarks(name, marks), suffix];
      }
      if (isUpperText(suffix) && !TECHNICAL_OR_UZBEK.includes(name) && isSuffix(suffix, script)) {
        return [withMarks(name, marks), suffix];
      }
    }
    const inCapitals = CAPITALS_NAME_RE.exec(word);
    if (inCapitals !== null) return nameAndSuffix(inCapitals, script, true);
  } else {
    const m = NAME_RE.exec(word);
    if (m !== null) return nameAndSuffix(m, script);
    if (small) return null;
  }
  const capitals = CAPITALS_RE.exec(word);
  if (capitals !== null) {
    const [, name, marks, suffix] = capitals;
    if (isLowerText(suffix) && foreignWord(name) && isEnding(name, suffix, script)) return [name + (marks && TUTUQ), suffix];
  }
  // What needs the text before the word: Fi of Wi-Fi, IP of TCP/IP.
  const start = Math.max(end - word.length, 0);
  const left = endOf(text, start, before);
  if (word === "F" && AFTER_DEGREE_RE.test(left)) return [word, ""]; // 68 °F: a unit, as °C (0.18.0)
  if (!JOINT_AT_END_RE.test(left)) return null;
  const named = NAME_END_RE.exec(word);
  if (named !== null && AFTER_NAME_RE.get(named[1]).test(left)) {
    return nameAndSuffix(named, script, isUpperText(named[1]));
  }
  const whole = PART_RE.test(word);
  const part = whole ? null : PART_WITH_SUFFIX_RE.exec(word);
  if ((!whole && part === null) || !AFTER_TECHNICAL_RE.test(left)) return null;
  return whole ? [word, ""] : nameAndSuffix(part, script);
}

/** The end of ``before`` and text.slice(0, start), as much of it as is read. */
const endOf = (text, start, before) =>
  start >= REACH ? text.slice(start - REACH, start) : (before + text.slice(0, start)).slice(-REACH);

/**
 * technicalAbbreviation() of the words of KEPT_ABBREVIATIONS and KEPT_WORDS
 * (0.19.0), or null. The suffix is one that STEM_SUFFIXES matches whole, in
 * lowercase or, in a heading, in capitals. See rules.py, _kept_word.
 */
function keptWord(word, script, text, end, before) {
  let m = KEPT_RE.exec(word);
  if (m === null) {
    if (word === "e" || word === "E") {
      BEFORE_MAIL_RE.lastIndex = end;
      m = BEFORE_MAIL_RE.exec(text);
      return m === null || keptAndRest(m, script) === null ? null : [word, ""];
    }
    m = MAIL_RE.exec(word);
    if (m === null || !AFTER_E_RE.test(endOf(text, Math.max(end - word.length, 0), before))) return null;
  } else if (word === "AI") {
    GRADE_RE.lastIndex = end;
    if (GRADE_RE.test(text)) return null;
  }
  return keptAndRest(m, script);
}

/** [kept, suffix] of a match of a word that stays, or null if the rest makes it another word. */
function keptAndRest([, kept, marks, suffix], script) {
  if (suffix === "s" && !marks) return [kept + suffix, ""];
  if (suffix) {
    if (isUpperText(suffix)) {
      if (!isUpperText(kept)) return null;
      if (KEPT_ABBREVIATIONS.includes(kept) && (!KEPT_BEFORE_CAPITALS.has(kept) || VOWELS_IN_CAPITALS.has(suffix[0]))) {
        return null;
      }
    } else if (!isLowerText(suffix)) {
      return null;
    }
    if (!isSuffix(suffix, script)) return null;
  }
  return [kept + (marks && TUTUQ), suffix]; // SEOʼni: its O is not the letter oʻ
}

/**
 * ``kept``, what technicalAbbreviation() keeps before a suffix, as Cyrillic
 * text has it (0.19.0): iPhoneʼ and CRMʼ without the mark, PDFʼ with it. See
 * rules.py, kept_in_cyrillic.
 */
export function keptInCyrillic(kept) {
  if (!MARKS.has(kept.slice(-1))) return kept;
  const head = kept.slice(0, -1);
  return MIXED_CASE.has(head) || (!TECHNICAL.has(head) && foreignWord(head)) ? head : kept;
}

/**
 * [converted, suffix] when ``word``, read in ``source``, is one of UNITS,
 * alone or before a suffix in lowercase; null otherwise, and when both
 * orthographies are in one script (0.19.0). Those of UNITS_BESIDE_A_NUMBER
 * need a number before them, or stand alone after a comma or a bracket.
 * ``word`` begins at text[start]. See rules.py, unit_of_measurement.
 */
export function unitOfMeasurement(word, source, target, text, start, before = "") {
  if (!UNIT_BEGINNINGS[source].has(word.slice(0, 2)) || (source === CYRILLIC) === (target === CYRILLIC)) return null;
  const m = UNIT_RE[source].exec(word);
  if (m === null) return null;
  const [, unit, marks, suffix] = m;
  if (suffix ? !(isLowerText(suffix) && isSuffix(suffix, source)) : marks) return null;
  if (BESIDE_A_NUMBER.has(unit) && !afterNumber(text, start, before)) {
    if (suffix || !BEFORE_ALONE_RE.test(endOf(text, start, before))) return null;
    AFTER_ALONE_RE.lastIndex = start + word.length;
    if (!AFTER_ALONE_RE.test(text)) return null;
  }
  const converted = UNITS_OF[source].get(unit);
  return [target === CYRILLIC ? converted : withMarks(converted, marks), suffix];
}

/** True if what ends at text.slice(0, start), after ``before``, is a number that a unit may follow (0.19.0). */
function afterNumber(text, start, before) {
  return AFTER_NUMBER_RE.test(endOf(text, start, before));
}

// --- the abbreviations of Uzbek (0.16.0; see rules.py) ------------------------------

// Orthography -> an abbreviation of UZBEK_ABBREVIATIONS as it writes it -> the
// same in every orthography; the forms of the list before the ones in capitals.
const UZBEK = { [CYRILLIC]: new Map(), [LATIN_1995]: new Map(), [LATIN_2026]: new Map() };
for (const cased of [(form) => form, (form) => form.toUpperCase()]) {
  for (const [latin, cyrillic] of UZBEK_ABBREVIATIONS) {
    const forms = {
      [CYRILLIC]: cased(cyrillic),
      [LATIN_1995]: cased(latin),
      [LATIN_2026]: cased(mapWord(latin, latin1995WordTo2026)),
    };
    for (const [script, form] of Object.entries(forms)) if (!UZBEK[script].has(form)) UZBEK[script].set(form, forms);
  }
}
const UZBEK_FORM_RE = Object.fromEntries(
  Object.entries(UZBEK).map(([script, forms]) => [script, beginsWith(forms.keys())]),
);

// Those that are Roman numerals by their letters (DXX, MXX), and how the words
// begin that make them numerals.
const NUMERAL_ABBREVIATIONS = new Set(
  [LATIN_1995, LATIN_2026].flatMap((script) => [...UZBEK[script].keys()]).filter((form) => ROMAN_NUMERAL_RE.test(form)),
);
// Two words in capitals that are 1009 and 504 by their letters (0.19.0): mix, a
// nail, and div, a giant.
for (const word of ["MIX", "DIV"]) NUMERAL_ABBREVIATIONS.add(word);
const ROMAN_YEARS = ["yil", "asr", "bob", "jild", "tom", "йил", "аср", "боб", "жилд", "том"];

/** True if ``word`` is DXX, MXX, MIX or DIV and ``following`` does not say that it is a number (DXX yil). */
export function numeralAbbreviation(word, following = "") {
  if (!NUMERAL_ABBREVIATIONS.has(word)) return false;
  const lower = following.toLowerCase();
  return !ROMAN_YEARS.some((begin) => lower.startsWith(begin));
}

/**
 * [converted, suffix] when ``word``, read in ``source``, is one of
 * UZBEK_ABBREVIATIONS, alone or with a suffix after it (any lowercase letters,
 * or capitals that STEM_SUFFIXES matches whole): the abbreviation as
 * ``target`` writes it, and the suffix; null otherwise, and when the two
 * orthographies are the same. A mark before the suffix is dropped in Cyrillic
 * and stays in Latin. See rules.py, uzbek_abbreviation.
 */
export function uzbekAbbreviation(word, source, target) {
  if (source === target || !isUpperText(word.slice(0, 2))) return null;
  const m = UZBEK_FORM_RE[source].exec(word);
  if (m === null) return null;
  const [, found, marks, suffix] = m;
  let converted = UZBEK[source].get(found)[target];
  if (isUpperText(suffix)) {
    if (!isUpperText(found) || !isSuffix(suffix, source)) return null;
    converted = converted.toUpperCase();
  } else if (suffix) {
    if (!isLowerText(suffix) || (suffix[0] === "h" && "SC".includes(found.at(-1)))) return null;
  } else if (marks) {
    return null;
  }
  if (marks && target !== CYRILLIC) {
    converted = withMarks(converted, marks);
    if (target === LATIN_2026) converted = converted.replaceAll(TURNED_COMMA, TUTUQ);
  }
  return [converted, suffix];
}

/**
 * ``word``, read as Latin in ``script``, without the mark that joins an Uzbek
 * suffix in lowercase to an abbreviation: AQSh'ga -> AQShga. The mark stays
 * after O and G, after a Roman numeral and before anything that is not a
 * suffix. See rules.py, without_suffix_mark.
 */
export function withoutSuffixMark(word, script) {
  const chars = Array.from(word);
  if (!chars.some((ch) => MARKS.has(ch)) || isLowerText(word)) return word;
  let at = chars.length;
  while (at > 0 && !isUpper(chars[at - 1])) at -= 1;
  if (at > 0 && "SC".includes(chars[at - 1]) && chars[at] === "h") at += 1;
  let end = at;
  while (end < chars.length && MARKS.has(chars[end])) end += 1;
  const head = chars.slice(0, at);
  const suffix = chars.slice(end).join("");
  if (at === 0 || end === at || !isLowerText(suffix) || "oOgG".includes(head.at(-1))) return word;
  if (!caseMask(head).replaceAll(NO_CASE, "").endsWith(UPPER + UPPER) || isRomanNumeral(head.join(""))) return word;
  // -ka after a K and -qa after a Q; -dagi before the suffixes of a noun.
  let lower = canonicalizeMarks(suffix);
  if ("kq".includes(lower[0]) && lower[0] === head.at(-1).toLowerCase()) lower = "g" + lower.slice(1);
  const dagi = lower.indexOf("dagi") + "dagi".length;
  const inTwo = lower.includes("dagi") && isSuffix(lower.slice(0, dagi), script) && isSuffix(lower.slice(dagi), script);
  return inTwo || isSuffix(lower, script) ? head.join("") + suffix : word;
}

/** The letters that a word in capitals may have for its TS to be ТС: oʻ gʻ sh ch are one each. */
export const MAX_CAPITALS_WITH_TS = 5;
const LETTERS_1995_RE = new RegExp(`[og]${TURNED_COMMA}|[sc]h|[^${TURNED_COMMA}${TUTUQ}]`, "gsu");

/**
 * ``cyrillic``, what the rules and ``lexicon`` write for the Latin ``word``,
 * with ТС for Ц when the word is most likely an abbreviation: a word in
 * capitals, or its capitals before a suffix in lowercase, of at most
 * MAX_CAPITALS_WITH_TS letters, that is not one of TS_SHORT_WORDS or a stem of
 * ``lexicon`` and does not begin with TS and have a vowel. See rules.py,
 * capitals_with_ts.
 */
export function capitalsWithTs(word, cyrillic, script, lexicon = null) {
  if (!word.includes("TS") || !cyrillic.includes("Ц")) return cyrillic;
  const chars = Array.from(word);
  const mask = caseMask(chars);
  const starts = unitStarts(mask);
  const end = starts.length === 2 ? starts[1] : chars.length;
  if (starts.length > 2 || mask.slice(0, end).includes(LOWER)) return cyrillic;
  let lower = canonicalizeMarks(chars.slice(0, end).join("").toLowerCase());
  if (script === LATIN_2026) lower = latin2026WordTo1995(lower);
  if (lower.match(LETTERS_1995_RE).length > MAX_CAPITALS_WITH_TS || TS_SHORT_WORDS.includes(lower)) return cyrillic;
  if (lexicon !== null && lexicon.get(lower) !== null) return cyrillic;
  if (lower.startsWith("ts") && Array.from(lower).some((ch) => LATIN_VOWELS.has(ch))) return cyrillic;
  return cyrillic.replaceAll("Ц", "ТС");
}

// A Roman numeral as romanNumeralSuffix reads it, and the letters after it.
const ROMAN_AND_LETTERS_RE = new RegExp(`^([IVX]{2,})(${LETTER}+)$`, "u");
const CYRILLIC_ONLY_RE = new RegExp(`^${CYRILLIC_CLASS}+$`, "u");

/**
 * technicalAbbreviation() of ``word``, or the numeral and the Cyrillic suffix
 * of a word such as IIIда, which conversion to Cyrillic writes too, null
 * otherwise (0.12.0). foldHomoglyphs() and validate() read the two parts of
 * such a word on their own. See rules.py, kept_and_suffix.
 */
export function keptAndSuffix(word, script, text = "", end = 0, before = "") {
  const found = technicalAbbreviation(word, script, text, end, before);
  if (found !== null) return found;
  const m = ROMAN_AND_LETTERS_RE.exec(word);
  if (m === null || !isRomanNumeral(m[1])) return null;
  const [, numeral, suffix] = m;
  if (!(isLowerText(suffix) && CYRILLIC_ONLY_RE.test(suffix))) return null;
  return isSuffix(suffix, script) ? [numeral, suffix] : null;
}

// The hyphens after which a lone е or e is the e of e-ilova: U+002D, U+2010, U+2011.
const E_PREFIX_HYPHENS = new Set(["-", "\u{2010}", "\u{2011}"]);

/** The lone Cyrillic е of е-илова, in both cases, as Latin writes it (U+0435, U+0415). */
export const E_PREFIX_TO_LATIN = new Map([["\u{435}", "e"], ["\u{415}", "E"]]);
/** The lone Latin e of e-ilova, in both cases, as Cyrillic writes it. */
export const E_PREFIX_TO_CYRILLIC = new Map([["e", "\u{435}"], ["E", "\u{415}"]]);

/**
 * True if a hyphen (-, U+2010 or U+2011) and a letter follow text.slice(0,
 * end): a lone е or e there is the e of e-ilova (see rules.py, e_prefix).
 * ``end`` is a UTF-16 index; the letter is read as one code point.
 */
export function ePrefix(text, end) {
  if (!E_PREFIX_HYPHENS.has(text.slice(end, end + 1))) return false;
  const next = text.codePointAt(end + 1);
  return next !== undefined && isAlpha(String.fromCodePoint(next));
}

// The month names that Cyrillic writes with ь when they stand alone.
const SOFT_SIGN_MONTHS = new Set([
  "yanvar", "fevral", "aprel", "iyun", "iyul",
  "sentabr", "sentyabr", "oktabr", "oktyabr", "noyabr", "dekabr",
]);

/**
 * ``cyrillic``, the Cyrillic of the Latin ``word``, with the ь of a month name
 * that stands alone, in the case of the letter before it (see rules.py).
 */
export function monthSoftSign(word, cyrillic) {
  if (!SOFT_SIGN_MONTHS.has(word.toLowerCase())) return cyrillic;
  // The last letter of a month name in Cyrillic is in the BMP.
  return cyrillic + (isUpper(cyrillic.slice(-1)) ? "Ь" : "ь");
}

// --- dates -------------------------------------------------------------------------

// A number with no letter or digit before it (Python's [^\W_]), and the one
// hyphen (U+002D or U+2011) or the one space (U+0020 or U+00A0) after it.
const NUMBER_HYPHEN_RE = /(?<![\p{L}\p{N}])([0-9]+)([-\u{2011}])/gu;
const NUMBER_SPACE_RE = /(?<![\p{L}\p{N}])([0-9]+)([ \u{A0}])/gu;
const WORD_AT_RE = new RegExp(WORD_SOURCE, "uy");

const DAYS = new Set(Array.from({ length: 31 }, (_, k) => String(k + 1)));

// A month name, lowercase, with the possessive and a case ending, each if it
// is there (fullmatch: anchored at both ends).
export const CYRILLIC_MONTH_RE = new RegExp(
  "^(?:январ|феврал|март|апрел|май|июн|июл|август|сентябр|октябр|ноябр|декабр)ь?" +
    "и?(?:нинг|ни|га|да|дан|даги|гача)?$",
  "u",
);
export const LATIN_MONTH_RE = new RegExp(
  "^(?:yanvar|fevral|mart|aprel|may|iyun|iyul|avgust|sentabr|sentyabr|oktabr|oktyabr|noyabr|dekabr)" +
    "i?(?:ning|ni|ga|da|dan|dagi|gacha|gaça)?$",
  "u",
);

// What makes a number before yil a count of years (0.19.0), in lowercase: 1000
// yillik, 2000 yil avval. yil avvalida is a date.
const YEARS_COUNTED_RE = new RegExp(
  `^(?:yilli[kg]|yil[ \\u00a0](?:avval|oldin|ilgari|muqaddam|burun)(?![\\p{L}\\p{N}]|${APOS_CLASS}))`,
  "u",
);
const YEARS_COUNTED_REACH = 16;

/** The word of ``text`` that starts at ``at``, lowercase, or "". */
function wordAt(text, at) {
  WORD_AT_RE.lastIndex = at;
  const m = WORD_AT_RE.exec(text);
  return m === null ? "" : m[0].toLowerCase();
}

/**
 * ``text``, converted to ``target``, with the separator after the number of a
 * year or of a day of the month as ``target`` writes it, where the word after
 * the number comes from the other script (see rules.py, dates). ``crossed``
 * holds the offsets (UTF-16) in ``text`` at which a word read in the other
 * script starts; only a number before one is written anew. null: every word.
 */
export function dates(text, target, crossed = null) {
  const skip = (all, offset) => crossed !== null && !crossed.has(offset + all.length);
  if (target === CYRILLIC) {
    return text.replace(NUMBER_HYPHEN_RE, (all, number, hyphen, offset) => {
      if (skip(all, offset)) return all;
      const word = wordAt(text, offset + all.length);
      const year = number.length >= 3 && number.length <= 4 && number[0] !== "0" && word.startsWith("йил");
      const day = DAYS.has(number) && CYRILLIC_MONTH_RE.test(word);
      if (!(year || day)) return all;
      return number + (hyphen === "-" ? " " : "\u{A0}");
    });
  }
  return text.replace(NUMBER_SPACE_RE, (all, number, space, offset) => {
    if (skip(all, offset)) return all;
    const start = offset + all.length;
    const word = wordAt(text, start);
    const year =
      number.length === 4 && Number(number) >= 1000 && Number(number) <= 2099 && word.startsWith("yil") &&
      !YEARS_COUNTED_RE.test(text.slice(start, start + YEARS_COUNTED_REACH).toLowerCase());
    const day = DAYS.has(number) && LATIN_MONTH_RE.test(word);
    if (!(year || day)) return all;
    return number + (space === " " ? "-" : "\u{2011}");
  });
}
