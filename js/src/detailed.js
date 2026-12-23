// What conversion did to each word, and how sure it is (0.9.0; Python 0.8.0).
// A port of src/akademtranslit/detailed.py; the docstrings there are the
// documentation. convertDetailed() in convert.js uses it.
//
// The records are made in UTF-16 offsets of the text, as convert() cuts it,
// and given in code points (Word), as Python gives them.

import {
  FOREIGN_LETTER_RE,
  canonicalizeMarks,
  caseMask,
  latin2026WordTo1995,
  lexiconParts,
  mapWord,
  monthSoftSign,
  unitStarts,
  words,
} from "./rules.js";
import { LATIN_2026, TURNED_COMMA } from "./tables.js";
import { isCombining } from "./unicode.js";

// --- the reasons -------------------------------------------------------------------------

export const LEXICON = "lexicon";
export const PROPER_NAME = "proper-name";
export const PROTECTED = "protected";
export const RUSSIAN_SKIPPED = "russian-skipped";
export const ENGLISH_SKIPPED = "english-skipped";
export const HOMOGLYPH_FOLDED = "homoglyph-folded";
export const CLOSING_QUOTE = "closing-quote";
export const TS_SPLIT = "ts-split";
export const SIYA_TSIYA = "siya-tsiya";
export const YE_AFTER_CONSONANT = "ye-after-consonant";
export const FOREIGN_LETTER_C_W = "foreign-letter-c-w";
export const SOFT_SIGN_LOST = "soft-sign-lost";

/** The reasons a Word may give, in the order it gives them (see detailed.py, REASONS). */
export const REASONS = Object.freeze([
  LEXICON,
  PROPER_NAME,
  PROTECTED,
  RUSSIAN_SKIPPED,
  ENGLISH_SKIPPED,
  HOMOGLYPH_FOLDED,
  CLOSING_QUOTE,
  TS_SPLIT,
  SIYA_TSIYA,
  YE_AFTER_CONSONANT,
  FOREIGN_LETTER_C_W,
  SOFT_SIGN_LOST,
]);

/** The reasons that make a word "ambiguous". */
export const AMBIGUOUS_REASONS = Object.freeze([CLOSING_QUOTE, TS_SPLIT, SIYA_TSIYA, YE_AFTER_CONSONANT, FOREIGN_LETTER_C_W]);
const AMBIGUOUS = new Set(AMBIGUOUS_REASONS);

/** "ambiguous" if one of ``reasons`` is, "certain" otherwise. */
export function confidence(reasons) {
  for (const reason of reasons) if (AMBIGUOUS.has(reason)) return "ambiguous";
  return "certain";
}

/** ``reasons``, each once, in the order of REASONS. */
function ordered(reasons) {
  const given = new Set(reasons);
  return REASONS.filter((reason) => given.has(reason));
}

// --- the record -------------------------------------------------------------------------------

/**
 * One piece of the text that convertDetailed() gives (Python's Word, a named
 * tuple): ``start`` and ``end`` in code points, as Python counts them;
 * ``source``, the piece; ``result``, what convert() writes for it;
 * ``confidence``, "certain" or "ambiguous"; ``reasons``, of REASONS, in their
 * order; ``alternatives``, the other forms ``result`` may have. Frozen, as
 * are its two arrays.
 */
export class Word {
  constructor(start, end, source, result, confidence, reasons, alternatives) {
    this.start = start;
    this.end = end;
    this.source = source;
    this.result = result;
    this.confidence = confidence;
    this.reasons = Object.freeze([...reasons]);
    this.alternatives = Object.freeze([...alternatives]);
    Object.freeze(this);
  }
}

/**
 * The Word of ``text.slice(start, end)`` (UTF-16 offsets), given with
 * ``cp``, a codePointIndexer of ``text``: its reasons in order, its
 * confidence, and its other forms each once, without ``result``.
 */
export function makeWord(text, cp, [start, end, result, reasons, alternatives]) {
  const others = [];
  for (const other of alternatives) if (other !== result && !others.includes(other)) others.push(other);
  return new Word(cp(start), cp(end), text.slice(start, end), result, confidence(reasons), ordered(reasons), others);
}

// --- what the rules did to a word ------------------------------------------------------------

// A ь that Latin does not write: not before о, where it is y.
const SOFT_SIGN_LOST_RE = /ь(?!о)/u;

// The other forms of the letters of each reason, in their order.
const OTHER_LETTERS = {
  [TS_SPLIT]: ["тс"],
  [SIYA_TSIYA]: ["ц"],
  [YE_AFTER_CONSONANT]: ["ъе", "ье"],
};

/**
 * True if the letter before word[i], a lowercase latin_1995 word, is a
 * consonant: a letter a-z but a e i o u y, or gʻ.
 */
function consonantBefore(word, i) {
  if (i === 0) return false;
  const before = word[i - 1];
  if (before === TURNED_COMMA) return word.slice(i - 2, i - 1) === "g";
  return before >= "a" && before <= "z" && !"aeiouy".includes(before);
}

/**
 * [used, notes, head, letters] for ``word``, a lowercase latin_1995 word
 * that the rules and ``lexicon`` (or null) write in Cyrillic (see
 * detailed.py, cyrillic_notes): notes is a Map from ts-split, siya-tsiya and
 * ye-after-consonant to the indices in ``letters`` of the letters the rules
 * wrote that way.
 */
function cyrillicNotes(word, lexicon) {
  const [head, letters, starts, used] = lexiconParts(word, lexicon);
  const notes = new Map();
  const note = (reason, k) => {
    if (!notes.has(reason)) notes.set(reason, []);
    notes.get(reason).push(k);
  };
  for (let k = 0; k < letters.length; k++) {
    const i = starts[k];
    const j = k + 1 < starts.length ? starts[k + 1] : word.length;
    const latin = word.slice(i, j);
    const cyrillic = letters[k];
    if (latin === "ts" && cyrillic === "ц") note(TS_SPLIT, k);
    else if (latin === "ye" && cyrillic === "е" && consonantBefore(word, i)) note(YE_AFTER_CONSONANT, k);
    else if (latin === "s" && cyrillic === "с" && word.startsWith("siya", i) && consonantBefore(word, i)) {
      note(SIYA_TSIYA, k);
    }
  }
  return [used, notes, head, letters];
}

/** The letter units of ``word``, as mapWord() converts them. */
function units(word) {
  if (word.toLowerCase() === word) return [word];
  const chars = Array.from(word);
  const starts = unitStarts(caseMask(chars));
  return starts.map((a, n) => chars.slice(a, n + 1 < starts.length ? starts[n + 1] : chars.length).join(""));
}

const same = (word) => word;

/**
 * [reasons, alternatives] of ``word``, read in ``script`` (a Latin
 * orthography), that convert() writes in Cyrillic by the rules and
 * ``lexicon`` (a Lexicon or null): a Set and an array (see detailed.py,
 * to_cyrillic_notes).
 */
export function toCyrillicNotes(word, script, lexicon) {
  const before = script === LATIN_2026 ? latin2026WordTo1995 : same;
  const reasons = new Set();
  for (const unit of units(word)) {
    const [used, notes] = cyrillicNotes(before(canonicalizeMarks(unit.toLowerCase())), lexicon);
    if (used) reasons.add(LEXICON);
    for (const reason of notes.keys()) reasons.add(reason);
  }
  const alternatives = [];
  for (const reason of [TS_SPLIT, SIYA_TSIYA, YE_AFTER_CONSONANT]) {
    if (!reasons.has(reason)) continue;
    for (const other of OTHER_LETTERS[reason]) {
      const transform = (unit) => {
        const [, notes, head, letters] = cyrillicNotes(before(unit), lexicon);
        const changed = [...letters];
        for (const k of notes.get(reason) ?? []) changed[k] = other;
        return head + changed.join("");
      };
      alternatives.push(monthSoftSign(word, mapWord(word, transform)));
    }
  }
  return [reasons, alternatives];
}

/** True if ``word``, read as Cyrillic, has a ь that Latin does not write. */
export function softSignLost(word) {
  return SOFT_SIGN_LOST_RE.test(word.toLowerCase());
}

/** True if ``word`` has c (not of ch) or w, in either case. */
export function foreignLetter(word) {
  return FOREIGN_LETTER_RE.test(word);
}

// --- the records ---------------------------------------------------------------------------
//
// A record before it is a Word: [start, end, result, reasons, alternatives],
// UTF-16 offsets, a Set and an array.

/**
 * The records of text[start:end], which conversion keeps as it is: a
 * protected span, one record; a Russian or an English passage, a record for
 * each word, with the reason ``skipped`` (RUSSIAN_SKIPPED or
 * ENGLISH_SKIPPED), and for the text between words.
 */
export function kept(text, start, end, skipped = null) {
  if (skipped === null) return [[start, end, text.slice(start, end), new Set([PROTECTED]), []]];
  const out = [];
  let last = start;
  for (const match of words(text.slice(start, end))) {
    const a = start + match.index;
    const b = a + match[0].length;
    if (a > last) out.push([last, a, text.slice(last, a), new Set(), []]);
    out.push([a, b, match[0], new Set([skipped]), []]);
    last = b;
  }
  if (last < end) out.push([last, end, text.slice(last, end), new Set(), []]);
  return out;
}

/**
 * Where ``piece`` -- ``original`` composed (NFC) and perhaps folded, which
 * keeps its length -- can be cut so that each part is the NFC of a part of
 * ``original``: a Map from offsets in ``piece`` to offsets in ``original``,
 * or null when NFC does not change ``original`` (see detailed.py,
 * nfc_bounds). UTF-16 offsets: the parts are made of code points, as
 * Python's, so the cut points are Python's.
 */
export function nfcBounds(original, piece) {
  const composed = original.normalize("NFC");
  if (composed === original) return null;
  const parts = [];
  for (const ch of original) {
    if (
      parts.length &&
      (isCombining(ch) ||
        (parts.at(-1) + ch).normalize("NFC") !== parts.at(-1).normalize("NFC") + ch.normalize("NFC"))
    ) {
      parts[parts.length - 1] += ch;
    } else {
      parts.push(ch);
    }
  }
  const bounds = new Map([[0, 0]]);
  let at = 0;
  let cut = 0;
  for (const part of parts) {
    at += part.normalize("NFC").length;
    cut += part.length;
    bounds.set(at, cut);
  }
  if (parts.map((part) => part.normalize("NFC")).join("") !== composed || piece.length !== composed.length) {
    return new Map([
      [0, 0],
      [piece.length, original.length],
    ]);
  }
  return bounds;
}

/**
 * The records of a piece of the text that starts at ``offset``, from
 * ``local``, records in the piece as conversion read it: with ``bounds``
 * (nfcBounds), the records between two cut points are joined into one, whose
 * other forms are each of theirs with the results of the others around it.
 */
export function joined(local, bounds, offset) {
  if (bounds === null) {
    return local.map(([a, b, result, reasons, others]) => [offset + a, offset + b, result, reasons, others]);
  }
  const out = [];
  let group = [];
  for (const item of local) {
    group.push(item);
    if (!bounds.has(item[1])) continue;
    const results = group.map((one) => one[2]);
    const reasons = new Set();
    for (const one of group) for (const reason of one[3]) reasons.add(reason);
    const others = [];
    group.forEach((one, i) => {
      const before = results.slice(0, i).join("");
      const after = results.slice(i + 1).join("");
      for (const other of one[4]) others.push(before + other + after);
    });
    out.push([offset + bounds.get(group[0][0]), offset + bounds.get(item[1]), results.join(""), reasons, others]);
    group = [];
  }
  return out;
}
