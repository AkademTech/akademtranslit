// XML read by position, for the parts of a document (0.11.0). A port of
// src/akademtranslit/markup.py; the docstrings there are the documentation.
//
// Linear in the length of the part, as there. str.find(x, start, end) stops
// at ``end``, indexOf() does not: where what is looked for may be missing from
// a tag, the tag is cut out first, or a miss ends the reading.

/** The kinds of tokens(). */
export const TEXT = 0;
export const CDATA = 1;
export const START = 2;
export const EMPTY = 3;
export const END_TAG = 4;

const SPACES = new Set([" ", "\t", "\r", "\n"]);
const NAME_RE = new RegExp("[^ \\t\\r\\n/<>=\"']+", "uy");

// The references that XML has without a DTD.
const ENTITIES = new Map([
  ["amp", "&"],
  ["lt", "<"],
  ["gt", ">"],
  ["quot", '"'],
  ["apos", "'"],
]);

/** Text that is not well-formed XML, or has a declaration. */
export class MarkupError extends Error {}

/** The name that starts at ``at``, or "". */
export function nameAt(text, at) {
  NAME_RE.lastIndex = at;
  return NAME_RE.exec(text)?.[0] ?? "";
}

/** ``text`` without the spaces of XML at its end. */
function withoutEnd(text) {
  let end = text.length;
  while (end > 0 && SPACES.has(text[end - 1])) end--;
  return text.slice(0, end);
}

/** ``text`` without the spaces of XML at both ends. */
export function trimmed(text) {
  let start = 0;
  while (start < text.length && SPACES.has(text[start])) start++;
  return withoutEnd(text.slice(start));
}

/**
 * The tags and the texts of ``text``, in order, as [kind, start, end, name]
 * (see markup.py, tokens).
 */
export function* tokens(text, declared = false) {
  const size = text.length;
  // The next " and ', looked for again only once they are passed.
  let double = -1;
  let single = -1;
  let at = 0;
  while (at < size) {
    let start = text.indexOf("<", at);
    if (start < 0) start = size;
    if (start > at) {
      yield [TEXT, at, start, null];
      if (start === size) return;
    }
    const mark = text[start + 1];
    let end;
    if (mark === "/") {
      end = text.indexOf(">", start);
      if (end < 0) throw new MarkupError("a tag with no end");
      yield [END_TAG, start, end + 1, withoutEnd(text.slice(start + 2, end))];
    } else if (mark === "!") {
      if (text.startsWith("<!--", start)) {
        end = text.indexOf("-->", start + 4) + 2;
        if (end < 2) throw new MarkupError("a comment with no end");
      } else if (text.startsWith("<![CDATA[", start)) {
        end = text.indexOf("]]>", start + 9) + 2;
        if (end < 2) throw new MarkupError("a CDATA section with no end");
        if (end - 2 > start + 9) yield [CDATA, start + 9, end - 2, null];
      } else if (declared && text.startsWith("<!DOCTYPE", start)) {
        end = text.indexOf(">", start);
        const subset = text.indexOf("[", start);
        if (subset >= 0 && subset < end) {
          end = text.indexOf("]", start);
          if (end >= 0) end = text.indexOf(">", end);
        }
        if (end < 0) throw new MarkupError("a declaration with no end");
      } else {
        throw new MarkupError("a declaration (<!DOCTYPE)");
      }
    } else if (mark === "?") {
      end = text.indexOf("?>", start + 2) + 1;
      if (end < 1) throw new MarkupError("a processing instruction with no end");
    } else {
      // The end of a start tag is the first ">" that is not in quotes.
      end = text.indexOf(">", start);
      let inside = start;
      while (end >= 0) {
        if (double < inside) {
          double = text.indexOf('"', inside);
          if (double < 0) double = size;
        }
        if (single < inside) {
          single = text.indexOf("'", inside);
          if (single < 0) single = size;
        }
        const quote = Math.min(double, single);
        if (quote > end) break;
        inside = text.indexOf(text[quote], quote + 1) + 1;
        if (inside < 1) end = -1;
        else if (end < inside) end = text.indexOf(">", inside);
      }
      const name = nameAt(text, start + 1);
      const next = text.indexOf("<", start + 1);
      if (end < 0 || !name || (next >= 0 && next < end)) throw new MarkupError("a tag that is not well-formed");
      yield [text[end - 1] === "/" ? EMPTY : START, start, end + 1, name];
    }
    at = end + 1;
  }
}

/**
 * The attributes of the start tag text[start:end], in order, as [name,
 * start, end]: the name as written, and where the value is, without its quotes.
 */
export function attributes(text, start, end) {
  const out = [];
  let at = start + 1 + nameAt(text, start + 1).length;
  end -= 1;
  for (;;) {
    while (SPACES.has(text[at])) at++;
    if (text[at] === "/" || text[at] === ">") return out;
    const equals = text.indexOf("=", at);
    if (equals < 0 || equals >= end) throw new MarkupError("an attribute with no value");
    const name = withoutEnd(text.slice(at, equals));
    at = equals + 1;
    while (SPACES.has(text[at])) at++;
    if (text[at] !== '"' && text[at] !== "'") throw new MarkupError("an attribute with no quotes");
    const close = text.indexOf(text[at], at + 1);
    if (close < 0 || close >= end) throw new MarkupError("an attribute with no end");
    out.push([name, at + 1, close]);
    at = close + 1;
  }
}

/** The namespaces in force, for the names of elements and attributes (see markup.py, Namespaces). */
export class Namespaces {
  #known;
  #bound = new Map([["xml", "xml"]]);

  constructor(known) {
    this.#known = known;
  }

  /** Read the declarations of the start tag text[start:end]; what restore() takes when its element ends. */
  declare(text, start, end) {
    const before = [];
    for (const [name, a, b] of attributes(text, start, end)) {
      if (name === "xmlns" || name.startsWith("xmlns:")) {
        const prefix = name.slice(6);
        before.push([prefix, this.#bound.get(prefix)]);
        this.#bound.set(prefix, this.#known.get(unescape(text.slice(a, b))[0]) ?? "?");
      }
    }
    return before;
  }

  restore(before) {
    for (const [prefix, bound] of before.reverse()) this.#bound.set(prefix, bound);
  }

  /** ``name``, of an element or an ``attribute``, with the known prefix. */
  name(name, attribute = false) {
    const colon = name.indexOf(":");
    if (colon < 0 && attribute) return name;
    const prefix = colon < 0 ? "" : name.slice(0, colon);
    const bound = this.#bound.get(prefix) ?? "?";
    return bound === prefix ? name : `${bound}:${name.slice(colon + 1)}`;
  }
}

/**
 * [text, places]: ``raw`` with its references read. ``places`` is null when
 * it has none, and otherwise where each UTF-16 unit of ``text``, and its end,
 * is in ``raw``.
 */
export function unescape(raw) {
  if (!raw.includes("&")) return [raw, null];
  const places = [];
  let text = "";
  let at = 0;
  for (;;) {
    const amp = raw.indexOf("&", at);
    const stop = amp < 0 ? raw.length : amp;
    text += raw.slice(at, stop);
    for (let i = at; i < stop; i++) places.push(i);
    if (amp < 0) {
      places.push(stop);
      return [text, places];
    }
    const end = raw.indexOf(";", amp);
    if (end < 0) throw new MarkupError("a reference with no end");
    const ch = character(raw.slice(amp + 1, end));
    text += ch;
    for (let i = 0; i < ch.length; i++) places.push(amp);
    at = end + 1;
  }
}

const HEXADECIMAL_RE = /^#x0*([0-9a-fA-F]{1,7})$/u;
const DECIMAL_RE = /^#0*([0-9]{1,7})$/u;

/** What the reference &name; stands for. */
function character(name) {
  const entity = ENTITIES.get(name);
  if (entity !== undefined) return entity;
  const hexadecimal = HEXADECIMAL_RE.exec(name);
  const digits = hexadecimal ?? DECIMAL_RE.exec(name);
  const code = digits === null ? 0 : Number.parseInt(digits[1], hexadecimal === null ? 10 : 16);
  if (
    code === 9 ||
    code === 10 ||
    code === 13 ||
    (code >= 0x20 && code < 0xd800) ||
    (code >= 0xe000 && code < 0xfffe) ||
    (code >= 0x10000 && code < 0x110000)
  ) {
    return String.fromCodePoint(code);
  }
  throw new MarkupError("a reference that XML does not have");
}

const ESCAPES = new Map([
  ["&", "&amp;"],
  ["<", "&lt;"],
  [">", "&gt;"],
  ['"', "&quot;"],
  ["'", "&apos;"],
  ["\t", "&#9;"],
  ["\n", "&#10;"],
  ["\r", "&#13;"],
]);

/** ``text`` as XML has it in a text, or in the ``value`` of an attribute. */
export function escape(text, value = false) {
  return text.replace(value ? /[&<>"'\t\n\r]/gu : /[&<>]/gu, (ch) => ESCAPES.get(ch));
}
