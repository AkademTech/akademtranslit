// Syllables, and the places where a word may be divided at the end of a line
// (0.13.0). A port of src/akademtranslit/hyphenation.py; the rules and the
// reasons are in its docstrings.

import { settingsFor, spans } from "./protect.js";
import {
  canonicalizeMarks,
  CYRILLIC_WORD,
  cyrillicLettersToLatin1995,
  latin2026CanonicalWord,
  LATIN_2026_WORD,
  O_FORM_WORD,
  SH_CH_WORD,
  wordClass,
  words,
} from "./rules.js";
import { CYRILLIC_ALPHABET, LATIN_1995_ALPHABET, LATIN_2026_ALPHABET, REFORM_PAIRS, TUTUQ } from "./tables.js";
import { isCombining, readOptions, requireArgument, requireString, W_BODY } from "./unicode.js";

const SOFT_HYPHEN = "\u00ad";

export const VOWELS = new Set(["a", "e", "i", "o", "u", "o\u02bb"]);
const LETTERS_1995 = new Set([...LATIN_1995_ALPHABET, TUTUQ]);
const LETTERS_2026 = new Set([...LATIN_2026_ALPHABET, TUTUQ]);
const LETTERS_CYRILLIC = new Set(CYRILLIC_ALPHABET);
const TO_1995 = new Map([...REFORM_PAIRS].map(([old, ours]) => [ours, old]));

// The consonants that may stand before r or l at the beginning of a syllable.
const STOPS = new Set(["b", "p", "d", "t", "g", "k", "f", "v", "g\u02bb", "q", "x", "s", "z", "sh", "ch"]);
// How the suffixes -lar, -li, -lik, -lash, -lab, -lan, -la, -lim and -roq go
// on (Python's SUFFIX_STARTS); a dot is the end of the word.
const SUFFIX_STARTS = [
  "lar", "lash", "lab.", "labk",
  "lan.", "lana", "landi", "langa", "lang\u02bb", "lani", "lanm", "lansa", "lansi", "lantir", "lanu",
  "lagan", "lagich", "lagu", "lam.", "lama", "lamch", "lamd", "lamg", "lami", "laml", "lamn", "lamo", "lams",
  "lasa", "lasin", "latad", "latay", "latg", "latib", "latil", "latish", "latm", "latuv",
  "laya", "laydi", "laym", "layo", "layv",
  "li.", "licha", "lida.", "lidag", "lidan.", "liga.", "ligi", "lig\u02bb",
  "lik.", "likch", "likd", "likk", "likl", "likn", "liks", "lilar", "liligi", "lilik",
  "lim.", "limd", "limg", "limi", "liml", "limn", "limsh", "lini.", "lining.", "liq", "liroq", "lisi",
  "roq.", "roqb", "roqch", "roqd", "roql", "roqn", "roqq", "roqs", "roqsh",
];
// Where one of them is a part of a loanword: what comes before it, and how it
// begins (Python's NOT_SUFFIXES).
const NOT_SUFFIXES = [
  ["ag", "landi"], ["akk", "lam"], [".ap", "lana"], [".bub", "li"], ["dek", "lam"], ["dek", "lar"], ["df", "lam"],
  ["dip", "lam"], ["drav", "li"], [".dub", "li."], [".keg", "li"], ["komp", "lana"], ["ktak", "li"], ["p", "lan."],
  ["p", "lani."], ["pab", "li"], ["prok", "lam"], ["pub", "li"], ["rek", "lam"], [".rub", "li"], ["samb", "li"],
  ["sik", "li"],
];
const NOT_AFTER_S = new Set(["b", "d", "g", "g\u02bb", "j", "s", "z", "sh"]);
const HISSING = new Set(["s", "sh", "z"]);
const BEFORE_S = new Set(["p", "t", "k", "b", "d", "g"]);
const AFTER_STOP = new Set(["s", "z", "j"]);
const OTHER_PAIRS = new Set(["pt", "ft", "pn", "gn", "kn"]);

const WORD_CHAR_RE = new RegExp(`^[${W_BODY}]`, "u");
const INVISIBLE = new Set(["\u00ad", "\u200b", "\u200c", "\u200d", "\u2060", "\ufeff"]);

/** The letters of a lowercase word; with ``old``, sh and ch are one letter. */
function units(word, old) {
  const out = [];
  for (let i = 0; i < word.length; ) {
    const two = word.slice(i, i + 2);
    const size = two === "o\u02bb" || two === "g\u02bb" || (old && (two === "sh" || two === "ch")) ? 2 : 1;
    out.push(word.slice(i, i + size));
    i += size;
  }
  return out;
}

/** What each character of ``word`` begins, as letters of latin_1995, or null (Python's _sounds). */
function soundsOf(word, kind) {
  let lower = word.toLowerCase();
  if (lower.length !== word.length) return null;
  if (kind === CYRILLIC_WORD) {
    for (const ch of lower) if (!LETTERS_CYRILLIC.has(ch)) return null;
    const out = cyrillicLettersToLatin1995(lower).map((piece) => units(piece, true));
    for (let i = 0; i < lower.length; i++) {
      if (lower[i] === "\u044c" && out[i].length) {
        // бульон, bulyon: the y opens the next syllable, буль-он.
        out[i + 1] = [...out[i], ...out[i + 1]];
        out[i] = [];
      }
    }
    return out;
  }
  lower = canonicalizeMarks(lower);
  const old = kind !== LATIN_2026_WORD && kind !== O_FORM_WORD;
  if (!old) lower = latin2026CanonicalWord(lower);
  const out = [];
  for (const unit of units(lower, old)) {
    if (!(old || unit.length > 1 ? LETTERS_1995 : LETTERS_2026).has(unit)) return null;
    out.push([TO_1995.get(unit) ?? unit]);
    if (unit.length > 1) out.push([]);
  }
  return out;
}

/** A syllable may begin with these two consonants (Python's may_open). */
export function mayOpen(first, second) {
  if (second === "r" || second === "l") return STOPS.has(first);
  if (second === "y" || second === "v" || (first === "n" && second === "g")) return true;
  if (HISSING.has(first)) return !NOT_AFTER_S.has(second);
  if (BEFORE_S.has(first) && AFTER_STOP.has(second)) return true;
  return OTHER_PAIRS.has(first + second);
}

/** The l or r at ``at`` in ``letters``, a word between dots, begins a suffix (Python's opens_suffix). */
function opensSuffix(letters, at) {
  if (!SUFFIX_STARTS.some((start) => letters.startsWith(start, at))) return false;
  return !NOT_SUFFIXES.some(([before, after]) => letters.startsWith(after, at) && letters.startsWith(before, at - before.length));
}

/** How many of the letters between two vowels stay with the first, or null (Python's _cut). */
function cutOf(middle, vowel, certain, suffix) {
  const size = middle.length;
  if (suffix) return size - 1;
  const mark = middle.indexOf(TUTUQ);
  if (mark >= 0) {
    if (size - mark - 1 < 2) return mark + 1;
  } else if (size < 2) {
    return 0;
  } else if (size === 2) {
    const [first, second] = middle;
    if ((STOPS.has(first) && (second === "r" || second === "l")) || (first === "n" && second === "g")) return null;
    return certain && second === "y" && vowel === "u" ? null : 1;
  }
  return !certain || mayOpen(middle[size - 2], middle[size - 1]) ? null : size - 1;
}

/** The places in ``word`` between its syllables, null where there is no answer, and its sounds. */
export function cuts(word, kind, certain) {
  const sounds = soundsOf(word, kind);
  if (sounds === null) return [null, null];
  const out = [];
  const letters = `.${sounds.map((some) => some.join("")).join("")}.`;
  let next = 1; // the offset in letters of the next sound
  // What follows the vowel before: the sounds, and the character of each,
  // after that of the vowel itself.
  let middle = null;
  let owners = null;
  for (let at = 0; at < sounds.length; at++) {
    for (const sound of sounds[at]) {
      const vowel = VOWELS.has(sound);
      const last = next - 1;
      next += sound.length;
      if (middle !== null) owners.push(at);
      if (!vowel) {
        if (middle !== null) middle.push(sound);
        continue;
      }
      if (middle !== null) {
        const suffix = middle.length > 1 && "lr".includes(middle[middle.length - 1]) && opensSuffix(letters, last);
        const cut = cutOf(middle, sound, certain, suffix);
        // Inside a letter (ц) there is no place.
        out.push(cut !== null && owners[cut] !== owners[cut + 1] ? owners[cut + 1] : null);
      }
      middle = [];
      owners = [at];
    }
  }
  return [out, sounds];
}

/**
 * The syllables of ``word``, an array whose items joined are ``word``, or null
 * where the rules give no one answer (Python's syllables).
 */
export function syllables(word) {
  word = requireString(requireArgument(word, "word", "syllables"), "word", "syllables").normalize("NFC");
  const [places] = cuts(word, wordClass(word), false);
  if (places === null || !places.length || places.includes(null)) return null;
  return [...places, word.length].map((end, i) => word.slice(i ? places[i - 1] : 0, end));
}

/** The places where hyphenate() puts its mark in ``word`` (Python's marked). */
function marked(word, kind) {
  const [places, sounds] = cuts(word, kind, true);
  if (places === null || !places.length) return [];
  const letters = [];
  sounds.forEach((some, at) => {
    const letter = kind === CYRILLIC_WORD ? !"\u044a\u044c\u042a\u042c".includes(word[at]) : some.length > 0 && some[0] !== TUTUQ;
    if (letter) letters.push(at);
  });
  if (letters.length < 4) return [];
  return places.filter((at) => at !== null && letters[1] < at && at <= letters[letters.length - 2]);
}

/** ``ch``, beside a word, makes it a part of something longer. */
function joins(ch) {
  return ch !== "" && (INVISIBLE.has(ch) || WORD_CHAR_RE.test(ch) || isCombining(ch));
}

/** The character that begins at ``at``, or that ends there; "" where there is none. */
const charAt = (text, at) => (at < text.length ? String.fromCodePoint(text.codePointAt(at)) : "");
const charBefore = (text, at) => [...text.slice(Math.max(0, at - 2), at)].pop() ?? "";

/**
 * ``text`` with ``mark``, a soft hyphen by default, at the places where its
 * words may be divided at the end of a line (Python's hyphenate). Options:
 * protect.
 */
export function hyphenate(text, mark = SOFT_HYPHEN, options = undefined) {
  requireString(requireArgument(text, "text", "hyphenate"), "text", "hyphenate");
  requireString(mark, "mark", "hyphenate");
  const { protect = true } = readOptions(options, ["protect"], "hyphenate");
  const settings = settingsFor(protect);
  if (!text) return text;
  const pieces = spans(text, settings).map(([a, b, kind]) => {
    if (kind !== null) return [text.slice(a, b), []];
    const piece = text.slice(a, b).normalize("NFC");
    return [piece, words(piece, true).map((match) => [match.index, match[0], wordClass(match[0])])];
  });
  const isNew = pieces.some(([, found]) => found.some(([, , kind]) => kind === LATIN_2026_WORD));
  let out = "";
  pieces.forEach(([piece, found], i) => {
    let done = 0;
    for (const [start, word, kind] of found) {
      const rest = word.slice(1);
      if ((isNew && kind === SH_CH_WORD) || rest !== rest.toLowerCase()) continue;
      const end = start + word.length;
      const before = start || !i ? charBefore(piece, start) : charBefore(pieces[i - 1][0], pieces[i - 1][0].length);
      const after = end < piece.length || i + 1 === pieces.length ? charAt(piece, end) : charAt(pieces[i + 1][0], 0);
      if (before === "@" || before === "#" || joins(before) || joins(after)) continue;
      for (const at of marked(word, kind)) {
        out += piece.slice(done, start + at) + mark;
        done = start + at;
      }
    }
    out += piece.slice(done);
  });
  return out;
}
