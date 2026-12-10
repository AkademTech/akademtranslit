// Closed-set answers about which script, and which Cyrillic, a text is in.
// A port of src/akademtranslit/detection.py.

import { CYRILLIC_CLASS } from "./rules.js";
import { LATIN_LETTER_CLASS, LATIN_LETTER_RANGES, isLatinLetter, requireString } from "./unicode.js";

// The Latin letters (Python's _is_latin_letter) are in unicode.js since 0.5.0,
// where rules.js (foreignWord) reads them too without importing this module,
// which imports rules.js. They are exported from here as before.
export { LATIN_LETTER_CLASS, LATIN_LETTER_RANGES, isLatinLetter };

const CYRILLIC_LETTER_RE = new RegExp(`^(?=\\p{L})${CYRILLIC_CLASS}$`, "u");
const ANY_LATIN_LETTER_RE = new RegExp(LATIN_LETTER_CLASS, "u");
const ANY_CYRILLIC_LETTER_RE = new RegExp(`(?=\\p{L})${CYRILLIC_CLASS}`, "u");

const UZBEK_LETTERS_RE = /[ўқғҳЎҚҒҲ]/u;
const RUSSIAN_LETTERS_RE = /[щыЩЫ]/u;

/** A letter in U+0400-U+052F (one code point). */
export function isCyrillicLetter(ch) {
  return CYRILLIC_LETTER_RE.test(ch);
}

/** Return "latin", "cyrillic" or "mixed" -- always one of the three. */
export function scriptClass(text) {
  requireString(text, "text", "scriptClass");
  // Python stops at the first character that makes the text mixed; whether a
  // kind of letter occurs at all is the same question.
  const cyrillic = ANY_CYRILLIC_LETTER_RE.test(text);
  const latin = ANY_LATIN_LETTER_RE.test(text);
  if (cyrillic && latin) return "mixed";
  return cyrillic ? "cyrillic" : "latin";
}

/** Return "uz", "ru", "mixed" or "unknown" for Cyrillic text. */
export function cyrillicLanguage(text) {
  requireString(text, "text", "cyrillicLanguage");
  const uzbek = UZBEK_LETTERS_RE.test(text);
  const russian = RUSSIAN_LETTERS_RE.test(text);
  if (uzbek && russian) return "mixed";
  if (uzbek) return "uz";
  if (russian) return "ru";
  return "unknown";
}
