// Type declarations for akademtranslit/mend (0.18.0). Written by hand;
// test/mend.test.js checks that every export is here.

import type { Protect } from "./index.js";

/** What a Mended may have as its kind. */
export type MendedKind = "character" | "mark" | "hyphen" | "inner-hyphen" | "line";

/** A list of words, asked in lowercase with the marks of the library: a function, or anything with has() (a Set, a Map). */
export type KnownWords = ((word: string) => boolean) | { has(word: string): boolean };

/** The options of mend() and mendDetailed(). */
export interface MendOptions {
  /** Join the lines of a paragraph, too: false unless given. */
  lines?: boolean;
  /** Which words there are, for the places where the letters do not tell; with it, words divided within a line are joined. */
  words?: KnownWords | null;
}

/** One change of mendDetailed(): the text from start to end, in code points as Python counts them. */
export declare class Mended {
  private constructor();
  readonly start: number;
  readonly end: number;
  /** What the text has there. */
  readonly old: string;
  /** What mend() writes for it. */
  readonly new: string;
  readonly kind: MendedKind;
}

/**
 * A text copied from a PDF with its marks, words and letters put together
 * again (Python's mend): "bo ‘yicha" is "boʻyicha", "masa-\nlani" is
 * "masalani". Mend first, then convert.
 */
export declare function mend(text: string, options?: MendOptions): string;

/** What mend() changes, in the order of the text (Python's mend_detailed). */
export declare function mendDetailed(text: string, options?: MendOptions): Mended[];

/** The values of Mended.kind. */
export declare const KINDS: readonly MendedKind[];
/** The closed classes of the rules: for the test that compares them with Python's. */
export declare const CLOSED: { readonly [name: string]: unknown };
/** A change as [start, end, new, kind], in UTF-16 offsets. What follows is for the module akademtranslit/documents. */
type Change = [start: number, end: number, text: string, kind?: MendedKind];
export declare function changesOf(text: string, options: MendOptions | undefined, where: string, settings?: Protect | null): Change[];
export declare function applied(text: string, changes: Change[]): string;
export declare function composed(first: Change[], then: Change[]): Change[];
export declare function byCharacter(whole: string, edits: Change[]): Change[];
