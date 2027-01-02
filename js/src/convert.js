// convert(), convertName(), toLatin(), toCyrillic(), toAscii() and
// detectScript(). A port of the functions in src/akademtranslit/__init__.py;
// the docstrings there are the documentation.

import { orthography, SCRIPTS_REPR } from "./tags.js";
import { settingsFor, spans } from "./protect.js";
import { asciiLetters } from "./normalize.js";
import { folded } from "./scripts.js";
import { russianSpansUnits } from "./russian.js";
import { englishSpansUnits } from "./english.js";
import {
  CLOSING_QUOTE,
  CODE_OR_ABBREVIATION,
  ENGLISH_SKIPPED,
  FOREIGN_LETTER_C_W,
  HOMOGLYPH_FOLDED,
  NAME_WITH_TS,
  PROPER_NAME,
  RUSSIAN_SKIPPED,
  SOFT_SIGN_LOST,
  TS_SPLIT,
  codeOrAbbreviation,
  foreignLetter,
  joined,
  kept,
  makeWord,
  nameWithTs,
  nfcBounds,
  softSignLost,
  toCyrillicNotes,
} from "./detailed.js";
import {
  CYRILLIC_CLASS,
  CYRILLIC_WORD,
  E_PREFIX_TO_CYRILLIC,
  E_PREFIX_TO_LATIN,
  Lexicon,
  LATIN_1995_WORD,
  LATIN_2026_WORD,
  O_FORM_WORD,
  PLAIN_WORD,
  REACH,
  SH_CH_WORD,
  applyCase,
  canonicalizeMarks,
  capitalsWithTs,
  closingQuotes,
  convertCyrillicWord,
  cyrillicClosingMark,
  dates,
  ePrefix,
  foreignInLatin1995,
  foreignWord,
  isRomanNumeral,
  keptInCyrillic,
  latin1995WordTo2026,
  latin1995WordToCyrillic,
  latin2026CanonicalWord,
  latin2026WordTo1995,
  lexiconWordToCyrillic,
  mapWord,
  monthSoftSign,
  nameDegree,
  nameNumeral,
  nameSoftSign,
  nameWordToCyrillic,
  nameWords,
  namesALetter,
  numeralAbbreviation,
  resolveLexicon,
  romanNumeralSuffix,
  romanSeriesMember,
  stemEndings,
  technicalAbbreviation,
  unitOfMeasurement,
  uzbekAbbreviation,
  withoutSuffixMark,
  wordClass,
  words,
} from "./rules.js";
import {
  APOSTROPHE_VARIANTS,
  ASCII_CAPITALS,
  ASCII_SCHEME,
  CYRILLIC,
  KNOWN_NAMES,
  LATIN_1995,
  LATIN_2026,
  SCRIPTS,
  TURNED_COMMA,
  TUTUQ,
} from "./tables.js";
import {
  codePointIndexer,
  escapeRegExp,
  isLowerText,
  isUpper,
  isUpperText,
  readOptions,
  repr,
  requireString,
} from "./unicode.js";

// Letters that exist only in latin_2026, with the other input forms of ö (o
// with macron and caron) and ş (s with comma below).
const REFORM_LETTERS_RE = new RegExp("[şçğöŞÇĞÖ\\u014D\\u01D2\\u014C\\u01D1\\u0219\\u0218]", "u");
const CYRILLIC_RE = new RegExp(CYRILLIC_CLASS, "u");

// Every conversion is a chain of word-level steps; latin_1995 is the pivot.
// Cyrillic is read with convertCyrillicWord; normalize keeps cyrillicWordToLatin1995.
const PIPELINES = new Map([
  [`${CYRILLIC}>${LATIN_1995}`, [convertCyrillicWord]],
  [`${CYRILLIC}>${LATIN_2026}`, [convertCyrillicWord, latin1995WordTo2026, latin2026CanonicalWord]],
  [`${LATIN_1995}>${CYRILLIC}`, [latin1995WordToCyrillic]],
  [`${LATIN_1995}>${LATIN_2026}`, [latin2026CanonicalWord, latin1995WordTo2026]],
  [`${LATIN_2026}>${LATIN_1995}`, [latin2026WordTo1995]],
  [`${LATIN_2026}>${LATIN_2026}`, [latin2026CanonicalWord]],
  [`${LATIN_2026}>${CYRILLIC}`, [latin2026WordTo1995, latin1995WordToCyrillic]],
]);

/** Which of the three orthographies ``text`` is written in (read in NFC). */
export function detectScript(text) {
  requireString(text, "text", "detectScript");
  text = text.normalize("NFC");
  if (CYRILLIC_RE.test(text)) return CYRILLIC;
  if (REFORM_LETTERS_RE.test(text)) return LATIN_2026;
  return LATIN_1995;
}

/** How source "auto" reads each word of ``pieces``: a Map word -> orthography. */
function autoSources(pieces, target) {
  const classes = new Map();
  const counts = {
    [CYRILLIC_WORD]: 0,
    [LATIN_2026_WORD]: 0,
    [LATIN_1995_WORD]: 0,
    [O_FORM_WORD]: 0,
    [SH_CH_WORD]: 0,
    [PLAIN_WORD]: 0,
  };
  for (const piece of pieces) {
    for (const match of words(piece, true)) {
      const word = match[0];
      let kind = classes.get(word);
      if (kind === undefined) {
        kind = wordClass(word);
        classes.set(word, kind);
      }
      counts[kind] += 1;
    }
  }
  const cyrillic = counts[CYRILLIC_WORD];
  const others =
    counts[LATIN_2026_WORD] + counts[LATIN_1995_WORD] + counts[O_FORM_WORD] + counts[SH_CH_WORD] + counts[PLAIN_WORD];
  const mostlyCyrillic = cyrillic >= 1 && cyrillic >= others;
  const neu = counts[LATIN_2026_WORD];
  const old = counts[LATIN_1995_WORD];
  const either = old + counts[SH_CH_WORD];
  const latin = neu > 0 && (neu > either || (neu === either && old === 0)) ? LATIN_2026 : LATIN_1995;
  const other = target === CYRILLIC && mostlyCyrillic ? CYRILLIC : latin;
  const byClass = {
    [CYRILLIC_WORD]: CYRILLIC,
    [LATIN_2026_WORD]: LATIN_2026,
    [LATIN_1995_WORD]: LATIN_1995,
    [O_FORM_WORD]: LATIN_2026,
    [SH_CH_WORD]: other,
    [PLAIN_WORD]: other,
  };
  const sources = new Map();
  for (const [word, kind] of classes) sources.set(word, byClass[kind]);
  return sources;
}

/**
 * The function that converts one lowercase word from ``source`` to
 * ``target``; with ``lexicon``, a Lexicon, a latin_1995 word is written in
 * Cyrillic with it, otherwise by ``wordToCyrillic``.
 */
export function steps(source, target, lexicon = null, wordToCyrillic = latin1995WordToCyrillic) {
  if (lexicon !== null) wordToCyrillic = (word) => lexiconWordToCyrillic(word, lexicon);
  const chain = (PIPELINES.get(`${source}>${target}`) ?? []).map((step) =>
    step === latin1995WordToCyrillic ? wordToCyrillic : step,
  );
  return (word) => {
    for (const step of chain) word = step(word);
    return word;
  };
}

// What separates one letter from the words that make it a Roman numeral or a
// letter: the word before it after one space or U+00A0, the word after it
// after one of those, a hyphen or U+2011 (see __init__.py).
const ONE_SPACE = new Set([" ", "\u{A0}"]);
const BEFORE_FOLLOWING = new Set([...ONE_SPACE, "-", "\u{2011}"]);

// What links two numerals in a series: one hyphen or dash, with no space
// around it or with one space or U+00A0 on each side; a comma and one space
// or U+00A0; or va or yoki, in any case, with one space or U+00A0 on each side.
const SERIES_DASHES = ["-", "\u{2010}", "\u{2011}", "\u{2012}", "\u{2013}", "\u{2014}"];
const SERIES_LINKS = new Set([
  ...SERIES_DASHES,
  ", ",
  ",\u{A0}",
  ...SERIES_DASHES.flatMap((dash) => [...ONE_SPACE].flatMap((a) => [...ONE_SPACE].map((b) => a + dash + b))),
]);
const SERIES_WORDS = new Set(["va", "yoki"]);

/**
 * The indices in ``matches`` (from matchAll over ``piece``, in order) of the
 * words that conversion to Cyrillic keeps as Roman numerals: a word that is
 * one on its own (isRomanNumeral), and the members of a series of two or more
 * of which one is, unless the word after the series begins with harf or
 * tovush, when only the members of two letters or more are kept and every
 * one letter is a letter (see __init__.py, _roman_numerals). Linear in the
 * length of the piece. The characters beside a word here are one UTF-16 unit each: only
 * ".", the spaces, the hyphens and dashes and "," count. DXX and MXX are
 * abbreviations (0.16.0), MIX and DIV words (0.19.0), and numerals only before
 * a word such as yil or in a series with a numeral that is none. The last of a
 * series may have a suffix (I–IIIda; 0.19.0).
 */
function romanNumerals(piece, matches) {
  const count = matches.length;
  const end = (i) => matches[i].index + matches[i][0].length;
  const between = (i, j) => piece.slice(end(i), matches[j].index);
  const after = (i) => piece.slice(end(i), end(i) + 1);
  const following = (i) => (i + 1 < count && BEFORE_FOLLOWING.has(between(i, i + 1)) ? matches[i + 1][0] : "");
  const alone = (i) => {
    const word = matches[i][0];
    if (word.length !== 1) return isRomanNumeral(word, after(i)) && !numeralAbbreviation(word, following(i));
    const before = i > 0 && ONE_SPACE.has(between(i - 1, i)) ? matches[i - 1][0] : "";
    return isRomanNumeral(word, after(i), before, following(i));
  };
  const member = (i) => romanSeriesMember(matches[i][0], after(i));
  const suffixed = (i) => romanNumeralSuffix(matches[i][0]) !== null;
  const linked = (i, allowed) => {
    if (i + 1 < count && SERIES_LINKS.has(between(i, i + 1)) && allowed(i + 1)) return i + 1;
    if (
      i + 2 < count &&
      SERIES_WORDS.has(matches[i + 1][0].toLowerCase()) &&
      ONE_SPACE.has(between(i, i + 1)) &&
      ONE_SPACE.has(between(i + 1, i + 2)) &&
      allowed(i + 2)
    ) {
      return i + 2;
    }
    return null;
  };

  const kept = new Set();
  let i = 0;
  while (i < count) {
    const series = [i];
    if (member(i)) {
      for (let link = linked(i, member); link !== null; link = linked(link, member)) series.push(link);
      // I–IIIda: the word with the suffix is a numeral, and is read on its own;
      // it makes the members before it numerals (0.19.0).
      if (linked(series.at(-1), suffixed) !== null) {
        for (const k of series) kept.add(k);
        i = series.at(-1) + 1;
        continue;
      }
    }
    if (series.length === 1) {
      if (alone(i)) kept.add(i);
    } else if (namesALetter(following(series.at(-1)))) {
      for (const k of series) if (matches[k][0].length > 1 && !numeralAbbreviation(matches[k][0])) kept.add(k);
    } else if (series.some(alone)) {
      for (const k of series) kept.add(k);
    }
    i = series.at(-1) + 1;
  }
  return kept;
}

/**
 * True if ``rest``, what follows ``name``, the last word of a name, in a word
 * read in ``script``, is Uzbek suffixes (STEM_ENDINGS; STEM_SUFFIXES until
 * 0.17.1): in lowercase, or in capitals after a name in capitals; -ga is -ka
 * after a k (0.15.0; see __init__.py, _name_suffix; 0.8.0).
 */
function nameSuffix(name, rest, capitals, script) {
  if (!(isLowerText(rest) || (capitals && isUpperText(rest)))) return false;
  let lower = canonicalizeMarks(rest.toLowerCase());
  if (script === LATIN_2026) lower = latin2026WordTo1995(lower);
  return stemEndings((name.at(-1).toLowerCase() + lower).replaceAll("kka", "kga"), 1);
}

const MARKS_AT_START_RE = new RegExp(`^[${escapeRegExp(APOSTROPHE_VARIANTS.join(""))}]+`, "u");

/**
 * The words of ``piece`` (``matches``, in order) that are a name of ``table``
 * (Lexicon.nameForms, 0.8.0): a Map index -> [cyrillic, rest], the Cyrillic of
 * the word of the name and the suffixes after it, for the last word only (see
 * __init__.py, _proper_names). A name is found whole, its words read as Latin,
 * as the table writes it or in capitals, with its separators; as latin_2026
 * writes it when its first word is read as latin_2026 (0.9.0); the names of
 * more words are tried first. One may lose its final ь before a suffix
 * (Lexicon.nameBeforeSuffix, 0.15.0), and a mark between the two is dropped
 * (Botsvanaʼga -> Ботсванага, 0.19.0).
 */
function properNames(piece, matches, table, sourceOf) {
  const found = new Map();
  const count = matches.length;
  const end = (k) => matches[k].index + matches[k][0].length;
  let i = 0;
  while (i < count) {
    let size = 0;
    const script = sourceOf(matches[i][0]) === LATIN_2026 ? LATIN_2026 : LATIN_1995;
    for (const [words, separators, cyrillic, capitals] of table.nameForms(matches[i][0][0], script)) {
      const n = words.length;
      if (i + n > count || !matches[i][0].startsWith(words[0])) continue;
      const group = matches.slice(i, i + n).map((match) => match[0]);
      if (group.slice(0, -1).some((word, k) => word !== words[k]) || !group[n - 1].startsWith(words[n - 1])) continue;
      let apart = false;
      for (let k = i; k < i + n - 1; k++) {
        if (piece.slice(end(k), matches[k + 1].index) !== separators[k - i]) apart = true;
      }
      if (apart || group.some((word) => sourceOf(word) === CYRILLIC)) continue;
      const after = group[n - 1].slice(words[n - 1].length);
      const rest = after.replace(MARKS_AT_START_RE, "");
      if (after && !nameSuffix(words[n - 1], rest, capitals, sourceOf(group[n - 1]))) continue;
      for (let k = 0; k < n - 1; k++) found.set(i + k, [applyCase(group[k], cyrillic[k]), ""]);
      const last = rest ? table.nameBeforeSuffix(cyrillic) : cyrillic[n - 1];
      found.set(i + n - 1, [applyCase(words[n - 1], last), rest]);
      size = n;
      break;
    }
    i += size || 1;
  }
  return found;
}

/**
 * Convert ``text`` from one orthography to another. ``source`` is "auto" (the
 * default: each word is read in the orthography it shows) or one of SCRIPTS or
 * a language tag; so is ``target`` (default latin_2026). options.protect is
 * true (the default), false or a Protect. options.lexicon is the table of
 * stems for Latin -> Cyrillic, ``lexicon`` from "akademtranslit/lexicon"
 * (Python's default, lexicon=True), or undefined, null or false for the
 * rules alone (the default here, Python's lexicon=False). options.fold
 * (0.8.0), options.skipRussian (0.9.0; Python's skip_russian, 0.8.0) and
 * options.dates (0.9.0; true, the default, or false to keep the separator of
 * a date as the source has it) are as Python's fold, skip_russian and dates;
 * so is options.skipEnglish (0.11.0), Python's skip_english.
 */
export function convert(text, source = "auto", target = LATIN_2026, options = undefined) {
  requireString(text, "text", "convert");
  const read = readArguments(source, target, options, "convert");
  return convertText(text, read.source, read.target, read.settings, read.table, true, read);
}

/**
 * convert() a piece at a time, with how sure each piece is (0.9.0; Python's
 * convert_detailed, 0.8.0): an array of Word, one for each word, protected
 * span and text between them, whose results join to convert() with the same
 * arguments; start and end count code points, as Python's do.
 */
export function convertDetailed(text, source = "auto", target = LATIN_2026, options = undefined) {
  requireString(text, "text", "convertDetailed");
  const read = readArguments(source, target, options, "convertDetailed");
  const records = [];
  convertText(text, read.source, read.target, read.settings, read.table, true, { ...read, records });
  const cp = codePointIndexer(text);
  return records.map((item) => makeWord(text, cp, item));
}

/** The arguments of convert() and convertDetailed(), read (__init__.py's _arguments). */
export function readArguments(source, target, options, where) {
  const {
    protect = true,
    lexicon,
    fold = false,
    skipRussian = false,
    skipEnglish = false,
    dates: writeDates = true,
  } = readOptions(options, ["protect", "lexicon", "fold", "skipRussian", "skipEnglish", "dates"], where);
  if (!SCRIPTS.includes(source) && source !== "auto") {
    source = orthography(source, `unknown source script: ${repr(source)}; expected one of ${SCRIPTS_REPR} or 'auto'`);
  }
  if (!SCRIPTS.includes(target)) {
    target = orthography(target, `unknown target script: ${repr(target)}; expected one of ${SCRIPTS_REPR}`);
  }
  return {
    source,
    target,
    settings: settingsFor(protect),
    table: resolveLexicon(lexicon, where),
    fold: readFold(fold),
    skipRussian: readSkipRussian(skipRussian),
    skipEnglish: readSkipEnglish(skipEnglish),
    writeDates: readDates(writeDates),
  };
}

/** The fold option (0.8.0): true or false, as Python's fold=True or False. */
function readFold(fold) {
  if (fold === true || fold === false) return fold;
  throw new TypeError(`fold must be true or false, not ${repr(fold)}`);
}

/** The skipRussian option (0.9.0): true or false, as Python's skip_russian=True or False. */
function readSkipRussian(skipRussian) {
  if (skipRussian === true || skipRussian === false) return skipRussian;
  throw new TypeError(`skipRussian must be true or false, not ${repr(skipRussian)}`);
}

/** The skipEnglish option (0.11.0): true or false, as Python's skip_english=True or False. */
function readSkipEnglish(skipEnglish) {
  if (skipEnglish === true || skipEnglish === false) return skipEnglish;
  throw new TypeError(`skipEnglish must be true or false, not ${repr(skipEnglish)}`);
}

/** The dates option (0.9.0): true or false, as Python's dates=True or False. */
function readDates(writeDates) {
  if (writeDates === true || writeDates === false) return writeDates;
  throw new TypeError(`dates must be true or false, not ${repr(writeDates)}`);
}

// The kinds of a span of russianSpans that skipRussian keeps as it is, and of
// one of englishSpans that skipEnglish keeps (__init__.py, RUSSIAN, ENGLISH),
// and the reason convertDetailed gives for their words.
const RUSSIAN = "russian";
export const ENGLISH = "english";
const SKIPPED = new Map([
  [RUSSIAN, RUSSIAN_SKIPPED],
  [ENGLISH, ENGLISH_SKIPPED],
]);

/**
 * ``spanList``, the pieces of spans(), with each of ``passages`` ([start,
 * end] UTF-16 pairs in order, none over another) cut out of the unprotected
 * ones as a piece of the kind ``passageKind``, RUSSIAN or ENGLISH
 * (__init__.py, _without_passages). Linear in the number of both.
 */
export function withoutPassages(spanList, passages, passageKind) {
  if (!passages.length) return spanList;
  const out = [];
  let first = 0;
  for (let [a, b, kind] of spanList) {
    if (kind !== null) {
      out.push([a, b, kind]);
      continue;
    }
    while (first < passages.length && passages[first][1] <= a) first += 1;
    for (let n = first; n < passages.length && passages[n][0] < b; n++) {
      const start = Math.max(passages[n][0], a);
      const end = Math.min(passages[n][1], b);
      if (a < start) out.push([a, start, null]);
      out.push([start, end, passageKind]);
      a = end;
    }
    if (a < b) out.push([a, b, null]);
  }
  return out;
}

/**
 * A piece between the protected spans as convert() reads it: NFC, then
 * foldHomoglyphs with ``fold``. ``before`` is the end of what comes before it.
 */
function unprotected(piece, fold, before) {
  piece = piece.normalize("NFC");
  return fold ? folded(piece, before) : piece;
}

/**
 * convert() with its arguments read (__init__.py's _convert_text): ``source``
 * "auto" or one of SCRIPTS, ``target`` one of them, ``settings`` a Protect,
 * ``table`` a Lexicon or null. ``keepForeign`` keeps a word with a letter that
 * Uzbek Latin does not have (foreignWord: c, w, ó...), read as Latin, as it is
 * (0.5.0), and, when ``source`` is latin_1995, a word with a letter the 1995
 * alphabet has not (foreignInLatin1995: ö ğ ş ç and their other forms; 0.9.0);
 * validate() passes false. The last argument holds the rest:
 * ``fold`` runs foldHomoglyphs on the text between the protected spans
 * (0.8.0); ``skipRussian`` keeps the passages of russianSpans as they are
 * when ``source`` is Cyrillic or "auto", ``writeDates``, the option dates,
 * runs dates() on each converted piece (false does not), and ``records``, an
 * array or null, gets the records of convertDetailed, in UTF-16 offsets,
 * whose results join to the output (all 0.9.0); ``skipEnglish`` keeps the
 * passages of englishSpans from any source, after the Russian ones: what is
 * in both is Russian (0.11.0). ``transforms``, orthography -> steps() of it,
 * and ``cyrillicNotes`` are given by documents.js, which converts many short
 * texts and keeps what they give for a word (0.11.0). ``before`` is the end of
 * what comes before ``text``, which checks.js gives for one word
 * (technicalAbbreviation; 0.12.0).
 */
export function convertText(
  text,
  source,
  target,
  settings,
  table,
  keepForeign,
  {
    fold = false,
    skipRussian = false,
    skipEnglish = false,
    writeDates = true,
    records = null,
    transforms = Object.fromEntries(SCRIPTS.map((script) => [script, steps(script, target, table)])),
    cyrillicNotes = toCyrillicNotes,
    before = "",
  } = {},
) {
  if (!text) return text;

  // Protected spans come out as they are; the text between them is composed
  // (NFC), with fold written in one alphabet a word at a time, and converted,
  // and only it decides the orthography. Russian passages are cut out like
  // protected spans with skipRussian, and English ones with skipEnglish.
  let spanList = spans(text, settings);
  if (skipRussian && (source === CYRILLIC || source === "auto")) {
    spanList = withoutPassages(spanList, russianSpansUnits(text), RUSSIAN);
  }
  if (skipEnglish) spanList = withoutPassages(spanList, englishSpansUnits(text), ENGLISH);
  const pieces = spanList.map(([a, b, kind]) =>
    kind !== null
      ? [text.slice(a, b), kind]
      : [unprotected(text.slice(a, b), fold, a ? text.slice(Math.max(a - REACH, 0), a) : before), null],
  );
  let sourceOf;
  if (source === "auto") {
    const sources = autoSources(
      pieces.filter(([, kind]) => kind === null).map(([piece]) => piece),
      target,
    );
    sourceOf = (word) => sources.get(word);
  } else {
    sourceOf = () => source;
  }
  const toCyrillic = target === CYRILLIC;
  // The official names of the table, before its stems and the rules (0.8.0).
  const names = toCyrillic && table !== null && table.names.length > 0;
  // Read from latin_1995 (not auto), a word with a letter the 1995 alphabet has
  // not -- ö ğ ş ç and their other forms -- is foreign too (0.9.0).
  const not1995 = source === LATIN_1995;
  // True if ``word``, read in ``script``, comes out as it is: read as Latin and
  // foreign (keepForeign; __init__.py, _foreign).
  const isForeign = (word, script) =>
    keepForeign && script !== CYRILLIC && (foreignWord(word) || (not1995 && foreignInLatin1995(word)));
  // [output, ruled]: the word converted, and whether the rules and the table
  // wrote it (mapWord), not one of the rules for whole words (__init__.py, _word).
  // ``left`` is the end of what comes before the piece.
  const convertWord = (piece, match, numeral, left) => {
    const word = match[0];
    const script = sourceOf(word);
    const technical = technicalAbbreviation(word, script, piece, match.index + word.length, left);
    if (technical !== null) {
      // PDF, and PDFga: the abbreviation stays, the suffix is converted
      // (0.12.0), unless it has a letter Uzbek does not have. The 2026 alphabet
      // has no ʻ: the mark of PNG'ga is ʼ there. Cyrillic has no mark after
      // iPhone and CRM (0.19.0).
      const [name, suffix] = technical;
      let stays = name;
      if (target === LATIN_2026) stays = name.replaceAll(TURNED_COMMA, TUTUQ);
      else if (suffix && toCyrillic && script !== CYRILLIC) stays = keptInCyrillic(name);
      const plain = suffix === "" || isForeign(suffix, script);
      return [stays + (plain ? suffix : mapWord(suffix, transforms[script])), false];
    }
    // 50 Hz and 50 Гц, and kVt anywhere: a unit of the table (0.19.0).
    const unit = unitOfMeasurement(word, script, target, piece, match.index, left);
    if (unit !== null) return [unit[0] + (unit[1] ? mapWord(unit[1], transforms[script]) : ""), false];
    // YTT, and YTTlar: the table has the abbreviation, the suffix is converted
    // (0.16.0). DXX may be a numeral: DXX yil.
    const listed = numeral ? null : uzbekAbbreviation(word, script, target);
    if (listed !== null && !isForeign(word, script)) {
      return [listed[0] + (listed[1] ? mapWord(listed[1], transforms[script]) : ""), false];
    }
    if ((script === CYRILLIC) !== toCyrillic) {
      // The e of е-илова, e-ilova, read in the other script (0.4.0).
      const loneE = (script === CYRILLIC ? E_PREFIX_TO_LATIN : E_PREFIX_TO_CYRILLIC).get(word);
      if (loneE !== undefined && ePrefix(piece, match.index + word.length)) return [loneE, false];
    }
    if (toCyrillic && script !== CYRILLIC) {
      // The rules that need the whole word as it stands, and the text around
      // it: a Roman numeral (numeral, from romanNumerals) stays as it is; so
      // does one of two letters or more, I, V and X only, before a suffix, which
      // is converted (0.5.0).
      if (numeral) return [word, false];
      const suffixed = romanNumeralSuffix(word);
      if (suffixed !== null) return [suffixed[0] + mapWord(suffixed[1], transforms[script]), false];
      if (isForeign(word, script)) return [word, false];
      // Any other abbreviation (0.16.0): AQSh'ga has no mark in Cyrillic, and the
      // TS of RTS is ТС.
      const plain = withoutSuffixMark(word, script);
      return [monthSoftSign(plain, capitalsWithTs(plain, mapWord(plain, transforms[script]), script, table)), true];
    }
    // A word with c, w or another letter Uzbek does not have, read as Latin, is
    // not Uzbek (0.5.0); nor, read from latin_1995, one with a letter the 1995
    // alphabet has not (0.9.0).
    if (isForeign(word, script)) return [word, false];
    return [mapWord(word, transforms[script]), true];
  };
  // mapWord canonicalises the marks even when there are no steps. Then dates:
  // the separator after the number of a year or a day of the month, before a
  // word read in the other script; crossed holds where those words start in
  // the converted piece (UTF-16 offsets, as dates() reads them).
  // A quote that closes a word after o or g, from Latin and auto (0.8.0); to
  // Cyrillic, a closing ʻ or ʼ is written by the mark that opens the word
  // (0.9.0): mark is the closing quote of the word before as Cyrillic writes
  // it, the first character of the text after it.
  // segments, an array or null, gets [match, word, named, ruled] for each word,
  // for convertDetailed.
  const closing = source !== CYRILLIC;
  const closingMarks = closing && toCyrillic;
  const convertPiece = (piece, left, segments = null) => {
    let converted = "";
    const crossed = new Set();
    let last = 0;
    let mark = null;
    const closes = closingQuotes(piece);
    const matches = words(piece, closing);
    const numerals = toCyrillic ? romanNumerals(piece, matches) : new Set();
    const named = names ? properNames(piece, matches, table, sourceOf) : new Map();
    for (const [index, match] of matches.entries()) {
      let between = piece.slice(last, match.index);
      if (mark !== null) {
        between = mark + between.slice(1);
        mark = null;
      }
      if ((sourceOf(match[0]) === CYRILLIC) !== toCyrillic) crossed.add(converted.length + between.length);
      let word;
      let ruled = false;
      if (named.has(index)) {
        const [cyrillic, rest] = named.get(index);
        word = cyrillic + (rest ? mapWord(rest, transforms[sourceOf(match[0])]) : "");
      } else {
        [word, ruled] = convertWord(piece, match, numerals.has(index), left);
      }
      converted += between + word;
      last = match.index + match[0].length;
      if (segments !== null) segments.push([match, word, named.has(index), ruled]);
      if (closingMarks && last < piece.length && closes(match.index, last + 1)) {
        // The character before the word is the opening mark of a quote of one word; a
        // closing ʻ or ʼ of several words pairs only with the same ʻ or ʼ (QUOTE_PAIRS),
        // which stays, as it does here (0.9.0).
        mark = cyrillicClosingMark(piece[match.index - 1], piece[last]);
      }
    }
    let tail = piece.slice(last);
    if (mark !== null) tail = mark + tail.slice(1);
    converted += tail;
    return writeDates ? dates(converted, target, crossed) : converted;
  };

  // What comes before each piece, for a part beside a protected abbreviation: MP3/AB.
  const leftOf = (n) => (n > 0 ? pieces[n - 1][0].slice(-REACH) : before);
  if (records === null) {
    let out = "";
    for (const [n, [piece, kind]] of pieces.entries()) out += kind !== null ? piece : convertPiece(piece, leftOf(n));
    return out;
  }

  // convertDetailed: the same conversion, a record for each word and for the
  // text between words, cut from the converted text (__init__.py).

  // A word converted as one word read in ``script``, as convertWord's rules
  // and table convert it: the reading of a closing quote as oʻ or gʻ.
  const otherReading = (word, script) => {
    if (isForeign(word, script)) return word;
    const converted = mapWord(word, transforms[script]);
    return toCyrillic && script !== CYRILLIC ? monthSoftSign(word, converted) : converted;
  };

  // The reasons and the other forms of one word (see REASONS).
  const notes = (match, isName, ruled, composed) => {
    const word = match[0];
    const script = sourceOf(word);
    let reasons = new Set();
    let alternatives = [];
    if (fold && composed.slice(match.index, match.index + word.length) !== word) reasons.add(HOMOGLYPH_FOLDED);
    if (isName) {
      reasons.add(PROPER_NAME);
    } else if (script !== CYRILLIC) {
      if (foreignLetter(word, match.input, match.index)) reasons.add(FOREIGN_LETTER_C_W);
      if (toCyrillic && ruled) {
        let more;
        const plain = withoutSuffixMark(word, script);
        [more, alternatives] = cyrillicNotes(plain, script, table);
        reasons = new Set([...reasons, ...more]);
        // The other form of РТС, which capitalsWithTs() wrote, is РЦ (0.16.0).
        if (more.has(TS_SPLIT)) alternatives = [otherReading(plain, script), ...alternatives];
      }
    } else if (!toCyrillic && softSignLost(word)) {
      reasons.add(SOFT_SIGN_LOST);
    }
    return [reasons, alternatives];
  };

  // The records of the piece text[a:b], read as ``piece`` (NFC, folded) and
  // converted to ``converted``, with ``segments`` from convertPiece.
  const pieceRecords = (a, b, piece, converted, segments) => {
    const composed = fold ? text.slice(a, b).normalize("NFC") : piece;
    const closes = closingQuotes(piece);
    const local = [];
    let last = 0;
    let size = 0;
    for (const [match, word, isName, ruled] of segments) {
      const start = match.index;
      const end = start + match[0].length;
      if (start > last) {
        local.push([last, start, converted.slice(size, size + start - last), new Set(), []]);
        size += start - last;
      }
      const [reasons, alternatives] = notes(match, isName, ruled, composed);
      local.push([start, end, converted.slice(size, size + word.length), reasons, alternatives]);
      size += word.length;
      last = end;
      if (closing && end < piece.length && closes(start, end + 1)) {
        // The closing mark goes with the word: its other reading is oʻ or gʻ.
        // The other forms end in the mark as the result writes it.
        const mark = piece[end];
        const item = local.at(-1);
        item[1] += 1;
        item[2] += converted[size];
        item[4] = [otherReading(match[0] + mark, sourceOf(match[0])), ...item[4].map((other) => other + converted[size])];
        item[3].add(CLOSING_QUOTE);
        size += 1;
        last = end + 1;
      } else if (sourceOf(match[0]) !== CYRILLIC) {
        if (word === match[0] || isName) continue;
        const reach = codeOrAbbreviation(piece, start, text.slice(Math.max(a - 2, 0), a), text.slice(b, b + 1));
        if (reach === null) continue;
        // SH-200, one record: the letters may be the code of a model, which
        // stays, or an abbreviation (0.18.0).
        const item = local.at(-1);
        item[1] = reach;
        item[2] += converted.slice(size, size + reach - end);
        item[3].add(CODE_OR_ABBREVIATION);
        item[4].push(composed.slice(start, reach));
        size += reach - end;
        last = reach;
      } else if (!toCyrillic && nameWithTs(match[0], piece.slice(end, end + 1)) && word[0] === "S") {
        // Цой, Tsoy in the documents of some; with the dot of an initial (0.18.0).
        const dot = end - start === 1 ? "." : "";
        const item = local.at(-1);
        item[1] += dot.length;
        item[2] += dot;
        item[3].add(NAME_WITH_TS);
        item[4].push((word.length > 1 && isUpperText(word) ? "TS" : "Ts") + word.slice(1) + dot);
        size += dot.length;
        last = end + dot.length;
      }
    }
    if (last < piece.length) local.push([last, piece.length, converted.slice(size), new Set(), []]);
    return joined(local, nfcBounds(text.slice(a, b), piece), a);
  };

  let out = "";
  spanList.forEach(([a, b, kind], n) => {
    const piece = pieces[n][0];
    let converted;
    let more;
    if (kind === null) {
      const segments = [];
      converted = convertPiece(piece, leftOf(n), segments);
      more = pieceRecords(a, b, piece, converted, segments);
    } else {
      converted = piece;
      more = kept(text, a, b, SKIPPED.get(kind));
    }
    // Not records.push(...more): a long piece has more records than a call may
    // have arguments (0.11.0).
    for (const item of more) records.push(item);
    out += converted;
  });
  return out;
}

/** Convert ``text`` to Latin, in ``variant`` (default latin_2026, or a tag for one). */
export function toLatin(text, variant = LATIN_2026, options = undefined) {
  requireString(text, "text", "toLatin");
  const {
    protect = true,
    fold = false,
    skipRussian = false,
    skipEnglish = false,
    dates: writeDates = true,
  } = readOptions(options, ["protect", "fold", "skipRussian", "skipEnglish", "dates"], "toLatin");
  if (variant !== LATIN_1995 && variant !== LATIN_2026) {
    const unknown = `unknown Latin variant: ${repr(variant)}; expected 'latin_1995' or 'latin_2026'`;
    if (SCRIPTS.includes(variant)) throw new RangeError(unknown);
    const script = orthography(variant, unknown);
    if (script !== LATIN_1995 && script !== LATIN_2026) {
      throw new RangeError(
        `${repr(variant)} names ${repr(script)}, not a Latin orthography; ` +
          "expected 'latin_1995' or 'latin_2026', or a tag for one of them",
      );
    }
    variant = script;
  }
  return convert(text, "auto", variant, { protect, fold, skipRussian, skipEnglish, dates: writeDates });
}

/** Convert ``text`` to Cyrillic from either Latin orthography (options as for convert(); no skipRussian). */
export function toCyrillic(text, options = undefined) {
  requireString(text, "text", "toCyrillic");
  const {
    protect = true,
    lexicon,
    fold = false,
    skipEnglish = false,
    dates: writeDates = true,
  } = readOptions(options, ["protect", "lexicon", "fold", "skipEnglish", "dates"], "toCyrillic");
  return convert(text, "auto", CYRILLIC, {
    protect,
    lexicon: resolveLexicon(lexicon, "toCyrillic"),
    fold,
    skipEnglish,
    dates: writeDates,
  });
}

/**
 * Convert the name of a person, which is not read as a text is (0.12.0; see
 * __init__.py, convert_name): the listed Russian names begin with Е in
 * Cyrillic and have their ь (0.13.0), a mark before a word is dropped, one
 * letter is an initial, PhD, DSc, MD and MBA stay, the names of KNOWN_NAMES are
 * written as it has them (0.15.0), and nothing is protected or looked up in the
 * table of stems. No options.
 */
export function convertName(name, source = "auto", target = LATIN_2026) {
  requireString(name, "name", "convertName");
  ({ source, target } = readArguments(source, target, { protect: false }, "convertName"));
  const text = name.normalize("NFC");
  const sources = source === "auto" ? autoSources([text], target) : new Map();
  const transforms = Object.fromEntries(
    SCRIPTS.map((script) => [script, steps(script, target, null, nameWordToCyrillic)]),
  );
  const pieces = nameWords(text, source !== CYRILLIC);
  // Marsel, Nyu-York: the names that a table has whole (0.15.0).
  const matches = pieces.map(([, match]) => match).filter((match) => match !== null);
  const sourceOf = (word) => sources.get(word) ?? source;
  const known = target === CYRILLIC ? properNames(text, matches, knownNames(), sourceOf) : new Map();
  const convertWord = (index, word) => {
    const script = sourceOf(word);
    if (known.has(index)) {
      const [cyrillic, rest] = known.get(index);
      return cyrillic + (rest ? mapWord(rest, transforms[script]) : "");
    }
    if (script === CYRILLIC) return mapWord(word, transforms[script]);
    const kept = target === CYRILLIC ? (nameDegree(word) ?? nameNumeral(word)) : null;
    if (kept !== null) return kept[0] + mapWord(kept[1], transforms[script]);
    if (foreignWord(word) || (source === LATIN_1995 && foreignInLatin1995(word))) return word;
    const converted = mapWord(word, transforms[script]);
    return target === CYRILLIC ? nameSoftSign(word, converted) : converted;
  };
  return pieces.map(([between, match], index) => between + (match === null ? "" : convertWord(index, match[0]))).join("");
}

let known = null;

/** KNOWN_NAMES alone, no stems, each found in any case, for convertName() (0.15.0; Python's known_names). */
function knownNames() {
  known ??= new Lexicon("", "known names", [], KNOWN_NAMES.map((name) => name.map((word) => word.toLowerCase())));
  return known;
}

const NO_MARKS_RE = new RegExp("[" + escapeRegExp(APOSTROPHE_VARIANTS.join("")) + "]", "gu");
const ASCII_CAPITAL_FORMS = new Map(ASCII_CAPITALS.map(([letter, ...forms]) => [letter, forms]));

/** Write capital Ş and Ç by the characters around them (see ASCII_CAPITALS). */
function asciiCapitals(text) {
  if (![...ASCII_CAPITAL_FORMS.keys()].some((letter) => text.includes(letter))) return text;
  // Code points: a neighbour outside the BMP (U+1D400 is a capital) is one
  // character to Python.
  const chars = Array.from(text);
  let out = "";
  for (let i = 0; i < chars.length; i++) {
    const forms = ASCII_CAPITAL_FORMS.get(chars[i]);
    if (forms === undefined) {
      out += chars[i];
      continue;
    }
    const besideACapital = (i > 0 && isUpper(chars[i - 1])) || (i + 1 < chars.length && isUpper(chars[i + 1]));
    out += besideACapital ? forms[0] : forms[1];
  }
  return out;
}

/** Write ``text`` in ASCII, for names and logins (see __init__.py, to_ascii). */
export function toAscii(text) {
  requireString(text, "text", "toAscii");
  text = toLatin(text, LATIN_1995);
  if (!text) return text;
  for (const [letter, asciiForm] of ASCII_SCHEME) text = text.replaceAll(letter, asciiForm);
  text = asciiCapitals(text);
  // Before NFKD, which makes U+2011 U+2010 HYPHEN, not ASCII.
  text = text.replaceAll("\u{2011}", "-");
  return asciiLetters(text.replace(NO_MARKS_RE, ""));
}
