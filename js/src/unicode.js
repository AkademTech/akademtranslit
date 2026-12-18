// Python's view of characters, for a port that must match it byte for byte.
//
// The Python library runs on CPython's `str` and `re`. JavaScript differs in
// ways that change output, so every module of the port takes its character
// classes and string helpers from here instead of using the JavaScript ones
// directly. Each equivalence below was measured over every code point with
// Python 3.12 (unicodedata 15.0.0); test/fixtures/unicode-15.0.json holds the
// measurement and test/traps.test.js checks this file against it.
//
// Trap: Python `re` and JavaScript RegExp do not mean the same thing by
// \w, \d, \s and \b. In Python, for str patterns:
//   \w         == [\p{L}\p{N}_]        (str.isalnum() or "_")
//   \d         == \p{Nd}               (str.isdecimal())
//   \s         == the 29 code points of str.isspace() (SPACE below)
//   [^\W\d_]   == [\p{L}\p{Nl}\p{No}]  (a letter, or a number that is not a digit)
// JavaScript's \w and \d are ASCII only even with the u flag, and its \s adds
// U+FEFF and leaves out U+0085 and U+001C-U+001F. None of them is used in src/.
//
// Trap: re.IGNORECASE. Python matches the ASCII letters i, k and s
// case-insensitively also against U+0130, U+0131 (i), U+212A KELVIN SIGN (k)
// and U+017F LONG S (s). JavaScript's i flag (with u) takes U+212A and U+017F
// but not U+0130 or U+0131. So the port never uses the i flag: ci() spells
// each letter out as Python matches it.
//
// Trap: indices. A Python str is indexed by code point; a JavaScript string by
// UTF-16 code unit, so a character outside the BMP (U+10000 and up) counts 1
// in Python and 2 here. The port computes in UTF-16 internally and converts
// the indices it returns with codePointIndexer(); the per-word rules iterate
// code points wherever Python looks at a neighbouring character.
//
// Trap: case. str.lower()/str.upper() and toLowerCase()/toUpperCase() apply
// the same full mappings (ß -> SS, İ -> i + U+0307, final sigma); the
// locale-sensitive toLocale* functions are never used. Python's str.isupper()
// on one character is the Unicode property Uppercase (Lu and Other_Uppercase:
// Ⅰ, Ⓐ), not the category Lu. Titlecase letters (ǅ) have case and are not
// upper.
//
// Unicode versions differ (Python 3.12: 15.0; Node 24: 17.0). The two can only
// disagree on code points that Unicode 15.0 leaves unassigned; nothing here
// pins either version.

// --- character classes, as RegExp source (always used with the u flag) ---------

/** The body of a class matching Python's whitespace (str.isspace(), re \s). */
export const SPACE_BODY =
  "\\t\\n\\v\\f\\r\\x1C-\\x20\\x85\\xA0\\u1680\\u2000-\\u200A\\u2028\\u2029\\u202F\\u205F\\u3000";
/** Python \s and \S. */
export const S = `[${SPACE_BODY}]`;
export const NOT_S = `[^${SPACE_BODY}]`;
/** The body of a class matching Python \w. */
export const W_BODY = "\\p{L}\\p{N}_";
/** Python [^\W\d_]: a letter, or a number that is not a decimal digit. */
export const LETTER = "[\\p{L}\\p{Nl}\\p{No}]";

const SPACE_RE = new RegExp(`^${S}$`, "u");
const ALPHA_RE = /^\p{L}$/u;
const UPPER_RE = /^\p{Uppercase}$/u;
const MARK_RE = /^\p{M}$/u;

/** str.isspace() for one character. */
export function isSpace(ch) {
  return SPACE_RE.test(ch);
}

/** str.isalpha() for one character: the categories Lu, Ll, Lt, Lm, Lo. */
export function isAlpha(ch) {
  return ALPHA_RE.test(ch);
}

/** str.isupper() for one character: the Unicode property Uppercase. */
export function isUpper(ch) {
  return UPPER_RE.test(ch);
}

const LOWER_RE = /^\p{Lowercase}$/u;
const TITLE_RE = /^\p{Lt}$/u;

/**
 * str.islower() for a string: no character Uppercase or titlecase (Lt), and
 * at least one Lowercase (0.8.0).
 */
export function isLowerText(text) {
  let cased = false;
  for (const ch of text) {
    if (UPPER_RE.test(ch) || TITLE_RE.test(ch)) return false;
    if (LOWER_RE.test(ch)) cased = true;
  }
  return cased;
}

/**
 * str.isupper() for a string: no character Lowercase or titlecase (Lt), and
 * at least one Uppercase (0.8.0).
 */
export function isUpperText(text) {
  let cased = false;
  for (const ch of text) {
    if (LOWER_RE.test(ch) || TITLE_RE.test(ch)) return false;
    if (UPPER_RE.test(ch)) cased = true;
  }
  return cased;
}

/** unicodedata.category(ch).startswith("M") for one character. */
export function isMark(ch) {
  return MARK_RE.test(ch);
}

/** ch.lower() != ch.upper(): whether a character has case. */
export function hasCase(ch) {
  return ch.toLowerCase() !== ch.toUpperCase();
}

const SPACE_UNITS = new Set(
  [0x09, 0x0a, 0x0b, 0x0c, 0x0d, 0x1c, 0x1d, 0x1e, 0x1f, 0x20, 0x85, 0xa0, 0x1680,
    0x2000, 0x2001, 0x2002, 0x2003, 0x2004, 0x2005, 0x2006, 0x2007, 0x2008, 0x2009, 0x200a,
    0x2028, 0x2029, 0x202f, 0x205f, 0x3000],
);

/** str.strip() with no argument: Python whitespace at both ends removed. */
export function strip(text) {
  let start = 0;
  let end = text.length;
  while (start < end && SPACE_UNITS.has(text.charCodeAt(start))) start++;
  while (end > start && SPACE_UNITS.has(text.charCodeAt(end - 1))) end--;
  return start === 0 && end === text.length ? text : text.slice(start, end);
}

// --- code points ------------------------------------------------------------------

/** The number of code points in ``text``: Python's len(). */
export function cpLength(text) {
  let n = text.length;
  for (let i = 0; i < text.length - 1; i++) {
    const c = text.charCodeAt(i);
    if (c >= 0xd800 && c <= 0xdbff) {
      const d = text.charCodeAt(i + 1);
      if (d >= 0xdc00 && d <= 0xdfff) {
        n--;
        i++;
      }
    }
  }
  return n;
}

const SURROGATE_RE = /[\uD800-\uDFFF]/;

/**
 * A function from a UTF-16 offset in ``text`` to the code point offset Python
 * would give: the identity when ``text`` has no surrogates, and otherwise a
 * table built in one pass. Offsets inside a surrogate pair are never asked for.
 */
export function codePointIndexer(text) {
  if (!SURROGATE_RE.test(text)) return (i) => i;
  const table = new Uint32Array(text.length + 1);
  let cp = 0;
  for (let i = 0; i < text.length; i++) {
    table[i] = cp;
    const c = text.charCodeAt(i);
    if (c >= 0xd800 && c <= 0xdbff && i + 1 < text.length) {
      const d = text.charCodeAt(i + 1);
      if (d >= 0xdc00 && d <= 0xdfff) {
        i++;
        table[i] = cp;
      }
    }
    cp++;
  }
  table[text.length] = cp;
  return (i) => table[i];
}

/** Python's comparison of two str: by code point, not by UTF-16 unit. */
export function compareCodePoints(a, b) {
  const x = Array.from(a);
  const y = Array.from(b);
  const n = Math.min(x.length, y.length);
  for (let i = 0; i < n; i++) {
    const d = x[i].codePointAt(0) - y[i].codePointAt(0);
    if (d !== 0) return d;
  }
  return x.length - y.length;
}

// --- str methods with positions ----------------------------------------------------

/** str.find(sub, start, end): the first ``sub`` wholly inside [start, end), or -1. */
export function pyFind(text, sub, start, end) {
  const i = text.indexOf(sub, start);
  return i === -1 || i + sub.length > end ? -1 : i;
}

/** str.count(ch, start, end) for one UTF-16 unit ``ch``. */
export function pyCount(text, ch, start, end) {
  let n = 0;
  for (let i = start; i < end; i++) if (text[i] === ch) n++;
  return n;
}

// --- regular expressions -------------------------------------------------------------

/** re.escape() for a pattern used with the u flag. */
export function escapeRegExp(text) {
  return text.replace(/[\\^$.*+?()[\]{}|/]/g, "\\$&");
}

// What Python's re.IGNORECASE adds to an ASCII letter, measured over every
// code point: re.fullmatch(letter, ch, re.I) for ch other than the letter in
// either case.
// By code point, since they look like ASCII letters.
const IGNORECASE_EXTRA = {
  i: String.fromCodePoint(0x0130, 0x0131), // LATIN CAPITAL LETTER I WITH DOT ABOVE, SMALL LETTER DOTLESS I
  k: String.fromCodePoint(0x212a), // KELVIN SIGN
  s: String.fromCodePoint(0x017f), // LATIN SMALL LETTER LONG S
};
// The same, as text: { i: "İı", k: "K", s: "ſ" };

/** A pattern that matches ``literal`` as Python does with re.IGNORECASE. */
export function ci(literal) {
  let out = "";
  for (const ch of literal) {
    const lower = ch.toLowerCase();
    if (lower >= "a" && lower <= "z" && lower.length === 1) {
      out += `[${lower}${lower.toUpperCase()}${IGNORECASE_EXTRA[lower] ?? ""}]`;
    } else {
      out += escapeRegExp(ch);
    }
  }
  return out;
}

/** The body of [A-Za-z0-9] under re.IGNORECASE. */
export const ASCII_ALNUM_CI_BODY = "A-Za-z0-9\\u0130\\u0131\\u017F\\u212A";

// --- Latin letters ------------------------------------------------------------------

// Trap: Python's "Latin letter" is unicodedata.name(ch).startswith("LATIN ")
// for a letter (str.isalpha()). JavaScript has no character names, and
// \p{Script=Latin} is a different set (it has ª, º, fullwidth A and the
// modifier letters, whose names do not start with LATIN). These are the 28
// ranges of the Python definition in Unicode 15.0, 1213 code points;
// test/traps.test.js compares them with test/fixtures/unicode-15.0.json.
// (In detection.js before 0.5.0, which still exports them.)
export const LATIN_LETTER_RANGES = Object.freeze([
  [0x41, 0x5a], [0x61, 0x7a], [0xc0, 0xd6], [0xd8, 0xf6], [0xf8, 0x2af],
  [0x1d00, 0x1d25], [0x1d62, 0x1d65], [0x1d6b, 0x1d77], [0x1d79, 0x1d9a],
  [0x1e00, 0x1eff], [0x2090, 0x209c], [0x2184, 0x2184], [0x2c60, 0x2c7c],
  [0x2c7e, 0x2c7f], [0xa722, 0xa76f], [0xa771, 0xa787], [0xa78b, 0xa7ca],
  [0xa7d0, 0xa7d1], [0xa7d3, 0xa7d3], [0xa7d5, 0xa7d9], [0xa7f5, 0xa7f7],
  [0xa7fa, 0xa7ff], [0xab30, 0xab5a], [0xab60, 0xab64], [0xab66, 0xab68],
  [0xfb00, 0xfb06], [0x1df00, 0x1df1e], [0x1df25, 0x1df2a],
].map((range) => Object.freeze(range)));

/** A Latin letter, as a RegExp class (u flag). */
export const LATIN_LETTER_CLASS =
  "[" +
  LATIN_LETTER_RANGES.map(([a, b]) =>
    a === b ? `\\u{${a.toString(16)}}` : `\\u{${a.toString(16)}}-\\u{${b.toString(16)}}`,
  ).join("") +
  "]";

const LATIN_LETTER_RE = new RegExp(`^${LATIN_LETTER_CLASS}$`, "u");

/** A letter whose Unicode name begins with LATIN (one code point). */
export function isLatinLetter(ch) {
  return LATIN_LETTER_RE.test(ch);
}

// --- str.isalnum() and unicodedata.combining() (0.9.0) -------------------------------

const ALNUM_RE = /^[\p{L}\p{N}]$/u;

/**
 * str.isalnum() for one character: a letter or a number (L, N). In Unicode
 * 15.0 Python's isalnum() is exactly that set (test/traps.test.js).
 */
export function isAlnum(ch) {
  return ALNUM_RE.test(ch);
}

// Trap: unicodedata.combining(ch), the canonical combining class, has no
// RegExp property in JavaScript, and \p{M} is not it (1528 marks have class
// 0). These are the 192 ranges of a class other than 0 in Unicode 15.0, 922
// code points, all marks; test/traps.test.js compares them with Python's.
export const COMBINING_RANGES = Object.freeze([
  [0x0300, 0x034e], [0x0350, 0x036f], [0x0483, 0x0487], [0x0591, 0x05bd], [0x05bf, 0x05bf], [0x05c1, 0x05c2],
  [0x05c4, 0x05c5], [0x05c7, 0x05c7], [0x0610, 0x061a], [0x064b, 0x065f], [0x0670, 0x0670], [0x06d6, 0x06dc],
  [0x06df, 0x06e4], [0x06e7, 0x06e8], [0x06ea, 0x06ed], [0x0711, 0x0711], [0x0730, 0x074a], [0x07eb, 0x07f3],
  [0x07fd, 0x07fd], [0x0816, 0x0819], [0x081b, 0x0823], [0x0825, 0x0827], [0x0829, 0x082d], [0x0859, 0x085b],
  [0x0898, 0x089f], [0x08ca, 0x08e1], [0x08e3, 0x08ff], [0x093c, 0x093c], [0x094d, 0x094d], [0x0951, 0x0954],
  [0x09bc, 0x09bc], [0x09cd, 0x09cd], [0x09fe, 0x09fe], [0x0a3c, 0x0a3c], [0x0a4d, 0x0a4d], [0x0abc, 0x0abc],
  [0x0acd, 0x0acd], [0x0b3c, 0x0b3c], [0x0b4d, 0x0b4d], [0x0bcd, 0x0bcd], [0x0c3c, 0x0c3c], [0x0c4d, 0x0c4d],
  [0x0c55, 0x0c56], [0x0cbc, 0x0cbc], [0x0ccd, 0x0ccd], [0x0d3b, 0x0d3c], [0x0d4d, 0x0d4d], [0x0dca, 0x0dca],
  [0x0e38, 0x0e3a], [0x0e48, 0x0e4b], [0x0eb8, 0x0eba], [0x0ec8, 0x0ecb], [0x0f18, 0x0f19], [0x0f35, 0x0f35],
  [0x0f37, 0x0f37], [0x0f39, 0x0f39], [0x0f71, 0x0f72], [0x0f74, 0x0f74], [0x0f7a, 0x0f7d], [0x0f80, 0x0f80],
  [0x0f82, 0x0f84], [0x0f86, 0x0f87], [0x0fc6, 0x0fc6], [0x1037, 0x1037], [0x1039, 0x103a], [0x108d, 0x108d],
  [0x135d, 0x135f], [0x1714, 0x1715], [0x1734, 0x1734], [0x17d2, 0x17d2], [0x17dd, 0x17dd], [0x18a9, 0x18a9],
  [0x1939, 0x193b], [0x1a17, 0x1a18], [0x1a60, 0x1a60], [0x1a75, 0x1a7c], [0x1a7f, 0x1a7f], [0x1ab0, 0x1abd],
  [0x1abf, 0x1ace], [0x1b34, 0x1b34], [0x1b44, 0x1b44], [0x1b6b, 0x1b73], [0x1baa, 0x1bab], [0x1be6, 0x1be6],
  [0x1bf2, 0x1bf3], [0x1c37, 0x1c37], [0x1cd0, 0x1cd2], [0x1cd4, 0x1ce0], [0x1ce2, 0x1ce8], [0x1ced, 0x1ced],
  [0x1cf4, 0x1cf4], [0x1cf8, 0x1cf9], [0x1dc0, 0x1dff], [0x20d0, 0x20dc], [0x20e1, 0x20e1], [0x20e5, 0x20f0],
  [0x2cef, 0x2cf1], [0x2d7f, 0x2d7f], [0x2de0, 0x2dff], [0x302a, 0x302f], [0x3099, 0x309a], [0xa66f, 0xa66f],
  [0xa674, 0xa67d], [0xa69e, 0xa69f], [0xa6f0, 0xa6f1], [0xa806, 0xa806], [0xa82c, 0xa82c], [0xa8c4, 0xa8c4],
  [0xa8e0, 0xa8f1], [0xa92b, 0xa92d], [0xa953, 0xa953], [0xa9b3, 0xa9b3], [0xa9c0, 0xa9c0], [0xaab0, 0xaab0],
  [0xaab2, 0xaab4], [0xaab7, 0xaab8], [0xaabe, 0xaabf], [0xaac1, 0xaac1], [0xaaf6, 0xaaf6], [0xabed, 0xabed],
  [0xfb1e, 0xfb1e], [0xfe20, 0xfe2f], [0x101fd, 0x101fd], [0x102e0, 0x102e0], [0x10376, 0x1037a], [0x10a0d, 0x10a0d],
  [0x10a0f, 0x10a0f], [0x10a38, 0x10a3a], [0x10a3f, 0x10a3f], [0x10ae5, 0x10ae6], [0x10d24, 0x10d27], [0x10eab, 0x10eac],
  [0x10efd, 0x10eff], [0x10f46, 0x10f50], [0x10f82, 0x10f85], [0x11046, 0x11046], [0x11070, 0x11070], [0x1107f, 0x1107f],
  [0x110b9, 0x110ba], [0x11100, 0x11102], [0x11133, 0x11134], [0x11173, 0x11173], [0x111c0, 0x111c0], [0x111ca, 0x111ca],
  [0x11235, 0x11236], [0x112e9, 0x112ea], [0x1133b, 0x1133c], [0x1134d, 0x1134d], [0x11366, 0x1136c], [0x11370, 0x11374],
  [0x11442, 0x11442], [0x11446, 0x11446], [0x1145e, 0x1145e], [0x114c2, 0x114c3], [0x115bf, 0x115c0], [0x1163f, 0x1163f],
  [0x116b6, 0x116b7], [0x1172b, 0x1172b], [0x11839, 0x1183a], [0x1193d, 0x1193e], [0x11943, 0x11943], [0x119e0, 0x119e0],
  [0x11a34, 0x11a34], [0x11a47, 0x11a47], [0x11a99, 0x11a99], [0x11c3f, 0x11c3f], [0x11d42, 0x11d42], [0x11d44, 0x11d45],
  [0x11d97, 0x11d97], [0x11f41, 0x11f42], [0x16af0, 0x16af4], [0x16b30, 0x16b36], [0x16ff0, 0x16ff1], [0x1bc9e, 0x1bc9e],
  [0x1d165, 0x1d169], [0x1d16d, 0x1d172], [0x1d17b, 0x1d182], [0x1d185, 0x1d18b], [0x1d1aa, 0x1d1ad], [0x1d242, 0x1d244],
  [0x1e000, 0x1e006], [0x1e008, 0x1e018], [0x1e01b, 0x1e021], [0x1e023, 0x1e024], [0x1e026, 0x1e02a], [0x1e08f, 0x1e08f],
  [0x1e130, 0x1e136], [0x1e2ae, 0x1e2ae], [0x1e2ec, 0x1e2ef], [0x1e4ec, 0x1e4ef], [0x1e8d0, 0x1e8d6], [0x1e944, 0x1e94a],
].map((range) => Object.freeze(range)));

/** unicodedata.combining(ch) != 0 for one character (one code point). */
export function isCombining(ch) {
  const cp = ch.codePointAt(0);
  let lo = 0;
  let hi = COMBINING_RANGES.length - 1;
  while (lo <= hi) {
    const mid = (lo + hi) >> 1;
    const [first, last] = COMBINING_RANGES[mid];
    if (cp < first) hi = mid - 1;
    else if (cp > last) lo = mid + 1;
    else return true;
  }
  return false;
}

// --- arguments ----------------------------------------------------------------------

/** The name of a value's type, for messages. */
export function typeName(value) {
  if (value === null) return "null";
  if (Array.isArray(value)) return "Array";
  return typeof value;
}

/** Python's repr() of a string, for messages. */
export function repr(value) {
  if (typeof value !== "string") return String(value);
  if (value.includes("'") && !value.includes('"')) return `"${value}"`;
  return `'${value.replace(/\\/g, "\\\\").replace(/'/g, "\\'")}'`;
}

/** TypeError unless ``value`` is a string: the text argument of every function. */
export function requireString(value, name, where) {
  if (typeof value !== "string") {
    throw new TypeError(`${where}(): ${name} must be a string, not ${typeName(value)}`);
  }
  return value;
}

/** TypeError if a required positional argument is missing, as in Python. */
export function requireArgument(value, name, where) {
  if (value === undefined) {
    throw new TypeError(`${where}() missing 1 required positional argument: '${name}'`);
  }
  return value;
}

/**
 * The options object that holds Python's keyword-only arguments. Undefined is
 * no options; anything but a plain object, and an unknown key, raise
 * TypeError, as Python does for an unexpected keyword argument.
 */
export function readOptions(options, allowed, where) {
  if (options === undefined) return {};
  if (options === null || typeof options !== "object" || Array.isArray(options)) {
    throw new TypeError(`${where}(): options must be an object, not ${typeName(options)}`);
  }
  for (const key of Object.keys(options)) {
    if (!allowed.includes(key)) {
      throw new TypeError(`${where}() got an unexpected option '${key}'`);
    }
  }
  return options;
}
