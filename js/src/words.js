// The texts of a document read, and words in them replaced (0.14.0). A port of
// src/akademtranslit/words.py; the docstrings there are the documentation.
// documents.js uses it.

import { INVISIBLE_CLASS } from "./apostrophes.js";
import { LETTER_RE, Rewriting, hasWords } from "./parts.js";
import { settingsFor, spans } from "./protect.js";
import { words as wordsOf } from "./rules.js";
import { isAlnum, isMark, repr, strip, typeName } from "./unicode.js";

const INVISIBLE_RE = new RegExp(`^${INVISIBLE_CLASS}$`, "u");
// A control character, half of a surrogate pair, or what ends a line or is no character.
const NOT_IN_A_LINE_RE = /[\p{Cc}\p{Cs}\u2028\u2029\uFFFE\uFFFF]/u;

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
 * In the place of a Conversion: ``table``, a Map of word -> what is written
 * for it. A word is cut as suggest_spelling of Python cuts it.
 */
export class Replacement extends Rewriting {
  constructor(table) {
    super();
    this.deleted = false;
    this.table = table;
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
      for (const match of wordsOf(between, true)) {
        words += 1;
        const [word] = match;
        const start = a + match.index;
        const written = this.table.get(word);
        if (written === undefined || !isWhole(whole, start, start + word.length)) continue;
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

/** The ``words`` argument of replaceInDocument(), read: a Map, without the words that are to stay as they are. */
export function readReplacements(words) {
  const prototype = words !== null && typeof words === "object" ? Object.getPrototypeOf(words) : undefined;
  if (prototype === undefined || (prototype !== null && Object.getPrototypeOf(prototype) !== null)) {
    throw new TypeError(`words must be a plain object, word -> string, not ${typeName(words)}`);
  }
  const out = new Map();
  for (const [word, written] of Object.entries(words)) {
    const name = "what is written for a word";
    if (typeof written !== "string") throw new TypeError(`${name} must be a string, not ${typeName(written)}`);
    if (!strip(word) || !strip(written)) {
      throw new RangeError(`${strip(word) ? name : "a word"} must not be empty: ${repr(word)}: ${repr(written)}`);
    }
    if (NOT_IN_A_LINE_RE.test(written)) {
      throw new RangeError(`${name} must have no line end and no control character: ${repr(written)}`);
    }
    if (word !== written) out.set(word, written);
  }
  return out;
}
