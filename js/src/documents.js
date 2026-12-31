// DOCX, PPTX, ODT and ODP documents converted (0.11.0), and XLSX, ODS, EPUB,
// HTML, subtitles and files of translations (0.12.0); their texts read, and
// words in them replaced (0.14.0). A port of src/akademtranslit/documents.py;
// the docstrings there are the documentation.
//
// An entry of its own, "akademtranslit/documents": index.js does not load it.

import { readArguments } from "./convert.js";
import { DocumentError, MAX_ENTRIES, latin1, readArchive, unpack, writeArchive } from "./archive.js";
import { MarkupError, trimmed } from "./markup.js";
import { CONTAINER, ENCRYPTION, EPUB, NCX_TYPE, PACKAGE, PAGE_TYPES, Page, htmlPage, unquoted } from "./pages.js";
import { CONTENT_TYPES, Conversion, MANIFEST, ODF, OOXML, Part, RELATIONS, inParagraph } from "./parts.js";
import { Sheet, Workbook, recalculate, workbookTables } from "./spreadsheets.js";
import { LATIN_2026 } from "./tables.js";
import { textFile } from "./texts.js";
import { readOptions, repr, requireArgument, typeName } from "./unicode.js";
import { Reading, Replacement, readReplacements } from "./words.js";

export { DocumentError, MAX_ENTRIES };

/** The formats, as documentFormat() and report.format name them. */
export const FORMATS = Object.freeze(["docx", "pptx", "odt", "odp", "xlsx", "ods", "epub", "html", "srt", "vtt", "po", "json"]);

/** Those of them that are text files: read as one only when options.format says so. */
export const TEXT_FORMATS = Object.freeze(["html", "srt", "vtt", "po", "json"]);

/** The most bytes a document may have unpacked, unless maxUnpacked says otherwise. */
export const MAX_UNPACKED = 512 * 1024 * 1024;

/** The codes of report.warnings (see documents.py, WARNINGS). */
export const WARNINGS = Object.freeze([
  "macro",
  "signature",
  "embedded-file",
  "not-utf-8",
  "data-binding",
  "formula-text",
  "sheet-name",
  "kept-text",
]);

// --- content types ----------------------------------------------------------------------

const WORD = "application/vnd.openxmlformats-officedocument.wordprocessingml.";
const SLIDES = "application/vnd.openxmlformats-officedocument.presentationml.";
const SHEETS = "application/vnd.openxmlformats-officedocument.spreadsheetml.";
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
  [`${SHEETS}sheet.main+xml`, "xlsx"],
  [`${SHEETS}template.main+xml`, "xlsx"],
  ["application/vnd.ms-excel.sheet.macroenabled.main+xml", "xlsx"],
  ["application/vnd.ms-excel.template.macroenabled.main+xml", "xlsx"],
  ["application/vnd.ms-excel.addin.macroenabled.main+xml", "xlsx"],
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

// The same, for a workbook, besides its charts.
const SHEET_TYPES = new Set([
  ...[
    "worksheet",
    "chartsheet",
    "dialogsheet",
    "sharedstrings",
    "comments",
    "table",
    "styles",
    "pivottable",
    "pivotcachedefinition",
    "pivotcacherecords",
  ].map((kind) => `${SHEETS}${kind}+xml`),
  ...["threadedcomments", "slicercache", "slicer", "timelinecache", "timeline"].map(
    (kind) => `application/vnd.ms-excel.${kind}+xml`,
  ),
]);
const SHAPES = "application/vnd.openxmlformats-officedocument.drawing+xml";
const CHART_TYPES = new Set([`${DRAWING}chart+xml`, "application/vnd.ms-office.chartex+xml"]);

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
  ["application/vnd.oasis.opendocument.spreadsheet", "ods"],
  ["application/vnd.oasis.opendocument.spreadsheet-template", "ods"],
]);
const ODF_PARTS = ["content.xml", "styles.xml", "meta.xml"];
const ODF_FORMATS = new Set(["odt", "odp", "ods"]);
const CONTENT = "content.xml";
const EPUB_TYPE = "application/epub+zip";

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

/**
 * The bytes of a part with its changes. XML is read once more before it is
 * written, the attributes of every tag too: a fault of this module is an
 * error, never a broken file.
 */
function writtenPart(part, name) {
  const text = part.result();
  if (part.constructor === Part) {
    // not a page, which may be no XML from the start
    const again = new Part(text, new Map());
    again.declared = part.declared;
    again.strict = true;
    readPart(again, name);
  }
  return new TextEncoder().encode(text);
}

/** What the openers find in a part that says what the others are. */
async function findIn(entry, openers, declared = false) {
  const text = decoded(await unpack(entry));
  if (text === null) throw new DocumentError("damaged", `${entry.name}: not UTF-8`);
  const part = new Part(text, openers);
  part.declared = declared;
  return readPart(part, entry.name).found;
}

/** The folder of an object of ODF, for its content.xml. */
const folderOf = (name) => name.slice(0, -CONTENT.length);

const notADocument = () => new DocumentError("unsupported-format", "not a DOCX, PPTX, XLSX, ODT, ODP, ODS or EPUB file");

/**
 * {format, main, parts, types} of an archive: the name of its main part, the
 * parts to read, name -> whether it has prompts, and the types of its parts by
 * name.
 */
async function readKind(entries) {
  const names = new Map(entries.map((entry) => [entry.name, entry]));
  if (names.has("mimetype")) {
    const type = trimmed(latin1(await unpack(names.get("mimetype"))));
    if (type === EPUB_TYPE) return readBook(names);
    const format = ODF_TYPES.get(type);
    if (format === undefined) throw notADocument();
    const manifest = names.get("META-INF/manifest.xml");
    const types = manifest === undefined ? new Map() : await findIn(manifest, MANIFEST);
    if (!names.has(CONTENT)) throw new DocumentError("damaged", "no content.xml");
    const present = ODF_PARTS.filter((name) => names.has(name));
    const parts = new Map(present.map((name) => [name, format === "odp" && name === "styles.xml"]));
    if (format === "ods") {
      for (const name of names.keys()) {
        if (name.endsWith(`/${CONTENT}`) && types.get(folderOf(name)) === "application/vnd.oasis.opendocument.chart") {
          parts.set(name, false);
        }
      }
    }
    return { format, types, main: CONTENT, parts };
  }
  if (!names.has("[Content_Types].xml")) throw notADocument();
  const found = await findIn(names.get("[Content_Types].xml"), CONTENT_TYPES);
  const types = new Map();
  for (const name of names.keys()) {
    const low = name.toLowerCase();
    const extension = low.slice(low.lastIndexOf(".") + 1);
    types.set(name, found.get(`ct:Override /${low}`) ?? found.get(`ct:Default ${extension}`) ?? "");
  }
  const main = [...types.keys()].find((name) => MAIN_TYPES.has(types.get(name)));
  if (main === undefined) {
    if ([...found.values()].some((kind) => MAIN_TYPES.has(kind))) throw new DocumentError("damaged", "no main part");
    throw notADocument();
  }
  const format = MAIN_TYPES.get(types.get(main));
  const parts = new Map();
  for (const [name, kind] of types) {
    const isText = MAIN_TYPES.has(kind) || TEXT_TYPES.has(kind) || PROMPT_TYPES.has(kind);
    if (isText || (format === "xlsx" && (SHEET_TYPES.has(kind) || kind === SHAPES))) parts.set(name, PROMPT_TYPES.has(kind));
  }
  return { format, types, main, parts };
}

/** readKind() of an EPUB: the container names the package documents, and they the pages and the contents. */
async function readBook(names) {
  const encryption = names.get("META-INF/encryption.xml");
  if (encryption !== undefined) await findIn(encryption, ENCRYPTION, true);
  const container = names.get("META-INF/container.xml");
  if (container === undefined) throw new DocumentError("damaged", "no META-INF/container.xml");
  const types = new Map();
  for (const [book, type] of await findIn(container, CONTAINER, true)) {
    if (!names.has(book)) continue;
    types.set(book, type);
    for (const [path, kind] of await findIn(names.get(book), PACKAGE, true)) {
      const name = resolved(book, unquoted(path));
      if (names.has(name) && (PAGE_TYPES.has(kind) || kind === NCX_TYPE)) types.set(name, kind);
    }
  }
  if (!types.size) throw new DocumentError("damaged", "no package document");
  const [main] = types.keys();
  return { format: "epub", types, main, parts: new Map([...types.keys()].map((name) => [name, false])) };
}

/** The code of WARNINGS that the name of a part gives, or null. */
function warningOf(name, { format, types, parts }) {
  const low = name.toLowerCase();
  if (low.endsWith(".rels") || low.endsWith("/")) return null;
  if (format === "epub") return low === "meta-inf/signatures.xml" ? "signature" : null;
  if (ODF_FORMATS.has(format)) {
    if (low.startsWith("basic/") || low.startsWith("scripts/")) {
      return low.endsWith("/script-lb.xml") || low.endsWith("/script-lc.xml") ? null : "macro";
    }
    if (low === "meta-inf/documentsignatures.xml" || low === "meta-inf/macrosignatures.xml") return "signature";
    if (types.get(name) === "application/vnd.sun.star.oleobject") return "embedded-file";
    if (name.endsWith(`/${CONTENT}`) && !parts.has(name)) {
      const formula = "application/vnd.oasis.opendocument.formula";
      return types.get(folderOf(name)) === formula ? null : "embedded-file";
    }
    return null;
  }
  if (low.endsWith("vbaproject.bin") || types.get(name) === "application/vnd.ms-excel.macrosheet+xml") return "macro";
  if (low.startsWith("_xmlsignatures/") && low.endsWith(".xml")) return "signature";
  return low.includes("/embeddings/") ? "embedded-file" : null;
}

/**
 * The parts that the part ``name`` has relations to, id -> name; ``names`` has
 * the entries. None if the list of them cannot be read.
 */
async function relationsOf(names, name) {
  const slash = name.lastIndexOf("/") + 1;
  const entry = names.get(`${name.slice(0, slash)}_rels/${name.slice(slash)}.rels`);
  const out = new Map();
  if (entry === undefined) return out;
  let found;
  try {
    found = await findIn(entry, RELATIONS);
  } catch (error) {
    if (error instanceof DocumentError) return out;
    throw error;
  }
  for (const [key, target] of found) out.set(key, resolved(name, target));
  return out;
}

/** The name of the part that the part ``name`` calls ``target``. */
function resolved(name, target) {
  const path = target.startsWith("/") ? [] : name.split("/").slice(0, -1);
  for (const step of target.split("/")) {
    if (step === "..") path.pop();
    else if (step !== "" && step !== ".") path.push(step);
  }
  return path.join("/");
}

/** The names of the workbooks of the charts of a DOCX or PPTX. */
async function workbooksOf({ format, types }, names) {
  const out = new Set();
  if (format !== "docx" && format !== "pptx") return out;
  for (const [name, kind] of types) {
    if (!CHART_TYPES.has(kind)) continue;
    for (const target of (await relationsOf(names, name)).values()) {
      if (/\.xls[xm]$/u.test(target.toLowerCase())) out.add(target);
    }
  }
  return out;
}

/** The name of the sheet for its part, and for a part that it has: a table, a comment, a drawing. */
async function sheetsOf({ format, main }, book, names) {
  const out = new Map();
  if (format === "ods") return out;
  const parts = await relationsOf(names, main);
  for (const [title, key] of book.sheets) {
    const part = parts.get(key);
    if (part === undefined) continue;
    out.set(part, title);
    for (const other of (await relationsOf(names, part)).values()) if (!out.has(other)) out.set(other, title);
  }
  return out;
}

const sizeOf = (entries) => entries.reduce((sum, entry) => sum + entry.size, 0);

/**
 * {kind, changed, warnings}: what convertDocument() writes for each part that
 * changes, in the order of the file. ``inner``: the file is the workbook of a
 * chart, whose texts are counted in the chart.
 */
async function converted(entries, limit, conversion, inner = false) {
  const kind = await readKind(entries);
  if (inner && kind.format !== "xlsx") throw new DocumentError("unsupported-format", "not a workbook");
  const names = new Map(entries.map((entry) => [entry.name, entry]));
  let book = null;
  let [openers, inside, unescape] = ODF_FORMATS.has(kind.format) ? [ODF, inParagraph] : [OOXML, null];
  if (kind.format === "xlsx" || kind.format === "ods") {
    book = new Workbook(conversion, kind.main, !inner);
    [openers, inside, unescape] = workbookTables(kind.format);
  }
  const isBook = kind.format === "epub";
  if (isBook) openers = EPUB;
  const read = (name, text) => {
    if (isBook && PAGE_TYPES.has(kind.types.get(name))) return readPart(new Page(text, conversion, true), name);
    const part = new Part(text, openers, inside, book ?? conversion, kind.parts.get(name));
    part.declared = isBook;
    if (book !== null) {
      part.sheet = new Sheet(book, name);
      if (SHEET_TYPES.has(kind.types.get(name)) || name === kind.main) part.unescape = unescape;
    }
    return readPart(part, name);
  };

  const warnings = [];
  const parts = new Map();
  const files = new Map();
  const workbooks = inner ? new Set() : await workbooksOf(kind, names);
  let room = limit - sizeOf(entries);
  for (const entry of entries) {
    const { name } = entry;
    if (workbooks.has(name)) {
      let made = null;
      try {
        made = await convertedWorkbook(await unpack(entry), room, conversion);
      } catch (error) {
        if (!(error instanceof DocumentError)) throw error; // its checksum too: it is unpacked again below
      }
      if (made !== null) {
        room -= made.size;
        files.set(name, made.data);
        for (const { code, part, ...more } of made.warnings) warnings.push({ code, part: `${name}/${part}`, ...more });
        continue;
      }
    }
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
    const part = read(name, text);
    if (part.bound) warnings.push({ code: "data-binding", part: name });
    parts.set(name, part);
  }

  if (book !== null) {
    if (book.clash()) {
      book.begin();
      for (const [name, part] of parts) parts.set(name, read(name, part.text));
    }
    book.settle();
    if (kind.format === "xlsx" && book.formulas && parts.has(kind.main)) recalculate(parts.get(kind.main));
    warnings.push(...book.warnings(book.hasNotes() ? await sheetsOf(kind, book, names) : new Map()));
  }
  if (conversion.collects && !inner) {
    const texts = [...parts.values()].flatMap(inOrder);
    conversion.texts = book === null ? texts : [...new Set(texts)]; // a text of a workbook is one, however many cells have it
  }
  const changed = new Map();
  if ([...parts.values()].some((part) => part.changes.length) || [...files.values()].some((data) => data !== null)) {
    for (const name of names.keys()) {
      const part = parts.get(name);
      if (part !== undefined && (part.changes.length || part.tags.length)) {
        changed.set(name, writtenPart(part, name));
      } else if (files.get(name)) {
        changed.set(name, files.get(name));
      }
    }
  }
  return { kind, changed, warnings };
}

/** The texts of a part, in the order in which they begin: a paragraph ends after the text box that is in it. */
const inOrder = (part) => [...part.texts].sort((a, b) => a[0] - b[0]).map(([, text]) => text);

/** The bytes of a text file converted: those given when no text changes. */
function convertedText(format, bytes, limit, conversion) {
  if (bytes.length > limit) throw new DocumentError("too-large", `${bytes.length} bytes; at most ${limit}`);
  const text = decoded(bytes);
  if (text === null) throw new DocumentError("not-utf-8", "the file is not UTF-8");
  const part = format === "html" ? htmlPage(text, conversion) : textFile(format, text, conversion);
  if (conversion.collects) conversion.texts = inOrder(part);
  return part.changes.length ? new TextEncoder().encode(part.result()) : bytes;
}

/** {size, data, warnings} of the workbook of a chart: its size unpacked, and its new bytes or null. */
async function convertedWorkbook(data, room, conversion) {
  const entries = readArchive(data, room);
  const { changed, warnings } = await converted(entries, room, conversion, true);
  return { size: sizeOf(entries), data: changed.size ? await writeArchive(entries, changed) : null, warnings };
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
 * A promise of "docx", "pptx", "odt", "odp", "xlsx", "ods" or "epub", or of null
 * for bytes that convertDocument() does not read as one of them (Python's
 * document_format).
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

/**
 * {data, format, parts, warnings}, a promise: the new bytes, the names of the
 * parts that changed. What every function that reads a document does.
 */
async function run(data, conversion, maxUnpacked, format) {
  const limit = readLimit(maxUnpacked);
  if (format !== null && !FORMATS.includes(format)) {
    throw new RangeError(`unknown format: ${repr(format)}; the formats are ${FORMATS.join(", ")}`);
  }
  const bytes = bytesOf(data);
  if (TEXT_FORMATS.includes(format)) {
    return { data: convertedText(format, bytes, limit, conversion), format, parts: [], warnings: [] };
  }
  const entries = readArchive(bytes, limit);
  const { kind, changed, warnings } = await converted(entries, limit, conversion);
  if (format !== null && format !== kind.format) {
    throw new DocumentError("unsupported-format", `the file is ${kind.format}, not ${format}`);
  }
  const made = changed.size ? await writeArchive(entries, changed) : bytes;
  return { data: made, format: kind.format, parts: [...changed.keys()], warnings };
}

const OPTIONS = ["protect", "lexicon", "fold", "skipRussian", "skipEnglish", "dates", "mend", "maxUnpacked", "format"];
const READING_OPTIONS = ["maxUnpacked", "format"];

/**
 * Convert ``data``, a Uint8Array with a DOCX, PPTX, XLSX, ODT, ODP, ODS
 * or EPUB document, or with a text file (options.format, one of TEXT_FORMATS): a promise of {data, report} (Python's convert_document, whose docstring says
 * what is converted and what report has). The arguments are those of
 * convert(), and hold for each paragraph on its own; skipEnglish is true
 * unless given, and options.maxUnpacked is the most bytes the document may
 * have unpacked. To Cyrillic, give options.lexicon the table of stems.
 *
 * With options.mend true (0.18.0) the texts, copied from a PDF, are mended first,
 * as mend() of "akademtranslit/mend" mends them, and the report has ``mended``,
 * how many places were. That module is loaded then, and only then.
 */
export async function convertDocument(data, source = "auto", target = LATIN_2026, options = undefined) {
  const {
    skipEnglish = true,
    mend = false,
    maxUnpacked = MAX_UNPACKED,
    format = null,
    ...others
  } = readOptions(options, OPTIONS, "convertDocument");
  const read = readArguments(source, target, { ...others, skipEnglish }, "convertDocument");
  if (mend !== true && mend !== false) throw new TypeError(`mend must be true or false, not ${repr(mend)}`);
  if (mend) data = bytesOf(data); // a copy, before the module is waited for
  const conversion = new Conversion(read, mend ? await import("./mend.js") : null);
  const made = await run(data, conversion, maxUnpacked, format);
  const report = {
    format: made.format,
    parts: made.parts,
    paragraphs: conversion.paragraphs,
    words: conversion.words,
    changed: conversion.changed,
    ...(mend ? { mended: conversion.mended } : {}),
    ambiguous: Object.fromEntries(conversion.ambiguous),
    warnings: made.warnings,
  };
  return { data: made.data, report };
}

/**
 * A promise of the paragraphs of a document, strings in the order of the file,
 * as convertDocument() reads them (0.14.0; Python's document_texts): each text
 * with a word in it, whole however many runs it is cut into, once where
 * convertDocument() counts it once. Not what is marked as deleted, nor
 * instructions of fields or formulas. ``options``: format and maxUnpacked, as
 * for convertDocument().
 */
export async function documentTexts(data, options = undefined) {
  const { maxUnpacked = MAX_UNPACKED, format = null } = readOptions(options, READING_OPTIONS, "documentTexts");
  const reading = new Reading();
  await run(data, reading, maxUnpacked, format);
  return reading.texts;
}

/**
 * Write one word for another in a document: a promise of {data, report}
 * (0.14.0; Python's replace_in_document, whose docstring says what is replaced
 * and what report has). ``words`` is an object, word -> what to write for it. A
 * word is replaced where it stands whole and in this spelling, capitals
 * included, outside protected spans; which character an apostrophe is, and
 * whether a letter is one character or two, does not count (0.15.0). The rest
 * of the file stays byte for byte, its language tags too. ``options``: format
 * and maxUnpacked.
 */
export async function replaceInDocument(data, words, options = undefined) {
  const { maxUnpacked = MAX_UNPACKED, format = null } = readOptions(options, READING_OPTIONS, "replaceInDocument");
  const replacement = new Replacement(readReplacements(requireArgument(words, "words", "replaceInDocument")));
  const made = await run(data, replacement, maxUnpacked, format);
  const report = {
    format: made.format,
    parts: made.parts,
    paragraphs: replacement.paragraphs,
    words: replacement.words,
    changed: replacement.changed,
    replaced: Object.fromEntries(replacement.replaced),
    warnings: made.warnings,
  };
  return { data: made.data, report };
}
