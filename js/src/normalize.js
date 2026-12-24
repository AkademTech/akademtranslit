// Cross-script normalization -- one search key for all three orthographies.
// A port of src/akademtranslit/normalize.py; see the docstring there.

import { CYRILLIC_CLASS, cyrillicWordToLatin1995, mapRuns } from "./rules.js";
import { APOSTROPHE_VARIANTS, CYRILLIC_FIRST, CYRILLIC_LAST, TURNED_COMMA, TUTUQ } from "./tables.js";
import { isAlpha, isUpper, requireString, strip } from "./unicode.js";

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

// The letters of other living Cyrillic alphabets that neither the
// transliterator nor CYRILLIC_FOLD has, and that are not a letter and a mark
// (0.10.0; see normalize.py). normalize() folds them before CYRILLIC_FOLD,
// which drops them; foldCyrillic() does not change.
export const CYRILLIC_LETTERS = new Map([
  // Karakalpak, Kazakh, Kyrgyz, Tatar, Bashkir; Mongolian, Buryat, Tuvan,
  // Kalmyk, Yakut.
  ["ә", "a"], ["ө", "o"], ["ү", "u"], ["ұ", "u"], ["ң", "n"], ["һ", "h"],
  ["җ", "j"], ["ҙ", "z"], ["ҫ", "s"], ["ҡ", "q"],
  // Tajik; Khakas; Azerbaijani.
  ["ҷ", "j"], ["ӌ", "j"], ["ҹ", "j"], ["ҝ", "g"],
  // Yakut, Altai, Mari.
  ["ҕ", "g"], ["ҥ", "n"],
  // Ukrainian and Belarusian.
  ["ґ", "g"],
  // Serbian and Macedonian.
  ["ђ", "d"], ["љ", "lj"], ["њ", "nj"], ["ћ", "c"], ["џ", "dz"], ["ѕ", "dz"],
  // Ossetian.
  ["ӕ", "ae"],
  // Abkhaz; ҧ is the older form of ԥ.
  ["ӷ", "g"], ["ӡ", "dz"], ["ҟ", "q"], ["ԥ", "p"], ["ҧ", "p"], ["ҭ", "t"], ["ҵ", "ts"],
  ["ҽ", "ch"], ["ҿ", "ch"], ["ҩ", "o"],
  // Kurdish; Juhuri.
  ["ԛ", "q"], ["ԝ", "w"], ["ԧ", "h"],
  // Siberia, the Far East and the North.
  ["ӄ", "q"], ["ӈ", "n"], ["ӊ", "n"], ["ԩ", "n"], ["ӎ", "m"], ["ҏ", "r"], ["ӆ", "l"],
  ["ԓ", "l"], ["ԯ", "l"], ["ҋ", "y"], ["ԑ", "e"], ["ӻ", "g"], ["ӽ", "x"], ["ӿ", "x"],
]);

/**
 * The lowercase Cyrillic letters that are a letter and a mark (NFD), each with
 * that letter (0.10.0; see normalize.py, _cyrillic_bases): ӑ ӗ ӧ ӱ ӣ ѐ... Not
 * those that CYRILLIC_FOLD reads whole, й ё ў ї ѓ ќ.
 */
function cyrillicBases() {
  const bases = new Map();
  for (let cp = CYRILLIC_FIRST; cp <= CYRILLIC_LAST; cp++) {
    const ch = String.fromCodePoint(cp);
    const [base] = ch.normalize("NFD");
    if (base !== ch && ch === ch.toLowerCase() && !CYRILLIC_FOLD.has(ch)) bases.set(ch, base);
  }
  return bases;
}

// What normalize() reads: CYRILLIC_LETTERS and the letters with a mark, whose
// letter may be in CYRILLIC_LETTERS itself (ӛ is ә and a mark, so a).
const CYRILLIC_LETTERS_FOLD = new Map([
  ...CYRILLIC_LETTERS,
  ...[...cyrillicBases()].map(([ch, base]) => [ch, CYRILLIC_LETTERS.get(base) ?? base]),
]);

// The Latin letters that NFKD does not take apart into an ASCII letter and a
// mark (0.10.0; see normalize.py for the letters of Latin Extended-B and IPA
// Extensions that are not here, and are a space).
export const LATIN_LETTERS = new Map([
  ["ı", "i"], ["ø", "o"], ["æ", "ae"], ["œ", "oe"], ["ß", "ss"], ["đ", "d"], ["ð", "d"],
  ["þ", "th"], ["ł", "l"], ["ħ", "h"], ["ŋ", "n"], ["ĸ", "k"], ["ŧ", "t"],
  // Azerbaijani, the same letter as the Cyrillic ә.
  ["ə", "a"],
  // Latin Extended-B; ⱥ and ⱦ are there as capitals only.
  ["ⱥ", "a"], ["ⱦ", "t"], ["ƀ", "b"], ["ƃ", "b"], ["ƈ", "c"], ["ƌ", "d"], ["ƒ", "f"], ["ƙ", "k"], ["ƚ", "l"],
  ["ƞ", "n"], ["ƥ", "p"], ["ƭ", "t"], ["ƴ", "y"], ["ƶ", "z"], ["ƿ", "w"], ["ǝ", "e"],
  ["ǥ", "g"], ["ȣ", "ou"], ["ȥ", "z"], ["ȼ", "c"], ["ȿ", "s"], ["ɀ", "z"], ["ɇ", "e"],
  ["ɉ", "j"], ["ɋ", "q"], ["ɍ", "r"], ["ɏ", "y"],
  // IPA Extensions.
  ["ɐ", "a"], ["ɑ", "a"], ["ɓ", "b"], ["ɔ", "o"], ["ɖ", "d"], ["ɗ", "d"], ["ɛ", "e"],
  ["ɜ", "e"], ["ɠ", "g"], ["ɡ", "g"], ["ɣ", "g"], ["ɦ", "h"], ["ɨ", "i"], ["ɩ", "i"],
  ["ɪ", "i"], ["ɫ", "l"], ["ɬ", "l"], ["ɱ", "m"], ["ɲ", "n"], ["ɵ", "o"], ["ɽ", "r"],
  ["ʀ", "r"], ["ʂ", "s"], ["ʃ", "sh"], ["ʈ", "t"], ["ʉ", "u"], ["ʊ", "u"], ["ʋ", "v"],
  ["ʒ", "z"], ["ʝ", "j"],
  // The Latin alphabets of the Turkic languages in the 1920s and 1930s, and
  // the Uyghur one of 1965-1982.
  ["ƣ", "g"], ["ʙ", "b"], ["ꞑ", "n"], ["ⱨ", "h"], ["ⱪ", "k"], ["ⱬ", "z"],
]);

// The combining diacritical marks but U+034F, which is invisible (see
// normalize.py, _DIACRITICS_RE).
const DIACRITICS_RE = /[\u0300-\u034e\u0350-\u036f]/gu;

/**
 * The signs of romanization and of stress, and the letters of the glottal stop
 * and of ayn, that go as the marks do, without a space (0.10.0; see
 * normalize.py, _SIGNS). U+02B9 PRIME is an apostrophe variant already.
 */
export const SIGNS = new Set([
  "\u{2BE}", // right half ring: hamza
  "\u{2BF}", // left half ring: ayn
  "\u{2BD}", // reversed comma: ayn; Greek, Armenian
  "\u{2C0}", // modifier glottal stop: hamza
  "\u{2C1}", // modifier reversed glottal stop: ayn
  "\u{294}", // glottal stop: hamza
  "\u{295}", // pharyngeal voiced fricative: ayn
  "\u{241}", // capital glottal stop
  "\u{242}", // small glottal stop
  "\u{2BA}", // modifier double prime
  "\u{2032}", // prime
  "\u{2033}", // double prime
  "\u{2C8}", // high vertical line: stress
  "\u{2CC}", // low vertical line: secondary stress
]);

const NOT_IN_KEY_RE = new RegExp(
  "[" + [...new Set([...APOSTROPHE_VARIANTS, TURNED_COMMA, TUTUQ, ...SIGNS])].join("") + "]",
  "gu",
);

// U+00B4 ACUTE ACCENT, the one apostrophe variant that NFKC decomposes.
const ACUTE_ACCENT = "´";

const CYRILLIC_ANY_RE = new RegExp(CYRILLIC_CLASS, "gu");
const CYRILLIC_TEST_RE = new RegExp(CYRILLIC_CLASS, "u");
const LATIN_2026_FOLD_RE = new RegExp("[" + [...LATIN_2026_FOLD.keys()].join("") + "]", "gu");
const CYRILLIC_LETTERS_RE = new RegExp("[" + [...CYRILLIC_LETTERS_FOLD.keys()].join("") + "]", "gu");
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
 * Нөкис and Nókis give nokis, чӑваш gives chavash. The signs ʾ ʿ ʽ ˀ ˁ ʔ ʕ Ɂ ɂ
 * ʹ ʺ ′ ″ ˈ ˌ go as the apostrophes do: Qurʾān and Qurʔān give quran.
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
  text = text.replace(NOT_IN_KEY_RE, "");
  text = foldLatin2026(text);
  text = text.replace(CYRILLIC_LETTERS_RE, (ch) => CYRILLIC_LETTERS_FOLD.get(ch));
  text = text.replace(CYRILLIC_ANY_RE, (ch) => CYRILLIC_FOLD.get(ch) ?? "");
  // No Cyrillic is left, so NFKD cannot take й or ў apart; the Uzbek ş ç ğ ö
  // are read by now.
  text = text.normalize("NFKD").replace(DIACRITICS_RE, "");
  text = text.replace(LATIN_LETTERS_RE, (ch) => LATIN_LETTERS.get(ch));
  text = text.replace(NON_ALNUM_RE, " ");
  // Python: \s+ -> " ", then strip(); only ASCII spaces remain at this point.
  return strip(text.replace(SPACES_RE, " "));
}

// What toAscii() writes for a Cyrillic letter that the conversion to Latin has
// left (0.12.0), as the key has it; ӏ and ҍ are signs, as ъ and ь are.
const ASCII_CYRILLIC = new Map([
  // A letter and a mark is a Cyrillic letter in that map: ӑ is а, so a.
  ...[...CYRILLIC_LETTERS_FOLD].map(([ch, letter]) => [ch, CYRILLIC_FOLD.get(letter) ?? letter]),
  ...CYRILLIC_FOLD,
  ["ӏ", ""],
  ["ҍ", ""],
]);

/** What toAscii() writes for a letter that it cannot write in ASCII (0.12.0). */
export const LOST_LETTER = "?";

/**
 * ``text`` with the letters of ``table``, lowercase, in either case. A capital
 * that becomes two letters is written by the characters around it, as
 * ASCII_CAPITALS are (see normalize.py, _cased_letters).
 */
function casedLetters(text, table) {
  const chars = Array.from(text);
  return chars
    .map((ch, i) => {
      const same = table.get(ch);
      if (same !== undefined) return same;
      const lower = table.get(ch.toLowerCase());
      if (lower === undefined) return ch;
      const besideACapital = (i > 0 && isUpper(chars[i - 1])) || (i + 1 < chars.length && isUpper(chars[i + 1]));
      return besideACapital ? lower.toUpperCase() : lower.slice(0, 1).toUpperCase() + lower.slice(1);
    })
    .join("");
}

const NOT_ASCII_RE = /[^\x00-\x7F]/gu;

/**
 * The last step of toAscii() (0.12.0): ``text``, converted to Latin and without
 * its apostrophes, in ASCII. A letter that Uzbek does not have is the letter
 * normalize() writes for it, in its own case; one in no table there is
 * LOST_LETTER; what is no letter, and the signs of SIGNS, are removed. See
 * normalize.py, ascii_letters.
 */
export function asciiLetters(text) {
  text = casedLetters(text, ASCII_CYRILLIC).normalize("NFKD").replace(DIACRITICS_RE, "");
  text = casedLetters(text, LATIN_LETTERS);
  return text.replace(NOT_ASCII_RE, (ch) => (isAlpha(ch) && !SIGNS.has(ch) ? LOST_LETTER : ""));
}

/** True if ``text`` contains any character in U+0400-U+052F. */
export function isCyrillic(text) {
  requireString(text, "text", "isCyrillic");
  return CYRILLIC_TEST_RE.test(text);
}
