// Changes in 0.3.1: protected spans in linear time (as tests/test_changes_0_3_1.py
// for the Python library).
//
// In 0.3.0 four inputs took time quadratic in their length: a URL, a DOI or a
// path followed by a long run of ")"; "%" followed by a long run of zeros; a
// long run of labels with no ending (a.a.a...); and a long word of letters
// joined by apostrophes (a'a'a'...). Each fix keeps the output. The 0.3.0 code
// is kept below; the differential tests run it and the new code on the same
// random inputs (fixed seeds) and compare, and the time tests time an input
// that 0.3.0 took seconds over.

import assert from "node:assert/strict";
import { test } from "node:test";

import * as lib from "../src/index.js";
import {
  BARE_DOMAIN_RE,
  PRINTF_RE,
  TOKEN,
  findToken,
  isToken,
  searchBareDomain,
  tokenHead,
  trim,
} from "../src/protect.js";
import { APOSTROPHE_VARIANTS } from "../src/tables.js";
import { ASCII_ALNUM_CI_BODY, NOT_S, SPACE_BODY, W_BODY, ci, escapeRegExp, pyCount } from "../src/unicode.js";
import { linear } from "./support.js";

// --- 0.3.0, as it was ------------------------------------------------------------------

const TRAILING = new Set(".,;:!?)»\"'");

function trim030(text, start, stop) {
  while (stop > start && TRAILING.has(text[stop - 1])) {
    if (text[stop - 1] === ")" && pyCount(text, "(", start, stop) >= pyCount(text, ")", start, stop)) break;
    stop -= 1;
  }
  return stop;
}

const PRINTF_030 = new RegExp(
  `(?<![${W_BODY}%])%(?:[0-9]+\\$)?(?:\\([^()${SPACE_BODY}]+\\))?[\\-+#0]*(?:[0-9]+|\\*)?(?:\\.(?:[0-9]+|\\*))?` +
    "(?:hh|h|ll|l|L|q|j|z|t)?[diouxXeEfFgGcrsaAp]",
  "gu",
);

const LABEL_CI_030 = `[${ASCII_ALNUM_CI_BODY}](?:[${ASCII_ALNUM_CI_BODY}\\-]{0,61}[${ASCII_ALNUM_CI_BODY}])?`;
// With the ending int, which 0.4.1 adds to the list: the differential test
// compares the two searches on one expression.
const TLDS_030 = ["uz", "com", "org", "net", "ru", "info", "edu", "gov", "io", "int"];
const BARE_DOMAIN_030 = new RegExp(
  `(?<![${W_BODY}@])(?<tail>${LABEL_CI_030}(?:\\.${LABEL_CI_030})*\\.(?:${TLDS_030.map(ci).join("|")})` +
    `(?![${W_BODY}\\-])(?:\\/${NOT_S}*)?)`,
  "gu",
);

const LETTER_MARKS = "\\u02B9\\u02BB\\u02BC";
const L = `(?:(?![${LETTER_MARKS}])[\\p{L}\\p{N}])`;
const NOT_AFTER_L = `(?:(?<![\\p{L}\\p{N}])|(?<=[${LETTER_MARKS}]))`;
const NOT_BEFORE_L = `(?:(?![\\p{L}\\p{N}])|(?=[${LETTER_MARKS}]))`;
const MARK = "[" + escapeRegExp(APOSTROPHE_VARIANTS.join("")) + "]";
const L_OR_MARK = "[\\p{L}\\p{N}" + escapeRegExp(APOSTROPHE_VARIANTS.join("")) + "]";
const CHUNK_030 = new RegExp(
  NOT_AFTER_L +
    `(?=${L_OR_MARK}*?(?:[0-9]|[a-z][A-Z]))` +
    `${L}+(?:${MARK}${L}+)*(?:(?<=[oOgG])${MARK})?` +
    NOT_BEFORE_L,
  "gu",
);

/** Python's pattern.search(text, pos, end), as protect.js has it. */
function search030(regex, scanner, pos, end) {
  regex.lastIndex = pos;
  return regex.exec(scanner.view(end));
}

function findToken030(scanner, pos, end) {
  for (;;) {
    const m = search030(CHUNK_030, scanner, pos, end);
    if (m === null) return null;
    // 0.5.0: a suffix after the token is not protected. The same cut of the
    // chunk on both sides; the search for it is what is compared.
    if (isToken(m[0])) return [m.index, m.index + tokenHead(m[0]), TOKEN, null];
    pos = m.index + m[0].length;
  }
}

// --- random inputs -----------------------------------------------------------------------

const N = 20000;

/** mulberry32: a small generator with a seed, the same sequence on every run. */
function generator(seed) {
  let a = seed >>> 0;
  const next = () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  const int = (low, high) => low + Math.floor(next() * (high - low + 1));
  const choice = (items) => items[int(0, items.length - 1)];
  return { next, int, choice };
}

const textOf = (rng, pieces, low, high) => {
  let out = "";
  for (let i = rng.int(low, high); i > 0; i--) out += rng.choice(pieces);
  return out;
};

/** pos <= end, both on code point boundaries: the whole text half the time. */
function bounds(rng, text) {
  const cuts = [0];
  for (let i = 0; i < text.length; ) {
    i += text.codePointAt(i) > 0xffff ? 2 : 1;
    cuts.push(i);
  }
  if (rng.next() < 0.5) return [0, text.length];
  const end = rng.int(0, cuts.length - 1);
  return [cuts[rng.int(0, end)], cuts[end]];
}

const scannerFor = (text) => ({ text, view: (end) => (end === text.length ? text : text.slice(0, end)) });
const spanOf = (m) => (m === null ? null : [m.index, m[0].length, m.groups?.tail ?? null]);

// --- differential tests ------------------------------------------------------------------

test("0.3.1: the bare domain's regular expression is 0.3.0's", () => {
  assert.equal(BARE_DOMAIN_RE.source, BARE_DOMAIN_030.source);
  assert.equal(BARE_DOMAIN_RE.flags, BARE_DOMAIN_030.flags);
});

test("0.3.1: trim matches 0.3.0", () => {
  const rng = generator(3101);
  const pieces = [..."((()))).,;:!?»\"'a/"];
  for (let i = 0; i < N; i++) {
    const text = textOf(rng, pieces, 0, 24);
    const start = rng.int(0, text.length);
    const stop = rng.int(start, text.length);
    assert.equal(trim(text, start, stop), trim030(text, start, stop), JSON.stringify([text, start, stop]));
  }
});

const PRINTF_PIECES = [
  ...Array(6).fill("%"),
  ..."0 0 00 000 1 12 - + # * . .5 .0 1$ 0$ (n) ( ) h hh l ll L z q d d s s x f a p ! _".split(" "),
  " ",
];

function directive(rng) {
  const parts = [
    rng.choice(["", "", "1$", "0$", "12$"]),
    rng.choice(["", "", "(n)", "("]),
    textOf(rng, ["-", "+", "#", "0", "0"], 0, 4),
    rng.choice(["", "", "*", "1", "5", "10", "0", "05", "007", "120"]),
    rng.choice(["", "", ".", ".*", ".0", ".25", ".00"]),
    rng.choice(["", "", "", "h", "hh", "l", "ll", "L", "q", "j", "z", "t"]),
    rng.choice(["d", "s", "x", "f", "p", "a", "!", "", "y", " "]),
  ];
  return rng.choice(["", "", "a", "%", " "]) + "%" + parts.join("") + rng.choice(["", "", "x", "%"]);
}

test("0.3.1: PRINTF_RE matches 0.3.0", () => {
  const rng = generator(3102);
  for (let i = 0; i < N; i++) {
    const text = i % 2 ? directive(rng) : textOf(rng, PRINTF_PIECES, 1, 8);
    const [pos, end] = bounds(rng, text);
    const scanner = scannerFor(text);
    const old = spanOf(search030(PRINTF_030, scanner, pos, end));
    const now = spanOf(search030(PRINTF_RE, scanner, pos, end));
    assert.deepEqual(now, old, JSON.stringify([text, pos, end]));
  }
});

const DOMAIN_PIECES = [
  ..."a b1 x-y - . . uz com io UZ Org @ / _ 1 K ſ İ ı é ш".split(" "),
  ..."a. a.a. -. .uz .uz .com .uz- .uzb .Io/x a.uz x-y.com/p .int int .Int/x".split(" "),
  " ",
  ".uz ",
  "x".repeat(40) + "-" + "y".repeat(30),
  "x".repeat(62) + "-",
  "z".repeat(63),
  "z".repeat(64),
  "q-".repeat(20),
];

test("0.3.1: the bare domain search matches 0.3.0", () => {
  const rng = generator(3103);
  for (let i = 0; i < N; i++) {
    const text = textOf(rng, DOMAIN_PIECES, 1, 10);
    const [pos, end] = bounds(rng, text);
    const scanner = scannerFor(text);
    const old = spanOf(search030(BARE_DOMAIN_030, scanner, pos, end));
    const now = spanOf(searchBareDomain(BARE_DOMAIN_RE, scanner, pos, end));
    assert.deepEqual(now, old, JSON.stringify([text, pos, end]));
  }
});

const WORD_PIECES = [
  ..."aabbABoOgG12'ʻ’`ʼ-._SCDhUT",
  " ",
  ..."Ş ш \u{1D400} o' g' '' 1a aB Sh MChJ ToshDU pH x2".split(" "),
];

test("0.3.1: findToken matches 0.3.0", () => {
  const rng = generator(3104);
  for (let i = 0; i < N; i++) {
    const text = textOf(rng, WORD_PIECES, 0, 20);
    const [pos, end] = bounds(rng, text);
    const scanner = scannerFor(text);
    assert.deepEqual(findToken(scanner, pos, end), findToken030(scanner, pos, end), JSON.stringify([text, pos, end]));
  }
});

// --- time tests ----------------------------------------------------------------------------
//
// Measured on one machine, 0.3.0 took 254 s, 11 s, 8 s, 7 s, 11 s and 19 s
// over these, and 0.3.1 takes 12 ms, 3 ms, 1 ms, 7 ms, 2 ms and 18 ms. Of the
// two for the bare domain, the first has no ending at all, the second has one
// that no label before it reaches; and of the two for the token, the first has
// no sign of a token, the second has one at the end of the word.

//
// The limit was one second; since 0.13.0 it is a ratio (linear in support.js).

const TIMED = [
  ["a URL and closing brackets", (n) => "https://akademtech.org/a" + ")".repeat(n), 200_000, (n) => [
    ["https://akademtech.org/a", "url"],
    [")".repeat(n), null],
  ]],
  ["% and zeros", (n) => "%" + "0".repeat(n) + "!", 80_000, null],
  ["labels and no ending", (n) => "a.".repeat(n) + "a", 40_000, null],
  ["labels and an ending out of reach", (n) => "a.".repeat(n) + "a-.uz", 40_000, null],
  ["apostrophes in a word", (n) => "a'".repeat(n), 80_000, null],
  ["apostrophe pairs, then a digit", (n) => "a''".repeat(n) + "1", 60_000, null],
];

for (const [name, make, size, expected] of TIMED) {
  test(`0.3.1: linear time: ${name}`, async () => {
    const text = make(size);
    assert.deepEqual(lib.segments(text), expected === null ? [[text, null]] : expected(size));
    await linear(make, lib.segments, size);
  });
}

test("0.16.0: linear time: the endings of a verb after ts", async () => {
  for (const [start, piece] of [["ketsa", "kimi"], ["ketsin", "mikinki"], ["yigitsan", "yamyu"], ["ketsa", "tsaydi"]]) {
    await linear((n) => (start + piece.repeat(n)).slice(0, n - 1) + "x", (text) => lib.toCyrillic(text), 20_000);
  }
});

test("0.13.0: the measure of time tells quadratic work", async () => {
  const work = (times) => (n) => {
    let sum = 0;
    for (let i = 0; i < n; i++) for (let k = 0; k < times(n); k++) sum = (sum + (i ^ k)) % 1000;
    return sum;
  };
  await linear((n) => n, work(() => 100), 40_000);
  // Without the waits of 0.17.1: they would only make this longer.
  await assert.rejects(linear((n) => n, work((n) => n), 6_000, "", { pauses: [] }), / ms; size 12000: /);
});
