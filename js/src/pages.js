// HTML pages, and the parts of an EPUB, converted (0.12.0). A port of
// src/akademtranslit/pages.py; the docstrings there are the documentation, and
// its head says what is converted. A page is read as a browser reads it, not
// as XML, and reading it is never an error.

import { DocumentError } from "./archive.js";
import { CDATA, TEXT, attributes, escape } from "./markup.js";
import { AS_IS, AS_TEXT, AS_VALUE, DELETED, IN_TEXT, KEEPS, Part, breakNode, isBreak, makeBlock, textBlock } from "./parts.js";

// --- references --------------------------------------------------------------------------

const LATIN_1 = (
  "nbsp iexcl cent pound curren yen brvbar sect uml copy ordf laquo not shy reg macr deg plusmn sup2 sup3 acute " +
  "micro para middot cedil sup1 ordm raquo frac14 frac12 frac34 iquest Agrave Aacute Acirc Atilde Auml Aring AElig " +
  "Ccedil Egrave Eacute Ecirc Euml Igrave Iacute Icirc Iuml ETH Ntilde Ograve Oacute Ocirc Otilde Ouml times Oslash " +
  "Ugrave Uacute Ucirc Uuml Yacute THORN szlig agrave aacute acirc atilde auml aring aelig ccedil egrave eacute " +
  "ecirc euml igrave iacute icirc iuml eth ntilde ograve oacute ocirc otilde ouml divide oslash ugrave uacute ucirc " +
  "uuml yacute thorn yuml"
).split(" ");
const CYRILLIC = (
  "Acy Bcy Vcy Gcy Dcy IEcy ZHcy Zcy Icy Jcy Kcy Lcy Mcy Ncy Ocy Pcy Rcy Scy Tcy Ucy Fcy KHcy TScy CHcy SHcy SHCHcy " +
  "HARDcy Ycy SOFTcy Ecy YUcy YAcy"
).split(" ");
const OTHERS = (
  "apos:27 grave:60 IOcy:401 iocy:451 Ubrcy:40E ubrcy:45E Gbreve:11E gbreve:11F Scedil:15E scedil:15F Idot:130 " +
  "imath:131 inodot:131 OElig:152 oelig:153 Scaron:160 scaron:161 Zcaron:17D zcaron:17E ensp:2002 emsp:2003 " +
  "thinsp:2009 zwnj:200C zwj:200D lrm:200E rlm:200F hyphen:2010 dash:2010 ndash:2013 mdash:2014 lsquo:2018 " +
  "OpenCurlyQuote:2018 rsquo:2019 rsquor:2019 CloseCurlyQuote:2019 sbquo:201A lsquor:201A ldquo:201C rdquo:201D " +
  "bdquo:201E bull:2022 hellip:2026 prime:2032 Prime:2033 lsaquo:2039 rsaquo:203A numero:2116"
).split(" ");

const named = (names, first) => names.map((name, n) => [name, String.fromCharCode(first + n)]);

// The names that a browser reads with no ";" after them too.
const WITH_NO_END = new Map([
  ...named(LATIN_1, 0xa0),
  ["amp", "&"],
  ["lt", "<"],
  ["gt", ">"],
  ["quot", '"'],
  ["AMP", "&"],
  ["LT", "<"],
  ["GT", ">"],
  ["QUOT", '"'],
  ["COPY", "\u{A9}"],
  ["REG", "\u{AE}"],
]);

// The names that matter to a word: letters, apostrophes, quotes, dashes and
// spaces. Any other (HTML has 2,125) stays as it is, and ends a word.
const REFERENCES = new Map([
  ...WITH_NO_END,
  ...named(CYRILLIC, 0x410),
  ...named(CYRILLIC.map((name) => name.toLowerCase()), 0x430),
  ...OTHERS.map((pair) => pair.split(":")).map(([name, code]) => [name, String.fromCharCode(Number.parseInt(code, 16))]),
]);

// What a browser reads for &#128; to &#159;: the characters of Windows-1252.
const WINDOWS =
  "\u20AC\x81\u201A\u0192\u201E\u2026\u2020\u2021\u02C6\u2030\u0160\u2039\u0152\x8D\u017D\x8F" +
  "\x90\u2018\u2019\u201C\u201D\u2022\u2013\u2014\u02DC\u2122\u0161\u203A\u0153\x9D\u017E\u0178";

// What a reference that is not known is read as: no letter, and never changed.
const OBJECT_MARK = "\u{FFFC}";

const REFERENCE_RE = /&(?:#([0-9]+|[xX][0-9A-Fa-f]+)|([A-Za-z][A-Za-z0-9]*))(;?)/gu;
const LONGEST_NAME = 6; // of those with no ";"

function numbered(digits) {
  const base = /^[xX]/u.test(digits) ? 16 : 10;
  digits = digits.slice(base === 16 ? 1 : 0).replace(/^0+/u, "");
  const code = digits.length > 0 && digits.length < 8 ? Number.parseInt(digits, base) : 0;
  if (code === 0 || (code >= 0xd800 && code < 0xe000) || code > 0x10ffff) return "\u{FFFD}";
  return code >= 0x80 && code < 0xa0 ? WINDOWS[code - 0x80] : String.fromCodePoint(code);
}

/**
 * unescape() of markup.js for a text of HTML, or for the ``value`` of an
 * attribute, where &copy= is no reference. Never an error.
 */
export function unescapeHtml(raw, value = false) {
  if (!raw.includes("&")) return [raw, null];
  let out = "";
  const places = [];
  let at = 0;
  for (const match of raw.matchAll(REFERENCE_RE)) {
    const [whole, number, name, close] = match;
    const start = match.index;
    let end = start + whole.length;
    let ch;
    if (number) {
      ch = numbered(number);
    } else if (close) {
      ch = REFERENCES.get(name) ?? OBJECT_MARK;
    } else if (value) {
      ch = raw[end] === "=" ? undefined : WITH_NO_END.get(name);
    } else {
      for (let size = Math.min(name.length, LONGEST_NAME); size > 1 && ch === undefined; size--) {
        ch = WITH_NO_END.get(name.slice(0, size));
        if (ch !== undefined) end = start + 1 + size;
      }
    }
    if (ch === undefined) continue;
    out += raw.slice(at, start) + ch;
    for (let k = at; k < start; k++) places.push(k);
    for (let k = 0; k < ch.length; k++) places.push(start);
    at = end;
  }
  if (!at) return [raw, null];
  for (let k = at; k <= raw.length; k++) places.push(k);
  return [out + raw.slice(at), places];
}

// --- tags -----------------------------------------------------------------------------------

const S = "\\t\\n\\f\\r ";
const LETTER_RE = /^[a-zA-Z]$/u;

/** The end of what ``pattern``, a sticky expression, matches at ``at``, or -1. */
function past(pattern, text, at) {
  pattern.lastIndex = at;
  return pattern.test(text) ? pattern.lastIndex : -1;
}

const NAME_RE = new RegExp(`[A-Za-z][^${S}/>]*`, "uy");
const BETWEEN_RE = new RegExp(`[${S}/]*`, "uy");
const ATTRIBUTE_RE = new RegExp(`[^${S}/>][^${S}/>=]*`, "uy");
const EQUALS_RE = new RegExp(`[${S}]*=[${S}]*`, "uy");
const BARE_RE = new RegExp(`[^${S}>]*`, "uy");

const SPACES = new Set("\t\n\f\r ");

/** [start, end] of ``text`` from ``start`` to ``end`` without the spaces of HTML at both ends. */
function strippedAt(text, start, end) {
  while (start < end && SPACES.has(text[start])) start++;
  while (end > start && SPACES.has(text[end - 1])) end--;
  return [start, end];
}

const stripped = (text) => text.slice(...strippedAt(text, 0, text.length));

/**
 * [attributes, end, whether it ends with "/>"] of the tag whose name ends at
 * ``at``: each attribute with a value as [name in lower case, start, end], and
 * -1 where the tag does not end.
 */
function attributesOf(text, at) {
  const found = [];
  for (;;) {
    at = past(BETWEEN_RE, text, at);
    if (at >= text.length) return [found, -1, false];
    if (text[at] === ">") return [found, at + 1, text[at - 1] === "/"];
    const ends = past(ATTRIBUTE_RE, text, at);
    const name = text.slice(at, ends).toLowerCase();
    at = past(EQUALS_RE, text, ends);
    if (at < 0) {
      at = ends;
      continue;
    }
    if (text[at] === '"' || text[at] === "'") {
      const end = text.indexOf(text[at], at + 1);
      if (end < 0) return [found, -1, false];
      found.push([name, at + 1, end]);
      at = end + 1;
    } else {
      const end = past(BARE_RE, text, at);
      found.push([name, at, end]);
      at = end;
      if (text[at] === ">") return [found, at + 1, false]; // a "/" before it is of the value
    }
  }
}

const setOf = (names) => new Set(names.split(" "));

// The elements that a paragraph ends at.
const BLOCKS = setOf(
  "address article aside blockquote body caption center col colgroup dd details dialog dir div dl dt fieldset " +
    "figcaption figure footer form frameset h1 h2 h3 h4 h5 h6 head header hgroup hr html legend li main menu meta nav " +
    "noscript ol optgroup option p search section select summary table tbody td template tfoot th thead tr ul",
);
// In svg.
const SVG_BLOCKS = setOf("text desc");
// Those in a paragraph that stand for something, and are no part of a word.
const OBJECTS = setOf("audio button canvas embed iframe img input meter object progress rp rt svg video");
// Those whose text is not text of the language. They hide all that is in them.
const KEPT = setOf("code kbd math pre samp var");
// Those with no tags in them: up to their own end tag.
const RAW = setOf("iframe noembed noframes plaintext script style xmp");
// Those with no end tag.
const VOID = setOf(
  "area base basefont bgsound br col embed frame hr img input keygen link meta param source track wbr",
);
const VALUES = setOf("title alt aria-label placeholder");

/** ``pattern`` for small and capital letters of ASCII, as re.IGNORECASE | re.ASCII reads it. */
const anyCase = (pattern) => pattern.replace(/[a-z]/gu, (ch) => `[${ch}${ch.toUpperCase()}]`);

const SCRIPT_RE = new RegExp(`<!---?>|<!--|-->|</?${anyCase("script")}(?=[${S}/>])`, "gu");
const CLOSINGS = new Map([...RAW, "title", "textarea"].map((name) => [name, new RegExp(`</${anyCase(name)}(?=[${S}/>])`, "gu")]));
// A textarea with one of these words in its class has code.
const CODE_RE = new RegExp(`(?:^|[${S}_\\-])${anyCase("(?:code|codemirror|language|lang)")}(?=[${S}_\\-]|$)`, "u");
const CHARSET_RE = new RegExp(`${anyCase("charset")}[${S}]*=[${S}]*["']?([^${S};"']+)`, "u");

// What makes a "<" before it more than a sign: to a browser a letter of ASCII, "/",
// "!" and "?"; any other Latin letter to a reader that is less strict.
const BEGINS_TAG_RE = /^[A-Za-z\u00c0-\u00d6\u00d8-\u00f6\u00f8-\u024f/!?]/u;

// How the value of an attribute with no quotes is written.
const AS_BARE_VALUE = 3;
const BARE_ESCAPES = new Map([
  [" ", "&#32;"],
  ["`", "&#96;"],
  ["=", "&#61;"],
]);

/**
 * Where the end tag of the script that begins at ``at`` is, or -1. In a
 * comment in it, <script> and </script> are a pair of the script.
 */
function scriptEnd(text, at) {
  let state = 0; // 1: in a comment; 2: in a script in it
  SCRIPT_RE.lastIndex = at;
  for (let match = SCRIPT_RE.exec(text); match !== null; match = SCRIPT_RE.exec(text)) {
    const mark = match[0].toLowerCase();
    if (mark === "<!--") {
      state ||= 1;
    } else if (mark === "-->") {
      state = 0;
    } else if (mark === "<script") {
      state = state ? 2 : 0;
    } else if (mark === "</script") {
      if (state < 2) return match.index;
      state = 1;
    }
  }
  return -1;
}

/** Where the end tag of ``name`` is, or -1. */
function closing(text, name, at) {
  if (name === "plaintext") return -1;
  const pattern = CLOSINGS.get(name);
  pattern.lastIndex = at;
  return pattern.exec(text)?.index ?? -1;
}

/** Where ``sub`` ends, looked for from ``at``, or -1. */
function after(text, sub, at) {
  const start = text.indexOf(sub, at);
  return start < 0 ? -1 : start + sub.length;
}

/** A page, HTML or (``xml``) XHTML; read() throws nothing. */
export class Page extends Part {
  constructor(text, conversion, xml = false) {
    super(text, new Map(), null, conversion);
    this.xml = xml;
    this.unescape = unescapeHtml;
    this.blocks.push(makeBlock(null));
    this.opened = []; // the elements that matter until they end
    this.counts = new Map(); // how many of each are in it
    this.foreign = 0; // in svg or math
    this.charset = null; // as the page names it
    this.afterLess = []; // where the changes right after a "<" of the text begin
  }

  read() {
    const { text } = this;
    let begin = 0;
    let at = 0;
    for (;;) {
      const start = text.indexOf("<", at);
      if (start < 0) {
        this.words(begin, text.length);
        break;
      }
      const mark = text[start + 1] ?? "";
      if (LETTER_RE.test(mark)) {
        this.words(begin, start);
        at = this.startTag(start);
      } else if (mark === "/" && LETTER_RE.test(text[start + 2] ?? "")) {
        this.words(begin, start);
        at = this.endTag(start);
      } else if (mark === "/" || mark === "!" || mark === "?") {
        this.words(begin, start);
        at = this.passed(start);
      } else {
        at = start + 1; // a "<" of the text
        continue;
      }
      if (at < 0) break;
      begin = at;
    }
    this.flush();
  }

  /** The text text[start:end] of the paragraph. */
  words(start, end, kind = TEXT) {
    // The byte order mark of the file is not a character of its text.
    if (start === 0 && this.conversion.mends && this.text.startsWith("\u{FEFF}")) start = 1;
    if (start >= end || this.hidden) return;
    this.mode = this.blocks.at(-1).removed ? DELETED : IN_TEXT;
    this.strips = KEEPS;
    this.add(kind, start, end);
  }

  /** The paragraph ends. */
  flush() {
    const block = this.blocks.at(-1);
    this.convert(block.deleted, true);
    this.convert(block.main);
  }

  between(text, node = null) {
    if (!this.hidden) this.gap(text, node);
  }

  /** The line ends of the file around a <br> are spaces that nobody sees; the line ends there, once. */
  shown(items) {
    const out = items.map(([text]) => text);
    const isText = (n) => n >= 0 && n < items.length && items[n][1] !== null && !isBreak(items[n][1]);
    items.forEach(([text, node], n) => {
      if (text !== "\n" || !(node === null || isBreak(node))) return;
      if (isText(n - 1)) {
        const before = out[n - 1];
        let end = before.length;
        while (end > 0 && SPACES.has(before[end - 1])) end--;
        out[n - 1] = before.slice(0, end) + " ".repeat(before.length - end);
      }
      if (isText(n + 1)) {
        const after = out[n + 1];
        let start = 0;
        while (start < after.length && SPACES.has(after[start])) start++;
        out[n + 1] = " ".repeat(start) + after.slice(start);
      }
    });
    return out.join("");
  }

  /** As in any part; and a change right after a "<" of the text is kept in ``afterLess``, for result(). */
  change(node, start, end, written, old) {
    if (node.form === AS_TEXT) {
      const at = node.at + (node.places === null ? start : node.places[start]);
      if (at > 0 && this.text[at - 1] === "<") this.afterLess.push(at);
    }
    super.change(node, start, end, written, old);
  }

  /**
   * The page with its changes. A "<" of the text (а<б, with no Latin letter
   * after it) would begin a tag before what is written now: it is "&lt;" then
   * (0.18.0).
   */
  result() {
    if (this.afterLess.length) {
      const changes = new Map();
      for (const [start, end, written] of this.changes) if (end > start) changes.set(start, [end, written]);
      for (const start of this.afterLess) {
        let at = start;
        let written = "";
        while (!written && changes.has(at)) [at, written] = changes.get(at); // what is taken away has nothing in its place
        if (BEGINS_TAG_RE.test(written || this.text.slice(at, at + 1))) this.changes.push([start - 1, start, "&lt;"]);
      }
      this.afterLess = [];
    }
    return super.result();
  }

  /** Where a comment, a declaration or an instruction ends, or -1. */
  passed(start) {
    const { text, xml } = this;
    if (text.startsWith("<!--", start)) {
      for (const short of ["<!-->", "<!--->"]) if (text.startsWith(short, start)) return start + short.length;
      return after(text, "-->", start + 4);
    }
    if (text.startsWith("<![CDATA[", start) && (xml || this.foreign)) {
      const end = after(text, "]]>", start + 9);
      if (xml && end >= 0) this.words(start + 9, end - 3, CDATA);
      return end;
    }
    if (text.startsWith("<?", start) && (xml || text.startsWith("<?php", start) || text.startsWith("<?=", start))) {
      return after(text, "?>", start);
    }
    const end = after(text, ">", start);
    if (!xml || end < 0 || !this.has("[", start, end)) return end;
    const close = text.indexOf("]", start); // after the declarations in a <!DOCTYPE
    return close < 0 ? -1 : after(text, ">", close);
  }

  /** The name of the element of a tag, and where it ends. */
  name(start) {
    const end = past(NAME_RE, this.text, start);
    const name = this.text.slice(start, end).toLowerCase();
    return [this.xml ? name.slice(name.lastIndexOf(":") + 1) : name, end];
  }

  startTag(start) {
    const { text } = this;
    const [name, at] = this.name(start + 1);
    const [found, end, slash] = attributesOf(text, at);
    if (end < 0) return -1;
    const empty = VOID.has(name) || (slash && (this.xml || this.foreign > 0));
    for (const [attribute, a, b] of found) if (attribute === "lang" || attribute === "xml:lang") this.tag(a, b);
    if (!this.hidden) this.values(name, found);
    if (RAW.has(name)) {
      this.between(" ");
      if (empty) return end;
      return name === "script" ? scriptEnd(text, end) : closing(text, name, end);
    }
    if (name === "title" || name === "textarea") {
      this.flush();
      if (empty) return end;
      const close = closing(text, name, end);
      const isCode = ([attribute, a, b]) => attribute === "class" && CODE_RE.test(text.slice(a, b));
      if (close >= 0 && !(name === "textarea" && found.some(isCode))) this.words(end, close);
      this.flush();
      return close;
    }
    if (BLOCKS.has(name) || (this.foreign && SVG_BLOCKS.has(name))) this.flush();
    else if (name === "br") this.between("\n", empty && this.conversion.mends ? breakNode(start, end) : null);
    else if (OBJECTS.has(name) || KEPT.has(name)) this.between(" ");
    else if (name !== "del") return end;
    if (!empty) {
      this.opened.push(name);
      this.counts.set(name, (this.counts.get(name) ?? 0) + 1);
      this.#within(name, 1);
    }
    return end;
  }

  #within(name, step) {
    if (KEPT.has(name)) this.hidden += step;
    if (name === "svg" || name === "math") this.foreign += step;
    if (name === "del") this.blocks.at(-1).removed += step;
  }

  endTag(start) {
    const [name, at] = this.name(start + 2);
    const [, end] = attributesOf(this.text, at);
    if (end < 0) return -1;
    if (this.counts.get(name)) {
      let last;
      do {
        last = this.opened.pop(); // with those in it that did not end
        this.counts.set(last, this.counts.get(last) - 1);
        this.#within(last, -1);
      } while (last !== name);
    }
    if (BLOCKS.has(name) || SVG_BLOCKS.has(name)) this.flush();
    else if (name === "br") this.between("\n");
    else if (OBJECTS.has(name) || KEPT.has(name)) this.between(" ");
    return end;
  }

  /** The values of a tag that hold text. */
  values(name, found) {
    if (name === "meta") {
      const given = new Map([...found].reverse().map(([attribute, a, b]) => [attribute, [a, b]]));
      const valueOf = (attribute) => this.text.slice(...given.get(attribute));
      if (given.has("name") && given.has("content") && stripped(valueOf("name")).toLowerCase() === "description") {
        this.value(...given.get("content"));
      }
      if (this.charset === null) {
        if (given.has("charset")) this.charset = valueOf("charset");
        else if (given.has("http-equiv") && given.has("content")) this.charset = CHARSET_RE.exec(valueOf("content"))?.[1] ?? null;
      }
    }
    for (const [attribute, a, b] of found) {
      if (VALUES.has(attribute) && !(attribute === "title" && (name === "link" || name === "style"))) this.value(a, b);
    }
  }

  item(start, end) {
    const [text, places] = unescapeHtml(this.text.slice(start, end), true);
    const quote = this.text[start - 1];
    const form = quote === '"' || quote === "'" ? AS_VALUE : AS_BARE_VALUE;
    return [text, { at: start, places, form, strips: KEEPS, size: text.length }];
  }

  written(text, form) {
    if (form === AS_IS) return text;
    const out = escape(text, form >= AS_VALUE).replaceAll("&apos;", "&#39;");
    return form === AS_BARE_VALUE ? out.replace(/[ `=]/gu, (ch) => BARE_ESCAPES.get(ch)) : out;
  }
}

/** The page of an HTML file, read. One that begins with <?xml is XHTML. */
export function htmlPage(text, conversion) {
  const page = new Page(text, conversion, /^\u{FEFF}*<\?xml/u.test(text));
  page.read();
  const charset = stripped(page.charset || "utf-8").toLowerCase();
  if (charset !== "utf-8" && charset !== "utf8") {
    throw new DocumentError("not-utf-8", `the page names another encoding: ${Array.from(charset).slice(0, 40).join("")}`);
  }
  return page;
}

// --- the other parts of an EPUB --------------------------------------------------------------

/** The types of the pages of an EPUB, as its package names them. */
export const PAGE_TYPES = new Set(["application/xhtml+xml", "text/html", "text/x-oeb1-document"]);
export const NCX_TYPE = "application/x-dtbncx+xml";
const PACKAGE_TYPE = "application/oebps-package+xml";

// A font may be encrypted so that it cannot be taken out of the book: no DRM.
const FONTS = new Set(["http://www.idpf.org/2008/embedding", "http://ns.adobe.com/pdf/enc#RC"]);

/** ``opener``, and the tag in xml:lang. */
const inLanguage =
  (opener = null) =>
  (part, name, start, end) => {
    if (part.has("xml:lang", start, end)) {
      for (const [attribute, a, b] of attributes(part.text, start, end)) if (attribute === "xml:lang") part.tag(a, b);
    }
    return opener === null ? null : opener(part, name, start, end);
  };

/** The text of a label of the contents, or of the title, not of an author. */
const label = (part) => (part.parents.at(-1) === "ncx:docAuthor" ? null : textBlock(part));

/** dc:language: the tag is its text. */
function bookLanguage(part) {
  part.blocks.push(makeBlock(part.mode));
  part.mode = IN_TEXT;
  return endLanguage;
}

function endLanguage(part) {
  const block = part.blocks.pop();
  part.mode = block.mode;
  for (const [text, { at, places }] of block.main) {
    if (places === null) part.tag(...strippedAt(part.text, at, at + text.length));
  }
}

const TAGGED =
  "opf:package opf:metadata opf:meta opf:collection dc:creator dc:contributor dc:publisher dc:subject dc:rights " +
  "ncx:ncx ncx:docTitle ncx:docAuthor ncx:navInfo ncx:navLabel";

/** The package document and the ncx. */
export const EPUB = new Map([
  ...TAGGED.split(" ").map((name) => [name, inLanguage()]),
  ["dc:title", inLanguage(textBlock)],
  ["dc:description", inLanguage(textBlock)],
  ["dc:language", bookLanguage],
  ["ncx:text", inLanguage(label)],
]);

function rootFile(part, name, start, end) {
  const path = part.attribute("full-path", start, end);
  const type = part.attribute("media-type", start, end);
  if (path && (type === null || type === PACKAGE_TYPE)) part.found.set(path, PACKAGE_TYPE);
}

/** META-INF/container.xml: the package documents. */
export const CONTAINER = new Map([["ocf:rootfile", rootFile]]);

function item(part, name, start, end) {
  const path = part.attribute("href", start, end);
  if (path) part.found.set(path, (part.attribute("media-type", start, end) ?? "").toLowerCase());
}

/** The list of the files of a book, in its package document. */
export const PACKAGE = new Map([["opf:item", item]]);

function encrypted(part) {
  const fonts = [];
  part.found.set("fonts", fonts);
  return () => {
    if (!fonts.length) throw new DocumentError("encrypted", "an EPUB with DRM");
  };
}

function method(part, name, start, end) {
  if (part.parents.at(-1) === "enc:EncryptedData" && FONTS.has(part.attribute("Algorithm", start, end))) {
    part.found.get("fonts").push(true);
  }
}

/** META-INF/encryption.xml: an error if anything but a font is encrypted. */
export const ENCRYPTION = new Map([
  ["enc:EncryptedData", encrypted],
  ["enc:EncryptionMethod", method],
]);

/** The path of a file in a book, with its %20 read, and no #place. */
export function unquoted(path) {
  const hash = path.indexOf("#");
  return (hash < 0 ? path : path.slice(0, hash)).replace(/(?:%[0-9A-Fa-f]{2})+/gu, (text) => {
    try {
      return decodeURIComponent(text);
    } catch {
      return text;
    }
  });
}
