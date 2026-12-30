// Shared by the tests: the golden fields, Python's error names and the
// fixtures made by tools/make-fixtures.py. Not a test file itself.

import { createHash } from "node:crypto";
import { readFileSync, readdirSync } from "node:fs";

import * as lib from "../src/index.js";
import { CODES } from "../src/checks.js";
import { lexicon } from "../src/lexicon.js";
import { mend } from "../src/mend.js";

export const GOLDEN_DIR = new URL("../../golden/", import.meta.url);
export const FIXTURES_DIR = new URL("./fixtures/", import.meta.url);

export const sha256 = (bytes) => createHash("sha256").update(bytes).digest("hex");

export const readGolden = (name) => readFileSync(new URL(name, GOLDEN_DIR));

/** A fixture, parsed; ``pattern`` picks the one file whose name matches it. */
export function readFixture(pattern) {
  const names = readdirSync(FIXTURES_DIR).filter((name) => pattern.test(name));
  if (names.length !== 1) throw new Error(`expected one fixture matching ${pattern}, found ${names.length}`);
  return JSON.parse(readFileSync(new URL(names[0], FIXTURES_DIR), "utf8"));
}

export const ORTHOGRAPHIES = ["cyrillic", "latin_1995", "latin_2026"];

/**
 * The golden fields: name -> function of the input text, as tools/golden.py
 * has them. Python writes Cyrillic with the table of stems by default
 * (0.4.0); the port, when it is given, so every call that can write Cyrillic
 * gets it here.
 */
export const FIELDS = {
  detect_script: (text) => lib.detectScript(text),
  normalize: (text) => lib.normalize(text),
  to_cyrillic: (text) => lib.toCyrillic(text, { lexicon }),
  to_latin_1995: (text) => lib.toLatin(text, "latin_1995"),
  to_latin_2026: (text) => lib.toLatin(text, "latin_2026"),
  ...Object.fromEntries(ORTHOGRAPHIES.map((o) => [`sort_key_${o}`, (text) => lib.sortKey(text, o)[0]])),
  ...Object.fromEntries(
    ["unicode", "ascii"].map((s) => [`normalize_apostrophes_${s}`, (text) => lib.normalizeApostrophes(text, s)]),
  ),
  script_class: (text) => lib.scriptClass(text),
  cyrillic_language: (text) => lib.cyrillicLanguage(text),
  ...Object.fromEntries(
    ORTHOGRAPHIES.flatMap((s) =>
      ORTHOGRAPHIES.map((t) => [`convert_from_${s}_to_${t}`, (text) => lib.convert(text, s, t, { lexicon })]),
    ),
  ),
  fold_cyrillic: (text) => lib.foldCyrillic(text),
  is_cyrillic: (text) => lib.isCyrillic(text),
  segments: (text) => lib.segments(text),
  to_ascii: (text) => lib.toAscii(text),
  script_spans: (text) => lib.scriptSpans(text),
  fold_homoglyphs: (text) => lib.foldHomoglyphs(text),
  ...Object.fromEntries(ORTHOGRAPHIES.map((o) => [`validate_${o}`, (text) => lib.validate(text, o, { lexicon })])),
  // 0.8.0: convert with fold.
  ...Object.fromEntries(
    ORTHOGRAPHIES.map((t) => [`convert_fold_to_${t}`, (text) => lib.convert(text, "auto", t, { lexicon, fold: true })]),
  ),
  // 0.8.0, Python only until 0.9.0: the Russian passages and convert_detailed,
  // in short (tools/golden.py, detailed).
  russian_spans: (text) => lib.russianSpans(text),
  ...Object.fromEntries(
    ORTHOGRAPHIES.map((t) => [`convert_detailed_to_${t}`, (text) => short(lib.convertDetailed(text, "auto", t, { lexicon }))]),
  ),
  // 0.9.0: convert without the separators of dates.
  ...Object.fromEntries(
    ORTHOGRAPHIES.map((t) => [`convert_nodates_to_${t}`, (text) => lib.convert(text, "auto", t, { lexicon, dates: false })]),
  ),
  // 0.12.0: the text read as the name of a person.
  ...Object.fromEntries(ORTHOGRAPHIES.map((t) => [`convert_name_to_${t}`, (text) => lib.convertName(text, "auto", t)])),
  // 0.13.0: with a mark that shows.
  hyphenate: (text) => lib.hyphenate(text, "|"),
  mend: (text) => mend(text), // 0.18.0, a module of its own
};

/**
 * convertDetailed() as the golden file holds it (its keys sorted): [index,
 * confidence, reasons] of each record with a reason, and the results.
 */
export function short(words) {
  return {
    reasons: words.flatMap((word, i) => (word.reasons.length ? [[i, word.confidence, [...word.reasons]]] : [])),
    results: words.map((word) => word.result),
  };
}

/** convertDetailed() as make-fixtures.py's full() gives it: each record but its source. */
export function full(words) {
  return words.map((w) => [w.start, w.end, w.result, w.confidence, [...w.reasons], [...w.alternatives]]);
}

/**
 * make-fixtures.py's SHOWN_CODES (0.7.0): every code of validate() but the
 * four an integrator leaves out before the target orthography is chosen.
 */
export const SHOWN_CODES = CODES.filter(
  (code) => !["invisible", "decomposed", "latin-1995-word", "latin-2026-word"].includes(code),
);

/** make-fixtures.py's DOTTED_TERMS: i, I, İ, ı, k and s in terms matched in any case. */
export const DOTTED_TERMS = ["bilim", "Kitob", "\u{131}\u{15F}t\u{131}r", "S\u{130}NOV"];

/**
 * The calls tools/make-fixtures.py makes beyond the golden fields (its
 * extra_fields() and trap_results()), for ``terms``, the terms it used.
 */
export function extraFields(terms) {
  const withTerms = new lib.Protect({ terms });
  // 0.5.0: terms in any case (make-fixtures.py, DOTTED_TERMS).
  const termsCi = new lib.Protect({ terms, caseInsensitive: true });
  const dotted = new lib.Protect({ terms: DOTTED_TERMS, caseInsensitive: true });
  return {
    convert_terms_ci_to_cyrillic: (text) => lib.convert(text, "auto", "cyrillic", { protect: termsCi, lexicon }),
    segments_terms_ci: (text) => lib.segments(text, termsCi),
    segments_dotted_terms_ci: (text) => lib.segments(text, dotted),
    ...Object.fromEntries(
      ORTHOGRAPHIES.map((t) => [
        `convert_auto_to_${t}_protect_false`,
        (text) => lib.convert(text, "auto", t, { protect: false, lexicon }),
      ]),
    ),
    convert_terms_to_cyrillic: (text) => lib.convert(text, "auto", "cyrillic", { protect: withTerms, lexicon }),
    convert_tags_latin_1995_to_cyrillic: (text) => lib.convert(text, "uz-Latn-1995", "uz-Cyrl", { lexicon }),
    to_latin_tag_latin_1995: (text) => lib.toLatin(text, "uz-Latn-1995"),
    to_cyrillic_protect_false: (text) => lib.toCyrillic(text, { protect: false, lexicon }),
    segments_protect_false: (text) => lib.segments(text, false),
    segments_terms: (text) => lib.segments(text, withTerms),
    segments_no_tokens_no_paths: (text) => lib.segments(text, new lib.Protect({ tokens: false, paths: false })),
    segments_placeholders_only: (text) =>
      lib.segments(
        text,
        new lib.Protect({ urls: false, emails: false, dois: false, markup: false, paths: false, tokens: false }),
      ),
    ...Object.fromEntries(
      ORTHOGRAPHIES.map((o) => [
        `validate_${o}_protect_false`,
        (text) => lib.validate(text, o, { protect: false, lexicon }),
      ]),
    ),
    validate_tag_cyrillic: (text) => lib.validate(text, "UZ_cyrl", { lexicon }),
    sort_key_tag_latin_2026: (text) => lib.sortKey(text, "uz-2026")[0],
    sort_key_text_latin_1995: (text) => lib.sortKey(text, "latin_1995")[1],
    normalize_apostrophes_unicode_strip_both: (text) =>
      lib.normalizeApostrophes(text, "unicode", { stripInvisible: true, stripStress: true }),
    normalize_apostrophes_ascii_strip_invisible: (text) =>
      lib.normalizeApostrophes(text, "ascii", { stripInvisible: true }),
    normalize_apostrophes_unicode_strip_stress: (text) => lib.normalizeApostrophes(text, "unicode", { stripStress: true }),
    homoglyph_spans: (text) => lib.homoglyphSpans(text),
    // Python's lexicon=False: the port's default.
    to_cyrillic_lexicon_false: (text) => lib.toCyrillic(text),
    convert_auto_to_cyrillic_lexicon_false: (text) => lib.convert(text, "auto", "cyrillic"),
    convert_latin_2026_to_cyrillic_lexicon_false: (text) => lib.convert(text, "latin_2026", "cyrillic"),
    validate_cyrillic_lexicon_false: (text) => lib.validate(text, "cyrillic"),
    // 0.7.0: the counts, and the findings of some codes only (with the table,
    // as Python's default).
    ...Object.fromEntries(
      ORTHOGRAPHIES.flatMap((o) => [
        [`validate_counts_${o}`, (text) => lib.validateCounts(text, o, { lexicon })],
        [`validate_${o}_codes_shown`, (text) => lib.validate(text, o, { codes: SHOWN_CODES, lexicon })],
      ]),
    ),
    // 0.9.0: convertDetailed in full, with the defaults and with every option
    // changed (Python's lexicon=False: no table here); skipRussian.
    ...Object.fromEntries(
      ORTHOGRAPHIES.flatMap((t) => [
        [`convert_detailed_full_to_${t}`, (text) => full(lib.convertDetailed(text, "auto", t, { lexicon }))],
        [
          `convert_detailed_options_to_${t}`,
          (text) =>
            full(
              lib.convertDetailed(text, "auto", t, {
                protect: false,
                fold: true,
                skipRussian: true,
                skipEnglish: true,
                dates: false,
              }),
            ),
        ],
        [`convert_skip_russian_to_${t}`, (text) => lib.convert(text, "auto", t, { lexicon, skipRussian: true })],
        // 0.11.0: skipEnglish (above too), and the passages.
        [`convert_skip_english_to_${t}`, (text) => lib.convert(text, "auto", t, { lexicon, skipEnglish: true })],
      ]),
    ),
    // 0.12.0: convertName from an orthography that is given.
    convert_name_latin_1995_to_cyrillic: (text) => lib.convertName(text, "latin_1995", "cyrillic"),
    convert_name_latin_2026_to_cyrillic: (text) => lib.convertName(text, "latin_2026", "cyrillic"),
    convert_name_cyrillic_to_latin_2026: (text) => lib.convertName(text, "cyrillic", "latin_2026"),
    english_spans: (text) => lib.englishSpans(text),
    to_latin_skip_russian_latin_1995: (text) => lib.toLatin(text, "latin_1995", { skipRussian: true }),
    migration_report: (text) => lib.migrationReport(text),
    migration_report_protect_false: (text) => lib.migrationReport(text, { protect: false }),
    // Python's str.lower()/str.upper() on the whole text.
    str_lower: (text) => text.toLowerCase(),
    str_upper: (text) => text.toUpperCase(),
  };
}

/** The processor time of ``run()``, in milliseconds; ``run`` may be async. */
export async function cpuTime(run) {
  const start = process.cpuUsage();
  await run();
  const { user, system } = process.cpuUsage(start);
  return (user + system) / 1000;
}

/** How long linear() waits before each new measure, in milliseconds. */
const PAUSES = [500, 1_000, 2_000, 4_000, 8_000];
const sleep = (ms) => new Promise((done) => setTimeout(done, ms));

/**
 * ``run(make(2 * size))`` takes at most 24 times as long as
 * ``run(make(size / 4))`` (0.13.0): tests/timing.py, which says why a ratio
 * and not a limit in seconds, why this one, and why the time of the processor.
 * Here the garbage collector cannot be kept out of it.
 * A ratio of short times fails nothing (0.17.0): the work is repeated, for both
 * sizes as many times, until the shorter takes more than 20 ms.
 * Where the ratio is still too large, the measure is taken again after 0.5, 1,
 * 2, 4 and 8 seconds, for 20 seconds in all, and the shortest time of each size
 * over all of that counts (0.17.1): a machine can be slow for seconds on end.
 * ``make`` is not timed; ``run`` may be async. The last argument is for the tests
 * of this function: the time of a run, the clock that the wait is counted by, and
 * the wait, all in milliseconds.
 */
export async function linear(
  make,
  run,
  size,
  name = "",
  { clock = cpuTime, now = () => performance.now(), wait = sleep, pauses = PAUSES } = {},
) {
  const sizes = [Math.floor(size / 4), 2 * size];
  const inputs = sizes.map((n) => make(n));
  const time = (given, times) =>
    clock(async () => {
      for (let i = 0; i < times; i++) await run(given);
    });
  let best = [Infinity, Infinity];
  for (let turn = 1; turn <= 12; turn++) {
    for (const [n, given] of inputs.entries()) best[n] = Math.min(best[n], await time(given, 1));
    if (turn >= 3 && best[1] <= 24 * Math.max(best[0], 1)) return;
  }
  let times = 1;
  while ((await time(inputs[0], times)) <= 20) times *= 2;
  best = [Infinity, Infinity];
  const start = now();
  let took = 0;
  for (const pause of [0, ...pauses]) {
    if (pause > 0) {
      // The next measure takes about as long as the last one.
      if (now() - start + pause + took > 20_000) break;
      await wait(pause);
    }
    const began = now();
    for (let turn = 1; turn <= 3; turn++) {
      for (const [n, given] of inputs.entries()) best[n] = Math.min(best[n], await time(given, times));
      if (best[1] <= 24 * best[0]) return;
    }
    took = now() - began;
  }
  throw new Error(
    `${name} ${times} times, size ${sizes[0]}: ${best[0].toFixed(1)} ms; size ${sizes[1]}: ${best[1].toFixed(1)} ms`,
  );
}

/** Python's name for a JavaScript error: ValueError is RangeError here. */
export function pythonError(error) {
  if (error instanceof RangeError) return "ValueError";
  if (error instanceof TypeError) return "TypeError";
  return error?.name ?? String(error);
}

/** The result of ``call`` as the fixtures record it: the value, or {"error": name}. */
export function outcome(call) {
  try {
    return call();
  } catch (error) {
    return { error: pythonError(error) };
  }
}

/** Equal as JSON values: arrays for tuples, null for None, order counts. */
export const sameJson = (a, b) => JSON.stringify(a) === JSON.stringify(b);

/** Compare ``fields`` on ``cases`` with ``expected(case, field)``; the cases that differ. */
export function differences(cases, fields, expected) {
  const misses = [];
  for (const item of cases) {
    for (const [field, func] of Object.entries(fields)) {
      const want = expected(item, field);
      if (want === undefined) continue;
      const got = outcome(() => func(item.text));
      if (!sameJson(got, want)) misses.push({ id: item.id, field, text: item.text, want, got });
    }
  }
  return misses;
}
