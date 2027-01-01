// Check a text against the orthography it is meant to be in. A port of
// src/akademtranslit/checks.py; see validate and migration_report there.
//
// Trap: indices. Python returns code point offsets. The findings are made
// with UTF-16 offsets and converted once, at the end, with codePointIndexer().

import { INVISIBLE_CLASS } from "./apostrophes.js";
import { ENGLISH, convert, convertText, withoutPassages } from "./convert.js";
import { ENGLISH_SKIPPED } from "./detailed.js";
import { englishSpansUnits } from "./english.js";
import { Protect, settingsFor, spans } from "./protect.js";
import {
  CYRILLIC_WORD,
  LATIN_1995_WORD,
  LATIN_2026_WORD,
  O_FORM_WORD,
  REACH,
  canonicalizeMarks,
  keptAndSuffix,
  resolveLexicon,
  wordClass,
  words as wordMatches,
} from "./rules.js";
import { foldWord, hasLatinLetter } from "./scripts.js";
import {
  APOSTROPHE_VARIANTS,
  CYRILLIC,
  LATIN_1995,
  LATIN_2026,
  RULES_VERSION,
  SCRIPTS,
  TURNED_COMMA,
  TUTUQ,
} from "./tables.js";
import { orthography as readOrthography, SCRIPTS_REPR } from "./tags.js";
import { codePointIndexer, readOptions, repr, requireArgument, requireString, typeName } from "./unicode.js";

// The codes of validate, in the order of the documentation.
export const INVISIBLE = "invisible";
export const DECOMPOSED = "decomposed";
export const MIXED_SCRIPT = "mixed-script";
export const CYRILLIC_WORD_FOUND = "cyrillic-word";
export const LATIN_1995_WORD_FOUND = "latin-1995-word";
export const LATIN_2026_WORD_FOUND = "latin-2026-word";
export const LOOK_ALIKE = "look-alike";
export const LETTER_FORM = "letter-form";
export const DIGRAPH = "digraph";
export const WRONG_MARK = "wrong-mark";
export const MARK_FORM = "mark-form";

export const CODES = Object.freeze([
  INVISIBLE,
  DECOMPOSED,
  MIXED_SCRIPT,
  CYRILLIC_WORD_FOUND,
  LATIN_1995_WORD_FOUND,
  LATIN_2026_WORD_FOUND,
  LOOK_ALIKE,
  LETTER_FORM,
  DIGRAPH,
  WRONG_MARK,
  MARK_FORM,
]);

// The two codes migrationReport adds.
export const ROUND_TRIP = "round-trip";
export const SEPARATOR = "separator";

// A run of the characters strip_invisible removes.
const INVISIBLE_RUN_RE = new RegExp(INVISIBLE_CLASS + "+", "gu");

// A character and the combining marks after it, as Python's _decomposed walks
// the text: the first character, or any that is not a mark, then marks.
const COMBINING_RUN_RE = /(?:^[^]|\P{M})\p{M}+/gu;

// Letters that look like ö or ğ, and the letter each stands for.
const LOOK_ALIKES = new Map([
  [String.fromCodePoint(0x014f), "o"], // LATIN SMALL LETTER O WITH BREVE
  [String.fromCodePoint(0x00f3), "o"], // LATIN SMALL LETTER O WITH ACUTE
  [String.fromCodePoint(0x00f5), "o"], // LATIN SMALL LETTER O WITH TILDE
  [String.fromCodePoint(0x014e), "O"], // LATIN CAPITAL LETTER O WITH BREVE
  [String.fromCodePoint(0x00d3), "O"], // LATIN CAPITAL LETTER O WITH ACUTE
  [String.fromCodePoint(0x00d5), "O"], // LATIN CAPITAL LETTER O WITH TILDE
  [String.fromCodePoint(0x1e21), "g"], // LATIN SMALL LETTER G WITH MACRON
  [String.fromCodePoint(0x01f5), "g"], // LATIN SMALL LETTER G WITH ACUTE
  [String.fromCodePoint(0x1e20), "G"], // LATIN CAPITAL LETTER G WITH MACRON
  [String.fromCodePoint(0x01f4), "G"], // LATIN CAPITAL LETTER G WITH ACUTE
]);
const IN_2026 = new Map([
  ["o", "ö"],
  ["O", "Ö"],
  ["g", "ğ"],
  ["G", "Ğ"],
]);
const LOOK_ALIKE_FIXES = new Map([
  [LATIN_2026, new Map([...LOOK_ALIKES].map(([ch, base]) => [ch, IN_2026.get(base)]))],
  [LATIN_1995, new Map([...LOOK_ALIKES].map(([ch, base]) => [ch, base + TURNED_COMMA]))],
]);
const LOOK_ALIKE_RE = new RegExp("[" + [...LOOK_ALIKES.keys()].join("") + "]", "gu");

// The other input forms of ö and ş, in both cases.
const LETTER_FORMS_RE = new RegExp("[\\u014D\\u01D2\\u0219\\u014C\\u01D1\\u0218]", "u");

// The letters of latin_2026 that latin_1995 writes with two characters.
const NEW_LETTERS_RE = /[şçğöŞÇĞÖ]/u;

// The Latin capitals that toLowerCase() and then toUpperCase() do not give
// back, and the letter without case that checkWord() puts in their place
// (0.13.0; checks.py, _CASE_LOST).
const CASE_LOST_RE = /[\u01C5\u01C8\u01CB\u01F2\u1E9E]/u;
const NO_CASE = "\u01BB";
const HELD_RE = /[\u01C5\u01C8\u01CB\u01F2\u1E9E\u01BB]/gu;

const MARKS = new Set(APOSTROPHE_VARIANTS);
const CANONICAL_MARKS = new Set([TURNED_COMMA, TUTUQ]);

// s, the tutuq belgisi and h: s and h that latin_1995 keeps apart from sh.
const S_TUTUQ_H = "s" + TUTUQ + "h";

/**
 * convert(text, source, target, { protect: false, lexicon }); a word with a
 * letter that Uzbek Latin does not have (foreignWord: c, w, ó...) is kept as
 * it is only with ``keepForeign``, as convert() keeps it (0.5.0):
 * validate() suggests what it suggested before, migrationReport() counts what
 * the conversion does. ``before`` is the end of what comes before the word
 * (0.12.0). See checks.py, _convert.
 */
function convertWord(text, source, target, lexicon = null, keepForeign = false, before = "") {
  return convertText(text, source, target, Protect.NONE, lexicon, keepForeign, { before });
}

/** The end of text.slice(0, start), as much of it as technicalAbbreviation() reads. */
const beforeWord = (text, start) => text.slice(Math.max(start - REACH, 0), start);

function resolve(orthography) {
  if (SCRIPTS.includes(orthography)) return orthography;
  return readOrthography(orthography, `unknown orthography: ${repr(orthography)}; expected one of ${SCRIPTS_REPR}`);
}

function byFinding(x, y) {
  return x[0] - y[0] || x[1] - y[1] || (x[2] < y[2] ? -1 : x[2] > y[2] ? 1 : 0);
}

/** Findings with UTF-16 offsets, sorted; ``lexicon`` (a Lexicon or null) is for a suggestion in Cyrillic. */
function findings(text, orthography, settings, lexicon) {
  if (!text) return [];
  const found = [];
  for (const [a, b, kind] of spans(text, settings)) {
    if (kind !== null) continue;
    const piece = text.slice(a, b);
    for (const match of piece.matchAll(INVISIBLE_RUN_RE)) {
      found.push([a + match.index, a + match.index + match[0].length, INVISIBLE, ""]);
    }
    for (const [i, j, composed] of decomposed(piece)) found.push([a + i, a + j, DECOMPOSED, composed]);
    // A quote that closes a word after o or g, in Latin text (0.8.0).
    for (const match of wordMatches(piece, orthography !== CYRILLIC)) {
      const finding = checkWord(match[0], orthography, lexicon, beforeWord(text, a + match.index));
      if (finding !== null) found.push([a + match.index, a + match.index + match[0].length, ...finding]);
    }
  }
  // Array.prototype.sort is stable, as Python's sort is.
  found.sort(byFinding);
  return found;
}

/** Findings with code point offsets, as Python gives them. */
function inCodePoints(text, found) {
  if (!found.length) return found;
  const index = codePointIndexer(text);
  return found.map(([start, end, code, suggestion]) => [index(start), index(end), code, suggestion]);
}

/**
 * What in ``text`` does not belong to ``orthography`` (one of SCRIPTS or a tag
 * for one): a list of [start, end, code, suggestion], in order of
 * [start, end, code]; start and end count code points. options.protect is as
 * for convert(): protected spans are not checked. options.lexicon too: the
 * suggestion for a Latin word in cyrillic text uses it when it is given.
 * options.codes (0.7.0), an array or a Set of codes of CODES, returns the
 * findings with one of them only, picked after they are made: a word whose
 * finding is left out gets none in its place. null or left out: all of them.
 */
export function validate(text, orthography, options = undefined) {
  return validated(text, orthography, options, "validate");
}

/**
 * How many findings of each code validate() gives (0.7.0): a plain object of
 * code -> number, with the codes that have at least one, in the order of
 * CODES. The arguments and the errors are validate()'s.
 */
export function validateCounts(text, orthography, options = undefined) {
  const counts = new Map();
  for (const [, , code] of validated(text, orthography, options, "validateCounts")) {
    counts.set(code, (counts.get(code) ?? 0) + 1);
  }
  const out = {};
  for (const code of CODES) if (counts.has(code)) out[code] = counts.get(code);
  return out;
}

/** validate(), for validate() and validateCounts(); ``where`` names the caller in messages. */
function validated(text, orthography, options, where) {
  requireString(text, "text", where);
  requireArgument(orthography, "orthography", where);
  const { protect = true, lexicon, codes } = readOptions(options, ["protect", "lexicon", "codes"], where);
  orthography = resolve(orthography);
  const settings = settingsFor(protect);
  const table = resolveLexicon(lexicon, where);
  const wanted = readCodes(codes);
  let found = findings(text, orthography, settings, table);
  // After the findings are made: a word keeps at most one.
  if (wanted !== null) found = found.filter(([, , code]) => wanted.has(code));
  return inCodePoints(text, found);
}

/**
 * The codes of options.codes as a Set, or null for all of them (undefined or
 * null, Python's None). See checks.py, _codes: an array or a Set here, a
 * list, tuple, set or frozenset there.
 */
function readCodes(codes) {
  if (codes === undefined || codes === null) return null;
  if (typeof codes === "string") throw new TypeError("codes takes an array or a Set of codes, not one str");
  if (!Array.isArray(codes) && !(codes instanceof Set)) {
    throw new TypeError(`codes takes an array or a Set of codes, not ${typeName(codes)}`);
  }
  for (const code of codes) {
    if (typeof code !== "string") throw new TypeError(`a code must be a str, not ${typeName(code)}`);
  }
  for (const code of codes) {
    if (!CODES.includes(code)) {
      throw new RangeError(`unknown code: ${repr(code)}; expected one of ${CODES.join(", ")}`);
    }
  }
  return new Set(codes);
}

/**
 * What converting a latin_1995 text to latin_2026 does to it: an object with
 * the keys of Python's dict, in its order -- words, changed, protected,
 * round_trip, rules_version, check, result. With options.skipEnglish (0.18.0),
 * as for convert(), check lists what stays as it is as "english-skipped".
 */
export function migrationReport(text, options = undefined) {
  requireString(text, "text", "migrationReport");
  const { protect = true, skipEnglish = false } = readOptions(options, ["protect", "skipEnglish"], "migrationReport");
  const settings = settingsFor(protect);

  const result = convert(text, LATIN_1995, LATIN_2026, { protect: settings, skipEnglish });
  const back = convert(result, LATIN_2026, LATIN_1995, { protect: settings, skipEnglish });
  let check = findings(text, LATIN_1995, settings);
  let spanList = text ? spans(text, settings) : [];
  if (skipEnglish) {
    spanList = withoutPassages(spanList, englishSpansUnits(text), ENGLISH);
    const kept = new Uint8Array(text.length);
    for (const [a, b, kind] of spanList) if (kind === ENGLISH) kept.fill(1, a, b);
    check = check.filter(([start, end]) => kept.subarray(start, end).includes(0));
  }
  const found = new Set(check.map(([start, end]) => `${start},${end}`));
  let words = 0;
  let changed = 0;
  let protectedSpans = 0;
  for (const [a, b, kind] of spanList) {
    if (kind === ENGLISH) {
      check.push([a, b, ENGLISH_SKIPPED, null]);
      continue;
    }
    if (kind !== null) {
      protectedSpans += 1;
      continue;
    }
    for (const match of wordMatches(text.slice(a, b), true)) {
      const word = match[0];
      if (onlyMarks(word)) continue;
      words += 1;
      const start = a + match.index;
      const end = start + word.length;
      const before = beforeWord(text, start);
      const neu = convertWord(word, LATIN_1995, LATIN_2026, null, true, before);
      const old = convertWord(word, LATIN_1995, LATIN_1995, null, true, before);
      if (neu !== old) changed += 1;
      if (found.has(`${start},${end}`)) continue;
      const again = convertWord(neu, LATIN_2026, LATIN_1995, null, true, before);
      if (again !== old) {
        check.push([start, end, ROUND_TRIP, again]);
      } else if (canonicalizeMarks(word.toLowerCase()).includes(S_TUTUQ_H)) {
        check.push([start, end, SEPARATOR, neu]);
      }
    }
  }
  check.sort(byFinding);
  return {
    words,
    changed,
    protected: protectedSpans,
    round_trip: back === convert(text, LATIN_1995, LATIN_1995, { protect: settings, skipEnglish }),
    rules_version: RULES_VERSION,
    check: inCodePoints(text, check),
    result,
  };
}

/** [start, end, NFC form] of each character with combining marks after it that NFC changes. */
function* decomposed(piece) {
  for (const match of piece.matchAll(COMBINING_RUN_RE)) {
    const composed = match[0].normalize("NFC");
    if (composed !== match[0]) yield [match.index, match.index + match[0].length, composed];
  }
}

function onlyMarks(word) {
  for (const ch of word) if (!MARKS.has(ch)) return false;
  return true;
}

/**
 * checkWord() of a word that conversion keeps, or keeps the start of (0.12.0):
 * ``kept`` is that part, with its marks as conversion writes them, and only
 * ``suffix`` is a word to check (see checks.py, _check_suffix).
 */
function checkSuffix(word, kept, suffix, orthography, lexicon, before) {
  if (orthography === LATIN_2026) kept = kept.replaceAll(TURNED_COMMA, TUTUQ);
  const part = word.slice(0, word.length - suffix.length);
  if (suffix) {
    const finding = checkWord(suffix, orthography, lexicon);
    if (finding !== null) {
      const [code, suggestion] = finding;
      if (code === MIXED_SCRIPT) {
        const folded = foldWord(word, before);
        return [code, folded !== word ? folded : null];
      }
      return [code, (orthography === CYRILLIC ? part : kept) + suggestion];
    }
  }
  if (part === kept || orthography === CYRILLIC) return null;
  // The two are as long: canonicalizeMarks writes one mark for one mark.
  const canonical = Array.from(part).some((ch, i) => ch !== kept[i] && CANONICAL_MARKS.has(ch));
  return [canonical ? WRONG_MARK : MARK_FORM, kept + suffix];
}

/**
 * [code, suggestion] for one word, or null; ``lexicon`` is for the suggestion
 * in Cyrillic, and ``before`` is the end of what comes before the word.
 */
function checkWord(word, orthography, lexicon = null, before = "") {
  if (onlyMarks(word)) return null;
  if (CASE_LOST_RE.test(word)) {
    const held = word.match(HELD_RE).values();
    const finding = checkWord(word.replace(HELD_RE, NO_CASE), orthography, lexicon, before);
    if (finding === null || finding[1] === null) return finding;
    return [finding[0], finding[1].replace(HELD_RE, () => held.next().value)];
  }
  const kind = wordClass(word);
  let script = orthography;
  if (orthography === CYRILLIC) {
    script = kind === LATIN_2026_WORD || kind === O_FORM_WORD ? LATIN_2026 : LATIN_1995;
  }
  const kept = keptAndSuffix(word, script, word, word.length, before);
  if (kept !== null) return checkSuffix(word, ...kept, orthography, lexicon, before);
  if (kind === CYRILLIC_WORD && hasLatinLetter(word)) {
    const folded = foldWord(word, before);
    return [MIXED_SCRIPT, folded !== word ? folded : null];
  }
  if (orthography === CYRILLIC) {
    if (kind !== LATIN_1995_WORD && kind !== LATIN_2026_WORD && kind !== O_FORM_WORD) return null;
    const code = kind === LATIN_1995_WORD ? LATIN_1995_WORD_FOUND : LATIN_2026_WORD_FOUND;
    return [code, convertWord(convertWord(word, LATIN_1995, LATIN_2026), LATIN_2026, CYRILLIC, lexicon)];
  }
  // before: 50 Гц is 50 Hz, a unit after a number (0.19.0).
  if (kind === CYRILLIC_WORD) return [CYRILLIC_WORD_FOUND, convertWord(word, CYRILLIC, orthography, null, false, before)];

  const fixes = LOOK_ALIKE_FIXES.get(orthography);
  const fixed = word.replace(LOOK_ALIKE_RE, (ch) => fixes.get(ch));
  let suggestion;
  if (orthography === LATIN_2026) {
    suggestion = convertWord(fixed, LATIN_1995, LATIN_2026);
  } else if ([LATIN_2026_WORD, O_FORM_WORD].includes(wordClass(fixed))) {
    // Through latin_2026 and back, so that an sh beside ş or ö stays sh.
    suggestion = convertWord(convertWord(fixed, LATIN_1995, LATIN_2026), LATIN_2026, LATIN_1995);
  } else {
    suggestion = convertWord(fixed, LATIN_1995, LATIN_1995);
  }
  // İ in lower case is i and a combining dot, so it comes out of the
  // conversion of a word as I and the dot: İ again in NFC (0.10.0).
  suggestion = suggestion.normalize("NFC");
  const low = canonicalizeMarks(word.toLowerCase());

  if (orthography === LATIN_2026 && (kind === LATIN_1995_WORD || low.includes(S_TUTUQ_H))) {
    return [LATIN_1995_WORD_FOUND, suggestion];
  }
  if (orthography === LATIN_1995 && NEW_LETTERS_RE.test(word)) return [LATIN_2026_WORD_FOUND, suggestion];
  if (fixed !== word) return [LOOK_ALIKE, suggestion];
  if (LETTER_FORMS_RE.test(word)) return [LETTER_FORM, suggestion];
  if (orthography === LATIN_2026 && (low.includes("sh") || low.includes("ch"))) return [DIGRAPH, suggestion];
  if (suggestion !== word) {
    // Compared in NFC, code point by code point, as Python's zip().
    const inNfc = word.normalize("NFC");
    const composed = Array.from(inNfc);
    const proposed = Array.from(suggestion);
    const changed = new Set();
    const n = Math.min(composed.length, proposed.length);
    for (let i = 0; i < n; i++) if (composed[i] !== proposed[i]) changed.add(composed[i]);
    if ([...changed].some((ch) => CANONICAL_MARKS.has(ch))) return [WRONG_MARK, suggestion];
    if ([...changed].some((ch) => MARKS.has(ch))) return [MARK_FORM, suggestion];
    // Only NFC changes the word: a compatibility character such as U+212A.
    if (inNfc !== word) return [DECOMPOSED, suggestion];
    // Else its case: a Greek capital that has no way back (0.13.0).
  }
  return null;
}
