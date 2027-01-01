// Protected spans: the parts of a text that conversion leaves alone. A port of
// src/akademtranslit/protect.py; its docstring describes each kind of span and
// how overlapping spans are resolved.
//
// Python's re has call forms JavaScript lacks, and the port emulates them:
// - pattern.search(text, pos, endpos): the string ends at endpos for the
//   pattern (\S+ stops there, lookaheads see the end there) while lookbehinds
//   still see the text before pos. The nested scan of an ICU message text has
//   endpos < len(text). Scanner.view(end) is the text cut at end; searching it
//   from lastIndex = pos does both.
// - pattern.match(text, pos, endpos): anchored at pos -- a sticky (y) RegExp.
//   The ICU patterns here all stop at the } at endpos, so the full text is used.
// - m.start("tail"): the tail group always ends the match, so it starts at the
//   end of the match minus its length.
// - fullmatch: ^...$.
// - re.IGNORECASE: spelt out with ci() (see unicode.js).

import { HYPHENS, stemSuffixes, suffixOfName } from "./rules.js";
import { APOSTROPHE_VARIANTS, MIXED_CASE_NAMES, TECHNICAL_NAMES, UNITS, UZBEK_ABBREVIATIONS } from "./tables.js";
import {
  ASCII_ALNUM_CI_BODY,
  NOT_S,
  S,
  SPACE_BODY,
  W_BODY,
  ci,
  compareCodePoints,
  cpLength,
  escapeRegExp,
  isLowerText,
  pyCount,
  pyFind,
  readOptions,
  repr,
  requireString,
  typeName,
} from "./unicode.js";

export const URL = "url";
export const EMAIL = "email";
export const DOI = "doi";
export const MARKUP = "markup";
export const PLACEHOLDER = "placeholder";
export const PATH = "path";
export const TERM = "term";
export const TOKEN = "token";

/** The kinds of span, in order of precedence. */
export const KINDS = Object.freeze([URL, EMAIL, DOI, MARKUP, PLACEHOLDER, PATH, TERM, TOKEN]);

const RANK = new Map(KINDS.map((kind, rank) => [kind, rank]));

// --- Protect -------------------------------------------------------------------

const FLAGS = ["urls", "emails", "dois", "placeholders", "markup", "paths", "tokens"];

/**
 * Which spans segments() and the conversion functions protect. Every kind is
 * on by default; pass false to turn one off. ``terms`` is a list of strings
 * to keep as they are, matched exactly, as whole words or followed by an Uzbek
 * suffix (0.5.0), which is converted; not after a letter or digit, nor after
 * a letter or digit and a mark (0.5.1: sh is not a term in boʻsh).
 * ``caseInsensitive`` (0.5.0, Python's case_insensitive) matches the terms in
 * any case, as Python's re.IGNORECASE does, but as whole words only: a suffix
 * follows a term only in the case it is given in (0.5.1: NIHSSga -> NIHSSга,
 * Nihssga -> Ниҳссга). Protect.NONE protects nothing. Immutable; compare with
 * equals().
 */
export class Protect {
  constructor(options = undefined) {
    const given = readOptions(options, [...FLAGS, "terms", "caseInsensitive"], "Protect");
    let terms = given.terms === undefined ? [] : given.terms;
    if (typeof terms === "string") throw new TypeError("terms takes a sequence of strings, not one str");
    if (terms === null || typeof terms !== "object" || typeof terms[Symbol.iterator] !== "function") {
      throw new TypeError(`terms takes a sequence of strings, not ${typeName(terms)}`);
    }
    terms = Array.from(terms);
    for (const term of terms) {
      if (typeof term !== "string") throw new TypeError(`a term must be a str, not ${typeName(term)}`);
      if (!term) throw new RangeError("a term must not be empty");
    }
    for (const name of FLAGS) this[name] = given[name] === undefined ? true : Boolean(given[name]);
    this.terms = Object.freeze(terms);
    this.caseInsensitive = Boolean(given.caseInsensitive);
    Object.defineProperty(this, "_termsRe", { value: termsPattern(terms, this.caseInsensitive) });
    Object.freeze(this);
  }

  /** True if ``other`` is a Protect with the same settings. */
  equals(other) {
    if (!(other instanceof Protect)) return false;
    return (
      FLAGS.every((name) => this[name] === other[name]) &&
      this.terms.length === other.terms.length &&
      this.terms.every((term, i) => term === other.terms[i]) &&
      this.caseInsensitive === other.caseInsensitive
    );
  }

  toString() {
    const parts = FLAGS.filter((name) => !this[name]).map((name) => `${name}: false`);
    if (this.terms.length) parts.push(`terms: ${JSON.stringify(this.terms)}`);
    if (this.caseInsensitive) parts.push("caseInsensitive: true");
    return parts.length ? `Protect({ ${parts.join(", ")} })` : "Protect()";
  }
}

/** The Protect for a ``protect`` argument: true, false or a Protect. */
export function settingsFor(protect) {
  if (protect === true) return DEFAULT;
  if (protect === false) return Protect.NONE;
  if (protect instanceof Protect) return protect;
  throw new RangeError(`protect must be true, false or a Protect, not ${repr(protect)}`);
}

// --- segments ------------------------------------------------------------------

/**
 * Split ``text`` into protected spans and the text between them: a list of
 * [piece, kind] pairs, kind null for text that is converted. Joined, the
 * pieces give ``text`` back. ``protect`` is true, false or a Protect.
 */
export function segments(text, protect = true) {
  requireString(text, "text", "segments");
  const settings = settingsFor(protect);
  if (!text) return [];
  return spans(text, settings).map(([start, stop, kind]) => [text.slice(start, stop), kind]);
}

/** [start, stop, kind] for each piece of ``text`` (UTF-16 offsets), covering all of it. */
export function spans(text, settings) {
  const finders = findersFor(settings);
  if (!finders.length) return [[0, text.length, null]];
  const pieces = [];
  new Scanner(text, finders).scan(0, text.length, pieces);
  const merged = [];
  for (const [start, stop, kind] of pieces) {
    if (start === stop) continue;
    const last = merged[merged.length - 1];
    if (last !== undefined && last[2] === kind) {
      last[1] = stop;
    } else {
      merged.push([start, stop, kind]);
    }
  }
  return merged;
}

const NOTHING = [-1, -1, null, null]; // a finder that has nothing more to find
const MAX_DEPTH = 32;

class Scanner {
  constructor(text, finders) {
    this.text = text;
    this.finders = finders;
    this.closingMap = null;
    this.argumentsCache = new Map();
    this.views = new Map();
  }

  /** The text as Python's re sees it with endpos ``end``. */
  view(end) {
    if (end === this.text.length) return this.text;
    let cut = this.views.get(end);
    if (cut === undefined) {
      cut = this.text.slice(0, end);
      this.views.set(end, cut);
    }
    return cut;
  }

  /** Append the pieces of text[start:end] to ``out``. */
  scan(start, end, out) {
    const found = new Array(this.finders.length).fill(null);
    let pos = start;
    while (pos < end) {
      let best = null;
      for (let i = 0; i < this.finders.length; i++) {
        let match = found[i];
        if (match === NOTHING) continue;
        if (match === null || match[0] < pos) {
          match = this.finders[i](this, pos, end) ?? NOTHING;
          found[i] = match;
          if (match === NOTHING) continue;
        }
        if (best === null || better(match, best)) best = match;
      }
      if (best === null) break;
      const [begin, stop, kind, inner] = best;
      if (begin > pos) out.push([pos, begin, null]);
      if (inner === null) {
        out.push([begin, stop, kind]);
      } else {
        for (const [a, b, pieceKind] of inner) {
          if (pieceKind === null) {
            this.scan(a, b, out);
          } else {
            out.push([a, b, pieceKind]);
          }
        }
      }
      pos = stop;
    }
    if (pos < end) out.push([pos, end, null]);
  }

  /** Index of the } that closes the { at ``i``, or undefined. */
  closing(i) {
    if (this.closingMap === null) {
      const closing = new Map();
      const stack = [];
      const text = this.text;
      for (let k = 0; k < text.length; k++) {
        const c = text[k];
        if (c === "{") {
          stack.push(k);
        } else if (c === "}" && stack.length) {
          closing.set(stack.pop(), k);
        }
      }
      this.closingMap = closing;
    }
    return this.closingMap.get(i);
  }

  /** The ICU argument whose { is at ``i``: [stop, pieces] or null. */
  argument(i, end, plural, depth) {
    const key = `${i},${end},${plural}`;
    if (!this.argumentsCache.has(key)) {
      if (depth > MAX_DEPTH) return null;
      this.argumentsCache.set(key, this.icuArgument(i, end, plural, depth));
    }
    return this.argumentsCache.get(key);
  }

  icuArgument(i, end, plural, depth) {
    const text = this.text;
    const close = this.closing(i);
    if (close === undefined || close >= end) return null;
    let m = matchAt(ICU_NAME_RE, text, i + 1, close);
    if (m === null) return null;
    let j = m.end;
    if (j === close) return [close + 1, null];
    if (text[j] !== ",") return null;
    m = matchAt(ICU_TYPE_RE, text, j + 1, close);
    if (m === null) return null;
    const argType = m.groups[1].toLowerCase();
    j = m.end;
    if (ICU_SIMPLE_TYPES.has(argType)) {
      if (j === close || text[j] === ",") return [close + 1, null];
      return null;
    }
    if (!ICU_PLURAL_TYPES.has(argType) && argType !== ICU_SELECT) return null;
    if (j === close || text[j] !== ",") return null;
    j += 1;
    if (ICU_PLURAL_TYPES.has(argType)) {
      plural = true;
      m = matchAt(ICU_OFFSET_RE, text, j, close);
      if (m !== null) j = m.end;
    }
    const pieces = [];
    let syntax = i;
    for (;;) {
      m = matchAt(ICU_SELECTOR_RE, text, j, close);
      if (m === null || m.end === close || text[m.end] !== "{") break;
      j = m.end;
      pieces.push([syntax, j + 1, PLACEHOLDER]);
      const message = this.message(j + 1, close, plural, depth);
      if (message === null) return null;
      const [messageClose, messagePieces] = message;
      pieces.push(...messagePieces);
      syntax = messageClose;
      j = messageClose + 1;
    }
    const space = matchAt(SPACE_RE, text, j, close);
    if (!pieces.length || space === null || space.end !== close) return null;
    pieces.push([syntax, close + 1, PLACEHOLDER]);
    return [close + 1, pieces];
  }

  /** The message text from ``i`` to its }: [close, pieces] or null. */
  message(i, end, plural, depth) {
    const text = this.text;
    const pieces = [];
    let start = i;
    let k = i;
    for (;;) {
      MESSAGE_SYNTAX_RE.lastIndex = k;
      const m = MESSAGE_SYNTAX_RE.exec(text);
      if (m === null || m.index >= end) return null;
      k = m.index;
      if (text[k] === "}") {
        pieces.push([start, k, null]);
        return [k, pieces];
      }
      if (text[k] === "#") {
        if (plural) {
          pieces.push([start, k, null]);
          pieces.push([k, k + 1, PLACEHOLDER]);
          start = k + 1;
        }
        k += 1;
        continue;
      }
      const nested = this.argument(k, end, plural, depth + 1);
      if (nested === null) return null;
      const [stop, nestedPieces] = nested;
      pieces.push([start, k, null]);
      pieces.push(...(nestedPieces !== null ? nestedPieces : [[k, stop, PLACEHOLDER]]));
      start = k = stop;
    }
  }
}

/** Whether span ``a`` wins over span ``b``: first, then longest, then by kind. */
function better(a, b) {
  if (a[0] !== b[0]) return a[0] < b[0];
  if (a[1] !== b[1]) return a[1] > b[1];
  return RANK.get(a[2]) < RANK.get(b[2]);
}

/** A sticky match of ``regex`` at ``pos``: { end, groups } or null. */
function matchAt(regex, text, pos, endpos) {
  regex.lastIndex = pos;
  const m = regex.exec(text);
  if (m === null) return null;
  const end = m.index + m[0].length;
  return end > endpos ? null : { end, groups: m };
}

/** The first match of global ``regex`` in text[pos:end], Python's search(text, pos, end). */
function search(regex, scanner, pos, end) {
  regex.lastIndex = pos;
  return regex.exec(scanner.view(end));
}

// --- the finders -----------------------------------------------------------------
//
// Each takes the scanner, a start and an end, and returns the first span it
// finds in text[start:end] as [start, stop, kind, inner], or null. inner is null
// unless the span has pieces of its own (an ICU plural or select; a term and
// the suffix after it, 0.5.0).

// A letter or digit, not counting the three apostrophe marks that Unicode
// calls letters (U+02B9, U+02BB, U+02BC): Python's [^\W_ʹʻʼ]. As a guard on
// either side of a word: not after / not before such a character.
const LETTER_MARKS = "\\u02B9\\u02BB\\u02BC";
const L = `(?:(?![${LETTER_MARKS}])[\\p{L}\\p{N}])`;
const NOT_AFTER_L = `(?:(?<![\\p{L}\\p{N}])|(?<=[${LETTER_MARKS}]))`;
const NOT_BEFORE_L = `(?:(?![\\p{L}\\p{N}])|(?=[${LETTER_MARKS}]))`;
const MARK = "[" + escapeRegExp(APOSTROPHE_VARIANTS.join("")) + "]";
// (?:L|MARK): every mark is a letter or one of the three.
const L_OR_MARK = "[\\p{L}\\p{N}" + escapeRegExp(APOSTROPHE_VARIANTS.join("")) + "]";

// Left out at the end of a URL, a DOI or a path.
const TRAILING = new Set(".,;:!?)»\"'");

/** ``stop`` moved back past trailing punctuation, but not before ``start``. */
export function trim(text, start, stop) {
  // The brackets are counted once, at the first trailing ")"; after that only
  // a ")" that is cut changes the count ("(" is never cut). Counting at every
  // step took time quadratic in a run of ")".
  let opened = 0;
  let closed = null;
  while (stop > start && TRAILING.has(text[stop - 1])) {
    if (text[stop - 1] === ")") {
      if (closed === null) {
        opened = pyCount(text, "(", start, stop);
        closed = pyCount(text, ")", start, stop);
      }
      if (opened >= closed) break;
      closed -= 1;
    }
    stop -= 1;
  }
  return stop;
}

/**
 * A finder for a pattern with a group ``tail`` that ends it; each match is
 * trimmed. ``searchFor`` finds the next match, search() unless given.
 */
function trimmed(regex, kind, searchFor = search) {
  return (scanner, pos, end) => {
    for (;;) {
      const m = searchFor(regex, scanner, pos, end);
      if (m === null) return null;
      const matchEnd = m.index + m[0].length;
      const tailStart = matchEnd - m.groups.tail.length;
      const stop = trim(scanner.text, tailStart, matchEnd);
      if (stop > tailStart) return [m.index, stop, kind, null];
      // Every pattern here starts with an ASCII character, so +1 is the next
      // code point, as in Python.
      pos = m.index + 1;
    }
  };
}

/** A finder whose first match is the span. */
function plain(regex, kind) {
  return (scanner, pos, end) => {
    const m = search(regex, scanner, pos, end);
    return m === null ? null : [m.index, m.index + m[0].length, kind, null];
  };
}

/** ``finder``, skipped when ``literal``, which every match contains, is absent. */
function needs(literal, finder) {
  return (scanner, pos, end) => (pyFind(scanner.text, literal, pos, end) === -1 ? null : finder(scanner, pos, end));
}

const DOMAIN_LABEL = "[A-Za-z0-9](?:[A-Za-z0-9\\-]{0,61}[A-Za-z0-9])?";
// The same under re.IGNORECASE (the bare domain): İ ı ſ K are letters too.
const DOMAIN_LABEL_CI =
  `[${ASCII_ALNUM_CI_BODY}](?:[${ASCII_ALNUM_CI_BODY}\\-]{0,61}[${ASCII_ALNUM_CI_BODY}])?`;

const SCHEME_URL_RE = new RegExp(
  `(?<![${W_BODY}])(?:(?:${ci("http")}${ci("s")}?|${ci("ftp")}):\\/\\/|${ci("www")}\\.)(?<tail>${NOT_S}+)`,
  "gu",
);

const TLDS = ["uz", "com", "org", "net", "ru", "info", "edu", "gov", "io", "int"];
export const BARE_DOMAIN_RE = new RegExp(
  `(?<![${W_BODY}@])(?<tail>${DOMAIN_LABEL_CI}(?:\\.${DOMAIN_LABEL_CI})*\\.(?:${TLDS.map(ci).join("|")})` +
    `(?![${W_BODY}\\-])(?:\\/${NOT_S}*)?)`,
  "gu",
);

// For searchBareDomain: the same pattern anchored, the end of a bare domain (a
// dot and an ending), the characters a bare domain is made of up to there,
// where one may start, and the labels from there, the last one captured.
const BARE_DOMAIN_AT_RE = new RegExp(BARE_DOMAIN_RE.source, "uy");
const DOMAIN_ENDING_RE = new RegExp(`\\.(?:${TLDS.map(ci).join("|")})(?![${W_BODY}\\-])`, "gu");
const DOMAIN_CHAR_RE = new RegExp(`[${ASCII_ALNUM_CI_BODY}.\\-]`, "uy");
const LABEL_START_RE = new RegExp(`(?<![${W_BODY}@])[${ASCII_ALNUM_CI_BODY}]`, "gu");
const LABELS_RE = new RegExp(`${DOMAIN_LABEL_CI}(?:\\.(?<last>${DOMAIN_LABEL_CI}))*`, "uy");

/**
 * search(BARE_DOMAIN_RE, ...) in linear time: protect.py's _BareDomain.search,
 * which says why it finds the same match. ``regex`` is BARE_DOMAIN_RE.
 */
export function searchBareDomain(regex, scanner, pos, end) {
  const text = scanner.text;
  const view = scanner.view(end);
  for (;;) {
    DOMAIN_ENDING_RE.lastIndex = pos;
    const ending = DOMAIN_ENDING_RE.exec(view);
    if (ending === null) return null;
    const dot = ending.index;
    let first = dot;
    for (;;) {
      if (first <= pos) break;
      DOMAIN_CHAR_RE.lastIndex = first - 1;
      if (!DOMAIN_CHAR_RE.test(text)) break;
      first -= 1;
    }
    pos = first;
    for (;;) {
      LABEL_START_RE.lastIndex = pos;
      const label = LABEL_START_RE.exec(view);
      if (label === null) return null;
      const start = label.index;
      if (start > dot) {
        pos = start;
        break;
      }
      BARE_DOMAIN_AT_RE.lastIndex = start;
      const m = BARE_DOMAIN_AT_RE.exec(view);
      if (m !== null) return m;
      LABELS_RE.lastIndex = start;
      const labels = LABELS_RE.exec(view);
      const last = labels.groups.last === undefined ? -1 : labels.index + labels[0].length - labels.groups.last.length;
      // Every label character is in the BMP: +1 is the next code point.
      pos = last > start ? last : start + 1;
    }
  }
}

const EMAIL_RE = new RegExp(
  `(?:${ci("mailto")}:)?(?<![A-Za-z0-9._%+\\-])[A-Za-z0-9._%+\\-]+@` +
    `${DOMAIN_LABEL}(?:\\.${DOMAIN_LABEL})*\\.[A-Za-z]{2,63}(?![${W_BODY}\\-])`,
  "gu",
);

const DOI_RE = new RegExp(`(?:${ci("doi")}:)?(?<![${W_BODY}.])10\\.[0-9]{4,9}\\/(?<tail>${NOT_S}+)`, "gu");

const TAG_RE = new RegExp(
  "<[A-Za-z\\/!](?:[^<>\"']|\"[^\"<]*\"|'[^'<]*')*>" + // quoted values may hold >
    "|<[A-Za-z\\/!][^<>]*>" + // an unmatched quote: up to the first >
    "|&(?:[A-Za-z][A-Za-z0-9]{1,31}|#[0-9]{1,7}|#[xX][0-9A-Fa-f]{1,6});",
  "gu",
);

// The width starts with 1-9: a 0 before it is a flag (protect.py's _PRINTF
// says why).
export const PRINTF_RE = new RegExp(
  `(?<![${W_BODY}%])%(?:[0-9]+\\$)?(?:\\([^()${SPACE_BODY}]+\\))?[\\-+#0]*(?:[1-9][0-9]*|\\*)?(?:\\.(?:[0-9]+|\\*))?` +
    "(?:hh|h|ll|l|L|q|j|z|t)?[diouxXeEfFgGcrsaAp]",
  "gu",
);

// The last start is a network path, \\SERVER\, with a name between (0.12.0).
const PATH_RE = new RegExp(
  `(?<![^${SPACE_BODY}(\\[{"'«“‘„])(?:\\.{1,2}\\/|~\\/|\\/|[A-Za-z]:\\\\|\\\\\\\\[${W_BODY}.?$\\-]+\\\\)(?<tail>${NOT_S}+)`,
  "gu",
);

const EXTENSIONS = [
  "docx", "doc", "pdf", "txt", "xlsx", "xls", "pptx", "csv", "json", "xml", "html", "md", "py", "js",
  "zip", "png", "jpg", "jpeg", "odt",
];
const FILE_NAME_RE = new RegExp(
  `(?<![${W_BODY}.\\-])[${W_BODY}.\\-]+\\.(?:${EXTENSIONS.map(ci).join("|")})(?![${W_BODY}])`,
  "gu",
);

// A run of letters and digits, joined by apostrophes, with a final apostrophe
// after o or g -- the shape of a word in rules.js.
const CHUNK_RE = new RegExp(NOT_AFTER_L + `${L}+(?:${MARK}${L}+)*(?:(?<=[oOgG])${MARK})?` + NOT_BEFORE_L, "gu");
// What every token has: a digit, or a lowercase letter before a capital. And
// the characters of a word, through which findToken looks for one.
const TOKEN_SIGN_RE = /[0-9]|[a-z][A-Z]/gu;
const WORD_CHAR_RE = new RegExp(L_OR_MARK, "uy");
const ASCII_CHUNK_RE = new RegExp("^[A-Za-z0-9" + escapeRegExp(APOSTROPHE_VARIANTS.join("")) + "]+$", "u");
const UZBEK_RE = new RegExp("[oOgG]" + MARK, "u");
const DIGIT_RE = /[0-9]/u;
const LETTER_RE = /[A-Za-z]/u;
const LOWER_THEN_UPPER_RE = /[a-z][A-Z]/u;
const H_OF_SH_CH_RE = /(?<=[SC])h/gu;
const NUMBER_WITH_SUFFIX_RE = /^[0-9]+[a-z]+$/u;
// ToshDU, SamDU, ToshPTI; a longer name before DU (0.19.0): TermizDU, QarshiDU.
const UZBEK_ABBREVIATION_RE = /^(?:[A-Z][a-z]{1,4}[A-Z]{2,}[a-z]*|[A-Z][a-z]{5,}DU[a-z]*)$/u;
// Those of the list with a small letter in them, QYoSV and SNiP (0.16.0).
const LISTED_ABBREVIATION_RE = new RegExp(
  `^(?:${UZBEK_ABBREVIATIONS.map(([latin]) => latin).filter((latin) => /[a-z]/u.test(latin)).join("|")})(?:${MARK}*[a-z]+)?$`,
  "u",
);
// A unit of measurement, with the number joined to it and a suffix (0.19.0).
const UNIT_NAMES = UNITS.map(([latin]) => latin).sort((a, b) => b.length - a.length);
const UNIT_CHUNK_RE = new RegExp(`^[0-9]*(?:${UNIT_NAMES.join("|")})(?:${MARK}*([a-z]+))?$`, "u");
// A name whose suffix an apostrophe joins, iPhone'ga (0.19.0).
const MARKED_NAME_RE = new RegExp(`^(${MIXED_CASE_NAMES.join("|")})${MARK}+([a-z]+)$`, "u");

const MESSAGE_SYNTAX_RE = /[{}#]/gu;
const SPACE_RE = new RegExp(`${S}*`, "uy");
const ICU_NAME_RE = new RegExp(`${S}*[${W_BODY}]+${S}*`, "uy");
const ICU_TYPE_RE = new RegExp(`${S}*([A-Za-z]+)${S}*`, "uy");
const ICU_OFFSET_RE = new RegExp(`${S}*offset${S}*:${S}*-?[0-9]+`, "uy");
const ICU_SELECTOR_RE = new RegExp(`${S}*(?:=-?[0-9]+(?:\\.[0-9]+)?|[${W_BODY}]+)${S}*`, "uy");
const ICU_SIMPLE_TYPES = new Set(["number", "date", "time", "spellout", "ordinal", "duration"]);
const ICU_PLURAL_TYPES = new Set(["plural", "selectordinal"]);
const ICU_SELECT = "select";

function findIcu(scanner, pos, end) {
  const text = scanner.text;
  let i = pyFind(text, "{", pos, end);
  while (i !== -1) {
    const argument = scanner.argument(i, end, false, 0);
    if (argument !== null) {
      const [stop, pieces] = argument;
      return [i, stop, PLACEHOLDER, pieces];
    }
    i = pyFind(text, "{", i + 1, end);
  }
  return null;
}

function findDoubleBraces(scanner, pos, end) {
  const text = scanner.text;
  const i = pyFind(text, "{{", pos, end);
  if (i === -1) return null;
  const close = pyFind(text, "}}", i + 2, end);
  if (close === -1) return null;
  return [i, close + 2, PLACEHOLDER, null];
}

function findComment(scanner, pos, end) {
  const text = scanner.text;
  const i = pyFind(text, "<!--", pos, end);
  if (i === -1) return null;
  const close = pyFind(text, "-->", i + 4, end);
  if (close === -1) return null;
  return [i, close + 3, MARKUP, null];
}

// --- a suffix after a token or a term (0.5.0) ---------------------------------------

const ASCII_LOWER = /^[a-z]$/u;
const ASCII_UPPER = /^[A-Z]$/u;
const ASCII_DIGIT = /^[0-9]$/u;
const L_AT = new RegExp(L, "uy");
const ONE_WORD_NAMES = TECHNICAL_NAMES.filter((name) => /^[A-Za-z]+$/u.test(name));
const NAME_RE = new RegExp(`^(?:${[...ONE_WORD_NAMES, ...MIXED_CASE_NAMES].join("|")})`, "u");

/** Whether text.slice(at) begins with a letter or a digit (protect.py's _L). */
function letterAt(text, at) {
  L_AT.lastIndex = at;
  return L_AT.test(text);
}

/**
 * Whether text[headEnd:end], after a term that ends at headEnd, is a suffix:
 * lowercase a-z that STEM_SUFFIXES matches whole, of two letters or more, or
 * of one after a digit or after a capital A-Z that does not follow a
 * lowercase a-z (NIHSSi; not WiFi). As protect.py's _suffix_after.
 */
function suffixAfter(text, headEnd, end) {
  if (end - headEnd < 1 || !stemSuffixes(text.slice(headEnd, end), 0)) return false;
  if (end - headEnd >= 2) return true;
  const last = headEnd > 0 ? text[headEnd - 1] : "";
  if (ASCII_DIGIT.test(last)) return true;
  const before = headEnd > 1 ? text[headEnd - 2] : "";
  return ASCII_UPPER.test(last) && !ASCII_LOWER.test(before);
}

/**
 * How much of ``chunk``, a token, is protected: all of it, or what is left
 * before the lowercase letters at its end, when they are a suffix
 * (STEM_SUFFIXES, whole) and what is left ends in a digit or in a capital
 * after a capital or a digit, and is still a token: SpO2 + dagi, ChatGPT + da,
 * 3D + da; eLearning and eGovda are whole. A name of TECHNICAL_NAMES (0.12.0)
 * or MIXED_CASE_NAMES (0.19.0) is protected without its suffix too: GitHub +
 * da, iPhone + ni. As protect.py's _token_head.
 */
export function tokenHead(chunk) {
  const n = chunk.length;
  const name = NAME_RE.exec(chunk);
  if (name !== null && suffixOfName(name[0], chunk.slice(name[0].length))) return name[0].length;
  let cut = n;
  while (cut > 0 && ASCII_LOWER.test(chunk[cut - 1])) cut -= 1;
  if (cut === 0 || cut === n) return n;
  const last = chunk[cut - 1];
  if (!ASCII_DIGIT.test(last)) {
    const before = cut > 1 ? chunk[cut - 2] : "";
    if (!ASCII_UPPER.test(last) || !(ASCII_UPPER.test(before) || ASCII_DIGIT.test(before))) return n;
  }
  if (!stemSuffixes(chunk.slice(cut), 0) || !isToken(chunk.slice(0, cut))) return n;
  return cut;
}

/**
 * Where the word of a term that ends at ``at`` stops, or null if the term is
 * not one there: at ``at`` when no letter or digit follows it; at the end of
 * the word when only a suffix (suffixAfter) does. As protect.py's _term_reach.
 */
function termReach(text, end, at) {
  if (at >= end || !letterAt(text, at)) return at;
  let j = at;
  while (j < end && ASCII_LOWER.test(text[j])) j += 1;
  if (j < end && letterAt(text, j)) return null;
  return suffixAfter(text, at, j) ? j : null;
}

export function isToken(chunk) {
  if (!ASCII_CHUNK_RE.test(chunk) || UZBEK_RE.test(chunk)) return false;
  if (NUMBER_WITH_SUFFIX_RE.test(chunk)) return false; // 10ta, 2026yil, 100mg
  if (DIGIT_RE.test(chunk) && LETTER_RE.test(chunk)) return true;
  if (LISTED_ABBREVIATION_RE.test(chunk)) return false;
  // Sh and Ch after a capital are one capital letter: MChJ, AQSh.
  chunk = chunk.replace(H_OF_SH_CH_RE, "H");
  if (UZBEK_ABBREVIATION_RE.test(chunk)) return false; // ToshDU, SamDU, ToshPTI, ToshDUga
  return LOWER_THEN_UPPER_RE.test(chunk);
}

/**
 * Whether the rules convert ``chunk``, which is a token by its letters
 * (0.19.0): a unit of UNITS, with the number joined to it or not (50Hz, kVt),
 * alone or before a suffix; or a name of MIXED_CASE_NAMES, an apostrophe and a
 * suffix (iPhone'ga). As protect.py's _is_converted.
 */
function isConverted(chunk) {
  const unit = UNIT_CHUNK_RE.exec(chunk);
  if (unit !== null) return unit[1] === undefined || stemSuffixes(unit[1], 0);
  const name = MARKED_NAME_RE.exec(chunk);
  return name !== null && suffixOfName(name[1], name[2]);
}

/**
 * The first token in text[pos:end]. A chunk is tried only if its word has a
 * sign of a token at or after the chunk's start: protect.py's _find_token
 * says how, and why it finds the same token.
 */
export function findToken(scanner, pos, end) {
  const text = scanner.text;
  for (;;) {
    const sign = search(TOKEN_SIGN_RE, scanner, pos, end);
    if (sign === null) return null;
    const at = sign.index;
    let first = at;
    for (;;) {
      if (first <= pos) break;
      // One code point back: a surrogate pair is one character.
      let i = first - 1;
      if (i > pos && isLowSurrogate(text.charCodeAt(i)) && isHighSurrogate(text.charCodeAt(i - 1))) i -= 1;
      WORD_CHAR_RE.lastIndex = i;
      if (!WORD_CHAR_RE.test(text)) break;
      first = i;
    }
    pos = first;
    for (;;) {
      const m = search(CHUNK_RE, scanner, pos, end);
      if (m === null) return null;
      if (m.index > at) {
        pos = m.index;
        break;
      }
      // A suffix after the token is not protected (0.5.0): SpO2da.
      if (isToken(m[0]) && !isConverted(m[0])) return [m.index, m.index + tokenHead(m[0]), TOKEN, null];
      pos = m.index + m[0].length;
    }
  }
}

// A code (0.18.0): parts of capitals or of digits, joined by hyphens. See
// protect.py, _find_code and _is_code.
const SH_CH_RE = /[SC]H/gu;
const CODE_CHAR = new RegExp(`[A-Z0-9${HYPHENS}]`, "u");
const CODE_RE = new RegExp(
  `(?<![${W_BODY}])(?<![${W_BODY}${escapeRegExp(APOSTROPHE_VARIANTS.join(""))}][${HYPHENS}])` +
    `(?:[A-Z]+|[0-9]+)(?:[${HYPHENS}](?:[A-Z]+|[0-9]+))+`,
  "uy",
);
const HYPHEN_AT = new RegExp(`[${HYPHENS}]`, "u");
const CODE_LETTERS = 4; // the most letters a part has: more are a word, TOSHKENT-2026
const CYRILLIC_RUN_RE = /[\u0400-\u04ff]+/uy;
const LOWER_AT = /\p{Lowercase}/uy;
const WORD_AT = new RegExp(`[${W_BODY}]`, "uy");

/** The first code in text[pos:end]: ID-CH-0045. Looked for from each SH and CH, which most texts have not. */
export function findCode(scanner, pos, end) {
  const text = scanner.text;
  let at = pos;
  for (;;) {
    const sign = search(SH_CH_RE, scanner, at, end);
    if (sign === null) return null;
    let first = sign.index;
    while (first > at && CODE_CHAR.test(text[first - 1])) first -= 1;
    at = sign.index + 2;
    while (at < end && CODE_CHAR.test(text[at])) at += 1;
    while (first < at && HYPHEN_AT.test(text[first])) first += 1; // a dash of a list: -ID-CH-0045
    const m = matchAt(CODE_RE, text, first, at);
    if (m !== null && isCode(text, first, m.end, end)) return [first, m.end, TOKEN, null];
  }
}

function isCode(text, start, stop, end) {
  const parts = text.slice(start, stop).split(HYPHEN_AT);
  const letters = parts.filter((part) => !ASCII_DIGIT.test(part[0]));
  if (parts.length < 3 || letters.length < 2 || letters.length === parts.length) return false;
  if (letters.some((part) => part.length > CODE_LETTERS)) return false;
  if (stop >= end) return true;
  const after = text[stop];
  if (HYPHEN_AT.test(after)) {
    WORD_AT.lastIndex = LOWER_AT.lastIndex = stop + 1;
    return stop + 1 >= end || !WORD_AT.test(text) || LOWER_AT.test(text);
  }
  if (APOSTROPHE_VARIANTS.includes(after)) return !"OG".includes(text[stop - 1]); // Oʻ and Gʻ are letters of Uzbek
  if (after === "_") return false;
  if (!letterAt(text, stop)) return true;
  const run = matchAt(CYRILLIC_RUN_RE, text, stop, end);
  if (run !== null) return isLowerText(run.groups[0]) && (run.end >= end || !letterAt(text, run.end)); // SCH-15-Xга
  let j = stop;
  while (j < end && ASCII_LOWER.test(text[j])) j += 1;
  return (j >= end || !letterAt(text, j)) && suffixAfter(text, stop, j);
}

const isHighSurrogate = (c) => c >= 0xd800 && c <= 0xdbff;
const isLowSurrogate = (c) => c >= 0xdc00 && c <= 0xdfff;

// The letters that Python's re.IGNORECASE reads as one, where the u and i
// flags of a RegExp (simple case folding) do not: i, I, İ (U+0130), whose
// lowercase is i, and ı (U+0131), which Python adds to i.
const DOTTED_I = new Set(["i", "I", "\u{130}", "\u{131}"]);

/**
 * A term as a pattern that matches it as Python's re.IGNORECASE does, with
 * the i and u flags: the ASCII letters as ci() spells them (k also matches
 * U+212A KELVIN SIGN, s U+017F LONG S), the four letters of DOTTED_I as one,
 * the other characters by the flags' case folding.
 */
function ignoreCase(term) {
  let out = "";
  for (const ch of term) out += DOTTED_I.has(ch) ? "[iI\\u0130\\u0131]" : ci(ch);
  return out;
}

// Where a term may start (protect.py's _TERM_START): not after a letter or
// digit, and not after a letter or digit and a mark (0.5.1). Before, only the
// first: a mark is not a letter, so in boʻsh, qoʻshing and taʼsh the term sh
// was found after the mark. L, not [\p{L}\p{N}]: ʻ before the mark is a mark,
// not a letter.
const TERM_START = `${NOT_AFTER_L}(?<!${L}${MARK})`;

/**
 * The finder of the terms of a Protect (protect.py's _Terms): the longest
 * term that starts where neither a letter or digit nor a letter or digit and
 * a mark is just before it (the mark since 0.5.1), then, where what follows
 * it is neither the end of the word nor a suffix, the shorter terms that also
 * match there, the longest first.
 */
function termsPattern(terms, caseInsensitive = false) {
  if (!terms.length) return null;
  // Longest first, by code points, then by code point order: Python's
  // sorted(set(terms), key=lambda term: (-len(term), term)).
  const longestFirst = [...new Set(terms)].sort(
    (a, b) => cpLength(b) - cpLength(a) || compareCodePoints(a, b),
  );
  const source = caseInsensitive ? ignoreCase : escapeRegExp;
  const flags = caseInsensitive ? "i" : "";
  const alternatives = longestFirst.map(source).join("|");
  const regex = new RegExp(`${TERM_START}(?:${alternatives})`, `gu${flags}`);
  const singles = longestFirst.map((term) => new RegExp(source(term), `uy${flags}`));
  // In any case, the terms as they are given: only these take a suffix
  // (0.5.1). null when the terms match in their own case.
  const exact = caseInsensitive ? new Set(terms) : null;
  // termReach of the term text[start:stop]; a suffix only after a term in its
  // own case (0.5.1): par with the term PAR, but not parda (protect.py's
  // _Terms._reach).
  const reachOf = (text, end, start, stop) => {
    const reach = termReach(text, end, stop);
    if (reach !== null && reach !== stop && exact !== null && !exact.has(text.slice(start, stop))) return null;
    return reach;
  };
  return (scanner, pos, end) => {
    const text = scanner.text;
    for (;;) {
      const m = search(regex, scanner, pos, end);
      if (m === null) return null;
      const matchEnd = m.index + m[0].length;
      let stop = matchEnd;
      let reach = reachOf(text, end, m.index, stop);
      if (reach === null) {
        const view = scanner.view(end);
        for (const single of singles) {
          single.lastIndex = m.index;
          const shorter = single.exec(view);
          if (shorter !== null && m.index + shorter[0].length < matchEnd) {
            stop = m.index + shorter[0].length;
            reach = reachOf(text, end, m.index, stop);
            if (reach !== null) break;
          }
        }
      }
      if (reach === stop) return [m.index, stop, TERM, null];
      // A term and its suffix: one span as long as the word, so it wins over a
      // token that is the whole word (mmHgga with the term mmHg); the suffix is
      // a piece that is not protected (protect.py's _Terms).
      if (reach !== null) return [m.index, reach, TERM, [[m.index, stop, TERM], [stop, reach, null]]];
      // One code point on, as Python's m.start() + 1.
      pos = m.index + (isHighSurrogate(text.charCodeAt(m.index)) && isLowSurrogate(text.charCodeAt(m.index + 1)) ? 2 : 1);
    }
  };
}

const URL_FINDERS = [trimmed(SCHEME_URL_RE, URL), trimmed(BARE_DOMAIN_RE, URL, searchBareDomain)];
const EMAIL_FINDERS = [needs("@", plain(EMAIL_RE, EMAIL))];
const DOI_FINDERS = [needs("10.", trimmed(DOI_RE, DOI))];
const MARKUP_FINDERS = [plain(TAG_RE, MARKUP), findComment];
const PLACEHOLDER_FINDERS = [findIcu, findDoubleBraces, needs("%", plain(PRINTF_RE, PLACEHOLDER))];
const PATH_FINDERS = [trimmed(PATH_RE, PATH), plain(FILE_NAME_RE, PATH)];
const TOKEN_FINDERS = [findToken, findCode];

function findersFor(settings) {
  const finders = [];
  if (settings.urls) finders.push(...URL_FINDERS);
  if (settings.emails) finders.push(...EMAIL_FINDERS);
  if (settings.dois) finders.push(...DOI_FINDERS);
  if (settings.markup) finders.push(...MARKUP_FINDERS);
  if (settings.placeholders) finders.push(...PLACEHOLDER_FINDERS);
  if (settings.paths) finders.push(...PATH_FINDERS);
  if (settings._termsRe !== null) finders.push(settings._termsRe);
  if (settings.tokens) finders.push(...TOKEN_FINDERS);
  return finders;
}

Object.defineProperty(Protect, "NONE", {
  value: new Protect({
    urls: false,
    emails: false,
    dois: false,
    placeholders: false,
    markup: false,
    paths: false,
    tokens: false,
  }),
  enumerable: true,
});

const DEFAULT = new Protect();
