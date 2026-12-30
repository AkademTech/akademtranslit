// Type declarations for akademtranslit, the JavaScript port of the Python
// library. Written by hand; test/api.test.js checks that every export is here.
//
// Errors: where the Python library raises ValueError, the port throws
// RangeError; where it raises TypeError, the port throws TypeError. The port
// also throws TypeError for text that is not a string, for an unknown option
// and for options that are not an object (Python: an unexpected keyword
// argument).
//
// Indices (validate, homoglyphSpans, migrationReport().check) count code
// points, as Python's do -- not UTF-16 units: "\u{1F600}a" has "a" at 1.

/** One of the three orthographies. */
export type Script = "cyrillic" | "latin_1995" | "latin_2026";

/**
 * An orthography, or a BCP 47 language tag for one: "uz-Cyrl",
 * "uz-Latn-1995", "uz-Latn-2026" (also "uz-1995", "uz-2026"; any case, "-" or
 * "_"). "uz" and "uz-Latn" are read as latin_1995 in 0.x (see scriptForTag).
 */
export type Orthography = Script | (string & {});

/** A source orthography: "auto" reads each word in the orthography it shows. */
export type Source = Orthography | "auto";

/** The kinds of protected span, in order of precedence. */
export type SpanKind = "url" | "email" | "doi" | "markup" | "placeholder" | "path" | "term" | "token";

/** The kind scriptSpans() gives a word. */
export type WordKind = "cyrillic" | "latin_1995" | "latin_2026" | "latin" | "mixed";

/** The codes of validate(), in the order of the documentation. */
export type ValidateCode =
  | "invisible"
  | "decomposed"
  | "mixed-script"
  | "cyrillic-word"
  | "latin-1995-word"
  | "latin-2026-word"
  | "look-alike"
  | "letter-form"
  | "digraph"
  | "wrong-mark"
  | "mark-form";

/** The codes of migrationReport().check: validate's and two more; with skipEnglish, that of what is kept (0.18.0). */
export type MigrationCode = ValidateCode | "round-trip" | "separator" | "english-skipped";

/** One finding: text.slice by code points [start, end) is what was found. */
export type Finding<Code extends string = ValidateCode> = [
  start: number,
  end: number,
  code: Code,
  suggestion: string | null,
];

/** The options of new Protect(): Python's keyword arguments. */
export interface ProtectOptions {
  urls?: boolean;
  emails?: boolean;
  dois?: boolean;
  placeholders?: boolean;
  markup?: boolean;
  paths?: boolean;
  tokens?: boolean;
  /**
   * Names to keep as they are, matched exactly, as whole words or followed by
   * an Uzbek suffix, which is converted (0.5.0). Not one string.
   */
  terms?: Iterable<string>;
  /**
   * Match the terms in any case, as Python's re.IGNORECASE does (0.5.0; Python's
   * case_insensitive), but as whole words only: a suffix follows a term only in
   * the case it is given in (0.5.1).
   */
  caseInsensitive?: boolean;
}

/**
 * Which spans segments() and the conversion functions protect. Every kind is
 * on by default. Immutable (frozen).
 * @throws {TypeError} terms is a string, or holds something else than strings.
 * @throws {RangeError} a term is empty.
 */
export declare class Protect {
  constructor(options?: ProtectOptions);
  readonly urls: boolean;
  readonly emails: boolean;
  readonly dois: boolean;
  readonly placeholders: boolean;
  readonly markup: boolean;
  readonly paths: boolean;
  readonly tokens: boolean;
  readonly terms: readonly string[];
  /** The terms match in any case (0.5.0). */
  readonly caseInsensitive: boolean;
  /** True if other is a Protect with the same settings (Python's ==). */
  equals(other: unknown): boolean;
  toString(): string;
  /** Protects nothing. */
  static readonly NONE: Protect;
}

/** The protect argument: true (every kind, the default), false (none) or a Protect. */
export type ProtectArgument = boolean | Protect;

/** The options of the functions that take Python's keyword-only protect. */
export interface ProtectOption {
  protect?: ProtectArgument;
}

/**
 * The table of stems for Latin -> Cyrillic: `lexicon` from
 * "akademtranslit/lexicon", which index.js does not load. Python uses it by
 * default (lexicon=True); the port, when it is passed.
 */
export interface Lexicon {
  /** The number of stems. */
  readonly size: number;
  /** The data it was made from. */
  readonly source: string;
  /** The first parts of compound words, after which a stem is found too (0.5.0). */
  readonly prefixes: readonly string[];
  /**
   * Proper names found whole before the stems, as [latin, cyrillic] (0.8.0),
   * and the Cyrillic before a suffix, if that is another (0.15.0). One in
   * lowercase is found in any case.
   */
  readonly names: readonly (readonly [latin: string, cyrillic: string, beforeSuffix?: string])[];
  /**
   * The roots of terms, found inside a word too, after the stems (0.17.0):
   * three parts of a regular expression, what stands before the root, the root
   * and what stands after it, and the root in Cyrillic.
   */
  readonly families: readonly (readonly [before: string, root: string, after: string, cyrillic: string])[];
  /** The Cyrillic of a latin_1995 stem, alone and before a suffix, or null. */
  get(stem: string): [alone: string, beforeSuffix: string] | null;
  /** Every entry, in the order of the stems; suffixesOnly: the stem is found only alone or before suffixes. */
  items(): [stem: string, alone: string, beforeSuffix: string, suffixesOnly: boolean][];
}

/** The options of the functions that write Cyrillic: protect, and the table of stems (none by default). */
export interface LexiconOption extends ProtectOption {
  lexicon?: Lexicon | null | false;
}

/**
 * The options of convert(), toLatin() and toCyrillic() (0.8.0): fold, true to
 * run foldHomoglyphs on the text outside the protected spans first (default false).
 */
export interface FoldOption {
  fold?: boolean;
}

/**
 * The options of convert(), toLatin() and toCyrillic() (0.9.0): dates, false
 * to keep the separator after the number of a year or a day of the month as
 * the source has it (default true: as the target writes it).
 */
export interface DatesOption {
  dates?: boolean;
}

/**
 * The option of convert(), convertDetailed() and toLatin() (0.9.0; Python's
 * skip_russian, 0.8.0): skipRussian, true to keep the Russian passages of
 * russianSpans() as they are when the source is Cyrillic or "auto" (default
 * false).
 */
export interface SkipRussianOption {
  skipRussian?: boolean;
}

/**
 * The option of convert(), convertDetailed(), toLatin() and toCyrillic()
 * (0.11.0), and of migrationReport() (0.18.0): skipEnglish, true to keep what
 * englishSpans() finds as it is, whatever the source and the target (default
 * false): English passages, and since 0.18.0 single English words too.
 */
export interface SkipEnglishOption {
  skipEnglish?: boolean;
}

/** A reason of a Word (0.9.0; Python 0.8.0), in the order of REASONS. */
export type Reason =
  | "lexicon"
  | "proper-name"
  | "protected"
  | "russian-skipped"
  | "english-skipped"
  | "homoglyph-folded"
  | "closing-quote"
  | "ts-split"
  | "siya-tsiya"
  | "ye-after-consonant"
  | "foreign-letter-c-w"
  /** SH-200: an abbreviation, whose letters are converted, or a code, which stays (0.18.0). */
  | "code-or-abbreviation"
  /** Цой: Soy by the rules, Tsoy in some documents (0.18.0). */
  | "name-with-ts"
  | "soft-sign-lost";

/** The reasons a Word may give, in the order it gives them (0.9.0). */
export declare const REASONS: readonly Reason[];

/**
 * One piece of the text that convertDetailed() gives (0.9.0; Python's Word,
 * a named tuple): a word, a protected span or the text between them. start
 * and end count code points, as Python's do; source is that part of the
 * text; result what convert() writes for it.
 */
export declare class Word {
  constructor(
    start: number,
    end: number,
    source: string,
    result: string,
    confidence: "certain" | "ambiguous",
    reasons: readonly Reason[],
    alternatives: readonly string[],
  );
  readonly start: number;
  readonly end: number;
  readonly source: string;
  readonly result: string;
  /** "ambiguous" when one of the reasons is (closing-quote, ts-split, siya-tsiya, ye-after-consonant, foreign-letter-c-w, code-or-abbreviation, name-with-ts). */
  readonly confidence: "certain" | "ambiguous";
  readonly reasons: readonly Reason[];
  /** The other forms result may have, without result. */
  readonly alternatives: readonly string[];
}

/** The options of validate() and validateCounts(). */
export interface ValidateOptions extends LexiconOption {
  /**
   * The codes to return (0.7.0): an array or a Set of codes (Python: a list,
   * tuple, set or frozenset); null or left out, all of them. Picked after the
   * findings are made: a word whose finding is left out gets none in its place.
   */
  codes?: readonly ValidateCode[] | ReadonlySet<ValidateCode> | null;
}

/** The result of validateCounts(): code -> number, only codes with a finding, in the order of the codes. */
export type ValidateCounts = { [Code in ValidateCode]?: number };

/** The result of migrationReport(): Python's dict, with its keys in its order. */
export interface MigrationReport {
  words: number;
  changed: number;
  protected: number;
  round_trip: boolean;
  rules_version: string;
  check: Finding<MigrationCode>[];
  result: string;
}

/** The library version, as the Python library's __version__. */
export declare const VERSION: string;
/** Which rules convert(), toLatin() and toCyrillic() follow. */
export declare const RULES_VERSION: string;

export declare const CYRILLIC: "cyrillic";
export declare const LATIN_1995: "latin_1995";
export declare const LATIN_2026: "latin_2026";
export declare const SCRIPTS: readonly ["cyrillic", "latin_1995", "latin_2026"];

/** U+02BB MODIFIER LETTER TURNED COMMA: part of oʻ and gʻ. */
export declare const TURNED_COMMA: "ʻ";
/** U+02BC MODIFIER LETTER APOSTROPHE: the tutuq belgisi. */
export declare const TUTUQ: "ʼ";

/** The four letters the 2026 reform changes: [1995, 2026] pairs. */
export declare const REFORM_PAIRS: readonly (readonly [string, string])[];
/** The 35 letters of the Uzbek Cyrillic alphabet, in order. */
export declare const CYRILLIC_ALPHABET: readonly string[];
/** The 1995 alphabet in sorting order: 24 letters, then oʻ gʻ sh ch. */
export declare const LATIN_1995_ALPHABET: readonly string[];
/** The 28 letters of the 2026 alphabet, in the order of Law No. O'RQ-1184. */
export declare const LATIN_2026_ALPHABET: readonly string[];

/**
 * Convert text from one orthography to another; to Cyrillic with the table
 * of stems when options.lexicon is given.
 * @throws {RangeError} an unknown source or target, or a bad protect.
 * @throws {TypeError} lexicon is not a Lexicon (true included: pass the table); fold, skipRussian, skipEnglish or dates is not a boolean.
 */
export declare function convert(
  text: string,
  source?: Source,
  target?: Orthography,
  options?: LexiconOption & FoldOption & SkipRussianOption & SkipEnglishOption & DatesOption,
): string;

/**
 * convert() a piece at a time, with how sure each piece is (0.9.0; Python's
 * convert_detailed): the results of the Words join to convert() with the same
 * arguments. Empty text gives [].
 * @throws {RangeError} an unknown source or target, or a bad protect.
 * @throws {TypeError} as convert().
 */
export declare function convertDetailed(
  text: string,
  source?: Source,
  target?: Orthography,
  options?: LexiconOption & FoldOption & SkipRussianOption & SkipEnglishOption & DatesOption,
): Word[];

/**
 * The passages of text that look Russian (0.9.0; Python's russian_spans), as
 * [start, end] pairs in code points, in order. A heuristic, not language
 * identification.
 */
export declare function russianSpans(text: string): [start: number, end: number][];

/**
 * The passages of text that look English (0.11.0; Python's english_spans), and
 * outside them the English words of a list, each without its Uzbek suffix
 * (0.18.0), as [start, end] pairs in code points, in order. A heuristic, not
 * language identification.
 */
export declare function englishSpans(text: string): [start: number, end: number][];

/**
 * Convert text to Latin, in variant (default latin_2026, or a tag for a Latin orthography).
 * @throws {RangeError} variant is not a Latin orthography.
 */
export declare function toLatin(
  text: string,
  variant?: Orthography,
  options?: ProtectOption & FoldOption & SkipRussianOption & SkipEnglishOption & DatesOption,
): string;

/** Convert text to Cyrillic from either Latin orthography (options as for convert(); no skipRussian). */
export declare function toCyrillic(
  text: string,
  options?: LexiconOption & FoldOption & SkipEnglishOption & DatesOption,
): string;

/**
 * Convert the name of a person (0.12.0; Python's convert_name). It is convert()
 * but for this: the Russian names of a closed list begin with Е in Cyrillic
 * (Elena -> Елена; Elbek -> Элбек) and have their ь (Vasilyev -> Васильев,
 * Olga -> Ольга; 0.13.0), a mark before a word is dropped (ʻAli -> Али), one
 * letter is an initial and no Roman numeral, PhD, DSc, MD and MBA stay
 * (0.13.0), and nothing is protected or looked up in the table of stems. The
 * names of a list of places and people are written as it has them, in any case
 * (Albert -> Альберт, Nyu-York -> Нью-Йорк; 0.15.0). A rule, not a guess; it
 * does not replace the spelling in a passport.
 * @throws {RangeError} an unknown source or target.
 */
export declare function convertName(name: string, source?: Source, target?: Orthography): string;

/**
 * Write text in ASCII, for names and logins (a project scheme, not a passport
 * standard). A letter of no table (Greek, Chinese...) becomes "?" (0.12.0).
 */
export declare function toAscii(text: string): string;

/**
 * The cross-script search key: lowercase Latin alphanumerics, single-spaced.
 * Never shown. A letter that Uzbek does not have is the ASCII letter nearest
 * to it, and the signs of romanization go as the apostrophes do (0.10.0).
 */
export declare function normalize(text: string): string;

/**
 * Rewrite the apostrophe marks in Latin words to one form.
 * @throws {RangeError} an unknown style.
 */
export declare function normalizeApostrophes(
  text: string,
  style?: "unicode" | "ascii",
  options?: { stripInvisible?: boolean; stripStress?: boolean },
): string;

/** Which orthography the text is written in (read in NFC). */
export declare function detectScript(text: string): Script;

/** "latin", "cyrillic" or "mixed": which letters the text has. */
export declare function scriptClass(text: string): "latin" | "cyrillic" | "mixed";

/** The words of text and the text between them, with the kind of each word. */
export declare function scriptSpans(text: string): [piece: string, kind: WordKind | null][];

/**
 * The protected spans of text and the text between them.
 * @throws {RangeError} protect is not true, false or a Protect.
 */
export declare function segments(text: string, protect?: ProtectArgument): [piece: string, kind: SpanKind | null][];

/** True if text has a character in U+0400-U+052F. */
export declare function isCyrillic(text: string): boolean;

/** "uz", "ru", "mixed" or "unknown": a routing heuristic for Cyrillic text. */
export declare function cyrillicLanguage(text: string): "uz" | "ru" | "mixed" | "unknown";

/** Fold Cyrillic characters to Latin (lossy); everything else passes through. */
export declare function foldCyrillic(text: string): string;

/**
 * Write each word with both Latin and Cyrillic letters in one of them; a
 * technical abbreviation or a Roman numeral and its suffix (PDFга, IIIда) are
 * two words for it (0.12.0).
 */
export declare function foldHomoglyphs(text: string): string;

/** Where foldHomoglyphs() changes text: [start, stop, word], in code points. */
export declare function homoglyphSpans(text: string): [start: number, stop: number, word: string][];

/**
 * The syllables of word, whose items joined are word, or null where the rules
 * give no one answer (0.13.0): a stop or a fricative before r or l (tak-lif,
 * dia-gramma) where no suffix begins (kitob-lar, 0.15.0), ng, three consonants
 * between two vowels, a word of one vowel, and what is not one word in one of
 * the three orthographies.
 */
export declare function syllables(word: string): string[] | null;

/**
 * text with mark, by default a soft hyphen (U+00AD), at the places where its
 * words may be divided at the end of a line (0.13.0): those that are certain
 * and leave no letter alone. Protected spans, abbreviations, words with a
 * digit and words that have a soft hyphen stay as they are. Convert first,
 * then hyphenate: convert() reads the two sides of a soft hyphen as two words.
 */
export declare function hyphenate(text: string, mark?: string, options?: ProtectOption): string;

/**
 * The key that sorts text in the alphabetical order of orthography (required):
 * [weights, text]. Compare the weights element by element, then the text.
 * @throws {RangeError} an unknown orthography.
 * @throws {TypeError} orthography is missing.
 */
export declare function sortKey(text: string, orthography: Orthography): [weights: number[], text: string];

/**
 * What in text does not belong to orthography, in order of [start, end, code];
 * with options.codes, the findings with one of those codes only (0.7.0).
 * @throws {RangeError} an unknown orthography, "auto" included; an unknown code.
 * @throws {TypeError} orthography is missing; codes is one string, not an
 *   array or a Set, or holds something else than strings.
 */
export declare function validate(text: string, orthography: Orthography, options?: ValidateOptions): Finding[];

/**
 * How many findings of each code validate() gives (0.7.0): only the codes with
 * one or more, in the order of the codes. The arguments and errors of validate().
 */
export declare function validateCounts(
  text: string,
  orthography: Orthography,
  options?: ValidateOptions,
): ValidateCounts;

/** What converting a latin_1995 text to latin_2026 does to it. skipEnglish (0.18.0) is as for convert(). */
export declare function migrationReport(text: string, options?: ProtectOption & SkipEnglishOption): MigrationReport;

/**
 * The orthography a language tag names. Python's FutureWarning for "uz" and
 * "uz-Latn" is returned as warning: "FutureWarning" (null otherwise); nothing
 * is written to the console.
 * @throws {RangeError} the tag breaks a rule.
 * @throws {TypeError} tag is not a string.
 */
export declare function scriptForTag(tag: string): { script: Script; warning: "FutureWarning" | null };

/**
 * The language tag for an orthography.
 * @throws {RangeError} anything but one of SCRIPTS.
 */
export declare function tagForScript(script: Script): "uz-Cyrl" | "uz-Latn-1995" | "uz-Latn-2026";
