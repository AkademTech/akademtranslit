// AkademTranslit -- Uzbek transliteration across three orthographies.
//
// The JavaScript port of the Python library akademtranslit (src/akademtranslit
// in the same repository). The public API is Python's __all__, in camelCase:
// positional arguments in Python's order, Python's keyword-only arguments in a
// last options object, and the same values ("latin_1995", "cyrillic", BCP 47
// tags). Python's ValueError is RangeError here; TypeError is TypeError.
//
// The port reproduces golden/golden-<version>.json byte for byte;
// test/golden.test.js checks every input and field.
//
// Only relative imports and no Node built-ins: the same files run in Node and
// in a browser (a module Worker).
//
// The table of stems for Latin -> Cyrillic, which Python uses by default, is
// not imported here: it is the module "akademtranslit/lexicon" (./lexicon.js),
// passed to convert(), toCyrillic(), validate() and validateCounts() as
// options.lexicon.

export const VERSION = "0.15.0";

export {
  CYRILLIC,
  CYRILLIC_ALPHABET,
  LATIN_1995,
  LATIN_1995_ALPHABET,
  LATIN_2026,
  LATIN_2026_ALPHABET,
  REFORM_PAIRS,
  RULES_VERSION,
  SCRIPTS,
  TURNED_COMMA,
  TUTUQ,
} from "./tables.js";
export { Protect, segments } from "./protect.js";
export { convert, convertDetailed, convertName, detectScript, toAscii, toCyrillic, toLatin } from "./convert.js";
export { REASONS, Word } from "./detailed.js";
export { russianSpans } from "./russian.js";
export { englishSpans } from "./english.js";
export { cyrillicLanguage, scriptClass } from "./detection.js";
export { foldCyrillic, isCyrillic, normalize } from "./normalize.js";
export { foldHomoglyphs, homoglyphSpans, scriptSpans } from "./scripts.js";
export { hyphenate, syllables } from "./hyphenation.js";
export { migrationReport, validate, validateCounts } from "./checks.js";
export { normalizeApostrophes } from "./apostrophes.js";
export { sortKey } from "./collation.js";
export { scriptForTag, tagForScript } from "./tags.js";
