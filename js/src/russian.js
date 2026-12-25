// Russian passages in Cyrillic text (0.9.0; Python 0.8.0). A port of
// src/akademtranslit/russian.py; the docstrings there are the documentation.
//
// The passages are found in UTF-16 offsets, which convert() cuts the text
// with (russianSpansUnits); russianSpans() gives them in code points, as
// Python does. Every character the rules compare is in the BMP but the one
// after the end of a sentence, which is read as a code point.

import { CYRILLIC_WORD, wordClass, words } from "./rules.js";
import { codePointIndexer, isAlnum, isSpace, requireString } from "./unicode.js";

/**
 * The Russian function words that russianSpans() counts, in lowercase, sorted
 * by code point (Python's RUSSIAN_FUNCTION_WORDS, a frozenset).
 */
export const RUSSIAN_FUNCTION_WORDS = Object.freeze(
  "в во на и с со по для от из что как это не к о об при или но же бы ли его её их он она они мы вы я"
    .split(" ")
    .sort((a, b) => (a < b ? -1 : a > b ? 1 : 0)),
);
const FUNCTION_WORDS = new Set(RUSSIAN_FUNCTION_WORDS);

/** The Cyrillic words a passage must have to be read as Russian. */
export const MIN_WORDS = 3;

/** The distinct function words a passage without щ or ы must have. */
export const MIN_FUNCTION_WORDS = 2;

/** Frequent Uzbek words without ў қ ғ ҳ, in lowercase, that Russian does not have, sorted by code point (0.16.0). */
export const UZBEK_WORDS = Object.freeze(
  (
    // pronouns, particles, conjunctions, postpositions
    "ва ёки ёхуд аммо лекин чунки агар балки масалан яъни билан учун каби сингари кейин олдин аввал сари буён " +
    "бу шу ушбу мен сен биз сиз улар мени сени уни бизни сизни уларни менга сенга унга бизга сизга уларга " +
    "менда унда бизда сизда уларда мендан ундан биздан сиздан менинг сенинг унинг бунинг шунинг бунда шунда " +
    "бундан шундан бундай шундай шунингдек нима нега нечта нечанчи баъзи барча бари бошка айрим энг жуда яна " +
    "эди эдим эдик эдилар экан эмиш эмас эса эга деб деди дея дейди деган илтимос албатта хайр майли борми " +
    // numbers and time
    "бир икки уч беш олти етти саккиз минг битта иккита учта бешта олтита мингта биринчи иккинчи учинчи " +
    "бугун кеча эрта эртага эрталаб кечаси кечки йил йили йилда йилги йиллик кун куни кунда кунги соатда ойда " +
    "душанба сешанба чоршанба пайшанба шанба якшанба " +
    // adjectives and adverbs
    "янги эски катта кичик яхши ёмон чиройли баланд паст узун оппок арзон тоза тез секин кам баъзан доим " +
    "керак лозим зарур мумкин тайёр мавжуд миллий олий умумий " +
    // people, places, things
    "ота отам отаси онам онаси дада дадам ойим акам укам опам синглим бола одам одамлар аёл киши оила дустим " +
    "вилоят вилояти вилоятида маркази марказида тумани туманида тошкент тошкентда бухоро андижон жиззах " +
    "мактаб мактаби мактабда китоб китоби китобни дарс дарси дарсда дарсга уй уйи уйда уйга ишга ишда ишдан иши " +
    "нарх нархи нархлари эшик эшиги эшикни хат сув суви нон чой мева сабзавот дарё ёмгир бозор бозорда бозорга " +
    "вазири вазирлиги раиси кенгаши идораси хизмат хизмати ташкилоти корхонаси тили номи номли сони " +
    "бино биноси майдон майдони расм таржима тажриба бекор " +
    // of laws and documents
    "давлат амалга ташкил таълим таълими ошириш асосида тегишли иш ишлар ишлари ахборот таъминлаш мазкур жорий " +
    "фаолият фаолияти фаолиятини тартибда тартиби тартибга махсус назорат назорати жумладан ижтимоий ички кейинги " +
    "хорижий жисмоний назарда киритиш божхона тайёрлаш асосий тизими тизимини ижро баён ариза жалб ваколатли ягона " +
    "савдо илмий тиббий марказий саноат тадбиркорлик жами мактабгача таъмирлаш масъул доир иштирок самарали янада " +
    "яратиш оид маданият шахсий нисбатан давомида замонавий асосан мурожаат рухсат бартараф риоя ичида шартнома " +
    "сифатида мажбурий расмий эълон оммавий ёрдам мерос яшаш " +
    // verbs
    "олиб келиб бориб кириб кетиб етиб сотиб этиб бериб туриб юриб ишлаб бошлаб айтиб ёзиб очиб кутиб " +
    "олди келди кетди берди борди кирди этди турди тушди чекди очди ёзди ёпди айтди билди урди юрди ювди ошди тугади топди бажарди " +
    "олдим келдим бордим этдим олдик келдик бордик этдик " +
    "олинг келинг беринг боринг айтинг ёзинг кутинг олади келади беради боради киради туради юради этади " +
    "этиш олиш бериш бориш келиш ишлаш этган этилган берган олган келган борган ёзган турибди"
  )
    .split(" ")
    .sort((a, b) => (a < b ? -1 : a > b ? 1 : 0)),
);
const UZBEK = new Set(UZBEK_WORDS);

/** The ends of an Uzbek word that Russian words do not have, as a regular expression for a word in lowercase (0.16.0). */
export const UZBEK_ENDINGS =
  "^(?:.{2,}(?:лар(?:и|им|имиз|ингиз)?(?:ни|нинг|га|да|дан|даги)?|нинг|даги|[аи]диган|йдиган|ётган|япти|яптилар" +
  "|[иу]нгиз|[аий]миз|[аиу]сиз|изми|[бдклнт]ми|[злнтчш]ган|майди|[бзйклнрстчш]мади|тади|(?:ил|ин)(?:ди|ади)" +
  "|[аиу]лади|[нрш]лади|[аио]тди|[аиу]шди|[иуюё]рди|[аиоу][кпс]ди|изди|[аи]бди|[лнрт]дими|[лнт]дим|[аиу]рдим|[нрш]ладим" +
  "|[лртш]дик|[кмпстчш]да|увда|[дкпстчш]га|[клмнчш]дан|[оу]вчи|[аиу]рлик|чилик|(?:ил|ин|ан)син)" +
  "|.{3,}(?:лиги(?:ни|нинг|га|да|дан)?|[аиоу]си(?:ни|га|да|дан)|[зклмнрст]идан|ан(?:ди|ади)" +
  "|[тш]ириш|ланиш|ликка)" +
  "|.{4,}[рт]дан)$";

/** Russian words, and ends of them, that UZBEK_ENDINGS would read. */
export const NOT_UZBEK_ENDINGS = "(?:доллар|(?:тре|скри|кли|тю|спин|^ин|^пин|^кер)нинг|(?:супер|евро|мини)лиги|^наманган)$";

const UZBEK_END_RE = new RegExp(UZBEK_ENDINGS, "u");
const NOT_UZBEK_END_RE = new RegExp(NOT_UZBEK_ENDINGS, "u");

// The function words that are Uzbek words too: mother, horse, ten, trace.
const FUNCTION_WORDS_OF_BOTH = new Set(["она", "от", "он", "из"]);

// What ends a sentence, and a line: the line ends of str.splitlines().
export const SENTENCE_ENDS = new Set([".", "!", "?", "\u{2026}"]);
export const LINE_ENDS = new Set(["\n", "\r", "\x0B", "\x0C", "\x1C", "\x1D", "\x1E", "\x85", "\u{2028}", "\u{2029}"]);

// The quotes a passage may be in: « », „ “ and " ".
const QUOTE_PAIRS = new Map([
  ["\u{AB}", "\u{BB}"],
  ["\u{201E}", "\u{201C}"],
  ['"', '"'],
]);

const UZBEK_LETTERS_RE = /[ўқғҳЎҚҒҲ]/u;
const RUSSIAN_LETTERS_RE = /[щыЩЫ]/u;
const ANY_LETTER_RE = /\p{L}/u;

/**
 * The passages of ``text`` that look Russian, as [start, end] pairs in code
 * points, in order (see russian.py, russian_spans): sentences, and quotes in
 * a sentence, of three Cyrillic words or more, none of ў қ ғ ҳ, and two
 * different Russian function words, or щ or ы and no more Uzbek words than
 * function words (0.16.0). A heuristic, not language identification.
 */
export function russianSpans(text) {
  requireString(text, "text", "russianSpans");
  const spans = russianSpansUnits(text);
  if (!spans.length) return [];
  const cp = codePointIndexer(text);
  return spans.map(([a, b]) => [cp(a), cp(b)]);
}

/** russianSpans() in UTF-16 offsets, for convert()'s skipRussian. */
export function russianSpansUnits(text) {
  const spans = [];
  let start = 0;
  for (let i = 0; i < text.length; i++) {
    if (LINE_ENDS.has(text[i])) {
      for (const span of line(text, start, i)) spans.push(span);
      start = i + 1;
    }
  }
  for (const span of line(text, start, text.length)) spans.push(span);
  return spans;
}

/**
 * [open, close], the offsets of the marks of each quote in text[start:end]; a
 * quote inside another is part of it. ``pairs`` has the marks, opening ->
 * closing. Linear in the length: a closing mark not found once is not looked
 * for again, and none is looked for after ``end`` (0.11.0).
 */
export function quotes(text, start, end, pairs = QUOTE_PAIRS) {
  const piece = text.slice(start, end);
  const out = [];
  const missing = new Set();
  let i = 0;
  while (i < piece.length) {
    const close = pairs.get(piece[i]);
    if (close !== undefined && !missing.has(close)) {
      const j = piece.indexOf(close, i + 1);
      if (j !== -1) {
        out.push([start + i, start + j]);
        i = j + 1;
        continue;
      }
      missing.add(close);
    }
    i += 1;
  }
  return out;
}

/**
 * [start, end, inner] for each of ``sentences``, [start, end] in order: inner
 * has the ones of ``quoted``, in order, that are in it (russian.py,
 * _with_quotes).
 */
export function withQuotes(sentences, quoted) {
  let n = 0;
  return sentences.map(([a, b]) => {
    const inner = [];
    while (n < quoted.length && quoted[n][1] < b) inner.push(quoted[n++]);
    return [a, b, inner];
  });
}

/** The Russian passages of the line text[start:end]. */
function line(text, start, end) {
  const quoted = quotes(text, start, end);
  const closes = new Map(quoted);
  const sentences = [];
  let first = start;
  let i = start;
  while (i < end) {
    if (closes.has(i)) {
      i = closes.get(i) + 1;
      continue;
    }
    if (SENTENCE_ENDS.has(text[i])) {
      while (i < end && SENTENCE_ENDS.has(text[i])) i += 1;
      if (i === end || !isAlnum(String.fromCodePoint(text.codePointAt(i)))) {
        sentences.push([first, i]);
        first = i;
      }
      continue;
    }
    i += 1;
  }
  if (first < end) sentences.push([first, end]);
  const spans = [];
  for (const [a, b, inner] of withQuotes(sentences, quoted)) {
    const outside = [];
    let last = a;
    for (const [o, c] of inner) {
      outside.push([last, o + 1]);
      last = c;
    }
    outside.push([last, b]);
    if (russian(text, outside)) {
      // The sentence, but for a quote with an Uzbek letter.
      last = a;
      for (const [o, c] of inner) {
        if (UZBEK_LETTERS_RE.test(text.slice(o + 1, c))) {
          spans.push(...stripped(text, last, o + 1));
          last = c;
        }
      }
      spans.push(...stripped(text, last, b));
    } else {
      for (const [o, c] of inner) {
        if (russian(text, [[o + 1, c]])) spans.push(...stripped(text, o + 1, c));
      }
    }
  }
  return spans;
}

/** True if the parts [start, end] of ``text``, read together, look Russian. */
function russian(text, parts) {
  const found = [];
  let letters = false;
  for (const [a, b] of parts) {
    const piece = text.slice(a, b);
    if (UZBEK_LETTERS_RE.test(piece)) return false;
    letters ||= RUSSIAN_LETTERS_RE.test(piece);
    for (const match of words(piece)) if (wordClass(match[0]) === CYRILLIC_WORD) found.push(match[0]);
  }
  if (found.length < MIN_WORDS) return false;
  const lower = found.map((word) => word.toLowerCase());
  const distinct = [...new Set(lower)].filter((word) => FUNCTION_WORDS.has(word));
  if (distinct.length >= MIN_FUNCTION_WORDS) return true;
  return letters && lower.filter(uzbekWord).length <= distinct.filter((word) => !FUNCTION_WORDS_OF_BOTH.has(word)).length;
}

/** True if ``word``, in lowercase, is one of UZBEK_WORDS or ends as only an Uzbek word does (0.16.0). */
function uzbekWord(word) {
  return UZBEK.has(word) || (UZBEK_END_RE.test(word) && !NOT_UZBEK_END_RE.test(word));
}

/** [[start, end]] without the spaces at either end, or [] if text[start:end] has no letter (russian.py, _trimmed). */
export function stripped(text, start, end) {
  while (start < end && isSpace(text[start])) start += 1;
  while (end > start && isSpace(text[end - 1])) end -= 1;
  return ANY_LETTER_RE.test(text.slice(start, end)) ? [[start, end]] : [];
}
