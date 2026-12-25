// The texts of a document read, and words in them replaced (0.14.0). A port of
// src/akademtranslit/words.py; the docstrings there are the documentation.
// documents.js uses it.

import { APOS_CLASS, INVISIBLE_CLASS } from "./apostrophes.js";
import { nfcBounds } from "./detailed.js";
import { LETTER_RE, Rewriting, hasWords } from "./parts.js";
import { settingsFor, spans } from "./protect.js";
import { words as wordsOf } from "./rules.js";
import { isAlnum, isMark, repr, strip, typeName } from "./unicode.js";

const INVISIBLE_RE = new RegExp(`^${INVISIBLE_CLASS}$`, "u");
const MARK_RE = new RegExp(APOS_CLASS, "gu");
// A control character, half of a surrogate pair, or what ends a line or is no character.
const NOT_IN_A_LINE_RE = /[\p{Cc}\p{Cs}\u2028\u2029\uFFFE\uFFFF]/u;

const composed = (text) => text.normalize("NFC");
/** Every apostrophe mark as one of them; each is one UTF-16 unit. */
const oneMark = (text) => text.replace(MARK_RE, "'");
/** ``word`` as all its spellings are that differ in an apostrophe or in a letter written as two characters. */
const alikeOf = (word) => oneMark(composed(word));

/** In the place of a Conversion: nothing changes, the texts are kept. */
export class Reading extends Rewriting {
  constructor() {
    super();
    this.deleted = false;
    this.collects = true;
    this.texts = [];
  }
}

/**
 * In the place of a Conversion: ``table``, what readReplacements() gives. A
 * word is cut as suggest_spelling of Python cuts it.
 */
export class Replacement extends Rewriting {
  constructor(table) {
    super();
    this.deleted = false;
    [this.exact, this.alike] = table;
    this.settings = settingsFor(true);
    this.replaced = new Map(); // word -> how many times, those that are counted
  }

  changes(whole, ends, counted = true) {
    if (!hasWords(whole)) return [];
    const out = [];
    let words = 0;
    let piece = 0;
    for (const [a, b, kind] of spans(whole, this.settings)) {
      const between = whole.slice(a, b);
      if (kind !== null) {
        if (LETTER_RE.test(between)) words += 1;
        continue;
      }
      for (const [from, to] of wordPlaces(between)) {
        words += 1;
        const word = between.slice(from, to);
        const start = a + from;
        const written = this.exact.get(word) ?? this.alike.get(alikeOf(word)) ?? null;
        if (written === null || written === word || !isWhole(whole, start, a + to)) continue;
        if (counted) {
          this.changed += 1;
          this.replaced.set(word, (this.replaced.get(word) ?? 0) + 1);
        }
        piece = this.put(out, ends, piece, start, word, written);
      }
    }
    if (counted) {
      this.words += words;
      if (words > 0) this.paragraphs += 1;
    }
    return out;
  }

  uncount(whole, found) {
    super.uncount(whole, found);
    for (const [a, b] of found) {
      const word = whole.slice(a, b);
      const times = this.replaced.get(word) - 1;
      if (times) this.replaced.set(word, times);
      else this.replaced.delete(word);
    }
  }

  /** The word and what is written for it with one apostrophe mark, and the function that composes a part. */
  reading(text, result) {
    return [oneMark(text), oneMark(result), composed];
  }
}

/** [start, end] of each word of ``piece``, which is read composed (see words.py, _word_places). */
function wordPlaces(piece) {
  const read = composed(piece);
  const places = wordsOf(read, true).map((match) => [match.index, match.index + match[0].length]);
  if (read === piece) return places;
  const bounds = nfcBounds(piece, read);
  // A place that is not there is inside a character of the text.
  return places.filter(([start, end]) => bounds.has(start) && bounds.has(end)).map(([start, end]) => [bounds.get(start), bounds.get(end)]);
}

/** The character of ``text`` that ends at ``at``, or "" at its start. */
function before(text, at) {
  const pair = at > 1 ? text.codePointAt(at - 2) : 0;
  return text.slice(pair > 0xffff ? at - 2 : Math.max(at - 1, 0), at);
}

/** The character of ``text`` that begins at ``at``, or "" at its end. */
const after = (text, at) => (at < text.length ? String.fromCodePoint(text.codePointAt(at)) : "");

/** False if the word text[start:end] is a part of a longer one (see words.py, _is_whole). */
function isWhole(text, start, end) {
  const inside = (ch) => ch !== "" && (ch === "_" || isAlnum(ch) || isMark(ch));
  let ch = before(text, start);
  while (ch !== "" && INVISIBLE_RE.test(ch)) {
    start -= ch.length;
    ch = before(text, start);
  }
  if (inside(ch)) return false;
  ch = after(text, end);
  while (ch !== "" && INVISIBLE_RE.test(ch)) {
    end += ch.length;
    ch = after(text, end);
  }
  return !inside(ch);
}

/**
 * The ``words`` argument of replaceInDocument(), read: [exact, alike], two
 * Maps (see words.py, replacements): the words as they were given, and as
 * alikeOf() writes them, without those that are to stay as they are; null
 * where two of the words are one there and are to be written differently.
 */
export function readReplacements(words) {
  const prototype = words !== null && typeof words === "object" ? Object.getPrototypeOf(words) : undefined;
  if (prototype === undefined || (prototype !== null && Object.getPrototypeOf(prototype) !== null)) {
    throw new TypeError(`words must be a plain object, word -> string, not ${typeName(words)}`);
  }
  const exact = new Map();
  const alike = new Map();
  for (const [word, written] of Object.entries(words)) {
    const name = "what is written for a word";
    if (typeof written !== "string") throw new TypeError(`${name} must be a string, not ${typeName(written)}`);
    if (!strip(word) || !strip(written)) {
      throw new RangeError(`${strip(word) ? name : "a word"} must not be empty: ${repr(word)}: ${repr(written)}`);
    }
    if (NOT_IN_A_LINE_RE.test(written)) {
      throw new RangeError(`${name} must have no line end and no control character: ${repr(written)}`);
    }
    exact.set(word, written);
    if (word === written) continue;
    const key = alikeOf(word);
    alike.set(key, !alike.has(key) || alike.get(key) === written ? written : null);
  }
  return [exact, alike];
}
