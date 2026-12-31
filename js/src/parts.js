// The XML parts of a document: what holds text, and how it is converted
// (0.11.0). A port of src/akademtranslit/parts.py; the docstrings there are the
// documentation. documents.js and spreadsheets.js use it.
//
// Offsets are UTF-16 units here, and code points in Python; the texts that are
// written are the same.

import { convertText, steps } from "./convert.js";
import { DocumentError } from "./archive.js";
import { CODE_OR_ABBREVIATION, NAME_WITH_TS, confidence, toCyrillicNotes } from "./detailed.js";
import {
  CDATA,
  EMPTY,
  END_TAG,
  MarkupError,
  Namespaces,
  attributes,
  escape,
  tokens,
  unescape,
} from "./markup.js";
import { CYRILLIC_WORD, LATIN_1995_WORD, LATIN_2026_WORD, O_FORM_WORD, mapWord, wordClass } from "./rules.js";
import { foldHomoglyphs } from "./scripts.js";
import { CYRILLIC, HOMOGLYPHS, LATIN_1995, LATIN_2026, SCRIPTS } from "./tables.js";
import { LETTER, cpLength } from "./unicode.js";

export const LETTER_RE = new RegExp(LETTER, "u");
const SIGNS_AFTER_RE = new RegExp(`(?:(?!${LETTER})[^])*$`, "u"); // what a record has after its word
const ASCII_RE = /^[\x00-\x7F]*$/u;
const composed = (text) => text.normalize("NFC");

// --- names ------------------------------------------------------------------------------

const TRANSITIONAL = "http://schemas.openxmlformats.org/";
const STRICT = "http://purl.oclc.org/ooxml/";
const MICROSOFT = "http://schemas.microsoft.com/office/";
const OASIS = "urn:oasis:names:tc:opendocument:xmlns:";

// The namespaces whose elements matter, each with the prefix the tables below use.
const KNOWN = new Map([
  [`${TRANSITIONAL}wordprocessingml/2006/main`, "w"],
  [`${STRICT}wordprocessingml/main`, "w"],
  [`${TRANSITIONAL}drawingml/2006/main`, "a"],
  [`${STRICT}drawingml/main`, "a"],
  [`${TRANSITIONAL}presentationml/2006/main`, "p"],
  [`${STRICT}presentationml/main`, "p"],
  [`${TRANSITIONAL}drawingml/2006/wordprocessingDrawing`, "wp"],
  [`${STRICT}drawingml/wordprocessingDrawing`, "wp"],
  [`${TRANSITIONAL}drawingml/2006/picture`, "pic"],
  [`${STRICT}drawingml/picture`, "pic"],
  [`${TRANSITIONAL}drawingml/2006/chart`, "c"],
  [`${STRICT}drawingml/chart`, "c"],
  [`${TRANSITIONAL}drawingml/2006/chartDrawing`, "cdr"],
  [`${STRICT}drawingml/chartDrawing`, "cdr"],
  [`${TRANSITIONAL}officeDocument/2006/math`, "m"],
  [`${STRICT}officeDocument/math`, "m"],
  [`${MICROSOFT}drawing/2014/chartex`, "cx"],
  [`${MICROSOFT}word/2010/wordprocessingShape`, "wps"],
  [`${MICROSOFT}word/2010/wordprocessingGroup`, "wpg"],
  [`${MICROSOFT}word/2012/wordml`, "w15"],
  [`${TRANSITIONAL}spreadsheetml/2006/main`, "x"],
  [`${STRICT}spreadsheetml/main`, "x"],
  [`${TRANSITIONAL}drawingml/2006/spreadsheetDrawing`, "xdr"],
  [`${STRICT}drawingml/spreadsheetDrawing`, "xdr"],
  [`${MICROSOFT}spreadsheetml/2009/9/main`, "x14"],
  [`${MICROSOFT}spreadsheetml/2010/11/main`, "x15"],
  [`${MICROSOFT}spreadsheetml/2011/1/ac`, "x12ac"],
  [`${MICROSOFT}spreadsheetml/2018/threadedcomments`, "tc"],
  [`${MICROSOFT}excel/2006/main`, "xm"],
  [`${TRANSITIONAL}officeDocument/2006/relationships`, "r"],
  [`${STRICT}officeDocument/relationships`, "r"],
  [`${TRANSITIONAL}package/2006/relationships`, "rel"],
  [`${TRANSITIONAL}package/2006/metadata/core-properties`, "cp"],
  [`${TRANSITIONAL}package/2006/content-types`, "ct"],
  [`${TRANSITIONAL}markup-compatibility/2006`, "mc"],
  ["http://purl.org/dc/elements/1.1/", "dc"],
  ["http://www.w3.org/1998/Math/MathML", "math"],
  [`${OASIS}text:1.0`, "text"],
  [`${OASIS}office:1.0`, "office"],
  [`${OASIS}drawing:1.0`, "draw"],
  [`${OASIS}dr3d:1.0`, "dr3d"],
  [`${OASIS}table:1.0`, "table"],
  [`${OASIS}presentation:1.0`, "presentation"],
  [`${OASIS}svg-compatible:1.0`, "svg"],
  [`${OASIS}xsl-fo-compatible:1.0`, "fo"],
  [`${OASIS}style:1.0`, "style"],
  [`${OASIS}form:1.0`, "form"],
  [`${OASIS}meta:1.0`, "meta"],
  [`${OASIS}datastyle:1.0`, "number"],
  [`${OASIS}manifest:1.0`, "manifest"],
  ["urn:org:documentfoundation:names:experimental:calc:xmlns:calcext:1.0", "calcext"],
  ["http://openoffice.org/2009/table", "tableooo"],
  ["http://www.idpf.org/2007/opf", "opf"],
  ["http://www.daisy.org/z3986/2005/ncx/", "ncx"],
  [`${OASIS}container`, "ocf"],
  ["http://www.w3.org/2001/04/xmlenc#", "enc"],
]);

// The fields of Word whose result is not text of the author: a date, the
// number of a page, the name of a person or of a file, a merged value.
const KEPT_FIELDS = new Set(
  (
    "DATE TIME CREATEDATE SAVEDATE PRINTDATE EDITTIME PAGE NUMPAGES SECTIONPAGES PAGEREF AUTHOR LASTSAVEDBY " +
    "USERNAME USERINITIALS USERADDRESS FILENAME TEMPLATE MERGEFIELD"
  ).split(" "),
);

// --- the words of a formula (0.18.0) --------------------------------------------------------

// Where in a formula a text is: in an index or an exponent, in the name of a function.
export const INDEX = 1;
export const NAME = 2;

const FUNCTIONS =
  "sin cos tan tg ctg cot ctn sec csc cosec sinh cosh tanh coth sech csch cth " +
  "arcsin arccos arctan arctg arcctg arccot arcsec arccsc arcctn asin acos atan actg arsh arch arth arcth arsinh arcosh " +
  "artanh lim limsup liminf sup inf max min argmax argmin log exp mod div gcd lcm det dim ker deg rank diag grad rot curl " +
  "sgn sign abs arg erf erfc cov var corr proj span const";
const FUNCTION_RE = new RegExp(`^(?:${FUNCTIONS.replaceAll(" ", "|")})(?:d?[xyzt])*$`, "u");
const CYRILLIC_LETTERS_RE = /[\u0400-\u0481\u048a-\u052f]/gu;
// A letter of the Latin alphabets, in lower case; sh and ch are one, as ш and ч are.
const LATIN_LETTERS_RE = /[sc]h|[a-z\u00df-\u00f6\u00f8-\u024f]/gu;
const LATIN_VOWEL_RE = /[aeiou\u00f6]/u;
const PRODUCT_RE = /^(?:[b-df-hj-np-tv-z]{2}[aeiou]|[aeiou][b-df-hj-np-tv-z]h)$/u;
const CAPITALS = HOMOGLYPHS.map(([, letter]) => letter).filter((letter) => letter !== letter.toLowerCase()).join("");
const POINTS_RE = new RegExp(`^(?:[A-FK-T]{3,4}|[${CAPITALS}]{3,4})$`, "u");
// The small letters that a Latin one looks like: ас may be a·c, typed with a Cyrillic keyboard.
const ALIKE = new Set(HOMOGLYPHS.map(([, letter]) => letter).filter((letter) => letter === letter.toLowerCase()));
// Two letters with nothing between them, no index as in б₁в.
const CYRILLIC_PAIR_RE = /[\u0400-\u0481\u048a-\u052f]{2}/u;
const SPACE_RE = /^[ \t\r\n\u00a0\u2000-\u200a\u202f\u205f\u3000]$/u;

/**
 * Whether ``text``, letters that stand together in a formula, is a word to
 * convert; ``apart``: a space is on both sides of it (Python's _is_formula_word).
 */
export function isFormulaWord(text, place, target, apart = false) {
  const word = composed(text);
  const lower = word.toLowerCase();
  const letters = lower.match(CYRILLIC_LETTERS_RE) ?? [];
  const cyrillic = letters.length;
  const latin = lower.match(LATIN_LETTERS_RE)?.length ?? 0;
  if (!latin && word === lower && CYRILLIC_PAIR_RE.test(word) && !letters.every((letter) => ALIKE.has(letter))) return true;
  if (word === "va") return apart && !place;
  if (cyrillic + latin < (place & INDEX ? 4 : 3) || POINTS_RE.test(word)) return false;
  if (cyrillic) return !latin || target !== CYRILLIC;
  const rest = (one) => one.replace(/^./su, "");
  return !(
    place & NAME ||
    FUNCTION_RE.test(lower) ||
    !LATIN_VOWEL_RE.test(lower) ||
    (rest(word) !== rest(lower) && word !== word.toUpperCase()) ||
    PRODUCT_RE.test(lower)
  );
}

// --- one paragraph ----------------------------------------------------------------------

// A word longer than this, in code points, is not cut between its runs: all
// of it goes to the first, so that the time stays linear.
const LONGEST = 64;

// How source "auto" may read a word that shows its orthography, by its class
// (wordClass); the others are latin_1995 or latin_2026 by the text.
const READINGS = new Map([
  [CYRILLIC_WORD, [CYRILLIC]],
  [LATIN_2026_WORD, [LATIN_2026]],
  [LATIN_1995_WORD, [LATIN_1995]],
  [O_FORM_WORD, [LATIN_2026]],
]);
const EITHER = [LATIN_1995, LATIN_2026];

// A text with more marks (category M) in a row, which no language has, is left
// as it is: NFC takes quadratic time to put them in order.
const MOST_MARKS = 100;
const MARKS_RE = new RegExp(`\\p{M}{${MOST_MARKS + 1}}`, "u");

/** ``func`` of a text with what it gave for each text kept: the words of a document come again. */
function remembered(func) {
  const given = new Map();
  return (text) => {
    let value = given.get(text);
    if (value === undefined) {
      value = func(text);
      given.set(text, value);
    }
    return value;
  };
}

/** True if a text has a word, and is read: see MOST_MARKS. */
export const hasWords = (whole) => LETTER_RE.test(whole) && !MARKS_RE.test(whole);

/**
 * What a Part asks about each text of one document, and the counts of the
 * report: changes(whole, ends, counted) gives what is written in it (0.14.0).
 * Here nothing changes. See parts.py, _Rewriting.
 */
export class Rewriting {
  constructor() {
    this.script = null; // the script that a language tag of Uzbek gets; null: the tags stay
    this.deleted = true; // whether a text that is marked as deleted is read
    this.collects = false; // whether the texts are kept, in Part.texts
    this.mends = false; // whether a text is mended first (0.18.0): then changes() is given what Part.mending() says too
    // Whether the texts that the formulas of a workbook give, and those in the formats of numbers, are read too (0.18.0).
    this.results = false;
    this.paragraphs = 0;
    this.words = 0;
    this.changed = 0;
  }

  /**
   * What changes in ``whole``, as [start, end, new] in order, none over two of
   * the pieces that end at ``ends``. ``counted``: whether its words go into the
   * counts of the report.
   */
  changes() {
    return [];
  }

  /** changes() of a text of a formula (m:oMath; 0.18.0), at ``place`` in it: 0, or INDEX and NAME. */
  equation() {
    return [];
  }

  /**
   * changes() of ``whole``, a text in the format of a number (0" сўм"; 0.18.0).
   * It is no paragraph, and is counted once.
   */
  formatText() {
    return [];
  }

  /** ``whole`` was counted, and stays as it is: ``found``, all that was to change in it, does not. */
  uncount(whole, found) {
    for (const [a, b] of found) if (LETTER_RE.test(whole.slice(a, b))) this.changed -= 1;
  }

  /**
   * Add to ``out`` what writes ``result`` for ``text``, the word at ``start``:
   * a change for each piece, from the one numbered ``piece`` on, that has a
   * part of it. The number of the first of them.
   */
  put(out, ends, piece, start, text, result) {
    const end = start + text.length;
    while (ends[piece] <= start) piece += 1;
    if (end <= ends[piece]) {
      out.push([start, end, result]);
      return piece;
    }
    let last = piece;
    while (ends[last] < end) last += 1;
    const places = ends.slice(piece, last).map((place) => place - start);
    const cuts = this.#cuts(text, result, places);
    let done = 0;
    let cut = 0;
    for (let n = 0; n <= places.length; n++) {
      const place = n < places.length ? places[n] : text.length;
      const stop = n < places.length ? cuts[n] : result.length;
      const written = result.slice(cut, stop);
      if (text.slice(done, place) !== written) out.push([start + done, start + place, written]);
      done = place;
      cut = stop;
    }
    return piece;
  }

  /** Where in ``result`` each part of ``text``, a word cut at ``places``, ends (see parts.py, _cuts). */
  #cuts(text, result, places) {
    if (cpLength(text) > LONGEST) return places.map(() => result.length);
    let read;
    [text, result, read] = this.reading(text, result);
    const cutAt = (cut) => {
      const before = text.slice(0, cut);
      for (const head of [before, read(before)]) if (result.startsWith(head)) return head.length;
      const tail = read(text.slice(cut));
      return result.endsWith(tail) ? result.length - tail.length : null;
    };
    const found = new Map();
    let last = 0;
    return places.map((place) => {
      let stop = result.length;
      for (let cut = place; cut < text.length; cut++) {
        const unit = text.charCodeAt(cut);
        if (unit >= 0xdc00 && unit < 0xe000) continue; // the second half of a character
        if (!found.has(cut)) found.set(cut, cutAt(cut));
        if (found.get(cut) !== null) {
          stop = found.get(cut);
          break;
        }
      }
      last = Math.max(last, stop);
      return last;
    });
  }

  /**
   * [text, result, read]: a word and its result as #cuts() compares them, and
   * the function that converts a part of the word.
   */
  reading(text, result) {
    return [text, result, (part) => part];
  }
}

/**
 * The arguments of one convertDocument(), read (readArguments), and its counts.
 * ``mending``: the module mend.js, loaded only for a document that is mended, or null.
 */
export class Conversion extends Rewriting {
  constructor(read, mending = null) {
    super();
    const { source, target, table, fold } = read;
    this.mending = mending;
    this.mends = mending !== null;
    this.results = true;
    this.formats = new Set(); // the texts of formats that are counted
    this.mended = 0;
    this.tallies = new Map(); // a text that was mended -> [words that changed, places mended], as counted
    this.read = read;
    this.source = source;
    this.fold = fold;
    this.transforms = Object.fromEntries(SCRIPTS.map((script) => [script, remembered(steps(script, target, table))]));
    const notes = Object.fromEntries(
      SCRIPTS.map((script) => [script, remembered((word) => toCyrillicNotes(word, script, table))]),
    );
    this.notes = (word, script) => notes[script](word);
    this.script = target === CYRILLIC ? "Cyrl" : "Latn";
    this.ambiguous = new Map();
  }

  /**
   * What converting ``whole`` changes in it: see Rewriting. With ``mends`` it is
   * mended first; ``shown`` and ``fixed`` are what Part.mending() says.
   */
  changes(whole, ends, counted = true, shown = whole, fixed = []) {
    const edits = this.mends ? this.edits(shown, ends, fixed) : [];
    if (!edits.length) return this.converted(whole, ends, counted);
    const steps = this.mending.byCharacter(whole, edits);
    const mended = this.mending.applied(whole, steps);
    if (MARKS_RE.test(mended)) return [];
    let shift = 0;
    let n = 0;
    const places = ends.map((end) => {
      for (; n < steps.length && steps[n][0] < end; n++) shift += 1 - steps[n][2].length;
      return end - shift;
    }); // the ends of the pieces in the text that is mended
    const { changed } = this;
    const found = this.converted(mended, places, counted);
    if (counted) {
      this.mended += edits.length;
      this.tallies.set(whole, [this.changed - changed, edits.length]);
    }
    return this.mending.composed(steps, found);
  }

  /** What mending changes in a text, but nothing of the pieces ``fixed`` (Python's edits). */
  edits(shown, ends, fixed) {
    const out = this.mending.changesOf(shown, undefined, "convertDocument", this.read.settings);
    let n = 0;
    return out.filter(([start, end]) => {
      while (n < fixed.length && ends[fixed[n]] <= start) n += 1;
      return n === fixed.length || (fixed[n] ? ends[fixed[n] - 1] : 0) >= end;
    });
  }

  uncount(whole, found) {
    const tally = this.tallies.get(whole);
    if (tally === undefined) {
      super.uncount(whole, found);
      return;
    }
    this.changed -= tally[0];
    this.mended -= tally[1];
  }

  /**
   * What changes in ``whole``, a text of a formula: only its words, see
   * isFormulaWord(). It is not mended, no hyphen is written in a date, which
   * would be a minus, and it is not counted as a paragraph.
   */
  equation(whole, ends, counted, place) {
    return this.converted(whole, ends, counted, place);
  }

  formatText(whole, counted = true) {
    const { paragraphs } = this;
    const found = this.changes(whole, [whole.length], counted && !this.formats.has(whole));
    if (counted) this.formats.add(whole);
    this.paragraphs = paragraphs;
    return found;
  }

  /** changes() of a text as it is, with nothing to mend. ``place``: where in a formula it is, or null. */
  converted(whole, ends, counted, place = null) {
    if (ASCII_RE.test(whole)) {
      if (!LETTER_RE.test(whole)) return [];
    } else if (MARKS_RE.test(whole) || (!LETTER_RE.test(whole) && composed(whole) === whole)) {
      return [];
    }
    const { source, target, settings, table } = this.read;
    const records = [];
    convertText(whole, source, target, settings, table, true, {
      ...this.read,
      ...(place === null ? {} : { dates: false }),
      records,
      transforms: this.transforms,
      cyrillicNotes: this.notes,
    });
    const out = [];
    let words = 0;
    let piece = 0;
    for (const [start, end, output, reasons] of records) {
      let text = whole.slice(start, end);
      let result = output;
      const shown = text;
      if (reasons.has(CODE_OR_ABBREVIATION) || reasons.has(NAME_WITH_TS)) {
        // SH-200 is one record, but a word and its signs in the document: these
        // are left as they are, each in its own run (0.18.0).
        const signs = SIGNS_AFTER_RE.exec(text)[0];
        if (signs && signs.length < text.length && result.endsWith(signs)) {
          text = text.slice(0, -signs.length);
          result = result.slice(0, -signs.length);
        }
      }
      if (place !== null) {
        const apart = start > 0 && SPACE_RE.test(whole[start - 1]) && end < whole.length && SPACE_RE.test(whole[end]);
        if (!isFormulaWord(text, place, target, apart)) continue;
      }
      if (counted && LETTER_RE.test(text)) {
        words += 1;
        if (result !== text) this.changed += 1;
        if (confidence(reasons) === "ambiguous") this.ambiguous.set(shown, (this.ambiguous.get(shown) ?? 0) + 1);
      }
      if (result === text) continue;
      if (result.length === text.length && !LETTER_RE.test(text)) {
        // The signs before the word of a date: only the one that changes is
        // written, since another may be a reference (&hearts; 1991-yil).
        for (let k = 0; k < text.length; k++) if (result[k] !== text[k]) out.push([start + k, start + k + 1, result[k]]);
        continue;
      }
      piece = this.put(out, ends, piece, start, text, result);
    }
    this.words += words;
    if (words > 0 && place === null) this.paragraphs += 1;
    return out;
  }

  /**
   * [text, result, read]: the word and its result in lower case when that
   * keeps their lengths, and the function that converts a part of the word as
   * the word was read.
   */
  reading(text, result) {
    if (this.fold && composed(text) === text) text = foldHomoglyphs(text);
    const lower = text.toLowerCase();
    const lowerResult = result.toLowerCase();
    if (lower.length === text.length && lowerResult.length === result.length) [text, result] = [lower, lowerResult];
    const scripts = this.source === "auto" ? (READINGS.get(wordClass(composed(text))) ?? EITHER) : [this.source];
    const readers = scripts.map((script) => (part) => mapWord(composed(part), this.transforms[script]));
    return [text, result, readers.find((read) => read(text) === result) ?? readers[0]];
  }
}

// --- one part ---------------------------------------------------------------------------

// What the text between two tags is: text of the paragraph, text of it that is
// marked as deleted, or the instruction of a field. null: nothing to convert.
export const IN_TEXT = "text";
export const DELETED = "deleted";
const INSTRUCTION = "instruction";

// How a text is written back: as it is in a CDATA section, with the escapes of
// a text, or with those of the value of an attribute.
export const AS_IS = 0;
export const AS_TEXT = 1;
export const AS_VALUE = 2;
// A line break that may be taken away with the hyphen before it (0.18.0): it is one
// character of the text, and the whole element in the file.
const BREAK = 7;

/** The node of the line break text[start:end]; and whether a node, or null, is one. */
export const breakNode = (start, end) => ({ at: start, places: [0, end - start], form: BREAK, strips: KEEPS, size: 1 });
export const isBreak = (node) => node !== null && node.form === BREAK;

// What a program does with a space at the edge of a text: keeps it; or drops it, and
// a new one is written as a no-break space (Word). A greater number: drops it, and
// the start tag that ends there gets xml:space="preserve" (Excel, where a formula
// may look for the text).
export const KEEPS = 0;
const STRIPS = 1;

/**
 * The texts of a paragraph, or of anything else converted on its own, as
 * [text, node]: node says where the text is (see Part.change), or is null for
 * what stands for a tab, a break or an object. ``mode``: what was read before it.
 * ``place``: of a text of a formula, where in it; there, ``run`` and ``last`` are
 * the m:rPr of the run now read, and of the last one with a text.
 */
export const makeBlock = (mode, place = null) => ({ main: [], deleted: [], removed: 0, mode, place, run: "", last: "" });

/**
 * One XML part: read() goes over it once, and leaves in ``changes`` and
 * ``tags`` what is to be written in place of what, as [start, end, new]; and in
 * ``texts``, if the conversion collects them, the texts that are counted, as
 * [where it begins, text].
 */
export class Part {
  constructor(text, openers, inside = null, conversion = null, prompts = false) {
    this.text = text;
    this.openers = openers;
    this.inside = inside;
    this.conversion = conversion;
    this.prompts = prompts;
    this.names = new Namespaces(KNOWN);
    this.parents = [];
    this.blocks = [];
    this.saved = [];
    this.mode = null;
    this.strips = KEEPS;
    this.preserved = 0; // the last start tag that got xml:space, where it ends
    this.fields = [];
    this.shapes = [];
    this.hidden = 0; // in a field that is kept, or in a prompt
    this.numbers = 0; // in the numbers of a chart
    this.versions = []; // the mc:AlternateContent that are open, see version()
    this.bound = false;
    this.unescape = unescape; // how a text is read: with more escapes in Excel
    this.at = 0; // where the element that ends now ends
    this.sheet = null; // of a workbook, see spreadsheets.js
    this.declared = false; // whether a <!DOCTYPE is passed over
    this.strict = false; // whether the attributes of every tag are read
    this.changes = [];
    this.breaks = new Set(); // where the line breaks that are taken away begin
    this.tags = [];
    this.texts = [];
    this.found = new Map();
  }

  /** The start tag text[start:end] has ``sub``. */
  has(sub, start, end) {
    return this.text.slice(start, end).includes(sub);
  }

  read() {
    const { text, names, parents } = this;
    const opened = [];
    const endings = [];
    let root = false;
    for (const [kind, start, end, name] of tokens(text, this.declared)) {
      if (kind <= CDATA) {
        if (this.mode !== null) this.add(kind, start, end);
        continue;
      }
      if (kind === END_TAG) {
        if (!opened.length || opened.pop() !== name) throw new MarkupError("an end tag that does not match");
        parents.pop();
        const [ending, before] = endings.pop();
        if (ending) {
          this.at = end;
          ending(this);
        }
        if (before !== null) names.restore(before);
        continue;
      }
      if (!opened.length) {
        if (root) throw new MarkupError("more than one root element");
        root = true;
      }
      if (this.strict && this.has("=", start, end)) {
        const found = attributes(text, start, end);
        if (found.length > 1 && new Set(found.map(([attribute]) => attribute)).size < found.length) {
          throw new MarkupError("an attribute twice");
        }
      }
      const before = this.has("xmlns", start, end) ? names.declare(text, start, end) : null;
      const known = names.name(name);
      let opener = this.openers.get(known);
      if (opener === undefined && this.mode !== null && this.inside !== null) opener = this.inside(known);
      const ending = opener ? opener(this, known, start, end) : null;
      if (kind === EMPTY) {
        if (ending) {
          this.at = end;
          ending(this);
        }
        if (before !== null) names.restore(before);
      } else {
        opened.push(name);
        parents.push(known);
        endings.push([ending, before]);
      }
    }
    if (opened.length || !root) throw new MarkupError(opened.length ? "an element with no end" : "no element");
  }

  /** The text text[start:end], for the block that is open. */
  add(kind, start, end) {
    const raw = this.text.slice(start, end);
    if (this.mode === INSTRUCTION) {
      this.fields.at(-1)?.instruction.push(raw); // a mark inside the instruction may have ended it
      return;
    }
    const [text, places] = kind === CDATA ? [raw, null] : this.unescape(raw);
    const form = kind === CDATA ? AS_IS : AS_TEXT;
    const item = [text, { at: start, places, form, strips: this.strips, size: text.length }];
    const block = this.blocks.at(-1);
    if (this.mode === DELETED) {
      block.deleted.push(item);
    } else {
      this.convert(block.deleted, true, block.place);
      block.main.push(item);
    }
  }

  /** An element that stands for ``text`` between two texts. ``node``: of a line break that may be taken away. */
  gap(text, node = null) {
    const block = this.blocks.at(-1);
    if (block === undefined) return;
    if (block.removed) {
      block.deleted.push([text, node]);
    } else {
      this.convert(block.deleted, true, block.place);
      block.main.push([text, node]);
    }
  }

  /** The value of an attribute, a text on its own. */
  value(start, end) {
    if (start < end) this.convert([this.item(start, end)]);
  }

  /** The value text[start:end] of an attribute, as a block has a text. */
  item(start, end) {
    const [text, places] = this.unescape(this.text.slice(start, end));
    return [text, { at: start, places, form: AS_VALUE, strips: KEEPS, size: text.length }];
  }

  /** Convert the texts of ``items`` together, and empty it. ``deleted``: they are marked as deleted. */
  convert(items, deleted = false, place = null) {
    if (!items.length) return;
    if (deleted && !this.conversion.deleted) {
      items.length = 0;
      return;
    }
    const ends = [];
    let size = 0;
    let whole = "";
    for (const [text] of items) {
      size += text.length;
      whole += text;
      ends.push(size);
    }
    let piece = 0;
    const counted = !this.versions.length || this.isFirst(whole);
    if (counted && this.conversion.collects && place === null) {
      this.collect(items.find(([, node]) => node !== null)?.[1].at ?? 0, whole);
    }
    let found;
    if (place === null) {
      const more = this.conversion.mends ? this.mending(items, whole) : [];
      found = this.conversion.changes(whole, ends, counted, ...more);
    } else {
      found = this.conversion.equation(whole, ends, counted, place);
    }
    for (const [start, end, written] of found) {
      while (ends[piece] <= start) piece += 1;
      const [text, node] = items[piece];
      if (node !== null) {
        const base = ends[piece] - text.length;
        this.change(node, start - base, end - base, written, whole.slice(start, end));
      }
    }
    items.length = 0;
  }

  /**
   * [shown, fixed]: what is to be known to mend ``whole``, the joined texts of
   * ``items`` (0.18.0): the text as its reader sees it, as long as ``whole``, and
   * the numbers of the items that have to stay.
   */
  mending(items, whole) {
    const fixed = [];
    items.forEach(([, node], n) => {
      if (node === null) fixed.push(n);
    });
    return [this.shown(items, whole), fixed];
  }

  shown(items, whole) {
    return whole;
  }

  /** Keep ``whole``, a text that begins at ``at``, if it has a word. */
  collect(at, whole) {
    if (hasWords(whole)) this.texts.push([at, whole]);
  }

  /**
   * False if ``whole``, a text in an mc:AlternateContent, is the text of an
   * earlier version of the same content once more.
   */
  isFirst(whole) {
    let first = true;
    for (const { version, seen } of this.versions.slice(0, VERSIONS)) {
      let [most, last, times] = seen.get(whole) ?? [0, version, 0];
      times = last === version ? times + 1 : 1;
      seen.set(whole, [Math.max(most, times), version, times]);
      if (times <= most) first = false;
    }
    return first;
  }

  /** ``written`` for ``old``, the units ``start`` to ``end`` of a text. */
  change({ at, places, form, strips, size }, start, end, written, old) {
    if (form === BREAK) {
      this.lineBreak(at, at + places[1], written);
      return;
    }
    if (strips > STRIPS) {
      const first = start === 0 && written.startsWith(" ") && !old.startsWith(" ");
      const lost = first || (end === size && written.endsWith(" ") && !old.endsWith(" "));
      if (lost && this.preserved !== strips) {
        this.preserved = strips;
        this.changes.push(this.preserving(strips));
      }
    } else if (strips) {
      // Word drops a space at the edge of this text; see documents.py.
      if (start === 0 && written[0] === " " && old[0] !== " ") written = `\u{A0}${written.slice(1)}`;
      if (end === size && written.endsWith(" ") && !old.endsWith(" ")) written = `${written.slice(0, -1)}\u{A0}`;
    }
    if (places !== null) [start, end] = [places[start], places[end]];
    this.changes.push([at + start, at + end, this.written(written, form)]);
  }

  /** ``written`` for the line break text[start:end]: with none it is taken away; else it stays. */
  lineBreak(start, end, written) {
    if (written) return;
    this.changes.push([start, end, ""]);
    this.breaks.add(start);
  }

  /**
   * The change that gives the start tag before ``end`` an
   * xml:space="preserve": in place of the value it has, if any.
   */
  preserving(end) {
    const found = attributes(this.text, this.text.lastIndexOf("<", end - 1), end).find(([name]) => name === "xml:space");
    return found ? [found[1], found[2], "preserve"] : [end - 1, end - 1, ' xml:space="preserve"'];
  }

  /** ``text`` with the escapes that its place needs. */
  written(text, form) {
    return form === AS_IS ? text : escape(text, form === AS_VALUE);
  }

  /** The language tag text[start:end]: the script of an Uzbek one. */
  tag(start, end) {
    const { script } = this.conversion;
    const match = script === null ? null : LANGUAGE_RE.exec(this.text.slice(start, end));
    if (match !== null && match[1].toLowerCase() !== script.toLowerCase()) this.tags.push([start + 3, start + 7, script]);
  }

  /** The value of the attribute ``wanted``, a name with the known prefix, of a start tag, or null. */
  attribute(wanted, start, end) {
    for (const [name, a, b] of attributes(this.text, start, end)) {
      if (this.names.name(name, true) === wanted) return unescape(this.text.slice(a, b))[0];
    }
    return null;
  }

  /** The part with its changes. Two over one another would write a broken file: they are refused. */
  result() {
    const out = [];
    let at = 0;
    let gone = 0;
    for (const [start, end, written] of [...this.changes, ...this.tags].sort((a, b) => a[0] - b[0] || a[1] - b[1])) {
      if (start < gone) continue; // the language of a line break that is taken away
      if (this.breaks.has(start)) gone = end;
      if (!(Number.isInteger(start) && Number.isInteger(end) && at <= start && start <= end)) {
        throw new DocumentError("damaged", `two changes over one another at ${start}`);
      }
      out.push(this.text.slice(at, start), written);
      at = end;
    }
    out.push(this.text.slice(at));
    return out.join("");
  }
}

// --- what an element does ------------------------------------------------------------------
//
// opener(part, name, start, end), for the start tag text[start:end] of the
// element name; it returns what is called with the part when the element ends,
// or nothing.

const LANGUAGE_RE = /^[uU][zZ]-([cC][yY][rR][lL]|[lL][aA][tT][nN])(?:-[uU][zZ])?$/u;

/** A paragraph whose text is in elements of its own (w:t, a:t). */
function paragraph(part) {
  part.blocks.push(makeBlock(part.mode));
  part.mode = null;
  return endBlock;
}

/** An element whose own text is converted on its own. */
export function textBlock(part) {
  part.blocks.push(makeBlock(part.mode));
  part.mode = IN_TEXT;
  part.strips = KEEPS;
  return endBlock;
}

export function endBlock(part) {
  const block = part.blocks.pop();
  part.mode = block.mode;
  part.convert(block.deleted, true, block.place);
  part.convert(block.main, false, block.place);
}

function runText(part, name, start, end) {
  if (!part.blocks.length) return null;
  if (part.hidden) {
    part.gap(" ");
    return null;
  }
  part.mode = name === "w:delText" || part.blocks.at(-1).removed ? DELETED : IN_TEXT;
  part.strips = name === "a:t" || part.has("preserve", start, end) ? KEEPS : STRIPS;
  return endText;
}

export function endText(part) {
  part.mode = null;
}

const gap = (text) => (part) => {
  part.gap(text);
};

/**
 * A line break: it goes, all of its element, when a word that it divides is
 * mended (0.18.0). The end of a page or of a column stays.
 */
function lineBreak(part, name, start, end) {
  const kind = part.conversion.mends ? part.attribute("w:type", start, end) : "page";
  if (kind === "page" || kind === "column") {
    part.gap("\n");
    return null;
  }
  const node = breakNode(start, end);
  part.gap("\n", node);
  return () => {
    node.places[1] = part.at - start;
  };
}

/** A formula: an object in its paragraph, and a text of its own (0.18.0). */
function equation(part) {
  part.gap(" ");
  part.blocks.push(makeBlock(part.mode, 0));
  part.mode = null;
  return endBlock;
}

const OBJECT_MARK = "\u{FFFC}";

/** A part of a formula with a text of its own: a base, an index, a numerator (Python's _argument). */
function argument(part, name) {
  const outer = part.blocks.at(-1)?.place ?? null;
  if (outer === null) return null;
  let place = outer;
  if (name === "m:sub" || name === "m:sup") place = INDEX;
  else if (name === "m:fName") place |= NAME;
  else if (name !== "m:e") place &= INDEX;
  part.gap(OBJECT_MARK);
  part.blocks.push(makeBlock(null, place));
  return endBlock;
}

function equationRun(part) {
  if (part.blocks.length) part.blocks.at(-1).run = "";
}

/** The properties of a run of a formula: whether it is a variable or a text. */
const equationStyle = (part, name, start) => () => {
  if (part.blocks.length) part.blocks.at(-1).run = part.text.slice(start, part.at);
};

function equationText(part) {
  const block = part.blocks.at(-1);
  if (block === undefined || block.place === null) return null;
  if (part.hidden) {
    part.gap(" ");
    return null;
  }
  // A variable beside a word is not a letter of it.
  if (block.run !== block.last && (block.main.length || block.deleted.length)) part.gap(OBJECT_MARK);
  block.last = block.run;
  part.mode = block.removed ? DELETED : IN_TEXT;
  part.strips = KEEPS;
  return endText;
}

/** w:tab is a tab in a run, and the place of a tab stop in w:tabs. */
function runTab(part) {
  if (part.parents.at(-1) === "w:r") part.gap("\t");
}

function removed(part) {
  const block = part.blocks.at(-1);
  if (block === undefined) return null;
  block.removed += 1;
  return () => {
    block.removed -= 1;
  };
}

/** An element whose text is kept: a field of a slide. */
export function hide(part) {
  part.gap(" ");
  part.hidden += 1;
  return show;
}

export function show(part) {
  part.hidden -= 1;
}

const FIELD_NAME_RE = new RegExp("[^ \\t\\r\\n\\\\]+", "u");

/** True if a field with this instruction, whose first word is the name of the field, keeps its result. */
function isKept(instruction) {
  const name = FIELD_NAME_RE.exec(instruction);
  return name !== null && KEPT_FIELDS.has(name[0].toUpperCase());
}

function simpleField(part, name, start, end) {
  return isKept(part.attribute("w:instr", start, end) ?? "") ? hide(part) : null;
}

/**
 * w:fldChar: a field is its instruction, then its result, and may be in
 * another's. ``part.fields`` has the texts of the instruction, whether it is
 * still read, and whether the text is hidden, for each that is open.
 */
function fieldMark(part, name, start, end) {
  const kind = part.attribute("w:fldCharType", start, end);
  const field = part.fields.at(-1);
  if (kind === "begin") {
    part.fields.push({ instruction: [], reading: true, hidden: true });
    part.hidden += 1;
  } else if (kind === "separate" && field?.reading) {
    field.reading = false;
    field.hidden = isKept(field.instruction.join(""));
    if (!field.hidden) part.hidden -= 1;
  } else if (kind === "end" && field) {
    part.fields.pop();
    if (field.hidden) part.hidden -= 1;
  }
}

function instruction(part) {
  if (!part.fields.at(-1)?.reading) return null;
  part.mode = INSTRUCTION;
  return endText;
}

function shape(part) {
  part.shapes.push(0);
  return endShape;
}

function endShape(part) {
  part.hidden -= part.shapes.pop();
}

/** p:ph: the shape is a placeholder. In a layout or a master, its text is a prompt. */
function placeholder(part) {
  if (part.prompts && part.shapes.at(-1) === 0) {
    part.shapes[part.shapes.length - 1] = 1;
    part.hidden += 1;
  }
}

// mc:AlternateContent has the same content in two versions or more. All of them
// are converted, and a text that an earlier one has is counted once (see
// documents.py). In one another they are told apart to this depth.
const VERSIONS = 8;

function versions(part) {
  part.versions.push({ version: 0, seen: new Map() });
  return endVersions;
}

function endVersions(part) {
  part.versions.pop();
}

function version(part) {
  if (part.versions.length) part.versions.at(-1).version += 1;
}

function numbers(part) {
  part.numbers += 1;
  return endNumbers;
}

function endNumbers(part) {
  part.numbers -= 1;
}

const chartText = (part) => (part.numbers ? null : textBlock(part));

/** ``whole`` with the changes ``found`` made. */
export function applied(whole, found) {
  let out = "";
  let at = 0;
  for (const [start, end, written] of found) {
    out += whole.slice(at, start) + written;
    at = end;
  }
  return out + whole.slice(at);
}

/**
 * ``written`` for the units ``start`` to ``end`` of the joined texts of
 * ``items``: in the first text that has any of them.
 */
export function write(part, items, start, end, written) {
  let at = 0;
  for (const [text, node] of items) {
    const a = Math.max(start - at, 0);
    const b = Math.min(end - at, text.length);
    if (a < b && node !== null) {
      part.change(node, a, b, written, text.slice(a, b));
      written = "";
    }
    at += text.length;
  }
}

/** The texts of the block that ends, which is not converted yet. */
export function taken(part) {
  const block = part.blocks.pop();
  part.mode = block.mode;
  return block.main;
}

export const joined = (items) => items.map(([text]) => text).join("");

// In the format of a number: a character after one of these three is not a code
// (after _ it is only a width, after * it fills the cell); then the codes in
// brackets, and a text in quotes.
const FORMAT_RE = /[\\_*].|\[[^[\]]*\]|"([^"]*)"/gsu;
// The most characters Excel takes in one.
const LONGEST_FORMAT = 255;

/**
 * Convert the texts in quotes of the format of a number (0.18.0): #,##0" сўм".
 * No other letter is one of a text for sure: д may be the code of a day.
 */
function formatCode(part, items) {
  const code = joined(items);
  const texts = [...code.matchAll(FORMAT_RE)].filter((match) => match[1]);
  const change = (counted) =>
    texts.flatMap(({ index, 1: text }) =>
      part.conversion.formatText(text, counted).map(([a, b, written]) => [index + 1 + a, index + 1 + b, written]),
    );
  if (cpLength(applied(code, change(false))) > Math.max(LONGEST_FORMAT, cpLength(code))) return;
  for (const [start, end, written] of change(true)) write(part, items, start, end, written);
}

export function numberFormat(part, name, start, end) {
  for (const [attribute, a, b] of attributes(part.text, start, end)) {
    if (attribute === "formatCode" && a < b) formatCode(part, [part.item(a, b)]);
  }
}

/** The format of the numbers of a chart, as an element. */
function formatElement(part) {
  textBlock(part);
  return (ending) => formatCode(ending, taken(ending));
}

/** The alternative text of a picture or a shape. */
export function described(part, name, start, end) {
  for (const [attribute, a, b] of attributes(part.text, start, end)) {
    if (attribute === "descr" || attribute === "title") part.value(a, b);
  }
}

/** The title and the description of a table of Word. */
function caption(part, name, start, end) {
  for (const [attribute, a, b] of attributes(part.text, start, end)) {
    if (part.names.name(attribute, true) === "w:val") part.value(a, b);
  }
}

const LANGUAGE_ATTRIBUTES = new Set(["w:val", "w:eastAsia", "w:bidi", "lang", "altLang"]);

function language(part, name, start, end) {
  if (!part.has("uz-", start, end)) return;
  for (const [attribute, a, b] of attributes(part.text, start, end)) {
    if (LANGUAGE_ATTRIBUTES.has(part.names.name(attribute, true))) part.tag(a, b);
  }
}

function binding(part) {
  part.bound = true;
}

const object = gap(" ");

// WordprocessingML, PresentationML, DrawingML, charts and the core properties.
export const OOXML = new Map(
  Object.entries({
    "w:p": paragraph,
    "a:p": paragraph,
    "w:t": runText,
    "a:t": runText,
    "w:delText": runText,
    "w:tab": runTab,
    "w:ptab": gap("\t"),
    "w:br": lineBreak,
    "w:cr": lineBreak,
    "a:br": lineBreak,
    "w:noBreakHyphen": gap("-"),
    "w:sym": object,
    "w:drawing": object,
    "w:pict": object,
    "w:object": object,
    "m:oMath": equation,
    "m:e": argument,
    "m:num": argument,
    "m:den": argument,
    "m:sub": argument,
    "m:sup": argument,
    "m:deg": argument,
    "m:lim": argument,
    "m:fName": argument,
    "m:r": equationRun,
    "m:rPr": equationStyle,
    "m:t": equationText,
    "w:footnoteReference": object,
    "w:endnoteReference": object,
    "w:commentReference": object,
    "w:footnoteRef": object,
    "w:endnoteRef": object,
    "w:annotationRef": object,
    "w:del": removed,
    "w:moveFrom": removed,
    "w:fldSimple": simpleField,
    "w:fldChar": fieldMark,
    "w:instrText": instruction,
    "a:fld": hide,
    "p:sp": shape,
    "p:pic": shape,
    "p:graphicFrame": shape,
    "p:cxnSp": shape,
    "p:ph": placeholder,
    "p:text": textBlock,
    "c:v": chartText,
    "cx:v": chartText,
    "cx:pt": chartText,
    "c:numCache": numbers,
    "c:numLit": numbers,
    "cx:numDim": numbers,
    "c:formatCode": formatElement,
    "c:numFmt": numberFormat,
    "cx:numFmt": numberFormat,
    "cx:lvl": numberFormat,
    "wp:docPr": described,
    "pic:cNvPr": described,
    "p:cNvPr": described,
    "wps:cNvPr": described,
    "wpg:cNvPr": described,
    "cdr:cNvPr": described,
    "w:tblCaption": caption,
    "w:tblDescription": caption,
    "w:lang": language,
    "w:themeFontLang": language,
    "a:rPr": language,
    "a:defRPr": language,
    "a:endParaRPr": language,
    "w:dataBinding": binding,
    "w15:dataBinding": binding,
    "mc:AlternateContent": versions,
    "mc:Choice": version,
    "mc:Fallback": version,
    "dc:title": textBlock,
    "dc:subject": textBlock,
    "dc:description": textBlock,
    "cp:keywords": textBlock,
    "cp:value": textBlock,
  }),
);

export const odfGap = (text) => (part) => {
  if (part.mode !== null) part.gap(text);
};

/**
 * An element in a paragraph whose own text is not text of it: a frame, a
 * note, a date. What is in it is read as if it were outside.
 */
export function odfObject(part) {
  if (part.mode === null) return null;
  part.gap(" ");
  part.saved.push(part.mode);
  part.mode = null;
  return endObject;
}

function endObject(part) {
  part.mode = part.saved.pop();
}

export const odfParagraph = (part) => (part.hidden ? null : textBlock(part));

// The placeholders of a master whose text is shown on the slides: no prompts.
const SHOWN_CLASSES = new Set(["header", "footer", "date-time", "page-number"]);

/**
 * True if a frame of a master holds a prompt: it has a class (title, outline,
 * notes...) but not one of SHOWN_CLASSES, or is marked as a placeholder and
 * has none. LibreOffice does not mark the placeholders of an ODP it makes
 * from a PPTX: they have the class alone.
 */
function isPrompt(part, start, end) {
  const kind = part.attribute("presentation:class", start, end);
  if (kind !== null) return !SHOWN_CLASSES.has(kind);
  return part.attribute("presentation:placeholder", start, end) === "true";
}

/**
 * draw:frame and draw:custom-shape: an object, and in the masters of a
 * presentation, where it is a placeholder, a prompt ("Click to edit"), as p:ph
 * in PPTX (0.12.0).
 */
function odfFrame(part, name, start, end) {
  const ending = odfObject(part);
  if (!part.prompts || !isPrompt(part, start, end)) return ending;
  part.hidden += 1;
  return () => {
    part.hidden -= 1;
    if (ending) ending(part);
  };
}

/**
 * In a paragraph of ODF, the elements of the text namespace that are not in
 * the table, and those of a namespace not known, hold text of it; any other
 * is an object.
 */
export const inParagraph = (name) => (name.startsWith("text:") || name.startsWith("?:") ? null : odfObject);

function odfLanguage(part, name, start, end) {
  const { script } = part.conversion;
  if (script === null) return;
  let uzbek = false;
  const found = [];
  for (const [written, a, b] of attributes(part.text, start, end)) {
    const attribute = part.names.name(written, true);
    const value = part.text.slice(a, b);
    if (attribute === "fo:language") uzbek = value === "uz";
    else if (attribute === "fo:script" && (value === "Cyrl" || value === "Latn")) found.push([a, b, value]);
    else if (attribute === "style:rfc-language-tag") part.tag(a, b);
  }
  if (uzbek) for (const [a, b, value] of found) if (value !== script) part.tags.push([a, b, script]);
}

const ODF_FIELDS = (
  "note page-number page-count date time creation-date creation-time modification-date modification-time " +
  "print-date print-time editing-duration author-name author-initials initial-creator creator printed-by " +
  "file-name template-name sender-firstname sender-lastname sender-initials sender-email sender-company " +
  "sender-position sender-title sender-street sender-city sender-postal-code sender-country " +
  "sender-state-or-province sender-phone-private sender-phone-work sender-fax database-display " +
  "database-name bibliography-mark script"
).split(" ");

// OpenDocument: content.xml, styles.xml and meta.xml.
export const ODF = new Map([
  ["text:p", odfParagraph],
  ["text:h", odfParagraph],
  ["draw:frame", odfFrame],
  ["draw:custom-shape", odfFrame],
  ...[
    "svg:title",
    "svg:desc",
    "table:title",
    "table:desc",
    "dc:title",
    "dc:subject",
    "dc:description",
    "meta:keyword",
  ].map((name) => [name, textBlock]),
  ["text:tab", odfGap("\t")],
  ["text:line-break", (part, ...tag) => (part.mode === null ? null : lineBreak(part, ...tag))],
  ["text:s", odfGap(" ")],
  ["style:text-properties", odfLanguage],
  ...ODF_FIELDS.map((name) => [`text:${name}`, odfObject]),
]);

function contentType(part, name, start, end) {
  const key = part.attribute(name === "ct:Override" ? "PartName" : "Extension", start, end);
  const kind = part.attribute("ContentType", start, end);
  if (key && kind) part.found.set(`${name} ${key.toLowerCase()}`, kind.toLowerCase());
}

export const CONTENT_TYPES = new Map([
  ["ct:Override", contentType],
  ["ct:Default", contentType],
]);

function fileEntry(part, name, start, end) {
  part.found.set(part.attribute("manifest:full-path", start, end), part.attribute("manifest:media-type", start, end));
}

function encryption() {
  throw new DocumentError("encrypted", "an ODF document with a password");
}

function relation(part, name, start, end) {
  if (part.attribute("TargetMode", start, end) !== "External") {
    part.found.set(part.attribute("Id", start, end), part.attribute("Target", start, end) ?? "");
  }
}

export const RELATIONS = new Map([["rel:Relationship", relation]]);

export const MANIFEST = new Map([
  ["manifest:file-entry", fileEntry],
  ["manifest:encryption-data", encryption],
]);
