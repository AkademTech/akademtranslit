// Type declarations for akademtranslit/documents (0.11.0; workbooks, EPUB and text files 0.12.0). Written by hand;
// test/documents.test.js checks that every export is here.

import type {
  DatesOption,
  FoldOption,
  LexiconOption,
  Orthography,
  SkipEnglishOption,
  SkipRussianOption,
  Source,
} from "./index.js";

/** The formats of convertDocument(). A document with macros, a template and a slide show have the format of the document they are. */
export type DocumentFormat = "docx" | "pptx" | "odt" | "odp" | "xlsx" | "ods" | "epub" | "html" | "srt" | "vtt" | "po" | "json";

/** Why a file is not converted (Python's DocumentError.code). */
export type DocumentErrorCode =
  | "not-a-document"
  | "old-format"
  | "encrypted"
  | "unsupported-format"
  | "damaged"
  | "not-utf-8"
  | "too-large";

/**
 * What to tell the reader of the converted document: macros; a digital
 * signature, no longer valid; a file in the document, not converted; a part
 * in another encoding, left as it is; a control bound to data that is not
 * converted. Of a workbook (0.12.0): texts in formulas, filters and rules that
 * no cell has whole, left as they are; the name of a sheet that the target
 * would write another way, left as it is; texts that stay in all of the
 * workbook, since two names would become one or the text too long. A
 * "formula-text" is about the format of TEXT too, when it has a word (0.18.0).
 */
export type DocumentWarningCode =
  | "macro"
  | "signature"
  | "embedded-file"
  | "not-utf-8"
  | "data-binding"
  | "formula-text"
  | "sheet-name"
  | "kept-text";

/** A warning, and the name of the part it is about. */
export interface DocumentWarning {
  code: DocumentWarningCode;
  part: string;
  /** The name of the sheet that the part is, or is on, where it is known (0.12.0). */
  sheet?: string;
  /** The first ten texts that a "formula-text" or "kept-text" is about, each cut at 100 characters (0.12.0). */
  texts?: string[];
}

/** The options of convertDocument(): those of convert(), maxUnpacked and format. */
export interface DocumentOptions
  extends LexiconOption,
    FoldOption,
    SkipRussianOption,
    SkipEnglishOption,
    DatesOption {
  /**
   * Keep the English passages, and since 0.18.0 single English words, as they
   * are: true unless given, not false as in convert().
   */
  skipEnglish?: boolean;
  /**
   * Mend the texts first, copied from a PDF, as mend() of akademtranslit/mend does
   * (0.18.0): false unless given. A word divided by a line break is put together, and
   * the break goes; other line breaks stay. The module is loaded with import() then.
   */
  mend?: boolean;
  /** The most bytes the document may have unpacked (default MAX_UNPACKED). */
  maxUnpacked?: number;
  /**
   * The format, when it is known (0.12.0). A text file (TEXT_FORMATS) is read
   * only when this names its format: it is never guessed. With the name of
   * another format, a document that is not of it is an "unsupported-format".
   */
  format?: DocumentFormat | null;
}

/** What convertDocument() did (Python's report, with its keys in its order). */
export interface DocumentReport {
  format: DocumentFormat;
  /** The names of the parts that changed, in the order of the file; none for a text file. */
  parts: string[];
  /** How many texts with a word in them were converted, each on its own. */
  paragraphs: number;
  /**
   * The words in them (a protected span is one); and those of formulas, those that the formulas
   * of a workbook give and those in formats of numbers, which are no paragraphs (0.18.0).
   */
  words: number;
  /** The words that changed. */
  changed: number;
  /** How many places were mended; only with options.mend true (0.18.0). */
  mended?: number;
  /** Each word that convertDetailed() calls ambiguous -> how many times. */
  ambiguous: { [word: string]: number };
  warnings: DocumentWarning[];
}

/** The result of convertDocument(): the converted document, and what was done. */
export interface DocumentResult {
  data: Uint8Array;
  report: DocumentReport;
}

/** The options of documentTexts() and replaceInDocument(): as for convertDocument() (0.14.0). */
export type ReadingOptions = Pick<DocumentOptions, "format" | "maxUnpacked">;

/** What replaceInDocument() did (Python's report, with its keys in its order; 0.14.0). */
export interface ReplacementReport extends Omit<DocumentReport, "ambiguous" | "mended"> {
  /** How many words were replaced. */
  changed: number;
  /** Each of them, as the document has it -> how many times. A word that is here in no spelling was not found, or had to stay. */
  replaced: { [word: string]: number };
}

/** The result of replaceInDocument(): the new document, and what was done (0.14.0). */
export interface ReplacementResult {
  data: Uint8Array;
  report: ReplacementReport;
}

/** A file that convertDocument() does not convert; code says why. */
export declare class DocumentError extends RangeError {
  constructor(code: DocumentErrorCode, message: string);
  readonly code: DocumentErrorCode;
}

export declare const FORMATS: readonly DocumentFormat[];
/** Those of FORMATS that are text files, read as one only when options.format says so (0.12.0). */
export declare const TEXT_FORMATS: readonly DocumentFormat[];
export declare const WARNINGS: readonly DocumentWarningCode[];
/** The most bytes a document may have unpacked, unless maxUnpacked says otherwise: 512 MiB. */
export declare const MAX_UNPACKED: number;
/** The most entries the ZIP file of a document may have. */
export declare const MAX_ENTRIES: number;

/**
 * Convert a DOCX, PPTX, XLSX, ODT, ODP, ODS or EPUB document, or a text file
 * whose format options.format names (Python's convert_document): its text and its Uzbek
 * language tags change, and the rest of it stays. A paragraph is converted whole, and each word given back to
 * the runs it came from; in a workbook, a text gives the same result in cells,
 * names of columns, formulas, filters and lists, and what a formula gives,
 * IF(A1>5,"Кўп","Кам"), and the text in quotes of the format of a number are
 * converted too (0.18.0). In a formula of Word or
 * PowerPoint the words are converted, and variables, products and the names of
 * functions stay (0.18.0). In a page a "<" of the text is written "&lt;" where
 * a Latin letter comes after it now (0.18.0). To Cyrillic, pass the table of stems as options.lexicon, as to
 * convert(). The promise is rejected with:
 * a DocumentError when the document cannot be converted; a RangeError for an
 * unknown orthography or format, or a maxUnpacked under 1; a TypeError when data is not a
 * Uint8Array or an option has a wrong type.
 */
export declare function convertDocument(
  data: Uint8Array,
  source?: Source,
  target?: Orthography,
  options?: DocumentOptions,
): Promise<DocumentResult>;

/**
 * The paragraphs of a document, in the order of the file (Python's
 * document_texts, 0.14.0): each text with a word in it, whole however many runs
 * it is cut into, where convertDocument() counts it once. Not what is marked
 * as deleted, nor the instructions of fields or formulas. The promise is
 * rejected as that of convertDocument().
 */
export declare function documentTexts(data: Uint8Array, options?: ReadingOptions): Promise<string[]>;

/**
 * Write one word for another in a document (Python's replace_in_document,
 * 0.14.0). ``words`` is a plain object, word -> what to write for it. A word is
 * replaced where it stands whole and in this spelling, capitals included,
 * outside protected spans. Which character the file has for an apostrophe does
 * not count, nor whether a letter is one character or two (O and U+0308):
 * "oʻquvchi" is found in "o'quvchi" (0.15.0). A key in the very spelling of the
 * file goes first; where two other keys would do and give different words, the
 * word stays. The rest of the file stays
 * byte for byte, its language tags too. The promise is rejected as that of
 * convertDocument(); with a TypeError when ``words`` is not a plain object of
 * strings, and a RangeError when one of them is empty or what is to be written
 * has a line end or a control character.
 */
export declare function replaceInDocument(
  data: Uint8Array,
  words: { readonly [word: string]: string },
  options?: ReadingOptions,
): Promise<ReplacementResult>;

/**
 * The format of a document, or null for bytes that convertDocument() does not
 * read as one (Python's document_format). A promise, since a part of the file
 * is unpacked to tell. A text file is never guessed: null.
 */
export declare function documentFormat(data: Uint8Array): Promise<DocumentFormat | null>;
