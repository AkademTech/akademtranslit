import type { Lexicon } from "./index.js";

/**
 * The table of stems for Latin -> Cyrillic, made from lex.uz word pairs, a
 * list of medical stems and a review of the table: the
 * entries of the Python library's lexicon_data.py. Pass it as the lexicon
 * option of convert(), toCyrillic() and validate().
 */
export declare const lexicon: Lexicon;
