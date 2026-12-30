// Subtitles (SRT, WebVTT) and files of translations (PO, JSON) converted
// (0.12.0). A port of src/akademtranslit/texts.py; the docstrings there are the
// documentation, and its head says what is converted.

import { DocumentError } from "./archive.js";
import { unescapeHtml } from "./pages.js";
import { AS_IS, AS_TEXT, KEEPS, Part, breakNode, isBreak } from "./parts.js";

// What an escape that is no character, or the name of a message, is read as.
const OBJECT_MARK = "\u{FFFC}";
const BOM = "\u{FEFF}";

// How a text is written back, besides those of parts.js.
const IN_PO = 4;
const IN_JSON = 5;
const IN_ASCII_JSON = 6;

const ASCII_RE = /^[\0-\x7F]*$/u;

// The tag of Uzbek in the ways that files of translations have it.
const LOCALE_RE =
  /^[uU][zZ](?:[-_](Cyrl|Latn|cyrl|latn))?(?:[-_][uU][zZ])?(?:[.][A-Za-z0-9-]+)?(?:@(cyrillic|latin|Cyrl|Latn))?$/u;

/** What ``pattern``, a sticky expression, matches at ``at``, or null. */
function matchAt(pattern, text, at) {
  pattern.lastIndex = at;
  return pattern.exec(text);
}

/** A text file. read() throws a DocumentError when it is not one of its format. */
class File extends Part {
  constructor(text, conversion) {
    super(text, new Map(), null, conversion);
  }

  damaged(at, what) {
    return new DocumentError("damaged", `line ${this.text.slice(0, at).split("\n").length}: ${what}`);
  }

  /** Whether text[start:end] is a tag of Uzbek; if so, its script becomes the target's. */
  locale(start, end, plain = false) {
    const match = LOCALE_RE.exec(this.text.slice(start, end));
    if (match === null) return false;
    const { script } = this.conversion;
    if (script === null) return true;
    const name = script === "Cyrl" ? "cyrillic" : "latin";
    const [, code, modifier] = match;
    if (code) {
      if (code.toLowerCase() !== script.toLowerCase()) this.tags.push([start + 3, start + 7, script]);
    } else if (modifier) {
      const written = modifier === "Cyrl" || modifier === "Latn" ? script : name;
      if (modifier !== written) this.tags.push([end - modifier.length, end, written]);
    } else if (plain && script === "Cyrl") {
      this.tags.push([end, end, `@${name}`]); // uz is in Latin when nothing else is said
    }
    return true;
  }
}

/** [text, places], as unescape() of markup.js gives them. */
function readEscapes(raw, escapes, character) {
  if (!raw.includes("\\")) return [raw, null];
  let out = "";
  const places = [];
  let at = 0;
  for (const match of raw.matchAll(escapes)) {
    const start = match.index;
    const ch = character(match);
    out += raw.slice(at, start) + ch;
    for (let k = at; k < start; k++) places.push(k);
    for (let k = 0; k < ch.length; k++) places.push(start);
    at = start + match[0].length;
  }
  for (let k = at; k <= raw.length; k++) places.push(k);
  return [out + raw.slice(at), places];
}

// --- subtitles ----------------------------------------------------------------------------

const LINE_RE = /([^\r\n]*)(\r\n|\n|\r|$)/uy;
const TIME_RE = /^[ \t]*(?:[0-9]+:)?[0-9]{1,2}:[0-9]{1,2}(?:[,.:][0-9]{1,3})?[ \t]*-->/u;
const NOT_BLANK_RE = /[^ \t]/u;
const NOT_EMPTY_RE = /[^\u{FEFF} \t\r\n]/u;
// What is in the text of a cue and is no text. The first group ends a word.
const SRT_RE = /(\r\n|[\r\n]|\\N|<[bB][rR][ \t]*\/?>)|<\/?[A-Za-z][^<>\r\n]*>|\{\\[^{}\r\n]*\}/gu;
const VTT_RE = /(\r\n|[\r\n])|<[^>]*(?:>|$)/gu;
const VTT_SIGNATURE_RE = /^\u{FEFF}?WEBVTT(?![^ \t\r\n])/u;
const VTT_LANGUAGE_RE = /^<lang[^ \t\r\n>]*[ \t\r\n]+([A-Za-z\-]+)/u;
const VTT_HEADER_RE = /^(Language:[ \t]*)([A-Za-z\-]+)[ \t]*$/u;

class Subtitles extends File {
  constructor(text, conversion, vtt) {
    super(text, conversion);
    this.vtt = vtt;
  }

  read() {
    const { text, vtt } = this;
    if (vtt && !VTT_SIGNATURE_RE.test(text)) throw this.damaged(0, "no WEBVTT");
    let at = text.startsWith(BOM) ? 1 : 0;
    let header = vtt;
    let timed = false; // whether there was a time
    let inside = false; // whether its text goes on
    let begin = -1; // of the lines of a text
    let stop = -1;
    while (at < text.length) {
      const start = at;
      const [whole, line] = matchAt(LINE_RE, text, at);
      const end = start + line.length;
      at = start + whole.length;
      const blank = !NOT_BLANK_RE.test(line);
      const time = TIME_RE.test(line);
      const ends = vtt && line.includes("-->");
      if (begin >= 0 && (blank || time || ends)) {
        this.cue(begin, stop);
        begin = -1;
      }
      if (time || ends) {
        timed = time;
        inside = time;
        header = false;
      } else if (blank) {
        // In SRT a blank line in a text is shown as one: the text goes on.
        inside = inside && !vtt;
        header = false;
      } else if (inside) {
        if (begin < 0) begin = start;
        stop = end;
      } else if (header) {
        const named = VTT_HEADER_RE.exec(line);
        if (named !== null) this.locale(start + named[1].length, start + named[1].length + named[2].length);
      }
    }
    if (begin >= 0) this.cue(begin, stop);
    if (!vtt && !timed && NOT_EMPTY_RE.test(text)) throw this.damaged(0, "no time of a subtitle");
  }

  /** The lines text[begin:stop], a text. */
  cue(begin, stop) {
    const raw = this.text.slice(begin, stop);
    const items = [];
    let at = 0;
    for (const mark of raw.matchAll(this.vtt ? VTT_RE : SRT_RE)) {
      this.words(items, begin + at, begin + mark.index);
      at = mark.index + mark[0].length;
      if (mark[1]) {
        items.push([" ", breakNode(begin + mark.index, begin + at)]);
      } else if (this.vtt) {
        const language = VTT_LANGUAGE_RE.exec(mark[0]);
        if (language !== null) {
          const end = begin + mark.index + language[0].length;
          this.locale(end - language[1].length, end);
        }
      }
    }
    this.words(items, begin + at, stop);
    this.convert(items);
  }

  /**
   * A space that becomes the hyphen of a date (22 | сентябрь -> 22- | sentabr)
   * is written before the break, which stays.
   */
  lineBreak(start, end, written) {
    if (written) this.changes.push([start, start, written]);
    else super.lineBreak(start, end, written);
  }

  /** A line that ends is read as a space, and mended as what it is. */
  shown(items) {
    return items.map(([text, node]) => (isBreak(node) ? "\n" : text)).join("");
  }

  words(items, start, end) {
    if (start >= end) return;
    const [text, places] = unescapeHtml(this.text.slice(start, end));
    items.push([text, { at: start, places, form: this.vtt ? AS_TEXT : AS_IS, strips: KEEPS, size: text.length }]);
  }
}

// --- PO -------------------------------------------------------------------------------------

const PO_RE = /[ \t\r\n\f\v]+|#[^\r\n]*|([a-z_]+)(?:[ \t]*\[[ \t]*[0-9]+[ \t]*\])?|(")/uy;
const PO_KEYWORDS = new Set(["domain", "msgctxt", "msgid", "msgid_plural", "msgstr"]);
const PO_STOP_RE = /["\\\r\n]/gu;
const PO_ESCAPE_RE = /\\(?:([0-7]{1,3}|x[0-9A-Fa-f]+)|(.))/gsu;
const PO_CHARACTERS = new Map([
  ["n", "\n"],
  ["t", "\t"],
  ["r", "\r"],
  ["a", "\x07"],
  ["b", "\x08"],
  ["f", "\f"],
  ["v", "\v"],
]);
const PO_WRITTEN = new Map([...[...PO_CHARACTERS].map(([name, ch]) => [ch, `\\${name}`]), ['"', '\\"'], ["\\", "\\\\"]]);
const PO_LANGUAGE_RE = /((?:^|\\n)Language:[ \t]*)([^ \t\\]+)/u;
const PO_CHARSET_RE = /charset=([^ \t\\;]+)/u;

const writtenWith = (table, text) => Array.from(text, (ch) => table.get(ch) ?? ch).join("");

class Translations extends File {
  read() {
    const { text } = this;
    let at = text.startsWith(BOM) ? 1 : 0;
    let keyword = null;
    let strings = [];
    let context = false; // whether the entry has a msgctxt
    let header = false; // whether it is the header
    while (at < text.length) {
      const token = matchAt(PO_RE, text, at);
      if (token === null) throw this.damaged(at, "not of a PO file");
      const [whole, name, quote] = token;
      if (name) {
        if (!PO_KEYWORDS.has(name)) throw this.damaged(at, "an unknown keyword");
        header = this.ended(keyword, strings, context, header);
        context = name === "msgctxt" || (context && keyword === "msgctxt");
        keyword = name;
        strings = [];
      } else if (quote) {
        if (keyword === null) throw this.damaged(at, "a string with no keyword");
        const end = this.stringEnd(at);
        strings.push([at + 1, end]);
        at = end + 1;
        continue;
      }
      at += whole.length;
    }
    this.ended(keyword, strings, context, header);
  }

  /** Where the string that begins at ``start`` has its last quote. */
  stringEnd(start) {
    let at = start + 1;
    for (;;) {
      const stop = matchAt(PO_STOP_RE, this.text, at);
      if (stop === null || stop[0] === "\r" || stop[0] === "\n") throw this.damaged(start, "a string with no end");
      if (stop[0] === '"') return stop.index;
      at = stop.index + 2;
    }
  }

  /** The strings of ``keyword`` are all read. Whether the entry is the header. */
  ended(keyword, strings, context, header) {
    if (keyword === "msgid") return !context && strings.every(([start, end]) => start === end);
    if (keyword !== "msgstr") return header && keyword !== null;
    if (header) {
      for (const [start, end] of strings) this.header(start, end);
      return true;
    }
    const items = [];
    for (const [start, end] of strings) {
      const [text, places] = readEscapes(this.text.slice(start, end), PO_ESCAPE_RE, ([, number, name]) =>
        number ? OBJECT_MARK : (PO_CHARACTERS.get(name) ?? name),
      );
      if (text) items.push([text, { at: start, places, form: IN_PO, strips: KEEPS, size: text.length }]);
    }
    this.convert(items);
    return false;
  }

  header(start, end) {
    const raw = this.text.slice(start, end);
    const charset = PO_CHARSET_RE.exec(raw)?.[1];
    // CHARSET is what a template has.
    if (charset !== undefined && !["utf-8", "utf8", "charset"].includes(charset.toLowerCase())) {
      const shown = Array.from(charset).slice(0, 40).join("");
      throw new DocumentError("not-utf-8", `the header names another encoding: ${shown}`);
    }
    const language = PO_LANGUAGE_RE.exec(raw);
    if (language !== null) {
      const at = start + language.index + language[1].length;
      this.locale(at, at + language[2].length, true);
    }
  }

  written(text) {
    return writtenWith(PO_WRITTEN, text);
  }
}

// --- JSON -----------------------------------------------------------------------------------

const JSON_SPACE_RE = /[ \t\r\n]*/uy;
const JSON_WORD_RE = /-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][\-+]?[0-9]+)?|true|false|null/uy;
const JSON_STOP_RE = /["\\\0-\x1F]/gu;
const JSON_ESCAPED_RE = /\\(?:["\\/bfnrt]|u[0-9A-Fa-f]{4})/uy;
const JSON_ESCAPE_RE =
  /\\(?:u([dD][89abAB][0-9A-Fa-f]{2})\\u([dD][c-fC-F][0-9A-Fa-f]{2})|u([0-9A-Fa-f]{4})|(.))/gu;
const JSON_CHARACTERS = new Map([
  ["n", "\n"],
  ["t", "\t"],
  ["r", "\r"],
  ["b", "\x08"],
  ["f", "\f"],
]);
const JSON_WRITTEN = new Map([...[...JSON_CHARACTERS].map(([name, ch]) => [ch, `\\${name}`]), ['"', '\\"'], ["\\", "\\\\"]]);
// An escape of a letter that ASCII does not have, and one in capital letters.
const JSON_LETTER_RE = /\\u(?!00[0-7])[0-9A-Fa-f]{4}/u;
const JSON_CAPITAL_RE = /\\u[0-9a-f]{0,3}[A-F]/u;
// The names of other messages: $t(key) of i18next, $NAME$ of the extensions of
// browsers, @:key and @.lower:key of Vue.
const JSON_NAMES_RE =
  /\$t\([^()]*\)|\$[A-Za-z0-9_@]+\$|@(?:\.[a-z]+)?:(?:[A-Za-z0-9_.\-]+|\{[^{}]*\}|\([^()]*\))/gu;
// What may come next: a value; one or the end of the list; a name; one or the
// end of the object; the colon; a comma or an end.
const VALUE = 0;
const ITEM = 1;
const NAME = 2;
const MEMBER = 3;
const COLON = 4;
const AFTER = 5;

function jsonCharacter([, high, low, unit, name]) {
  if (high) return String.fromCharCode(Number.parseInt(high, 16), Number.parseInt(low, 16));
  if (unit) {
    const code = Number.parseInt(unit, 16);
    return code < 0xd800 || code >= 0xe000 ? String.fromCharCode(code) : OBJECT_MARK;
  }
  return JSON_CHARACTERS.get(name) ?? name;
}

class Messages extends File {
  read() {
    const { text } = this;
    let at = text.startsWith(BOM) ? 1 : 0;
    // A file with no letter but those of ASCII, and escapes of others, is
    // written so again.
    this.ascii = ASCII_RE.test(text) && JSON_LETTER_RE.test(text);
    this.capital = JSON_CAPITAL_RE.test(text);
    const opened = [];
    let state = VALUE;
    let about = false; // whether the value is of a name with "@"
    let locale = false;
    let kept = null; // how many are open around the object of such a name
    for (;;) {
      at += matchAt(JSON_SPACE_RE, text, at)[0].length;
      if (at >= text.length) break;
      const ch = text[at];
      const isValue = state === VALUE || state === ITEM;
      if (ch === '"' && state < COLON) {
        const end = this.stringEnd(at);
        if (isValue) {
          if (about && locale) this.locale(at + 1, end);
          else if (!about && kept === null) this.string(at + 1, end);
          state = AFTER;
          about = false;
        } else {
          about = text[at + 1] === "@";
          locale = text.startsWith('@@locale"', at + 1);
          state = COLON;
        }
        at = end + 1;
        continue;
      }
      if ((ch === "{" || ch === "[") && isValue) {
        if (about && kept === null) kept = opened.length;
        about = false;
        opened.push(ch);
        state = ch === "{" ? MEMBER : ITEM;
      } else if (
        (ch === "}" && opened.at(-1) === "{" && (state === AFTER || state === MEMBER)) ||
        (ch === "]" && opened.at(-1) === "[" && (state === AFTER || state === ITEM))
      ) {
        opened.pop();
        if (kept === opened.length) kept = null;
        state = AFTER;
      } else if (ch === "," && state === AFTER && opened.length) {
        state = opened.at(-1) === "{" ? NAME : VALUE;
      } else if (ch === ":" && state === COLON) {
        state = VALUE;
      } else {
        const word = isValue ? matchAt(JSON_WORD_RE, text, at) : null;
        if (word === null) throw this.damaged(at, "not JSON");
        at += word[0].length;
        state = AFTER;
        about = false;
        continue;
      }
      at += 1;
    }
    if (opened.length || state !== AFTER) throw this.damaged(text.length, "JSON that is cut");
  }

  /** Where the string that begins at ``start`` has its last quote. */
  stringEnd(start) {
    let at = start + 1;
    for (;;) {
      const stop = matchAt(JSON_STOP_RE, this.text, at);
      if (stop !== null && stop[0] === '"') return stop.index;
      const escaped = stop && matchAt(JSON_ESCAPED_RE, this.text, stop.index);
      if (!escaped) throw this.damaged(start, "a string that is not of JSON");
      at = stop.index + escaped[0].length;
    }
  }

  /** The value text[start:end], a text. */
  string(start, end) {
    if (start === end || this.locale(start, end)) return;
    const raw = this.text.slice(start, end);
    const form = this.ascii || JSON_LETTER_RE.test(raw) ? IN_ASCII_JSON : IN_JSON;
    const [text, places] = readEscapes(raw, JSON_ESCAPE_RE, jsonCharacter);
    const items = [];
    const piece = (a, b) => {
      if (a >= b) return;
      const place = places === null ? { at: start + a, places } : { at: start, places: places.slice(a, b + 1) };
      items.push([text.slice(a, b), { ...place, form, strips: KEEPS, size: b - a }]);
    };
    let at = 0;
    for (const name of text.matchAll(JSON_NAMES_RE)) {
      piece(at, name.index);
      items.push([OBJECT_MARK, null]);
      at = name.index + name[0].length;
    }
    piece(at, text.length);
    this.convert(items);
  }

  written(text, form) {
    const out = writtenWith(JSON_WRITTEN, text);
    if (form === IN_JSON) return out;
    return out.replace(/[^\0-\x7F]/gu, (ch) => {
      let codes = "";
      for (let k = 0; k < ch.length; k++) {
        const digits = ch.charCodeAt(k).toString(16).padStart(4, "0");
        codes += `\\u${this.capital ? digits.toUpperCase() : digits}`;
      }
      return codes;
    });
  }
}

/** The file ``text`` of ``format``, read. */
export function textFile(format, text, conversion) {
  let part;
  if (format === "po") part = new Translations(text, conversion);
  else if (format === "json") part = new Messages(text, conversion);
  else part = new Subtitles(text, conversion, format === "vtt");
  part.read();
  return part;
}
