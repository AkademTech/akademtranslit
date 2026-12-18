// Cross-script normalization -- one search key for all three orthographies.
// A port of src/akademtranslit/normalize.py; see the docstring there.

import { CYRILLIC_CLASS, cyrillicWordToLatin1995, mapRuns } from "./rules.js";
import { APOSTROPHE_VARIANTS, TURNED_COMMA, TUTUQ } from "./tables.js";
import { requireString, strip } from "./unicode.js";

// Residual Cyrillic fold, applied after the real transliteration has run.
// Anything in U+0400-U+052F that it does not cover is dropped.
export const CYRILLIC_FOLD = new Map([
  ["а", "a"], ["б", "b"], ["в", "v"], ["г", "g"], ["д", "d"], ["е", "e"], ["ё", "yo"],
  ["ж", "j"], ["з", "z"], ["и", "i"], ["й", "y"], ["к", "k"], ["л", "l"], ["м", "m"],
  ["н", "n"], ["о", "o"], ["п", "p"], ["р", "r"], ["с", "s"], ["т", "t"], ["у", "u"],
  ["ф", "f"], ["х", "x"], ["ц", "ts"], ["ч", "ch"], ["ш", "sh"], ["щ", "sh"],
  ["ъ", ""], ["ы", "i"], ["ь", ""], ["э", "e"], ["ю", "yu"], ["я", "ya"],
  // Uzbek-specific letters, folded to their bare Latin base.
  ["ў", "o"], ["ғ", "g"], ["қ", "q"], ["ҳ", "h"],
  // Homoglyphs from neighbouring Cyrillic orthographies.
  ["ј", "j"], ["і", "i"], ["ї", "i"], ["є", "e"], ["ѓ", "g"], ["ќ", "k"],
]);

// The reformed letters, folded to the same base the Cyrillic table produces.
export const LATIN_2026_FOLD = new Map([
  ["ş", "sh"],
  ["ç", "ch"],
  ["ğ", "g"],
  ["ö", "o"],
  // The other input forms (LATIN_2026_INPUT_ALIASES).
  [String.fromCodePoint(0x014d), "o"], // o with macron
  [String.fromCodePoint(0x01d2), "o"], // o with caron
  [String.fromCodePoint(0x0219), "sh"], // s with comma below
]);

// The letters of neighbouring Cyrillic alphabets that neither the
// transliterator nor CYRILLIC_FOLD has (0.10.0; see normalize.py). normalize()
// folds them before CYRILLIC_FOLD, which drops them; foldCyrillic() does not
// change.
export const CYRILLIC_LETTERS = new Map([
  // Karakalpak, Kazakh, Kyrgyz, Tatar, Bashkir.
  ["ә", "a"], ["ө", "o"], ["ү", "u"], ["ұ", "u"], ["ң", "n"], ["һ", "h"],
  ["җ", "j"], ["ҙ", "z"], ["ҫ", "s"], ["ҡ", "q"],
  // Tajik.
  ["ӣ", "i"], ["ӯ", "u"], ["ҷ", "j"],
  // Ukrainian and Belarusian.
  ["ґ", "g"],
  // Serbian.
  ["ђ", "d"], ["љ", "lj"], ["њ", "nj"], ["ћ", "c"], ["џ", "dz"],
  // е and и with a grave accent: NFKC makes one letter of the two.
  ["ѐ", "e"], ["ѝ", "i"],
]);

// The Latin letters that NFKD does not take apart into an ASCII letter and a
// mark (0.10.0).
export const LATIN_LETTERS = new Map([
  ["ı", "i"], ["ø", "o"], ["æ", "ae"], ["œ", "oe"], ["ß", "ss"], ["đ", "d"], ["ð", "d"],
  ["þ", "th"], ["ł", "l"], ["ħ", "h"], ["ŋ", "n"], ["ĸ", "k"], ["ŧ", "t"],
  // Azerbaijani, the same letter as the Cyrillic ә.
  ["ə", "a"],
]);

// The combining diacritical marks but U+034F, which is invisible (see
// normalize.py, _DIACRITICS_RE).
const DIACRITICS_RE = /[\u0300-\u034e\u0350-\u036f]/gu;

const MARKS_RE = new RegExp(
  "[" + [...new Set([...APOSTROPHE_VARIANTS, TURNED_COMMA, TUTUQ])].join("") + "]",
  "gu",
);

// U+00B4 ACUTE ACCENT, the one apostrophe variant that NFKC decomposes.
const ACUTE_ACCENT = "´";

const CYRILLIC_ANY_RE = new RegExp(CYRILLIC_CLASS, "gu");
const CYRILLIC_TEST_RE = new RegExp(CYRILLIC_CLASS, "u");
const LATIN_2026_FOLD_RE = new RegExp("[" + [...LATIN_2026_FOLD.keys()].join("") + "]", "gu");
const CYRILLIC_LETTERS_RE = new RegExp("[" + [...CYRILLIC_LETTERS.keys()].join("") + "]", "gu");
const LATIN_LETTERS_RE = new RegExp("[" + [...LATIN_LETTERS.keys()].join("") + "]", "gu");
const NON_ALNUM_RE = /[^a-z0-9]/gu;
const SPACES_RE = / +/g; // after NON_ALNUM_RE only ASCII spaces are left

/** Fold Cyrillic characters to Latin; pass everything else through. */
export function foldCyrillic(text) {
  requireString(text, "text", "foldCyrillic");
  return text.replace(CYRILLIC_ANY_RE, (ch) => CYRILLIC_FOLD.get(ch) ?? "");
}

/** Fold the reformed letters to their latin_1995-shaped bases. */
export function foldLatin2026(text) {
  return text.replace(LATIN_2026_FOLD_RE, (ch) => LATIN_2026_FOLD.get(ch));
}

/**
 * Return the cross-script match key for ``text``. A letter that Uzbek does not
 * have becomes the ASCII letter nearest to it (0.10.0): José gives jose,
 * Нөкис and Nókis give nokis.
 */
export function normalize(text) {
  requireString(text, "text", "normalize");
  if (!text || !strip(text)) return "";
  // U+00B4 is an apostrophe variant, but NFKC would turn it into a space and
  // a combining accent. Make it a mark first.
  text = text.replaceAll(ACUTE_ACCENT, TUTUQ);
  text = text.normalize("NFKC");
  text = text.toLowerCase();
  // A mark that NFKC leaves on its own (a stress mark, the dot of İ in lower
  // case) goes before the words are read: it splits none.
  text = text.replace(DIACRITICS_RE, "");
  // The words as 0.6.0 read them, quote marks included: the key does not
  // change in a patch release.
  if (CYRILLIC_TEST_RE.test(text)) text = mapRuns(text, cyrillicWordToLatin1995);
  text = text.replace(MARKS_RE, "");
  text = foldLatin2026(text);
  text = text.replace(CYRILLIC_LETTERS_RE, (ch) => CYRILLIC_LETTERS.get(ch));
  text = text.replace(CYRILLIC_ANY_RE, (ch) => CYRILLIC_FOLD.get(ch) ?? "");
  // No Cyrillic is left, so NFKD cannot take й or ў apart; the Uzbek ş ç ğ ö
  // are read by now.
  text = text.normalize("NFKD").replace(DIACRITICS_RE, "");
  text = text.replace(LATIN_LETTERS_RE, (ch) => LATIN_LETTERS.get(ch));
  text = text.replace(NON_ALNUM_RE, " ");
  // Python: \s+ -> " ", then strip(); only ASCII spaces remain at this point.
  return strip(text.replace(SPACES_RE, " "));
}

/** True if ``text`` contains any character in U+0400-U+052F. */
export function isCyrillic(text) {
  requireString(text, "text", "isCyrillic");
  return CYRILLIC_TEST_RE.test(text);
}
