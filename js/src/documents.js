// DOCX, PPTX, ODT and ODP documents converted (0.11.0). A port of
// src/akademtranslit/documents.py; the docstrings there are the documentation.
//
// An entry of its own, "akademtranslit/documents": index.js does not load it.
// Offsets are UTF-16 units here, and code points in Python; the texts that are
// written are the same.

import { convertText, readArguments, steps } from "./convert.js";
import { DocumentError, MAX_ENTRIES, latin1, readArchive, unpack, writeArchive } from "./archive.js";
import { confidence, toCyrillicNotes } from "./detailed.js";
import {
  CDATA,
  EMPTY,
  END_TAG,
  MarkupError,
  Namespaces,
  attributes,
  escape,
  tokens,
  trimmed,
  unescape,
} from "./markup.js";
import { CYRILLIC_WORD, LATIN_1995_WORD, LATIN_2026_WORD, O_FORM_WORD, mapWord, wordClass } from "./rules.js";
import { foldHomoglyphs } from "./scripts.js";
import { CYRILLIC, LATIN_1995, LATIN_2026, SCRIPTS } from "./tables.js";
import { LETTER, cpLength, readOptions, repr, typeName } from "./unicode.js";

export { DocumentError, MAX_ENTRIES };

/** The formats, as documentFormat() and report.format name them. */
export const FORMATS = Object.freeze(["docx", "pptx", "odt", "odp"]);

/** The most bytes a document may have unpacked, unless maxUnpacked says otherwise. */
export const MAX_UNPACKED = 512 * 1024 * 1024;

/** The codes of report.warnings (see documents.py, WARNINGS). */
export const WARNINGS = Object.freeze(["macro", "signature", "embedded-file", "not-utf-8", "data-binding"]);

const LETTER_RE = new RegExp(LETTER, "u");
const ASCII_RE = /^[\x00-\x7F]*$/u;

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
  [`${OASIS}manifest:1.0`, "manifest"],
]);

const WORD = "application/vnd.openxmlformats-officedocument.wordprocessingml.";
const SLIDES = "application/vnd.openxmlformats-officedocument.presentationml.";
const DRAWING = "application/vnd.openxmlformats-officedocument.drawingml.";

// The content type of the main part, in lower case -> the format.
const MAIN_TYPES = new Map([
  [`${WORD}document.main+xml`, "docx"],
  [`${WORD}template.main+xml`, "docx"],
  ["application/vnd.ms-word.document.macroenabled.main+xml", "docx"],
  ["application/vnd.ms-word.template.macroenabledtemplate.main+xml", "docx"],
  [`${SLIDES}presentation.main+xml`, "pptx"],
  [`${SLIDES}template.main+xml`, "pptx"],
  [`${SLIDES}slideshow.main+xml`, "pptx"],
  ["application/vnd.ms-powerpoint.presentation.macroenabled.main+xml", "pptx"],
  ["application/vnd.ms-powerpoint.template.macroenabled.main+xml", "pptx"],
  ["application/vnd.ms-powerpoint.slideshow.macroenabled.main+xml", "pptx"],
]);

// The content types of the other parts that are read. styles, settings and
// numbering have language tags and no text.
const TEXT_TYPES = new Set([
  ...["header", "footer", "footnotes", "endnotes", "comments", "document.glossary", "styles", "settings", "numbering"].map(
    (kind) => `${WORD}${kind}+xml`,
  ),
  ...["slide", "notesslide", "comments"].map((kind) => `${SLIDES}${kind}+xml`),
  ...["chart", "chartshapes", "diagramdata"].map((kind) => `${DRAWING}${kind}+xml`),
  "application/vnd.ms-powerpoint.comments+xml",
  "application/vnd.ms-office.chartex+xml",
  "application/vnd.ms-office.drawingml.diagramdrawing+xml",
  "application/vnd.openxmlformats-package.core-properties+xml",
]);

// The same, for the layouts and the masters: the text of a placeholder there
// is a prompt ("Click to add a title"), which the slides do not show.
const PROMPT_TYPES = new Set(
  ["slidelayout", "slidemaster", "notesmaster", "handoutmaster"].map((kind) => `${SLIDES}${kind}+xml`),
);

const ODF_TYPES = new Map([
  ["application/vnd.oasis.opendocument.text", "odt"],
  ["application/vnd.oasis.opendocument.text-template", "odt"],
  ["application/vnd.oasis.opendocument.presentation", "odp"],
  ["application/vnd.oasis.opendocument.presentation-template", "odp"],
]);
const ODF_PARTS = ["content.xml", "styles.xml", "meta.xml"];

// The fields of Word whose result is not text of the author: a date, the
// number of a page, the name of a person or of a file, a merged value.
const KEPT_FIELDS = new Set(
  (
    "DATE TIME CREATEDATE SAVEDATE PRINTDATE EDITTIME PAGE NUMPAGES SECTIONPAGES PAGEREF AUTHOR LASTSAVEDBY " +
    "USERNAME USERINITIALS USERADDRESS FILENAME TEMPLATE MERGEFIELD"
  ).split(" "),
);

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

const composed = (text) => text.normalize("NFC");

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

/** The arguments of one convertDocument(), read (readArguments), and its counts. */
class Conversion {
  constructor(read) {
    const { source, target, table, fold } = read;
    this.read = read;
    this.source = source;
    this.fold = fold;
    this.transforms = Object.fromEntries(SCRIPTS.map((script) => [script, remembered(steps(script, target, table))]));
    const notes = Object.fromEntries(
      SCRIPTS.map((script) => [script, remembered((word) => toCyrillicNotes(word, script, table))]),
    );
    this.notes = (word, script) => notes[script](word);
    this.script = target === CYRILLIC ? "Cyrl" : "Latn";
    this.paragraphs = 0;
    this.words = 0;
    this.changed = 0;
    this.ambiguous = new Map();
  }

  /**
   * What converting ``whole`` changes in it, as [start, end, new] in order,
   * none over two of the pieces that end at ``ends``. ``counted``: whether its
   * words go into the counts of the report.
   */
  changes(whole, ends, counted = true) {
    if (ASCII_RE.test(whole)) {
      if (!LETTER_RE.test(whole)) return [];
    } else if (MARKS_RE.test(whole) || (!LETTER_RE.test(whole) && composed(whole) === whole)) {
      return [];
    }
    const { source, target, settings, table } = this.read;
    const records = [];
    convertText(whole, source, target, settings, table, true, {
      ...this.read,
      records,
      transforms: this.transforms,
      cyrillicNotes: this.notes,
    });
    const out = [];
    let words = 0;
    let piece = 0;
    for (const [start, end, result, reasons] of records) {
      const text = whole.slice(start, end);
      if (counted && LETTER_RE.test(text)) {
        words += 1;
        if (result !== text) this.changed += 1;
        if (confidence(reasons) === "ambiguous") this.ambiguous.set(text, (this.ambiguous.get(text) ?? 0) + 1);
      }
      if (result === text) continue;
      while (ends[piece] <= start) piece += 1;
      if (end <= ends[piece]) {
        out.push([start, end, result]);
        continue;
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
    }
    this.words += words;
    if (words > 0) this.paragraphs += 1;
    return out;
  }

  /** Where in ``result`` each part of ``text``, a word cut at ``places``, ends (see documents.py, _cuts). */
  #cuts(text, result, places) {
    const size = cpLength(text);
    if (!LETTER_RE.test(text) && size === cpLength(result)) return places;
    if (size > LONGEST) return places.map(() => result.length);
    let read;
    [text, result, read] = this.#reading(text, result);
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
   * [text, result, read]: the word and its result in lower case when that
   * keeps their lengths, and the function that converts a part of the word as
   * the word was read.
   */
  #reading(text, result) {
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
const IN_TEXT = "text";
const DELETED = "deleted";
const INSTRUCTION = "instruction";

// How a text is written back: as it is in a CDATA section, with the escapes of
// a text, or with those of the value of an attribute.
const AS_IS = 0;
const AS_TEXT = 1;
const AS_VALUE = 2;

/**
 * The texts of a paragraph, or of anything else converted on its own, as
 * [text, node]: node says where the text is (see Part.change), or is null for
 * what stands for a tab, a break or an object. ``mode``: what was read before it.
 */
const makeBlock = (mode) => ({ main: [], deleted: [], removed: 0, mode });

/**
 * One XML part: read() goes over it once, and leaves in ``changes`` and
 * ``tags`` what is to be written in place of what, as [start, end, new].
 */
class Part {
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
    this.strips = false;
    this.fields = [];
    this.shapes = [];
    this.hidden = 0; // in a field that is kept, or in a prompt
    this.numbers = 0; // in the numbers of a chart
    this.versions = []; // the mc:AlternateContent that are open, see version()
    this.bound = false;
    this.changes = [];
    this.tags = [];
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
    for (const [kind, start, end, name] of tokens(text)) {
      if (kind <= CDATA) {
        if (this.mode !== null) this.add(kind, start, end);
        continue;
      }
      if (kind === END_TAG) {
        if (!opened.length || opened.pop() !== name) throw new MarkupError("an end tag that does not match");
        parents.pop();
        const [ending, before] = endings.pop();
        if (ending) ending(this);
        if (before !== null) names.restore(before);
        continue;
      }
      if (!opened.length) {
        if (root) throw new MarkupError("more than one root element");
        root = true;
      }
      const before = this.has("xmlns", start, end) ? names.declare(text, start, end) : null;
      const known = names.name(name);
      let opener = this.openers.get(known);
      if (opener === undefined && this.mode !== null && this.inside !== null) opener = this.inside(known);
      const ending = opener ? opener(this, known, start, end) : null;
      if (kind === EMPTY) {
        if (ending) ending(this);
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
    const [text, places] = kind === CDATA ? [raw, null] : unescape(raw);
    const form = kind === CDATA ? AS_IS : AS_TEXT;
    const item = [text, { at: start, places, form, strips: this.strips, size: text.length }];
    const block = this.blocks.at(-1);
    if (this.mode === DELETED) {
      block.deleted.push(item);
    } else {
      this.convert(block.deleted);
      block.main.push(item);
    }
  }

  /** An element that stands for ``text`` between two texts. */
  gap(text) {
    const block = this.blocks.at(-1);
    if (block === undefined) return;
    if (block.removed) {
      block.deleted.push([text, null]);
    } else {
      this.convert(block.deleted);
      block.main.push([text, null]);
    }
  }

  /** The value of an attribute, a text on its own. */
  value(start, end) {
    if (start >= end) return;
    const [text, places] = unescape(this.text.slice(start, end));
    this.convert([[text, { at: start, places, form: AS_VALUE, strips: false, size: text.length }]]);
  }

  /** Convert the texts of ``items`` together, and empty it. */
  convert(items) {
    if (!items.length) return;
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
    for (const [start, end, written] of this.conversion.changes(whole, ends, counted)) {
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
    if (strips) {
      // Word drops a space at the edge of this text; see documents.py.
      if (start === 0 && written[0] === " " && old[0] !== " ") written = `\u{A0}${written.slice(1)}`;
      if (end === size && written.endsWith(" ") && !old.endsWith(" ")) written = `${written.slice(0, -1)}\u{A0}`;
    }
    if (places !== null) [start, end] = [places[start], places[end]];
    this.changes.push([at + start, at + end, form === AS_IS ? written : escape(written, form === AS_VALUE)]);
  }

  /** The language tag text[start:end]: the script of an Uzbek one. */
  tag(start, end) {
    const match = LANGUAGE_RE.exec(this.text.slice(start, end));
    if (match !== null && match[1] !== this.conversion.script) {
      this.tags.push([start + 3, start + 7, this.conversion.script]);
    }
  }

  /** The value of the attribute ``wanted``, a name with the known prefix, of a start tag, or null. */
  attribute(wanted, start, end) {
    for (const [name, a, b] of attributes(this.text, start, end)) {
      if (this.names.name(name, true) === wanted) return unescape(this.text.slice(a, b))[0];
    }
    return null;
  }

  /** The part with its changes. */
  result() {
    const out = [];
    let at = 0;
    for (const [start, end, written] of [...this.changes, ...this.tags].sort((a, b) => a[0] - b[0])) {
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

const LANGUAGE_RE = /^uz-(Cyrl|Latn)(?:-UZ)?$/u;

/** A paragraph whose text is in elements of its own (w:t, a:t). */
function paragraph(part) {
  part.blocks.push(makeBlock(part.mode));
  part.mode = null;
  return endBlock;
}

/** An element whose own text is converted on its own. */
function textBlock(part) {
  part.blocks.push(makeBlock(part.mode));
  part.mode = IN_TEXT;
  part.strips = false;
  return endBlock;
}

function endBlock(part) {
  const block = part.blocks.pop();
  part.mode = block.mode;
  part.convert(block.deleted);
  part.convert(block.main);
}

function runText(part, name, start, end) {
  if (!part.blocks.length) return null;
  if (part.hidden) {
    part.gap(" ");
    return null;
  }
  part.mode = name === "w:delText" || part.blocks.at(-1).removed ? DELETED : IN_TEXT;
  part.strips = name !== "a:t" && !part.has("preserve", start, end);
  return endText;
}

function endText(part) {
  part.mode = null;
}

const gap = (text) => (part) => {
  part.gap(text);
};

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
function hide(part) {
  part.gap(" ");
  part.hidden += 1;
  return show;
}

function show(part) {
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

/** The alternative text of a picture or a shape. */
function described(part, name, start, end) {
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
const OOXML = new Map(
  Object.entries({
    "w:p": paragraph,
    "a:p": paragraph,
    "w:t": runText,
    "a:t": runText,
    "w:delText": runText,
    "w:tab": runTab,
    "w:ptab": gap("\t"),
    "w:br": gap("\n"),
    "w:cr": gap("\n"),
    "a:br": gap("\n"),
    "w:noBreakHyphen": gap("-"),
    "w:sym": object,
    "w:drawing": object,
    "w:pict": object,
    "w:object": object,
    "m:oMath": object,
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

const odfGap = (text) => (part) => {
  if (part.mode !== null) part.gap(text);
};

/**
 * An element in a paragraph whose own text is not text of it: a frame, a
 * note, a date. What is in it is read as if it were outside.
 */
function odfObject(part) {
  if (part.mode === null) return null;
  part.gap(" ");
  part.saved.push(part.mode);
  part.mode = null;
  return endObject;
}

function endObject(part) {
  part.mode = part.saved.pop();
}

const odfParagraph = (part) => (part.hidden ? null : textBlock(part));

/**
 * draw:frame: an object, and in the masters of a presentation, where it is a
 * placeholder, a prompt ("Click to edit"), as p:ph in PPTX (0.12.0).
 */
function odfFrame(part, name, start, end) {
  const ending = odfObject(part);
  if (!part.prompts || part.attribute("presentation:placeholder", start, end) !== "true") return ending;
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
const inParagraph = (name) => (name.startsWith("text:") || name.startsWith("?:") ? null : odfObject);

function odfLanguage(part, name, start, end) {
  let uzbek = false;
  const found = [];
  for (const [written, a, b] of attributes(part.text, start, end)) {
    const attribute = part.names.name(written, true);
    const value = part.text.slice(a, b);
    if (attribute === "fo:language") uzbek = value === "uz";
    else if (attribute === "fo:script" && (value === "Cyrl" || value === "Latn")) found.push([a, b, value]);
    else if (attribute === "style:rfc-language-tag") part.tag(a, b);
  }
  const { script } = part.conversion;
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
const ODF = new Map([
  ["text:p", odfParagraph],
  ["text:h", odfParagraph],
  ["draw:frame", odfFrame],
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
  ["text:line-break", odfGap("\n")],
  ["text:s", odfGap(" ")],
  ["style:text-properties", odfLanguage],
  ...ODF_FIELDS.map((name) => [`text:${name}`, odfObject]),
]);

function contentType(part, name, start, end) {
  const key = part.attribute(name === "ct:Override" ? "PartName" : "Extension", start, end);
  const kind = part.attribute("ContentType", start, end);
  if (key && kind) part.found.set(`${name} ${key.toLowerCase()}`, kind.toLowerCase());
}

const CONTENT_TYPES = new Map([
  ["ct:Override", contentType],
  ["ct:Default", contentType],
]);

function fileEntry(part, name, start, end) {
  part.found.set(part.attribute("manifest:full-path", start, end), part.attribute("manifest:media-type", start, end));
}

function encryption() {
  throw new DocumentError("encrypted", "an ODF document with a password");
}

const MANIFEST = new Map([
  ["manifest:file-entry", fileEntry],
  ["manifest:encryption-data", encryption],
]);

// --- the document -------------------------------------------------------------------------

const ENCODING_RE = new RegExp("^[ \\t\\r\\n=]*([^ \\t\\r\\n=])([^]*)$", "u");

/** The text of a part, or null if it is not UTF-8. A byte order mark stays, as its first character. */
function decoded(data) {
  let text;
  try {
    text = new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(data);
  } catch (error) {
    if (error instanceof TypeError) return null;
    throw new DocumentError("too-large", "a part longer than a string may be");
  }
  const start = text[0] === "\u{FEFF}" ? 1 : 0;
  if (text.startsWith("<?xml", start)) {
    const end = text.indexOf("?>", start);
    const declaration = end < 0 ? "" : text.slice(start, end);
    const at = declaration.indexOf("encoding");
    const value = at < 0 ? null : ENCODING_RE.exec(declaration.slice(at + 8));
    if (value !== null && !["utf-8", "us-ascii"].includes(value[2].split(value[1], 1)[0].toLowerCase())) return null;
  } else if (text.slice(start, start + 4).includes("\0")) {
    return null; // UTF-16 or UTF-32 with no byte order mark
  }
  return text;
}

function readPart(part, name) {
  try {
    part.read();
  } catch (error) {
    if (error instanceof MarkupError) throw new DocumentError("damaged", `${name}: ${error.message}`);
    throw error;
  }
  return part;
}

/** What the openers find in a part that says what the others are. */
async function findIn(entry, openers) {
  const text = decoded(await unpack(entry));
  if (text === null) throw new DocumentError("damaged", `${entry.name}: not UTF-8`);
  return readPart(new Part(text, openers), entry.name).found;
}

const notADocument = () => new DocumentError("unsupported-format", "not a DOCX, PPTX, ODT or ODP file");

/**
 * {format, parts, types} of an archive: the parts to read, name -> whether it
 * has prompts, and the types of its parts by name.
 */
async function readKind(entries) {
  const names = new Map(entries.map((entry) => [entry.name, entry]));
  if (names.has("mimetype")) {
    const format = ODF_TYPES.get(trimmed(latin1(await unpack(names.get("mimetype")))));
    if (format === undefined) throw notADocument();
    const manifest = names.get("META-INF/manifest.xml");
    const types = manifest === undefined ? new Map() : await findIn(manifest, MANIFEST);
    if (!names.has("content.xml")) throw new DocumentError("damaged", "no content.xml");
    const present = ODF_PARTS.filter((name) => names.has(name));
    return { format, types, parts: new Map(present.map((name) => [name, format === "odp" && name === "styles.xml"])) };
  }
  if (!names.has("[Content_Types].xml")) throw notADocument();
  const found = await findIn(names.get("[Content_Types].xml"), CONTENT_TYPES);
  const types = new Map();
  for (const name of names.keys()) {
    const low = name.toLowerCase();
    const extension = low.slice(low.lastIndexOf(".") + 1);
    types.set(name, found.get(`ct:Override /${low}`) ?? found.get(`ct:Default ${extension}`) ?? "");
  }
  const main = [...types.values()].find((kind) => MAIN_TYPES.has(kind));
  if (main === undefined) {
    if ([...found.values()].some((kind) => MAIN_TYPES.has(kind))) throw new DocumentError("damaged", "no main part");
    throw notADocument();
  }
  const parts = new Map();
  for (const [name, kind] of types) {
    if (MAIN_TYPES.has(kind) || TEXT_TYPES.has(kind) || PROMPT_TYPES.has(kind)) parts.set(name, PROMPT_TYPES.has(kind));
  }
  return { format: MAIN_TYPES.get(main), types, parts };
}

/** The code of WARNINGS that the name of a part gives, or null. */
function warningOf(name, { format, types }) {
  const low = name.toLowerCase();
  if (low.endsWith(".rels") || low.endsWith("/")) return null;
  if (format === "odt" || format === "odp") {
    if (low.startsWith("basic/") || low.startsWith("scripts/")) {
      return low.endsWith("/script-lb.xml") || low.endsWith("/script-lc.xml") ? null : "macro";
    }
    if (low === "meta-inf/documentsignatures.xml" || low === "meta-inf/macrosignatures.xml") return "signature";
    if (types.get(name) === "application/vnd.sun.star.oleobject") return "embedded-file";
    if (name.endsWith("/content.xml")) {
      const formula = "application/vnd.oasis.opendocument.formula";
      return types.get(name.slice(0, -"content.xml".length)) === formula ? null : "embedded-file";
    }
    return null;
  }
  if (low.endsWith("vbaproject.bin")) return "macro";
  if (low.startsWith("_xmlsignatures/") && low.endsWith(".xml")) return "signature";
  return low.includes("/embeddings/") ? "embedded-file" : null;
}

/** A copy of ``data``: the reading waits for the streams, and the caller may write on. */
function bytesOf(data) {
  if (!(data instanceof Uint8Array)) throw new TypeError(`data must be a Uint8Array, not ${typeName(data)}`);
  return new Uint8Array(data);
}

function readLimit(maxUnpacked) {
  if (!Number.isInteger(maxUnpacked)) throw new TypeError(`maxUnpacked must be an integer, not ${repr(maxUnpacked)}`);
  if (maxUnpacked < 1) throw new RangeError(`maxUnpacked must be 1 or more, not ${maxUnpacked}`);
  return maxUnpacked;
}

/**
 * A promise of "docx", "pptx", "odt" or "odp", or of null for bytes that
 * convertDocument() does not read as one of them (Python's document_format).
 */
export async function documentFormat(data) {
  const bytes = bytesOf(data);
  try {
    return (await readKind(readArchive(bytes, MAX_UNPACKED))).format;
  } catch (error) {
    if (error instanceof DocumentError) return null;
    throw error;
  }
}

const OPTIONS = ["protect", "lexicon", "fold", "skipRussian", "skipEnglish", "dates", "maxUnpacked"];

/**
 * Convert ``data``, a Uint8Array with a DOCX, PPTX, ODT or ODP document: a
 * promise of {data, report} (Python's convert_document, whose docstring says
 * what is converted and what report has). The arguments are those of
 * convert(), and hold for each paragraph on its own; skipEnglish is true
 * unless given, and options.maxUnpacked is the most bytes the document may
 * have unpacked. To Cyrillic, give options.lexicon the table of stems.
 */
export async function convertDocument(data, source = "auto", target = LATIN_2026, options = undefined) {
  const {
    skipEnglish = true,
    maxUnpacked = MAX_UNPACKED,
    ...others
  } = readOptions(options, OPTIONS, "convertDocument");
  const conversion = new Conversion(readArguments(source, target, { ...others, skipEnglish }, "convertDocument"));
  const limit = readLimit(maxUnpacked);
  const bytes = bytesOf(data);
  const entries = readArchive(bytes, limit);
  const kind = await readKind(entries);
  const [openers, inside] = kind.format === "odt" || kind.format === "odp" ? [ODF, inParagraph] : [OOXML, null];

  const warnings = [];
  const parts = [];
  for (const entry of entries) {
    const { name } = entry;
    const code = warningOf(name, kind);
    if (code !== null) warnings.push({ code, part: name });
    if (!kind.parts.has(name)) {
      await unpack(entry, false); // its checksum
      continue;
    }
    const text = decoded(await unpack(entry));
    if (text === null) {
      warnings.push({ code: "not-utf-8", part: name });
      continue;
    }
    const part = readPart(new Part(text, openers, inside, conversion, kind.parts.get(name)), name);
    if (part.bound) warnings.push({ code: "data-binding", part: name });
    parts.push([name, part]);
  }

  const changed = new Map();
  if (parts.some(([, part]) => part.changes.length)) {
    for (const [name, part] of parts) {
      if (part.changes.length || part.tags.length) changed.set(name, new TextEncoder().encode(part.result()));
    }
  }
  const report = {
    format: kind.format,
    parts: [...changed.keys()],
    paragraphs: conversion.paragraphs,
    words: conversion.words,
    changed: conversion.changed,
    ambiguous: Object.fromEntries(conversion.ambiguous),
    warnings,
  };
  return { data: changed.size ? await writeArchive(entries, changed) : bytes, report };
}
