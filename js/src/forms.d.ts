// Type declarations for akademtranslit/forms (0.12.0). Written by hand;
// test/forms.test.js checks that every export is here.

/** A list of words: a Set, a Map, or anything with has(). Its words are lowercase latin_1995 with the marks of the library, a verb as its -moq word. */
export interface Words {
  has(word: string): boolean;
}

/** The options of stems() and isForm(). */
export interface FormsOptions {
  /** Read the suffixes that make a new word, too (aql -> aqlli): false unless given. */
  derived?: boolean;
}

/**
 * The words of the list that a word may be a form of, the longest stem first;
 * the word itself, if the list has it, comes before them (Python's stems).
 * A verb must be in the list as its -moq word: "bordik" is found with
 * new Set(["bormoq"]), and not with new Set(["bor"]).
 * The word may be in any of the three orthographies. A TypeError when word is
 * not a string or words has no has().
 */
export declare function stems(word: string, words: Words, options?: FormsOptions): string[];

/** True if word may be a form of stem, or is it (Python's is_form); a verb is given as its -moq word. */
export declare function isForm(word: string, stem: string, options?: FormsOptions): boolean;

/** The longest word that is read, in characters. */
export declare const MAX_WORD: number;
/** The grammar, as text: for the test that compares it with Python's. */
export declare const GRAMMAR: string;
/** What derived adds to it. */
export declare const DERIVED: string;
/** The closed classes of the grammar, for the same test. */
export declare const CLOSED: { readonly [name: string]: unknown };
