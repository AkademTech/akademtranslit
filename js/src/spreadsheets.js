// Workbooks, XLSX and ODS, converted (0.12.0). A port of
// src/akademtranslit/spreadsheets.py; the docstrings there are the
// documentation, and its head says how a workbook is converted: the same text
// gives the same result everywhere; first the texts of the cells, then what
// looks for them; names that must differ stay different.

import { attributes, nameAt, unescape } from "./markup.js";
import {
  IN_TEXT,
  KEEPS,
  ODF,
  OOXML,
  applied,
  breakNode,
  described,
  endBlock,
  endText,
  hide,
  inParagraph,
  joined,
  makeBlock,
  numberFormat,
  odfGap,
  odfObject,
  odfParagraph,
  show,
  taken,
  textBlock,
  write,
} from "./parts.js";
import { W_BODY, cpLength, isAlnum } from "./unicode.js";

// The most characters Excel takes in a cell; in a text of a formula, a header
// or footer, a list of values, the name of a column; in the title of a message.
const CELL = 32767;
const NAME = 255;
const TITLE = 32;

// How many texts a warning names, and how much of each.
const NAMED = 10;
const SHOWN = 100;

// After this many rounds of names that clash, all names that change are kept.
const ROUNDS = 10;

// _x000D_: how SpreadsheetML writes a character that XML has not, and an
// underscore before what would be read so.
const ESCAPE = "_x([0-9A-Fa-f]{4})_";
const ESCAPE_RE = new RegExp(ESCAPE, "u");
const ESCAPES_RE = new RegExp(ESCAPE, "gu");

// The signs before the text of a criterion: "<>Тошкент".
const CRITERION_RE = /^(?:<>|<=|>=|=|<|>)/u;

// Where a formula has a text, a name in quotes, a reference in brackets, a
// function that begins or ends, or an array of constants.
const FORMULA = "[\"'\\[(),;{}]";
const FUNCTION_RE = /^[a-zA-Z0-9._]$/u;

// The same, and the signs that compare two values or join two texts.
const PLACES = "[\"'\\[(),;{}=<>&]";

// What a formula begins with: "of:=" in ODS; in XLSX nothing, or "=" of some programs.
const BEGINNING_RE = /^(?:[A-Za-z]+:)?=/u;

// What the files write before the name of a function that is newer than they are.
const NEWER_RE = /^(?:_XLFN\.|_XLWS\.|COM\.MICROSOFT\.)+/u;

// The functions that put a text together of their arguments; those that give
// any of their arguments, "" for a group in parentheses.
const JOINS = new Set(["CONCATENATE", "CONCAT", "TEXTJOIN"]);
const PASSES = new Set([...JOINS, "", "IFERROR", "IFNA"]);

// In the format of TEXT: what is in brackets, a word, and the words that are
// codes of a date or a number. Excel in Russian has the Cyrillic ones.
const BRACKETS_RE = /\[[^[\]]*\]/gu;
const WORDS_RE = /[\p{L}\p{Nl}\p{No}]+/gu;
const [CODES_RE, MORE_CODES_RE] = ["dmyhs", "dmyhsдмгчс"].map(
  (codes) => new RegExp(`^(?:([${codes}])\\1*|(?:([${codes}])\\2+)+|general|основной|am|pm|e)$`, "u"),
);

// The codes of a header or footer: a part of it, a font, a size, a color; a
// field, whose text is not here; two & for one.
const CODE_RE = /&(?:"[^"]*"|[Kk](?:[0-9A-Fa-f]{6}|[0-9]{2}[+-][0-9]{3})|[0-9]{1,3}|[^"])/gu;
const HEADER_PARTS = new Set("LCRlcr");
const HEADER_FIELDS = new Set("PNDTZFAGpndtzfag&");

// A name in the formula of a field of a pivot table, with no quotes.
const BARE = `[\\p{L}\\p{Nl}\\p{No}_][${W_BODY}]*`;

const lower = (text) => text.toLowerCase();

/** The longest that ``text`` may become, where ``most`` characters are taken. */
const room = (most, text) => Math.max(most, cpLength(text));

/** unescape() of markup.js, and the _xHHHH_ of SpreadsheetML. Half of a surrogate pair is read as U+FFFD. */
export function unescapeExcel(raw) {
  let [text, places] = unescape(raw);
  if (!text.includes("_x")) return [text, places];
  places ??= Array.from({ length: raw.length + 1 }, (_, n) => n);
  const out = [];
  const where = [];
  let at = 0;
  const copy = (start, end) => {
    for (let k = start; k < end; k++) where.push(places[k]);
  };
  for (const match of text.matchAll(ESCAPES_RE)) {
    const code = Number.parseInt(match[1], 16);
    out.push(text.slice(at, match.index), code >= 0xd800 && code < 0xe000 ? "\u{FFFD}" : String.fromCharCode(code));
    copy(at, match.index + 1);
    at = match.index + match[0].length;
  }
  out.push(text.slice(at));
  copy(at, places.length);
  return [out.join(""), where];
}

/** What is known in one part of a workbook while it is read. */
export class Sheet {
  constructor(book, part) {
    this.book = book;
    this.part = part; // its name
    this.cell = null; // the type of the cell
    this.columns = null; // of the table: name in lower case -> name
    this.group = null; // the items of the field, which must differ
    this.listed = false; // in a validation by a list
    this.after = null; // where x:calcPr may be written if there is none, and its prefix
    this.calculation = null; // if there is one: what to write in it, as Part.tags has it
    this.notes = new Map(); // the code of a warning -> its texts
  }
}

/**
 * The texts of a workbook. It stands in the place of the Conversion of its
 * parts: changes() gives for one text the same always. Texts are counted once
 * in the report, however many cells have them.
 */
export class Workbook {
  constructor(conversion, main, counted = true) {
    this.conversion = conversion;
    this.main = main; // the name of the main part
    this.script = conversion.script;
    this.deleted = conversion.deleted;
    this.mends = conversion.mends;
    this.equated = new Set(); // the texts of formulas of Office Math that are counted, each after its place
    this.collects = conversion.collects && counted;
    this.counted = counted;
    this.known = new Map(); // text -> what changes in it
    this.tallied = new Set(); // those of them that are in the counts of the report
    this.kept = new Set(); // the texts that stay, see the head of spreadsheets.py
    this.stays = new Map(); // name of a part -> texts of ``kept`` to name
    this.begin();
  }

  /** Forget what was read; what was converted stays. */
  begin() {
    this.cells = new Set(); // the texts of the map, in order
    this.fields = []; // the names of the fields of all pivot tables
    this.groups = [[null, this.fields]]; // [part, texts that must differ]
    this.tables = new Map(); // name of a table -> its columns
    this.given = new Map(); // the texts that formulas give, and those of formats -> whether it is one of the map
    this.later = []; // what looks for a text of the map
    this.names = []; // the names of sheets, and of ranges
    this.sheets = []; // [name, r:id] or, of ODS, [name, null]
    this.formulas = 0;
    this.notes = []; // [code, part, texts]
  }

  // The map.

  /** What changes in ``whole``, a text on its own. */
  one(whole, counted = false) {
    let found = this.known.get(whole);
    if (found !== undefined && (!counted || this.tallied.has(whole))) return found;
    found = this.conversion.changes(whole, [whole.length], counted);
    this.known.set(whole, found);
    if (counted) this.tallied.add(whole);
    if (this.kept.has(whole)) {
      this.forget(whole);
    } else if (found.length) {
      const result = applied(whole, found);
      if (cpLength(result) > room(CELL, whole) || (ESCAPE_RE.test(result) && !ESCAPE_RE.test(whole))) {
        this.keep(this.main, [whole]);
      }
    }
    return this.known.get(whole);
  }

  /** ``whole`` stays as it is. */
  forget(whole) {
    if (this.tallied.has(whole)) this.conversion.uncount(whole, this.known.get(whole));
    this.known.set(whole, []);
  }

  /** Those of ``texts``, of the part of that name, that change stay. */
  keep(part, texts) {
    for (const text of texts) {
      if (!this.one(text).length) continue;
      this.forget(text);
      this.kept.add(text);
      if (!this.stays.has(part)) this.stays.set(part, []);
      nameIn(this.stays.get(part), text);
    }
  }

  /** As changes() of a Conversion. */
  changes(whole, ends, counted = true, ...more) {
    const found = this.one(whole, this.counted);
    return found.length && ends.length > 1 ? this.conversion.changes(whole, ends, false, ...more) : found;
  }

  /** As equation() of a Conversion: of a formula in a shape. Those of the cells are read by formula(). */
  equation(whole, ends, counted, place) {
    const key = `${place} ${whole}`;
    counted = this.counted && !this.equated.has(key);
    if (counted) this.equated.add(key);
    return this.conversion.equation(whole, ends, counted, place);
  }

  /** As formatText() of a Conversion. It is counted in settle(), since a cell may have the same text. */
  formatText(whole, counted = true) {
    if (!this.conversion.results) return [];
    if (counted) this.give(whole, false);
    return this.one(whole);
  }

  /** ``text`` is what a formula gives, or a part of it if not ``whole``. */
  give(text, whole) {
    this.given.set(text, whole || (this.given.get(text) ?? false));
  }

  result(whole) {
    const found = this.one(whole);
    return found.length ? applied(whole, found) : whole;
  }

  /** Whether Excel takes in a formula what ``text`` becomes. */
  fits(text) {
    return cpLength(this.result(text)) <= room(NAME, text);
  }

  /** ``whole`` is a text of the map. */
  text(whole) {
    if (whole) this.cells.add(whole);
  }

  note(code, sheet, text) {
    if (!sheet.notes.has(code)) {
      sheet.notes.set(code, []);
      this.notes.push([code, sheet.part, sheet.notes.get(code)]);
    }
    nameIn(sheet.notes.get(code), text);
  }

  hasNotes() {
    return this.notes.length > 0 || this.stays.size > 0;
  }

  // After the reading.

  /**
   * Keep the texts that would give one name where two must be. True if there
   * are any: then the parts are read again.
   */
  clash() {
    const before = this.kept.size;
    for (let turn = 0; turn <= ROUNDS; turn++) {
      const { size } = this.kept;
      for (const [part, texts] of this.groups) {
        const results = new Map();
        for (const text of new Set(texts)) {
          const result = lower(this.result(text));
          if (!results.has(result)) results.set(result, new Map());
          const same = results.get(result);
          const low = lower(text);
          if (same.has(low)) same.get(low).push(text);
          else same.set(low, [text]);
        }
        const where = part === null ? this.main : part.part;
        for (const same of results.values()) {
          if (same.size > 1 || turn === ROUNDS) this.keep(where, [...same.values()].flat());
        }
        if (part === null || part.columns !== null) {
          this.keep(where, texts.filter((text) => cpLength(this.result(text)) > room(NAME, text)));
        }
      }
      if (this.kept.size === size) break;
    }
    return this.kept.size > before;
  }

  /** Convert what looks for a text of the map, and what formulas give. */
  settle() {
    const { paragraphs } = this.conversion;
    for (const [text, whole] of this.given) {
      if (!this.fits(text)) continue;
      this.one(text, this.counted);
      if (whole) this.text(text);
    }
    this.conversion.paragraphs = paragraphs;
    this.lookup = new Map();
    for (const text of this.cells) {
      const low = lower(text);
      const result = lower(this.result(text));
      this.lookup.set(low, (this.lookup.get(low) ?? result) === result && this.lookup.get(low) !== null ? result : null);
    }
    this.taken = new Set(this.names.map(lower));
    this.moved = this.names.some((name) => this.one(name).length > 0);
    this.titles = new Set(this.fields.map(lower));
    for (const [reader, part, items] of this.later) {
      const whole = items.map(([text]) => text).join("");
      for (const [start, end, written] of reader(this, part, whole)) write(part, items, start, end, written);
    }
  }

  /** What changes in ``text``, which a formula looks for, or null if it is no text of the map. */
  matched(text) {
    for (const start of [0, CRITERION_RE.exec(text)?.[0].length ?? text.length]) {
      const wanted = text.slice(start);
      if (wanted && (this.cells.has(wanted) || this.lookup.get(lower(wanted)) === lower(this.result(wanted)))) {
        return this.one(wanted).map(([a, b, written]) => [start + a, start + b, written]);
      }
    }
    return null;
  }

  /** matched(), with the warning for a text that is not of the map. */
  lookedFor(part, text, most = CELL) {
    const found = this.matched(text);
    if (found === null) {
      if (this.one(text).length) this.note("formula-text", part.sheet, text);
      return [];
    }
    if (found.length && cpLength(applied(text, found)) > room(most, text)) {
      this.note("kept-text", part.sheet, text);
      return [];
    }
    return found;
  }

  /** The warnings of the workbook; ``sheets`` has the name of the sheet for the name of a part. */
  warnings(sheets) {
    const out = [];
    for (const [name] of this.sheets) {
      if (this.one(name).length) out.push({ code: "sheet-name", part: this.main, sheet: name });
    }
    const stays = [...this.stays].map(([part, texts]) => ["kept-text", part, texts]);
    for (const [code, part, texts] of [...stays, ...this.notes]) {
      out.push(sheets.has(part) ? { code, part, sheet: sheets.get(part), texts } : { code, part, texts });
    }
    return out;
  }
}

/** Name ``text`` in a warning. */
function nameIn(texts, text) {
  // Its first characters, not units: Python counts so.
  text = text.length > SHOWN ? Array.from(text.slice(0, 2 * SHOWN)).slice(0, SHOWN).join("") : text;
  if (text && texts.length < NAMED && !texts.includes(text)) texts.push(text);
}

// --- formulas -----------------------------------------------------------------------------
//
// reader(book, part, text) gives what changes in the text of a formula, or of
// another place that looks for a text of a cell, as [start, end, new].

/**
 * Where the text in quotes that begins at ``start``, after its quote, ends:
 * two quotes are one of it. -1 if it does not end.
 */
function closed(text, start, quote) {
  for (;;) {
    const end = text.indexOf(quote, start);
    if (end < 0 || text[end + 1] !== quote) return end;
    start = end + 2;
  }
}

/** [text, places] of text[start:end], with two quotes read as one. */
function insideOf(text, start, end, quote) {
  let out = "";
  const places = [];
  for (let at = start; at < end; at += text[at] === quote ? 2 : 1) {
    out += text[at];
    places.push(at);
  }
  places.push(end);
  return [out, places];
}

const placed = (found, places, quote = "") =>
  found.map(([a, b, written]) => [places[a], places[b], quote ? written.replaceAll(quote, quote + quote) : written]);

function wordBefore(text, at) {
  let start = at;
  while (start > 0 && FUNCTION_RE.test(text[start - 1])) start -= 1;
  return text.slice(start, at);
}

/**
 * The name of the function whose arguments begin at ``at``, in capitals: "" for
 * a group in parentheses, and "?" for a name in other letters.
 */
function functionAt(text, at) {
  while (at > 0 && " \t\r\n".includes(text[at - 1])) at -= 1;
  const name = wordBefore(text, at);
  const start = at - name.length;
  if (start > 0) {
    const unit = text.charCodeAt(start - 1);
    if (isAlnum(text.slice(start - (unit >= 0xdc00 && unit < 0xe000 && start > 1 ? 2 : 1), start))) return "?";
  }
  return name.toUpperCase().replace(NEWER_RE, "");
}

/**
 * Whether what the function ``name`` gives may be its argument of that number,
 * or has it as a part; ``last`` is the number of the last one.
 */
function gives(name, number, last) {
  if (PASSES.has(name)) return true;
  if (name === "IF" || name === "CHOOSE" || name === "HYPERLINK") return number > 0;
  if (name === "IFS") return number % 2 === 1;
  return name === "SWITCH" && number > 1 && (number % 2 === 0 || number === last);
}

/**
 * The texts that the formula of a cell gives (0.18.0), as [start, end, whole],
 * where they are between their quotes; not ``whole``: a part of a text that is
 * put together. See spreadsheets.py, _given. A place is the formula itself, an
 * argument of a function, or a group in parentheses.
 */
function givenBy(text, openDocument) {
  // last: [the number of the last argument], one list for all of them.
  const placeOf = (name, number, outer, last) => ({ name, number, outer, last, compared: false, joined: false });
  let place = placeOf("", 0, null, [0]);
  const places = [place];
  const found = [];
  let array = false;
  const marks = new RegExp(PLACES, "gu");
  marks.lastIndex = BEGINNING_RE.exec(text)?.[0].length ?? 0;
  for (let match = marks.exec(text); match !== null; match = marks.exec(text)) {
    let at = marks.lastIndex;
    const [mark] = match;
    if (mark === "(") {
      place = placeOf(functionAt(text, at - 1), 0, place, [0]);
      places.push(place);
    } else if (mark === ")") {
      place = place.outer ?? place;
    } else if (mark === "," || mark === ";") {
      if (place.outer !== null && !array) {
        const { name, outer, last } = place;
        last[0] += 1;
        place = placeOf(name, last[0], outer, last);
        places.push(place);
      }
    } else if (mark === "{" || mark === "}") {
      array = mark === "{";
    } else if (mark === "&") {
      place.joined = true;
    } else if (mark === "[") {
      at = openDocument ? reference(text, at) : namesIn(text, at)[1];
    } else if (mark === '"' || mark === "'") {
      const end = closed(text, at, mark);
      if (end < 0) break;
      if (mark === '"' && at < end && !array) found.push([at, end, place]);
      at = end + 1;
    } else {
      place.compared = true;
    }
    marks.lastIndex = at;
  }
  for (const one of places) {
    // Each is after the one that it is in.
    const { name, number, outer, last } = one;
    one.gives = !one.compared && (outer === null || (outer.gives && gives(name, number, last[0])));
    one.joined ||= JOINS.has(name) || (outer?.joined ?? false);
  }
  return found.filter(([, , one]) => one.gives).map(([start, end, one]) => [start, end, !one.joined]);
}

/** Whether the format of TEXT has no word for a reader: dd.mm.yyyy. */
function onlyCodes(text) {
  const codes = /[0#]/u.test(text) ? CODES_RE : MORE_CODES_RE;
  return (text.replace(BRACKETS_RE, "").match(WORDS_RE) ?? []).every((word) => codes.test(word.toLowerCase()));
}

/**
 * The texts in a formula, and in XLSX the columns in ``Table[Column]``.
 * ``given``: where those begin that the formula gives.
 */
function formula(book, part, text, openDocument = false, given = null) {
  const out = [];
  const calls = []; // the functions that are open: [name, place of the argument]
  let array = false;
  const marks = new RegExp(FORMULA, "gu");
  for (;;) {
    const match = marks.exec(text);
    if (match === null) return out;
    let at = marks.lastIndex;
    const mark = match[0];
    if (mark === "(") {
      calls.push([functionAt(text, at - 1), 0]);
      // INDIRECT reads the name of a sheet or a range, and these stay.
      if (calls.at(-1)[0] === "INDIRECT" && book.moved) book.note("formula-text", part.sheet, "INDIRECT");
    } else if (mark === ")") {
      calls.pop();
    } else if (mark === "{" || mark === "}") {
      array = mark === "{";
    } else if (mark === "," || mark === ";") {
      if (calls.length && !array) calls.at(-1)[1] += 1;
    } else if (mark === "[") {
      at = openDocument ? reference(text, at) : columnsIn(book, part, text, at, out);
    } else {
      const end = closed(text, at, mark);
      if (end < 0) return out;
      const [call, place] = calls.at(-1) ?? ["", 0];
      if (mark === '"') {
        const [inside, places] = insideOf(text, at, end, mark);
        if (call === "TEXT" && place === 1) {
          // The format of a number.
          if (!onlyCodes(inside) && book.one(inside).length) book.note("formula-text", part.sheet, inside);
        } else if (calls.slice(-3).some(([name]) => name === "INDIRECT") && book.taken.has(lower(inside))) {
          if (book.one(inside).length) book.note("formula-text", part.sheet, inside);
        } else if (given?.has(at)) {
          if (!book.fits(inside)) book.note("kept-text", part.sheet, inside);
          else for (const one of placed(book.one(inside), places, mark)) out.push(one);
        } else {
          for (const one of placed(book.lookedFor(part, inside, NAME), places, mark)) out.push(one);
        }
      }
      at = end + 1;
    }
    marks.lastIndex = at;
  }
}

/** Where the reference of OpenFormula ``[.A1]`` that begins at ``at`` ends. */
function reference(text, at) {
  for (;;) {
    const end = text.indexOf("]", at);
    if (end < 0) return text.length;
    const quote = text.slice(at, end).indexOf("'");
    if (quote < 0) return end + 1;
    at = closed(text, at + quote + 1, "'") + 1;
    if (at < 1) return text.length;
  }
}

/** Where the name in brackets that begins at ``at`` ends: ' is before a character that is one of the name. */
function bracket(text, at) {
  while (at < text.length && text[at] !== "]") at += text[at] === "'" ? 2 : 1;
  return Math.min(at, text.length);
}

/** Where the name that ends at ``at`` begins. */
function tableBefore(text, at) {
  while (at > 0) {
    const unit = text.charCodeAt(at - 1);
    const size = unit >= 0xdc00 && unit < 0xe000 && at > 1 ? 2 : 1;
    const ch = text.slice(at - size, at);
    if (!isAlnum(ch) && !"_.\\".includes(ch)) break;
    at -= size;
  }
  return at;
}

/** [found, end]: where the names are in the brackets that begin at ``at``, and where the brackets end. */
function namesIn(text, at) {
  const found = [];
  if (text[at] === "[" || text[at] === " ") {
    while (at < text.length && text[at] !== "]") {
      if (text[at] === "[") {
        const end = bracket(text, at + 1);
        found.push([at + 1, end]);
        at = end;
      }
      at += 1;
    }
  } else {
    found.push([at, bracket(text, at)]);
    at = found[0][1];
  }
  return [found, at + 1];
}

/**
 * The columns in the brackets of a table, which begin at ``at``:
 * ``Table1[Column]``, ``Table1[[#Headers],[One]:[Two]]``. Where they end.
 */
function columnsIn(book, part, text, at, out) {
  const columns = book.tables.get(lower(text.slice(tableBefore(text, at - 1), at - 1)));
  const [found, ending] = namesIn(text, at);
  for (const [start, end] of columns?.size ? found : []) {
    const places = [];
    let column = "";
    for (let k = text[start] === "@" ? start + 1 : start; k < end; k++) {
      places.push(k);
      if (text[k] === "'" && k + 1 < end) k += 1;
      column += text[k];
    }
    if (columns.has(lower(column))) for (const one of placed(book.one(column), [...places, end])) out.push(one);
  }
  return ending;
}

const openFormula = (book, part, text) => formula(book, part, text, true);

/** A text that is looked for as it is: a filter, a rule of a format. */
const valueText = (book, part, text) => book.lookedFor(part, text);

/** The names of fields in the formula of a field of a pivot table. */
function fieldFormula(book, part, text) {
  const out = [];
  const bare = new RegExp(BARE, "uy");
  let at = 0;
  while (at < text.length) {
    if (text[at] === "'") {
      const end = closed(text, at + 1, "'");
      if (end < 0) break;
      const [name, places] = insideOf(text, at + 1, end, "'");
      if (book.titles.has(lower(name))) for (const one of placed(book.one(name), places, "'")) out.push(one);
      at = end + 1;
      continue;
    }
    bare.lastIndex = at;
    const match = bare.exec(text);
    if (match === null) {
      at += text.codePointAt(at) > 0xffff ? 2 : 1;
      continue;
    }
    at = bare.lastIndex;
    const [name] = match;
    if (book.titles.has(lower(name)) && text[at] !== "(" && book.one(name).length) {
      out.push([match.index, at, `'${book.result(name).replaceAll("'", "''")}'`]);
    }
  }
  return out;
}

// --- what an element does: XLSX -----------------------------------------------------------------

function later(part, reader, items) {
  part.sheet.book.later.push([reader, part, items]);
}

/** Convert the attributes ``wanted``, name -> the most characters it takes. */
function convertValues(part, start, end, wanted) {
  for (const [name, a, b] of attributes(part.text, start, end)) {
    const local = name.slice(name.lastIndexOf(":") + 1);
    if (Object.hasOwn(wanted, local) && a < b) convertLimited(part, part.item(a, b), wanted[local]);
  }
}

function convertLimited(part, item, most) {
  const { book } = part.sheet;
  const [text] = item;
  if (most < CELL && cpLength(book.result(text)) > room(most, text)) book.note("kept-text", part.sheet, text);
  else part.convert([item]);
}

/** Convert the attributes ``wanted``, texts of the map; the texts. */
function mapped(part, start, end, ...wanted) {
  const out = [];
  for (const [name, a, b] of attributes(part.text, start, end)) {
    if (!wanted.includes(name) || a >= b) continue;
    const item = part.item(a, b);
    part.sheet.book.text(item[0]);
    out.push(item[0]);
    part.convert([item]);
  }
  return out;
}

/** A block for texts in elements of their own. */
function openBlock(part) {
  part.blocks.push(makeBlock(part.mode));
  part.mode = null;
}

/** A text of a cell, in x:t elements or runs of them. */
function string(part) {
  openBlock(part);
  return endString;
}

function endString(part) {
  part.sheet.book.text(joined(part.blocks.at(-1).main));
  endBlock(part);
}

function comment(part) {
  openBlock(part);
  return endBlock;
}

function stringText(part, name, start, end) {
  if (!part.blocks.length || part.hidden) return null;
  part.mode = IN_TEXT;
  part.strips = part.has("preserve", start, end) ? KEEPS : end;
  return endText;
}

/** How to say the text: not a text of the cell. */
function phonetic(part) {
  part.hidden += 1;
  return show;
}

function cell(part, name, start, end) {
  part.sheet.cell = part.attribute("t", start, end);
}

/**
 * x:v is a text in a cell with t="str", the result of a formula, and elsewhere
 * a number, or the place of a text.
 */
function cellValue(part) {
  if (part.sheet.cell !== "str" || part.parents.at(-1) !== "x:c") return null;
  textBlock(part);
  return endString;
}

function formulaText(part, name) {
  if (name === "x:f") part.sheet.book.formulas += 1;
  textBlock(part);
  return endFormula;
}

const looks = (text) => text.includes('"') || text.toUpperCase().includes("INDIRECT");

function endFormula(part) {
  const items = taken(part);
  const text = joined(items);
  if (looks(text) || text.includes("[")) later(part, formula, items);
}

/** The formula of a cell, or of the cells of a column. */
function cellFormula(part, name) {
  formulaText(part, name);
  return endCellFormula;
}

function endCellFormula(part) {
  const items = taken(part);
  const text = joined(items);
  if (looks(text) || text.includes("[")) giving(part, text, items);
}

/** Put by ``text``, the formula of a cell, and note what it gives. */
function giving(part, text, items, openDocument = false) {
  const { book } = part.sheet;
  const given = new Set();
  if (book.conversion.results && text.includes('"')) {
    for (const [at, end, whole] of givenBy(text, openDocument)) {
      book.give(insideOf(text, at, end, '"')[0], whole);
      given.add(at);
    }
  }
  later(part, (...all) => formula(...all, openDocument, given), items);
}

const VALIDATION = { promptTitle: TITLE, errorTitle: TITLE, prompt: NAME, error: NAME };

function validation(part, name, start, end) {
  part.sheet.listed = part.attribute("type", start, end) === "list";
  convertValues(part, start, end, VALIDATION);
  return endValidation;
}

function endValidation(part) {
  part.sheet.listed = false;
}

function validationText(part) {
  textBlock(part);
  return part.sheet.listed ? endList : endFormula;
}

function endList(part) {
  const items = taken(part);
  const text = joined(items);
  const end = text[0] === '"' ? closed(text, 1, '"') : -1;
  if (end !== text.length - 1 || end < 1) {
    if (looks(text) || text.includes("[")) later(part, formula, items);
    return;
  }
  const [inside, places] = insideOf(text, 1, end, '"');
  const found = [];
  let at = 0;
  for (const piece of inside.split(",")) {
    for (const one of listed(part, piece, at)) found.push(one);
    at += piece.length + 1;
  }
  writeList(part, items, inside, placed(found, places, '"'), found);
}

/** What changes in one value of a list, which begins at ``at``. */
function listed(part, piece, at) {
  let start = 0;
  let end = piece.length;
  while (start < end && piece[start] === " ") start++;
  while (end > start && piece[end - 1] === " ") end--;
  if (start === end) return [];
  const value = piece.slice(start, end);
  const { book } = part.sheet;
  book.text(value);
  if (book.collects) part.collect(part.at, value);
  return book.one(value, book.counted).map(([a, b, written]) => [at + start + a, at + start + b, written]);
}

function writeList(part, items, inside, found, changes) {
  if (changes.length && cpLength(applied(inside, changes)) > room(NAME, inside)) {
    part.sheet.book.note("kept-text", part.sheet, inside);
    return;
  }
  for (const [start, end, written] of found) write(part, items, start, end, written);
}

/** x12ac:list: values with a comma between them, in quotes where one has a comma. */
function quotedList(part) {
  textBlock(part);
  return endQuotedList;
}

function endQuotedList(part) {
  const items = taken(part);
  const text = joined(items);
  const found = [];
  let at = 0;
  while (at < text.length) {
    if (text[at] === '"') {
      let end = closed(text, at + 1, '"');
      if (end < 0) end = text.length;
      const [value, places] = insideOf(text, at + 1, end, '"');
      for (const one of placed(listed(part, value, 0), places, '"')) found.push(one);
      at = text.indexOf(",", end);
    } else {
      const end = text.indexOf(",", at);
      for (const one of listed(part, text.slice(at, end < 0 ? text.length : end), at)) found.push(one);
      at = end;
    }
    if (at < 0) break;
    at += 1;
  }
  writeList(part, items, text, found, found);
}

/** An element whose attributes ``wanted`` have a text that is looked for. */
const lookedFor =
  (...wanted) =>
  (part, name, start, end) => {
    for (const [attribute, a, b] of attributes(part.text, start, end)) {
      if (wanted.includes(attribute) && a < b) later(part, valueText, [part.item(a, b)]);
    }
  };

function header(part) {
  textBlock(part);
  return endHeader;
}

/**
 * A header or footer: its left, center and right parts are texts of their
 * own; a code of a font is inside a text, and a field ends a word.
 */
function endHeader(part) {
  const items = taken(part);
  const text = joined(items);
  const { book } = part.sheet;
  const texts = [[]];
  for (const [value, { at, places, form, strips }] of items.length === 1 ? items : []) {
    const piece = (a, b) => {
      if (a >= b) return;
      const node = places === null ? { at: at + a, places } : { at, places: places.slice(a, b + 1) };
      texts.at(-1).push([value.slice(a, b), { ...node, form, strips, size: b - a }]);
    };
    let last = 0;
    for (const match of value.matchAll(CODE_RE)) {
      piece(last, match.index);
      last = match.index + match[0].length;
      const code = match[0][1];
      if (HEADER_PARTS.has(code)) texts.push([]);
      else if (HEADER_FIELDS.has(code)) texts.at(-1).push([" ", null]);
    }
    piece(last, value.length);
  }
  let size = cpLength(text);
  for (const pieces of texts) {
    const whole = joined(pieces);
    size += cpLength(book.result(whole)) - cpLength(whole);
  }
  if (size > room(NAME, text)) {
    book.note("kept-text", part.sheet, text);
    return;
  }
  for (const pieces of texts) part.convert(pieces);
}

function link(part, name, start, end) {
  convertValues(part, start, end, { display: CELL, tooltip: NAME });
}

function workbookSheet(part, name, start, end) {
  const title = part.attribute("name", start, end);
  if (title) {
    part.sheet.book.sheets.push([title, part.attribute("r:id", start, end)]);
    part.sheet.book.names.push(title);
  }
}

function definedName(part, name, start, end) {
  const title = part.attribute("name", start, end);
  if (title && !title.startsWith("_xlnm.")) part.sheet.book.names.push(title);
  return formulaText(part, name);
}

/** An element of the workbook that x:calcPr comes after. */
function beforeCalculation(part, name, start) {
  const written = nameAt(part.text, start + 1);
  const prefix = written.slice(0, written.lastIndexOf(":") + 1);
  return () => {
    part.sheet.after = [part.at, prefix];
  };
}

/** x:calcPr. One that asks already, as openpyxl writes it, stays as it is. */
function calculation(part, name, start, end) {
  const { sheet } = part;
  sheet.calculation ??= [];
  for (const [attribute, a, b] of attributes(part.text, start, end)) {
    if (attribute !== "fullCalcOnLoad") continue;
    const value = part.text.slice(a, b);
    if (value !== "1" && value !== "true") sheet.calculation.push([a, b, "1"]);
    return;
  }
  const at = start + 1 + nameAt(part.text, start + 1).length;
  sheet.calculation.push([at, at, ' fullCalcOnLoad="1"']);
}

/** Ask Excel to calculate the formulas when it opens the workbook. */
export function recalculate(part) {
  const { after, calculation: written } = part.sheet;
  if (written !== null) {
    for (const one of written) part.tags.push(one);
  } else if (after !== null) {
    const [at, prefix] = after;
    part.tags.push([at, at, `<${prefix}calcPr fullCalcOnLoad="1"/>`]);
  }
}

/** A list of names that must differ, from here on. */
function openGroup(sheet) {
  sheet.group = [];
  sheet.book.groups.push([sheet, sheet.group]);
}

function table(part, name, start, end) {
  const { sheet } = part;
  sheet.columns = new Map();
  for (const [attribute, a, b] of attributes(part.text, start, end)) {
    if (attribute === "name" || attribute === "displayName") {
      sheet.book.tables.set(lower(unescape(part.text.slice(a, b))[0]), sheet.columns);
    }
  }
  openGroup(sheet);
}

function column(part, name, start, end) {
  const { sheet } = part;
  for (const title of mapped(part, start, end, "name")) {
    if (sheet.columns !== null) {
      sheet.columns.set(lower(title), title);
      sheet.group.push(title);
    }
  }
  mapped(part, start, end, "totalsRowLabel");
}

function tableDescribed(part, name, start, end) {
  convertValues(part, start, end, { altText: CELL, altTextSummary: CELL });
}

/**
 * x:cacheField: a column of the source. In a cube ([Measures].[...]) the names
 * are of the server.
 */
function field(part, name, start, end) {
  if ((part.attribute("name", start, end) ?? "").startsWith("[")) return;
  part.sheet.book.fields.push(...mapped(part, start, end, "name"));
  mapped(part, start, end, "caption");
  for (const [attribute, a, b] of attributes(part.text, start, end)) {
    if (attribute === "formula" && a < b) later(part, fieldFormula, [part.item(a, b)]);
  }
}

function itemsOf(part) {
  openGroup(part.sheet);
  return endItems;
}

function endItems(part) {
  part.sheet.group = null;
}

function item(part, name, start, end) {
  const found = mapped(part, start, end, "v");
  if (part.sheet.group !== null && part.sheet.columns === null) part.sheet.group.push(...found);
}

const CAPTIONS = Object.fromEntries(
  ["dataCaption", "grandTotalCaption", "errorCaption", "missingCaption", "rowHeaderCaption", "colHeaderCaption"].map(
    (name) => [name, NAME],
  ),
);

function pivotTable(part, name, start, end) {
  convertValues(part, start, end, CAPTIONS);
}

function pivotField(part, name, start, end) {
  part.sheet.book.fields.push(...mapped(part, start, end, "name"));
  mapped(part, start, end, "subtotalCaption");
}

function pivotItem(part, name, start, end) {
  mapped(part, start, end, "n");
}

function slicer(part, name, start, end) {
  convertValues(part, start, end, { sourceName: CELL, caption: CELL });
}

/** A comment of a thread. One that mentions someone stays: it says where in its text the name is. */
function thread(part, name, start, end) {
  const close = part.text.indexOf("threadedComment>", end);
  if (!part.has("mentions", end, close < 0 ? -1 : close)) return null;
  part.sheet.book.note("kept-text", part.sheet, "");
  part.hidden += 1;
  return show;
}

const threadText = (part) => (part.hidden ? null : textBlock(part));

/** a:fld: the text of a cell in a shape (TxLink), or a field that is kept. */
function drawnField(part, name, start, end) {
  return part.attribute("type", start, end) === "TxLink" ? null : hide(part);
}

const XLSX = new Map([
  ...OOXML,
  ["a:fld", drawnField],
  ["xdr:cNvPr", described],
  ["x:si", string],
  ["x:is", string],
  ["x:text", comment],
  ["x:t", stringText],
  ["x:rPh", phonetic],
  ["x:c", cell],
  ["x:v", cellValue],
  ["x:f", cellFormula],
  ["x:formula", formulaText],
  ["x:calculatedColumnFormula", cellFormula],
  ["x:totalsRowFormula", cellFormula],
  ["x:numFmt", numberFormat],
  ["x:dataValidation", validation],
  ["x14:dataValidation", validation],
  ["x:formula1", validationText],
  ["x:formula2", formulaText],
  ["xm:f", validationText],
  ["x12ac:list", quotedList],
  ["x:cfRule", lookedFor("text")],
  ["x14:cfRule", lookedFor("text")],
  ["x:filter", lookedFor("val", "stringValue1", "stringValue2")],
  ["x:customFilter", lookedFor("val")],
  ...["odd", "even", "first"].flatMap((when) => [`x:${when}Header`, `x:${when}Footer`]).map((name) => [name, header]),
  ["x:hyperlink", link],
  ["x:sheet", workbookSheet],
  ["x:definedName", definedName],
  ["x:sheets", beforeCalculation],
  ["x:functionGroups", beforeCalculation],
  ["x:externalReferences", beforeCalculation],
  ["x:definedNames", beforeCalculation],
  ["x:calcPr", calculation],
  ["x:table", table],
  ["x:tableColumn", column],
  ["x14:table", tableDescribed],
  ["x:cacheField", field],
  ["x:sharedItems", itemsOf],
  ["x:groupItems", itemsOf],
  ["x:s", item],
  ["x:pivotTableDefinition", pivotTable],
  ["x:pivotField", pivotField],
  ["x:dataField", pivotField],
  ["x:item", pivotItem],
  ["x14:slicerCacheDefinition", slicer],
  ["x14:slicer", slicer],
  ["x15:timelineCacheDefinition", slicer],
  ["x15:timeline", slicer],
  ["tc:threadedComment", thread],
  ["tc:text", threadText],
]);

// --- what an element does: ODS -------------------------------------------------------------------

const CELLS = new Set(["table:table-cell", "table:covered-table-cell"]);
const COUNT_RE = /^[0-9]{1,8}$/u;

// The most spaces read of text:s.
const SPACES = 1000;

/**
 * A cell: its paragraphs are one text, with a line break between two, and
 * office:string-value, where there is one, is the same text. In a cell with a
 * number or a date they are how it looks, and stay.
 */
function odsCell(part, name, start, end) {
  const { sheet } = part;
  let kind = null;
  for (const [written, a, b] of attributes(part.text, start, end)) {
    const attribute = part.names.name(written, true);
    if (attribute === "office:value-type" || attribute === "table:value-type") {
      kind = part.text.slice(a, b);
    } else if (attribute === "table:formula" && a < b) {
      sheet.book.formulas += 1;
      openLater(part, a, b, true);
    } else if (attribute === "office:string-value" && a < b) {
      mapValue(part, a, b);
    }
  }
  const before = sheet.cell;
  sheet.cell = kind;
  openBlock(part);
  return () => {
    sheet.cell = before;
    endString(part);
  };
}

/** The value text[a:b] of an attribute is a text of the map. */
function mapValue(part, a, b) {
  const value = part.item(a, b);
  part.sheet.book.text(value[0]);
  part.convert([value]);
}

function openLater(part, a, b, ofCell = false) {
  const value = part.item(a, b);
  if (!looks(value[0])) return;
  if (ofCell) giving(part, value[0], [value], true);
  else later(part, openFormula, [value]);
}

/** number:text: a text in the format of a number or a date (0.18.0). */
function odsFormat(part) {
  textBlock(part);
  return endOdsFormat;
}

function endOdsFormat(part) {
  const items = taken(part);
  for (const [start, end, written] of part.conversion.formatText(joined(items))) write(part, items, start, end, written);
}

const END_RE = /^<\/([^ \t\r\n>]+)[ \t\r\n]*>[ \t\r\n]*$/u;

/**
 * The line break between two paragraphs of a cell, of which the second begins
 * with the tag text[start:end]: the end tag of the first and that tag; or null
 * (Python's _two_paragraphs).
 */
function twoParagraphs(part, start, end) {
  const { text } = part;
  const at = part.at ? text.lastIndexOf("<", part.at - 1) : -1;
  const name = at < 0 ? undefined : END_RE.exec(text.slice(at, start))?.[1];
  return name === undefined || nameAt(text, start + 1) !== name || text[end - 2] === "/" ? null : breakNode(at, end);
}

function odsParagraph(part, name, start, end) {
  if (!CELLS.has(part.parents.at(-1))) return odfParagraph(part);
  if (part.hidden || (part.sheet.cell !== null && part.sheet.cell !== "string")) return null;
  const block = part.blocks.at(-1);
  if (block.main.length) block.main.push(["\n", part.conversion.mends ? twoParagraphs(part, start, end) : null]);
  part.mode = IN_TEXT;
  part.strips = KEEPS;
  return endText;
}

function odsSpace(part, name, start, end) {
  if (part.mode === null) return;
  const count = part.attribute("text:c", start, end) ?? "";
  part.gap(" ".repeat(COUNT_RE.test(count) ? Math.min(Number(count), SPACES) : 1));
}

/** An element whose attributes ``wanted``, by the known prefix, are read by ``read``. */
const odsAttributes =
  (read, ...wanted) =>
  (part, name, start, end) => {
    for (const [attribute, a, b] of attributes(part.text, start, end)) {
      if (wanted.includes(part.names.name(attribute, true)) && a < b) read(part, a, b);
    }
  };

/** An element with a condition, whose texts are looked for. */
const odsCondition = (...wanted) => odsAttributes(openLater, ...wanted);

/** An element whose attributes ``wanted`` are texts of the map. */
const odsValues = (...wanted) => odsAttributes(mapValue, ...wanted);

/** The values that a cell may have: texts of the map. */
const odsValidation = odsAttributes((part, a, b) => {
  const value = part.item(a, b);
  const [text] = value;
  if (!text.includes("cell-content-is-in-list")) {
    openLater(part, a, b);
    return;
  }
  let at = 0;
  for (;;) {
    at = text.indexOf('"', at) + 1;
    const close = at ? closed(text, at, '"') : -1;
    if (close < 0) return;
    const [one, places] = insideOf(text, at, close, '"');
    for (const [from, to, written] of placed(listed(part, one, 0), places, '"')) write(part, [value], from, to, written);
    at = close + 1;
  }
}, "table:condition");

const namedExpression = odsCondition("table:expression");

function odsNamed(part, name, start, end) {
  const title = part.attribute("table:name", start, end);
  if (title) part.sheet.book.names.push(title);
  namedExpression(part, name, start, end);
}

function odsTable(part, name, start, end) {
  const title = part.attribute("table:name", start, end);
  // A chart has a table of its own; and a table may be in a table.
  if (title && part.sheet.part === "content.xml" && part.parents.at(-1) === "office:spreadsheet") {
    part.sheet.book.sheets.push([title, null]);
    part.sheet.book.names.push(title);
  }
}

const odsFilter = odsAttributes((part, a, b) => later(part, valueText, [part.item(a, b)]), "table:value");

const ODS = new Map([
  ...ODF,
  ["table:table-cell", odsCell],
  ["table:covered-table-cell", odsCell],
  ["text:p", odsParagraph],
  ["text:h", odsParagraph],
  ["text:s", odsSpace],
  ["text:tab", odfGap("\t")],
  ["text:sheet-name", odfObject],
  ["text:title", odfObject],
  ["table:table", odsTable],
  ["table:named-range", odsNamed],
  ["table:named-expression", odsNamed],
  ["table:content-validation", odsValidation],
  ["table:help-message", odsValues("table:title")],
  ["table:error-message", odsValues("table:title")],
  ["table:filter-condition", odsFilter],
  ["table:filter-set-item", odsFilter],
  ["number:text", odsFormat],
  ["style:map", odsCondition("style:condition")],
  ["calcext:condition", odsCondition("calcext:value")],
  ["table:data-pilot-field", odsValues("table:source-field-name", "table:selected-page", "tableooo:display-name")],
  ["table:data-pilot-member", odsValues("table:name", "table:display-name", "tableooo:display-name")],
  ["table:data-pilot-group", odsValues("table:name")],
  ["table:data-pilot-group-member", odsValues("table:name")],
]);

/** [openers, inside, unescape] for the parts of a workbook. */
export const workbookTables = (format) =>
  format === "xlsx" ? [XLSX, null, unescapeExcel] : [ODS, inParagraph, unescape];
