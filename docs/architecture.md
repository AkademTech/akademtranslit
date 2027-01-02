# Architecture

How the package is put together. For what it does and how to call it, see the
[README](../README.md).

## Purpose

The library does two jobs, and keeps them apart:

- **Transliteration** (`convert`, `to_latin`, `to_cyrillic`) writes text in
  another orthography, for people to read. It restores each word's case and
  leaves unchanged everything that is not a word, as well as protected spans:
  URLs, e-mail addresses, DOIs, markup, placeholders, file paths, terms the
  caller names and tokens such as `pH`. `latin_1995` ↔ `latin_2026`
  round-trips exactly for canonical text; the Cyrillic round trip has the
  gaps listed in [limits.md](limits.md#guarantees-and-their-limits).
- **Normalization** (`normalize`) is deliberately lossy. It gives one key for
  the same word in all three orthographies, for search and deduplication, and
  the key is never meant to be shown.

Sorting (`sort_key`), detection (`detect_script`, `script_class`,
`cyrillic_language`), the script of each word (`script_spans`,
`fold_homoglyphs`, `homoglyph_spans`), checking (`validate`,
`migration_report`), documents (`akademtranslit.documents`) and the
command-line tool are described further down.

## Layout

Everything is in `src/akademtranslit/`. The library's only imports from
outside the package are `re`, `unicodedata` and `warnings`, and `zlib` in
`archive.py`, and it opens no file: `WordList.from_file` takes the lines of a
file its caller has opened, and the functions of `documents.py` the bytes of one.
The command-line tool (`cli.py`, `__main__.py`) also
imports `argparse`, `json`, `sys` and `samefile` of `os.path`, and no library
module imports it. `tests/test_privacy.py` pins both.

- `tables.py` is data only: orthography names, `RULES_VERSION`, the two
  marks and the eight `APOSTROPHE_VARIANTS`, `DEFAULT_IGNORABLE` (Unicode
  15.1), the Cyrillic range (`CYRILLIC_FIRST`, `CYRILLIC_LAST`), vowel sets,
  the context-free mapping tables, the reform steps, `ASCII_SCHEME` and
  `ASCII_CAPITALS`, `HOMOGLYPHS`, the three alphabets and
  `TS_LOANWORD_STEMS`. Apart from `__future__`, it imports nothing.
- `rules.py` is the word engine: the word pattern `_WORD_RE`,
  `canonicalize_marks`, the case of each letter (`_case_mask`, `apply_case`),
  `map_words`, `map_words_by` and `map_word`, `word_class` (the orthography
  one word shows), the four per-word conversion functions with the context
  rules and `convert_cyrillic_word`, the Cyrillic step of `convert`; and,
  from 0.3.2, the rules that look at a whole word or at the text around it:
  `is_roman_numeral`, `month_soft_sign` and `dates`; from 0.4.0, `e_prefix`,
  `lexicon_word_to_cyrillic` and `STEM_SUFFIXES`; from 0.5.0,
  `foreign_word` and `roman_numeral_suffix`; from 0.12.0,
  `technical_abbreviation` and `kept_and_suffix`, and for `convert_name`
  `name_words`, `name_word_to_cyrillic` and `name_numeral`. It uses `tables`,
  `re`, `unicodedata` and `detection._is_latin_letter` (in JS,
  `unicode.isLatinLetter`, since `detection.js` imports `rules.js`).
- `lexicon.py` (0.4.0) has `Lexicon`, the table of stems for Latin -> Cyrillic, and
  `resolve`, which reads the `lexicon` argument of `convert`, `to_cyrillic`
  and `validate`. A `Lexicon` holds the stems (`entries`; one with a `+`
  takes suffixes only), the first parts of compounds (`prefixes`, 0.5.0) and
  foreign names (`names`, 0.8.0), which are found whole, before the stems and
  the rules, and the roots of terms (`families`, 0.17.0), which are found inside a
  word, after the stems. `lexicon_data.py` is the table made
  from lex.uz, the medical stems, the review, the loanwords, the names and the terms (`evaluation/`),
  written by `tools/build_lexicon.py`, with `js/src/lexicon.js` beside it;
  `lexicon.builtin()` reads it on first use. It uses `rules`
  (`STEM_SUFFIXES`, `map_word`, `latin_1995_word_to_2026`) and `tables`.
- `normalize.py` has `normalize`, `fold_cyrillic`, `fold_latin_2026` and
  `is_cyrillic`. It uses `rules`, `tables`, `re` and `unicodedata`.
- `collation.py` has `sort_key` (uses `rules.map_words`, `tables`, `tags`,
  `unicodedata`); `apostrophes.py` has `normalize_apostrophes` (uses
  `rules._WORD_RE`, `tables` and `re`); `detection.py` has `script_class` and
  `cyrillic_language` (uses `tables` and `unicodedata`).
- `scripts.py` has `script_spans`, `homoglyph_spans` and `fold_homoglyphs`.
  It uses `rules` (`_WORD_RE`, `word_class`), `detection` (which letters are
  Latin and which Cyrillic) and `tables` (`HOMOGLYPHS`).
- `russian.py` (0.8.0; in JavaScript `js/src/russian.js` since 0.9.0) has `russian_spans`: it splits each
  line into sentences (at `. ! ? …` before a character that is not a
  letter or digit, but not inside a quote) and quotes (`« »`, `„ “`,
  `" "`, opened and closed on the line), reads a sentence without its
  quotes and each quote on its own (`_russian`: the Cyrillic words of
  `rules._words`, `detection._UZBEK_LETTERS` and `_RUSSIAN_LETTERS`,
  `RUSSIAN_FUNCTION_WORDS`), and gives the Russian ones without the spaces
  around them. Where `щ` or `ы` is the only sign, the Uzbek words are counted
  against the function words (0.16.0; `_uzbek_word`: `UZBEK_WORDS`, a list, and
  `UZBEK_ENDINGS`, one regular expression that the port has too). Both leave out
  what Russian has as well: a Russian passage must not be lost to a word such as
  `бор`, or to `найди`, which ends like `келди`. The whole sentence is then
  converted: a span of the one Russian word would leave a word in Cyrillic in the
  middle of Latin text. `convert(..., skip_russian=True)` cuts them out of the
  unprotected pieces (`_without_passages`, kind `russian`) when the source
  is Cyrillic or `auto`; such a piece comes out as it is, as a protected
  one, and is not read by `_auto_sources`. A module of its own because
  `rules.py` imports `detection.py`.
- `english.py` (0.11.0; `js/src/english.js`) has `english_spans`, the same
  for English: it reads each stretch of a line between two Cyrillic words,
  with the quotes of `russian.py` and brackets, and sentences that go on
  after an initial or an abbreviation. `_read` counts the signs of English
  in a sentence or a quote (function words, spellings) and stops at a sign
  of Uzbek (`_uzbek`); a passage that these leave out may be a name or an
  address (`_name`, 0.12.0), by the closed list `NAME_WORDS`. Outside the
  passages, `_listed_words` finds the single words of `english_words.py`
  (0.18.0; `js/src/english-words.js`), a list made by the project of English
  words with `sh` or `ch` that no Uzbek word is; the span is the word without
  its Uzbek suffix, which is a piece of its own and is converted. `mend` reads
  the passages alone (`_passages`). The tables and
  the limits are at the top of the module, with why. `convert(..., skip_english=True)` cuts the spans out
  after the Russian ones (kind `english`), from any source. It uses `re`,
  `rules` (`_words`, `word_class`) and the sentences and quotes of
  `russian.py`. `tools/evaluate_english.py` measures it on `evaluation/english-2026-12/`
  and on sentences made of the words of lex.uz.
- `documents.py`, `markup.py` and `archive.py` (0.11.0) convert documents;
  see "Documents" below. The package does not import them.
- `detailed.py` (0.8.0; in JavaScript `js/src/detailed.js` since 0.9.0) has `Word`, a tuple with the fields of
  a named tuple written out (the library imports neither `collections` nor
  `typing`), `REASONS`, and what finds them. `convert_detailed` runs
  `_convert_text` with a `records` list: `_piece` hands each word, with
  whether `map_word` wrote it (`_word` returns that too), to
  `_piece_records`, which cuts the converted piece (after `dates`, which
  changes one character for one) into a record per word and per text
  between words, keeps a closing quote with its word, and since 0.18.0 the
  number of `SH-200` and the dot of `Ц.` (`parts.py` cuts them off again: a
  document writes the letters alone), and asks `detailed`
  for the reasons: `to_cyrillic_notes` reads each letter unit through
  `rules._lexicon_parts` (what the table wrote, then each letter the rules
  wrote and where it begins; `lexicon_word_to_cyrillic` is the join of it)
  and writes each other form with `map_word`. `nfc_bounds` and `joined`
  join the records where NFC changed the input, so that each is cut where
  the input can be. The results join to `convert`'s output by
  construction; the tests check it on every golden input.
- `checks.py` has `validate`, `validate_counts`, `migration_report` and
  `CODES`, the codes of `validate`. It uses `apostrophes` (`_INVISIBLE_RE`),
  `detection`, `lexicon` (`resolve`), `protect` (`_spans`, `_settings`),
  `rules` (`_WORD_RE`, `word_class`, `canonicalize_marks`), `scripts` (`_fold_word`), `tables`, `tags`
  (`_orthography`), `re` and `unicodedata`. It also calls `convert`, which it
  imports from the package inside the function that calls it, because the
  package imports `checks.py`.
- `protect.py` finds protected spans: `Protect` (which kinds; immutable),
  `segments`, and `_spans` and `_settings`, which `convert` calls. Its module
  docstring gives the rule for each kind. Two finders give tokens: words
  (`_find_token`), and codes such as `ID-CH-0045` (`_find_code`, 0.18.0),
  which are looked for from each `SH` and `CH` in capitals. It uses `tables` and `re`.
- `tags.py` reads BCP 47 language tags: `script_for_tag`, `tag_for_script`,
  and `_orthography`, which `convert`, `to_latin` and `sort_key` call for an
  argument that is not a name from `SCRIPTS`. It raises the `FutureWarning`
  for a tag without a variant (`uz-Latn`, `uz`), pointed at the line that
  called the public function. It uses `tables`, `re` and `warnings`.
- `__init__.py` is the public API: it re-exports the public names, defines
  `__version__` and `__all__`, and holds `detect_script`, `convert`,
  `convert_name`, `to_latin`, `to_cyrillic`, `to_ascii`, the `_PIPELINES`
  table and `_auto_sources`, which decides how `source="auto"` reads each
  word. It uses `unicodedata` for NFC in `convert`, `convert_name` and
  `detect_script`.
- `convert_name` (0.12.0) does not go through `_convert_text`: it has none of
  its spans, tables and dates. `rules.name_words` gives the words without the
  marks before them, `_auto_sources` their orthography, and `_steps` with
  `rules.name_word_to_cyrillic` (`tables.RUSSIAN_E_NAMES`) converts them;
  `rules.name_numeral` keeps the numerals and `rules.name_degree` the degrees
  (`tables.DEGREES`). `name_word_to_cyrillic` also writes the `ь` of Russian
  names (0.13.0): that of the closed lists `RUSSIAN_NAMES` (whole words, with
  a case ending) and `RUSSIAN_BEGINNINGS`, that before `-yev` and `-yov`,
  which `_SOFT_ENDING_RE` finds in the Latin word, and that of `-lsk-` in the
  Cyrillic one. `rules.name_soft_sign` adds the one that ends a name
  (`RUSSIAN_SOFT_NAMES`) to the whole word, as `month_soft_sign` does for a
  month, so that `IGORga` has none.
- `spelling.py` (0.5.0, Python only) has `WordList`, `Suggestion`, `Change`,
  `suggest_spelling` and `apply_spelling`: spellings with `ye`, `ts` or the
  tutuq that a list of words knows. It uses `protect` (`_spans`,
  `_settings`), `rules` (`_WORD_RE`, `word_class`, `canonicalize_marks`,
  `foreign_word`, `STEM_SUFFIXES`), `forms` (`_heads`), `tables` and
  `unicodedata`; `WordList.from_file` reads the lines it is given (an open text
  file or any iterable), and `Suggestion` and `Change` are immutable records
  (`_Record`, with `__slots__`) rather than dataclasses. Since 0.14.0:
  - `mistakes`, the caller's table. `Mistakes` (0.15.0) reads it once: beside the
    table it has the heads of the wrong words that a suffix may follow, each with
    the heads of the right word that may stand there. `_corrected` looks up each
    beginning of a word there, puts the right head in its place, and gives the
    word only if it is a form of the right stem by the grammar of `forms`. The library
    has no such table and is not to get one: which mistakes are made depends on
    the texts.
  - `suggest_near`. `_near` makes the spellings that are one mistake away, in
    four lists from the likeliest kind to the least, and the word list is asked
    about each list whole, until there are enough. `_reading` is `known` with
    the verbs of `forms`; the number of letters it leaves to the suffixes sorts
    what is found in one list. A missing consonant is not tried: it would be some
    20 more spellings for each place in the word. `Budget` counts the questions,
    so the work has a limit that does not depend on the speed of the computer.
  - `suggest_marks` and `suggest_x_h` (0.15.0). A word of 24 letters that may each
    be wrong has 2 ** 24 spellings, so none is made. Instead `WordList._typed_as`
    has the heads of the words of the list by how they are typed (`toʻgʻri` under
    `togri`), one table for each kind of mistake, made at the first call. `_respelt`
    looks up each beginning of the word, as it is typed, and asks the list about
    what it finds with the suffixes: one question for most words. A word in
    Cyrillic is read into Latin first; what is found goes back, and counts only if
    nothing but the marks has changed. `suggest_marks(u=True)` (0.17.0) is a second
    look, with a table of its own (`toʻgʻri` under `tugri`), after a first that found
    nothing.
  - `cyrillic_spelling`, a word converted into Latin and back with the table of
    stems. `_as_said` compares the two without the four letters, and nothing but
    more of them is let through. `_with_ts` lets `тс` through for a `ц`: where the
    table has a stem or a name with it (0.16.0), and where the word ends in one of a
    short list of endings (`_FORM_WITH_C_RE`, 0.17.0) and the rules read it so
    (`айцайдим` айтсайдим). Most words in `-ца` and `-цин` are right (`столовица`,
    `вакцин`), so those are read only after a closed list of verbs (`кеца`).
- `forms.py` (0.12.0; in JavaScript `js/src/forms.js`, a module of its own)
  has `stems` and `is_form`. The grammar is a text, `GRAMMAR`: a line for
  each state, with the suffixes that may follow and the state each leads to;
  `DERIVED` adds the suffixes that make a new word. A second verb in one
  word with the first (0.13.0) has states of its own, `OL` for `-ol-`, `VR`
  for `-aver-`, `EK` for `ekan`; none leads back to `V`, so each is read once.
  The defective verb (0.15.0) has states of its own too, `EM` and those it leads
  to, since `emoq` has five forms and no others. The wish (`borgim`, 0.17.0) is
  `WG`, which only a possessive leaves; `_verb` starts it from `WI`. Its `G` is that of
  every other suffix: `k` after `k`, `q` after `q`, and `g` after anything else, `g` and
  `gʻ` too (`teggim`). `_spelt` looks for a capital `K` or `Q` before the capitals of a
  word go: with a small `g` after it, an abbreviation ends there, and `-ga` may stand
  for `-ka` and `-qa`.
  `_not_taken` (0.16.0) gives the suffixes of `DERIVED` that a noun does not take as
  they are written: `-lik` if the list has the word in `-liq` and not in `-lik`, `-li`
  after `ll`, and `-li` after the `-moq` of a verb, where `MOQ_NOUNS` are the nouns
  in `-moq`. Only with `derived=True`: the default grammar has none of them.
  The port has the same text, and a test compares the two. What only some
  words take is a closed class, a set or a dict beside the grammar. `_heads`
  goes over the places
  where the word can be cut, asks the list for the stem there, in the
  spelling the suffix gives it (`_stems_at`), and only then reads the
  suffixes (`_Reader`, which keeps what it has read, so the time grows with
  the length of the word; `MAX_WORD`). It uses `rules` (`word_class` and the
  conversions of one word) and `unicodedata`. `WordList.known` does not use
  it: without the derived suffixes it mended fewer slips in the measurement
  of 0.12.0, and with them it would know more misspelt words. Its own list of
  suffixes has `-ga` and not `-ka`, so it reads `DNKka` by a rule for a capital
  `K` or `Q` (`_SPELT_KA_RE`, 0.16.0). `_two_capitals` lets an abbreviation of two
  letters take a suffix, which no other short word does; `WordList.known` asks it
  too (`_after_two_capitals`), and then reads the suffix by its own list.
  `tools/evaluate_forms.py` measures `forms.py`.
- `hyphenation.py` (0.13.0; `js/src/hyphenation.js`) has `syllables` and
  `hyphenate`. `_sounds` reads a word of any orthography as letters of
  `latin_1995`, a tuple for each character (`ё` is `y` and `o`, `ь` nothing);
  for Cyrillic it asks `rules.cyrillic_letters_to_latin_1995`, which is
  `convert_cyrillic_word` before its letters are joined. `_cut` has the rules
  between two vowels, and `cuts` gives the places as offsets into the word,
  `None` where there is no answer. With `certain`, as `hyphenate` asks, three
  consonants are parted before the last one if `may_open` says that the last two
  begin no syllable. Before a suffix that begins with `l` or `r` the place is
  always certain (`opens_suffix`, 0.15.0): `SUFFIX_STARTS` has the letters by
  which such a suffix is known, and `NOT_SUFFIXES` the few loanwords with the
  same letters. Both are written so that a pattern can say the same.
  `hyphenate` takes its words from `rules._words` between the
  spans of `protect`, and looks at the character on each side of a word.
  `tools/make_hyphenation.py` writes the same rules as Liang patterns into
  `hyphenation/`: level 1 allows a place, 2 takes it back where the letters do
  not tell, 3 is for a suffix and a digraph, 4 for the loanwords of
  `NOT_SUFFIXES`, and 8 forbids a single letter. The `.dic` files
  also have the beginnings of patterns with what ends in them (`for_libhyphen`),
  since libhyphen takes one pattern at each letter. It has a reader of patterns,
  with which the tests compare the files and `hyphenate` (`marked`), and
  `--measure` does so on `evaluation/lexuz-2026-12/`.
- `mend.py` (0.18.0; in JavaScript `js/src/mend.js`, a module of its own) has `mend`,
  `mend_detailed` and `Mended`: a text copied from a PDF is put together again before
  it is converted. [mend.md](mend.md) says what it does. Four steps, each on the text that
  the one before it made: `_characters`, `_marks`, `_hyphens` and, with `lines`, `_lines`.
  A round of them is repeated until nothing changes, at most `ROUNDS` times, and
  `_composed` puts the changes of all rounds together as changes of the text that was
  given. `closed` has a byte for each character, 1 where nothing may change: the protected
  spans, and the English and Russian passages. There is no dictionary: what tells a mark
  from a quote and a divided word from two words are closed classes at the top of the
  module (`BEFORE_TUTUQ`, `PAIRS`, `VERBS_BEFORE`), the syllables of `hyphenation.cuts`,
  and the caller's `words`. `_stays` reads one hyphen: `_pair_by_rule` finds a pair by
  `CLASSES`, by the suffix of its first word or by `FIRST_WORDS`, after `_is_a_part` has
  said that the second half is no suffix (`_SUFFIXES_RE`) and no second part of a compound;
  the same `_is_a_part` keeps `words` from reading a suffix as a word (`_known_pair`). A
  word longer than `MAX_WORD` stays, so the time is linear. The port has the same classes,
  and `js/test/mend.test.js` compares each.
- `cli.py` is the command-line tool, `main(argv)`, and `__main__.py` runs it
  for `python -m akademtranslit`. `cli.py` uses the package's public
  functions, `documents`, `checks.CODES`, `tags._orthography`, `argparse`,
  `json`, `sys`, `warnings` and `samefile` of `os.path`. The package does not
  import either file.

## Conversion pipeline

`latin_1995` is the pivot. Every conversion is a chain of word-level steps,
listed in `_PIPELINES` in `__init__.py`: Cyrillic and `latin_2026` each have
one step to and from `latin_1995`, so Cyrillic ↔ `latin_2026` is two steps
through it. `latin_2026` → `latin_2026` has one step,
`latin_2026_canonical_word`, which writes the other input forms of `ö` and
`ş` as those letters (`LATIN_2026_INPUT_ALIASES`: o with macron and o with
caron, s with comma below); it also runs first in `latin_1995` → `latin_2026` and last in
Cyrillic → `latin_2026` (a Latin word inside Cyrillic text). Cyrillic and
`latin_1995` to themselves are not in the table and have no steps. The step
from Cyrillic is `convert_cyrillic_word`; `normalize` reads Cyrillic with
`cyrillic_word_to_latin_1995` instead (see Normalization).

`convert` reads `source` or `target` as a language tag when it is not a name
from `SCRIPTS` (or `"auto"` for `source`) and `protect` as `True`, `False` or
a `Protect`, raising `ValueError` for anything it cannot read. It returns
empty text as it is. Otherwise it splits the text into protected spans and
the text between them (`protect._spans`), and composes each piece of that
text with `unicodedata.normalize("NFC", ...)`, so that a base letter and a
combining mark (`O` and U+0308) are one letter (`Ö`) before any step reads
them. It goes over the words of each piece of that text with `_WORD_RE` and
converts each with `map_word` and a function that applies the steps for its
source and `target` in order. With a named `source` that is the source of
every word. With `source="auto"`, `_auto_sources`
first decides a source for each word of that text (below), and each word is
converted with the steps for its own source. Each protected span is
copied as it is. `to_latin` and `to_cyrillic` call `convert` with
`source="auto"`; `to_latin` reads a tag in `variant` first.

Two rules need a word as it stands, before `map_word` lowercases it and
splits it into letter units, so `convert` applies them itself, to a word
read from a Latin orthography and converted to Cyrillic: a Roman numeral
stays as it is (`is_roman_numeral`, which also sees the character after the
word, and for one letter the words beside it; `_roman_numerals` reads the
numerals of a series together), and a month name standing
alone gets its `ь` after the steps
(`month_soft_sign`). Then, on each converted piece of text, `dates` writes
the separator after the number of a year or of a day of the month as the
target does, where the word after the number was read in the other script.
`convert` goes over the words of the piece itself, so that it knows where
each converted word starts: it passes `dates` the offsets of the words read
in Cyrillic when the target is Latin, or in a Latin orthography when the
target is Cyrillic. Within one script the separator stays. The text between
protected spans is converted piece by piece, so a number and the word after
it count only within one piece.

`source="auto"` is decided in two passes over the words of the composed text
outside the protected spans. `word_class` puts each word, lowercased and with its
marks canonicalised, in the first class that fits: `C` (a letter in
U+0400–U+052F), `N` (`ş ç ğ ö` or s with comma below), `O` (`oʻ` or `gʻ`),
`D` (o with macron or o with caron), `W` (`sh` or `ch`) or `-` (none). The
counts decide two things:

- the Latin orthography of the text: `latin_2026` if `N > 0` and either
  `N > O + W`, or `N = O + W` and `O = 0`; otherwise `latin_1995`. `D` is not
  counted: foreign names have those letters;
- whether the text is mostly Cyrillic: `C ≥ 1` and `C ≥ N + O + D + W + -`.

Then `C` words are read as Cyrillic, `N` and `D` words as `latin_2026`, `O`
words as `latin_1995`, and `W` and `-` words in the Latin orthography of the
text, except that they keep no steps (stay as they are) when the target is
Cyrillic and the text is mostly Cyrillic. `detect_script` is not used and
does not change: it still answers for the whole text.

`segments` scans once per call. Each kind has one or more finders: regular
expressions, a brace matcher for ICU MessageFormat, and plain string search
for `{{`, `<!--` and the like. A finder reports the first span it sees from a
position, and the scanner takes the one that starts first, then the longest,
then the kind listed first in `protect.KINDS`. The message texts inside an ICU
`plural` or `select` are scanned again, for every kind, and adjacent pieces of
one kind are joined. Each finder takes time linear in the text; from 0.3.1
`tests/test_changes_0_3_1.py` times the inputs that took 0.3.0 quadratic time.

`to_ascii` calls `to_latin` with `variant="latin_1995"`, applies
`ASCII_SCHEME`, writes capital `Ş` and `Ç` by `ASCII_CAPITALS` (`SH`, `CH`
beside a capital, `Sh`, `Ch` otherwise, judged on the characters around them),
removes the apostrophe marks and hands the rest to `normalize.ascii_letters`
(0.12.0): NFKD, then the tables of `normalize` for the letters Uzbek does not
have, in the case of the letter (two letters are both capitals beside a
capital), `?` for a letter of no table, and nothing for any other character that
is not ASCII. The signs of romanization, `ъ`, `ь` and the palochka are signs, not
lost letters.

`map_words` does the tokenising and the casing:

1. `_WORD_RE` finds words: runs of letters, joined by apostrophe-like marks,
   with a trailing mark kept only after `o` or `g` (so the quote in `'salom'`
   is not taken, while `togʻ` keeps its letter). Since 0.6.1 `_word_span`
   takes the quote marks off a run, which `ʼ` and `ʻ` (letters to Unicode)
   left on: the marks before its first letter, and as many of the same at
   its end; two marks after `o` or `g` join a run (`mo''jiza`); and
   `normalize` keeps the runs of 0.6.0 (`_map_runs`). Since 0.8.0
   `_words(..., closing=True)` and `_sub_words(..., closing=True)` also
   leave out a quote that closes after `o` or `g` (`_closing_quote`): one
   of `QUOTE_MARKS` before the end of the line, a space or punctuation,
   that closes a quote opened before it on its line (0.9.0; 0.8.0 asked
   that a quote mark open the word itself): `'ma'no'` is `ma'no`. Each
   line, `\n` to `\n`, is paired once (`_closers`, `_closer`,
   `QUOTE_PAIRS`), in time linear in its length, when a word of the text
   first may end in such a mark (`_closing_quotes`, one for each text, and
   each piece that `convert` writes). `convert` (from a Latin orthography or `auto`, not from
   `cyrillic`), `normalize_apostrophes`, `validate` (in the Latin
   orthographies), `migration_report` and the spelling suggestions pass it;
   `sort_key`, `script_spans` and the homoglyph functions do not. Since
   0.9.0 `convert` to Cyrillic writes such a closing `ʻ` or `ʼ` by the mark
   that opens the word (`cyrillic_closing_mark`, `CYRILLIC_CLOSING_MARKS`):
   `'bogʻ` -> `'бог'`, `‘maʼnoʻ` -> `‘маъно’`.
2. `_case_mask` gives each character its case: capital, lowercase, or none
   (`ʻ`, `ʼ`). An `h` after a capital `S` or `C` is a capital when the word
   has another capital, since `Sh` and `Ch` are one letter: `MChJ` and `AQSh`
   are all caps, `Shahar` is not. Where a lowercase letter is followed by a
   capital, and where two or more capitals are followed by a lowercase
   letter, the word is split into letter units (`Tosh|DU|ga`, `Oʻz|MU`,
   `AQSh|da`); a character without case stays with the letter before it. A
   word without a capital is one unit and skips this step.
3. Each unit is lowercased, and `canonicalize_marks` rewrites every variant
   to `ʻ` after `o` or `g` and to `ʼ` elsewhere.
4. The steps convert the lowercase unit.
5. `apply_case` puts the unit's case back, judged by the unit's own letters
   (the `Sh` of `Ter|Sh` has no other capital, so its `h` is lowercase).
   Irregular case (`MChJ`, `ShAHAR`, `McDonald`) is copied letter by letter
   when the output is as long as the input. Otherwise it is re-applied as all
   caps (judged by the mask), an initial capital or lowercase, because the
   length changes: `ш` is one character, `sh` is two.

Text between words is never passed to a step, so digits, punctuation and
whitespace come through unchanged, except the hyphen or space after the
number of a date that changes script, which `dates` writes for the target.
Because the marks are canonicalised even when there are no steps,
converting text to its own orthography normalises the marks rather than
doing nothing. A date in its own script keeps its separator.

## Context rules

The context-free readings are tables in `tables.py`. Seven readings depend on
position and are code in `rules.py`; the module docstring describes each.

- `е`: `cyrillic_word_to_latin_1995` writes `ye` at the start of a word and
  after a vowel, `ъ` or `ь`, and `e` elsewhere. In the other direction,
  `latin_1995_word_to_cyrillic` checks `ye` (always `е`) and then a bare `e`
  (`э` at the start of a word and after `a e i o u` unless `v` follows, `е`
  elsewhere) before it looks at the table.
- `ц`: `cyrillic_word_to_latin_1995` writes `ts` after a vowel and `s`
  elsewhere.
- `ts`: in `latin_1995_word_to_cyrillic`, after the `e` checks, `_ts_splits`
  decides whether `t` is read alone as `т` or `ts` is the table's `ц`; its
  docstring lists the checks in order, and the first that applies decides.
- `с` + `ҳ`: `cyrillic_word_to_latin_1995` writes `sʼh`, and the first row of
  `LATIN_1995_TO_CYRILLIC` reads it back. `LATIN_1995_TO_2026_STEPS` replaces
  the four letters first and only then drops the separator; the comment in
  `tables.py` says why the order matters. `LATIN_2026_TO_1995_STEPS` puts the
  separator back before it expands the four letters.
- `ъ`: `cyrillic_word_to_latin_1995` drops it after `ў`, and after a
  consonant before `е ё ю я`; elsewhere the table gives `ʼ`.
- `ь`: `cyrillic_word_to_latin_1995` writes `y` before `о`; elsewhere the
  table drops it.

`cyrillic_word_to_latin_1995` checks `е`, `ц`, `с` before `ҳ`, `ъ` and `ь`
in that order, then the table; `LATIN_1995_TO_CYRILLIC` is tried row by row,
longer forms first. `latin_2026_word_to_1995` first calls
`latin_2026_canonical_word`, which rewrites the other input forms of `ö` and
`ş` (`LATIN_2026_INPUT_ALIASES`).

From 0.3.2 more rules look at a whole word or at the text around it:

- Word-final `ц`: `convert_cyrillic_word` writes `s` for a `ц` at the end of
  the word or followed by Uzbek suffixes only (`_FINAL_TS_SUFFIXES_RE`:
  `лар` with a possessive, then a case ending), and reads any other `ц` as
  above. `cyrillic_word_to_latin_1995` does not. Since 0.15.0 it reads a
  double `ц` as one, `t` for the first and `s` for the last, so that a syllable
  can still end between them (`пиц-ца`, `pit-sa`).
- Month names: `convert_cyrillic_word` writes the `я` of `сентябр` and
  `октябр` as `a` (`_CYRILLIC_MONTHS_WITH_A`), and
  `latin_1995_word_to_cyrillic` the `a` of `sentabr` and `oktabr` as `я`
  (`_LATIN_MONTHS_WITH_YA`), with any suffix. `month_soft_sign` adds `ь`,
  in the case of the letter before it, when the whole Latin word is a month
  name that Cyrillic writes with one (`_SOFT_SIGN_MONTHS`).
- Roman numerals: `is_roman_numeral(word, after, previous, following)` is
  true for a word of two letters or more that `_ROMAN_NUMERAL_RE` matches in
  full (1 to 3999, capitals). One letter is false unless it is in
  `_ROMAN_ONE_LETTER` (`I V X`), and false when `following`, lowercased and
  with its marks and 2026 input forms canonical, begins with a word of
  `_ROMAN_LETTER_WORDS` (`harf`, `tovush`, `tovuş`). Otherwise it is true
  only when `following` begins with a word of `_ROMAN_COUNTED` (the 1995
  list and its 2026 forms, written by `latin_1995_word_to_2026`), or when
  `previous` begins with a capital, has two characters or more besides
  apostrophe marks, and `after` is not `.`. `_names_a_letter` is the
  `harf`/`tovush` test and `_roman_series_member` says whether a word can be
  a member of a series (two letters or more, or one `I V X` not before `.`).
  `convert` (`_roman_numerals`) goes over the words of each piece once,
  before converting them. It looks up `previous` and `following` for one
  letter only, and passes `previous` when one space or U+00A0 separates it
  from the letter, `following` when one space, U+00A0, `-` or U+2011 does
  (`_BEFORE_FOLLOWING`). It links members into a series by
  `_SERIES_LINKS` (a hyphen or dash of `_SERIES_DASHES`, U+002D and U+2010
  to U+2014, with nothing around it or with one space or U+00A0 on each
  side; a comma and one space or U+00A0) or `_SERIES_WORDS` (`va`, `yoki`,
  compared lowercased, with one space or U+00A0 on each side). A series of two
  or more is kept whole when one member is a numeral on its own, unless
  the word after its last member begins with `harf` or `tovush`: then only
  its members of two letters or more are kept. Each word is looked
  at a fixed number of times, so the pass is linear.
- Dates: `dates(text, target, crossed)` finds a number with no letter or
  digit before it and one separator after it (`_NUMBER_HYPHEN_RE` for
  Cyrillic, `_NUMBER_SPACE_RE` for Latin). If the word after it starts at
  an offset in `crossed` (a word read in the other script; with `crossed`
  left out, any word), it reads that word with `_WORD_RE`, lowercased, and
  changes the separator for a year (three or four digits and `йил…`; 1000
  to 2099 and `yil…`) or a day (`_DAYS` and `_CYRILLIC_MONTH_RE` or
  `_LATIN_MONTH_RE`). The word is lowercased rather than matched with
  `re.IGNORECASE`, so the JavaScript port reads it the same way. The JS
  port's offsets count UTF-16 units, as its `replace` callbacks do.

From 0.4.0, two rules of the official spelling dictionary, and the table of
stems:

- `е-`: `convert` reads a word that is the one letter `е` (Cyrillic) or `e`
  (Latin), read in the script it is written in, and that `e_prefix` finds
  followed by a hyphen (`-`, U+2010, U+2011) and a letter, as the other
  script's `e`/`е` (`E_PREFIX_TO_LATIN`, `E_PREFIX_TO_CYRILLIC`), before
  any other rule for the word.
- The possessive of `мавқе`: `convert_cyrillic_word` writes the `и` of a
  word that begins with `мавқеи` as `yi` (`_CYRILLIC_MAVQE_YI`), and
  `latin_1995_word_to_cyrillic` the `yi` of `mavqeyi` as `и`
  (`_LATIN_MAVQE_YI`). `cyrillic_word_to_latin_1995`, and so `normalize`,
  does not.
- The table: with a `Lexicon`, `_steps` puts `lexicon_word_to_cyrillic` in
  place of `latin_1995_word_to_cyrillic`. It reads the word letter by letter
  with the rules (`_latin_1995_letters_to_cyrillic`, which also records
  where each letter starts), asks `Lexicon.find` for the longest stem that
  ends where a letter ends -- a stem marked to take suffixes only counts
  when `STEM_SUFFIXES` matches the rest -- and writes the stem's Cyrillic,
  alone or before a suffix, then the rules' letters for the rest. Case is
  restored by `map_word`, as for any other step. `convert` and
  `to_cyrillic` use the table by default, `validate` for its Cyrillic
  suggestions; nothing else does.
- The names of the table (0.8.0): `Lexicon(entries, source, prefixes,
  names)` keeps `(latin, cyrillic)` pairs and, by first character, each
  name as written and in capitals (`Lexicon.name_forms`), and, since
  0.9.0, the same as `latin_2026` writes them (`name_forms(first,
  "latin_2026")`: `Polşa` for `Polsha`). Before the words
  of a piece are converted to Cyrillic, `_proper_names` (in `__init__.py`)
  finds the names in them: all the words of one, with its separators, read
  as Latin, the last one with `STEM_ENDINGS` after it or nothing
  (`_name_suffix`; `STEM_SUFFIXES` until 0.17.1); the names of more words first; the
  `latin_2026` forms when the first word is read as `latin_2026`. Such a word is the
  name's Cyrillic word (`apply_case`) and its suffix as `map_word` writes
  it; the other per-word rules do not see it. `tools/build_lexicon.py` step
  9 writes `PROPER_NAMES` from `evaluation/places-2026-12/proper-names.tsv`
  (24 names since 0.9.0, 25 since 0.14.0).
- The names of places and people (0.15.0): `tables.KNOWN_NAMES`, written by
  hand from `evaluation/names-2026-12/names.tsv` (a test compares them), and
  not by `build_lexicon.py`, because `convert_name` reads them too, which has no
  table of stems (`lexicon.known_names()`, a `Lexicon` of these names alone,
  all in lowercase). A name in lowercase has three forms in `name_forms`:
  lowercase, first letters capital, all capitals. A third string is the
  Cyrillic before a suffix; `name_forms` does not show it,
  `Lexicon.name_before_suffix` gives it. `_name_suffix` reads `-ka` and
  `-kacha` after a `k` as `-ga` and `-gacha`, which is what `STEM_SUFFIXES` has.
  In JavaScript they are in `tables.js`, and `lexicon.js` takes them from there.
- The loanwords of the table (0.14.0): `evaluation/loanwords-2026-12/stems.tsv`,
  which `tools/build_lexicon.py` applies as step 10 (`add_loanwords`), after
  the names are checked against the table of steps 1-8. Each row takes the
  place of an entry for the same stem, as it is given, and no check of the
  other steps is asked: they are what kept these words out. A row with a
  hyphen makes no entry, since a word is converted part by part. The rows
  `polimeriya` and `mezomeriya` only keep `meriya` out of them, after the
  prefixes `poli` and `mezo`. The misspelt loanwords (0.15.0),
  `evaluation/misspellings-2026-12/stems.tsv`, have the same columns and follow
  them in the same step; `sezdi` there keeps `sezd` out of the verb. In 19 rows of
  0.16.0 (`otsoqol`, `sportsmen`) `_ts_splits` has no suffix to tell their т + с by.
  `postsovetsk` has a row beside `postsovet`: a stem ends where a letter does, and
  the rules read the `ts` of `postsovetskiy` as one. 75 rows of 0.17.1 have `s` for `z`
  (`deposit`); there is no rule, because `resurs` and `hosil` have the same letters, and
  `sz.tsv` there has the words that the tests ask, both kinds. The 51 rows of 0.18.0 are
  terms in `-oz` and `-oza` (`stenos`, `glukosa`), and `oz.tsv` has their words. `--report` lists the
  lex.uz pairs that the step makes wrong; [table-of-stems.md](table-of-stems.md#measurements)
  has their number. The library
  reads the table as before.
- The families of terms (0.17.0): `evaluation/terms-2026-12/families.tsv`, which
  `tools/build_lexicon.py` writes as `FAMILIES`, the fifth argument of `Lexicon`,
  in its step 11. Each is `(before, root, after, cyrillic)`: a regular expression
  in three parts, the lookaround before, the root and the lookaround after, with
  no capturing groups. `_lexicon_parts` asks `Lexicon.find_families` for the
  roots in what the stem or the compound leaves, and puts the Cyrillic of each
  in place of the letters it covers, if it begins and ends where a letter does;
  a root is one item of `letters`, so `cyrillic_notes` reads it like a letter.
  `find_families` first searches for any root without its conditions, since few
  words have one, and tries the families only there; Python's `re` compares
  each branch of an alternation with every character, so the roots are grouped
  by their first letter. Without the two steps a word took ten times as long.
  The 16 terms of `stems.tsv` there are entries, last in step 10.
  A root must not lie across the border of a word and its suffix (`sirka` + `dan`,
  `nemis` + `ing`, `kanal` + `gina`), nor come or go with a suffix. A condition is
  therefore about what tells the two apart, and not about the words that were
  found: `-misin` is `-мицин` before anything but an `i`, and before an `i`
  (`gentamisini`, but `jamisini`) only after the front of an antibiotic's name.
  `borders.tsv` there has the words and terms that the tests ask.
- What may close a word after a stem that takes suffixes only, after a root with `~`
  and after a name is `rules.STEM_ENDINGS` since 0.17.1: `STEM_SUFFIXES`, which is of
  nouns only, with the forms of a verb made with `-la-` between its two halves, `-m` and
  `-ng` after a vowel among the possessives, and one particle after it (`dietalab`,
  `visam`, `leykositku`). Until then the root went away before
  such an ending. `STEM_SUFFIXES` itself is as it was, for `protect`, the Roman
  numerals, the spelling functions and the steps of `tools/build_lexicon.py` that look
  for a stem. `-oq` is in neither: `sentroq` is not центр. Since the endings also reach
  words like `albuminlangan`, `albumin` is no entry any more; its family writes it.

In 0.4.1, `_ts_splits` also reads `-simon` and `-siz` followed by the
suffixes of a noun or of a verb made with `-lan` or `-lash`, each in its
place (`_TS_ADJECTIVE`), as т + с (since 0.16.0 `-soz` and `-sifat` too, the
verbs in `-sira-`, `_TS_VERB`, and the endings of `-sa`, `-sin` and `-san` that
`_TS_SUFFIXES` lacks, `_TS_FORMS`: ketsaydi, ketsinki, yigitsan; since 0.17.0
the compounds in `-saroy` and `-sanoat`, `_TS_COMPOUND`);
`_ROMAN_COUNTED` has `tip`, `trimestr`, `davr`, `faza` and `juft`; `_TLDS` in
`protect` has `int`. The table has a
second source, `evaluation/medical-2026-12/`, and `tools/build_lexicon.py`
two more steps: a shorter stem in place of an entry that is it and suffixes,
and the medical stems. The library reads the table as before.

In 0.5.0:

- The table has a third source, `evaluation/lexicon-review-2026-12/review.tsv`,
  which `tools/build_lexicon.py` applies as step 8 (`drop`, `suffixes`,
  `add`), and the first parts of compound words, `prefixes.tsv` there,
  written into the table files as `PREFIXES` (the third argument of
  `Lexicon`). `lexicon_word_to_cyrillic` tries them first
  (`_compound_to_cyrillic`): the longest prefix that ends where a letter
  ends, when the stem `Lexicon.find` gives is not longer than it and the
  rest, of `COMPOUND_REST_LETTERS` letters or more, begins with a stem of
  the table; then the prefix (the table's, alone, or the rules') and the
  rest as `find` and the rules write it on its own. `Lexicon.prefixes_of`
  looks only at the prefixes that begin with the word's first character.
- `protect`: a token or a term may be followed by an Uzbek suffix, which is
  left out of its span and converted with the text. `_token_head` cuts a
  token only before all the lowercase `a`-`z` at its end, when they are
  `STEM_SUFFIXES` whole and what is left ends in a digit or in a capital
  after a capital or a digit and is still a token (`SpO2` + `dagi`,
  `ChatGPT` + `da`), and after a name of a list (`rules.suffix_of_name`;
  0.12.0 and 0.19.0); any other token is whole (`mmHgga`, `eLearning`).
  After a term the suffix is `_suffix_after` (lowercase `a`-`z`,
  `STEM_SUFFIXES` whole, one letter only after a digit or a capital that
  follows no lowercase letter) up to the end of the word; `_Terms.find`
  tries the longest term, then the shorter ones that match at the same
  place, each with `_term_reach`, and gives a term with a suffix as one
  span as long as the word with two pieces, the term and the suffix (kind
  `None`), so it comes before a token that is the whole word (`mmHgga`
  with the term `mmHg`). `Protect` has `case_insensitive`, which compiles
  the terms with `re.IGNORECASE`.
- `convert`: a word read from a Latin orthography to Cyrillic that
  `rules.roman_numeral_suffix` splits into a numeral of two letters or more,
  of `I`, `V` and `X` only, and a suffix keeps the numeral and converts the
  suffix; and since 0.12.0, first of all and in every direction, so does one
  that `rules.technical_abbreviation` splits into an abbreviation of
  `tables.TECHNICAL_ABBREVIATIONS`, a name of `tables.TECHNICAL_NAMES` or the
  part beside an abbreviation (`TCP/IP`), and what follows it. It sees the
  digit after the word (`MP3` with `protect=False`) and the text before it, at
  most `rules._REACH` characters, also from the piece before a protected span
  (`before`). A word read
  from a Latin orthography with `w`, a `c` not before `h`, or another Latin
  letter not in `rules.UZBEK_LATIN_LETTERS` (`a`-`z`, `ğ ö ş ç` and the
  input aliases, in both cases) -- `rules.foreign_word` -- comes out as it
  is, to every target. Since 0.9.0, read from `latin_1995` (not `auto`), so
  does a word with a letter that the 1995 alphabet has not, `ö ğ ş ç` and
  the input aliases (`rules.foreign_in_latin_1995`,
  `NOT_LATIN_1995_LETTERS`). The body of
  `convert` is `_convert_text`, whose `keep_foreign` is `False` for
  `validate`'s suggestions (`checks._convert`), so `validate` is unchanged,
  and `True` for `migration_report`.
- `spelling.py` (see Layout), Python only.

In 0.16.0, the abbreviations of Uzbek. `tables.UZBEK_ABBREVIATIONS` has 46 pairs (41
then), `latin_1995` and Cyrillic, written by hand from
`evaluation/abbreviations-2026-12/abbreviations.tsv` (a test compares them); the
`latin_2026` form is what `map_word` makes of the first. `rules._UZBEK` has them by
orthography, as the list writes them and in capitals. `map_word` works on letter
units in lowercase, where `YTT` and `ytt` are one, so the list is read before it, on
the word as it is written, in the per-word function of `_convert_text` (`_word`):

1. `technical_abbreviation`, as before;
2. `uzbek_abbreviation`: the abbreviation from the list, and its suffix, which
   `map_word` converts; not for a word that `_roman_numerals` kept (`DXX yil`), nor
   for a foreign one. `numeral_abbreviation` tells `_roman_numerals` when `DXX` and
   `MXX` are none;
3. the lone `e-`, the Roman numerals and the foreign words, as before;
4. to Cyrillic, `without_suffix_mark` takes out the mark before a suffix, and after
   `map_word`, `capitals_with_ts` writes `ТС` for the `Ц` of a short word in capitals.
   The table of stems has no part in the first three; here a stem of it (`TSEX`) keeps
   its `Ц`, as do `tables.TS_SHORT_WORDS`.

`convert_detailed` gives a word of the list no reason, as it gives none to a technical
abbreviation; one with `ТС` by rule 4 is `ts-split`, with `Ц` as the other reading.
`protect._is_token` lets the forms with a small letter through (`QYoSV`, `SNiP`).
`normalize`, `sort_key`, `convert_name` and `spelling.py` do not go through `_word`, so
nothing changes there.

In 0.5.1, `protect` only: `_Terms.regex` begins with `_TERM_START`, which
also refuses a term after a letter or digit and a mark (`sh` in `boʻsh`),
and `_Terms._reach` refuses a suffix after a term that `case_insensitive`
found in a case other than its own (`_Terms.exact`, the terms as given), so
`parda` with the term `PAR` is a word. The port has the same in
`termsPattern` (`TERM_START`, `reachOf`).

In 0.19.0, what stays in Latin in Cyrillic text, and units. `rules._kept_word`, which
`technical_abbreviation` asks first, keeps `tables.KEPT_ABBREVIATIONS` and
`tables.KEPT_WORDS`, so `validate` and `fold_homoglyphs` read `IDси` in two parts as they
do `PDFга`. They are not in `TECHNICAL_ABBREVIATIONS` for two reasons: a part in capitals
beside one of those stays, and `QR-KOD` has a word there; and two capitals and a suffix
in capitals are often another word (`IPLAR`, `AIDA`, `QRIM`), so only some of them take a
suffix in capitals. `e-mail` is two words: `mail` looks at the text before it, and `e` at
the text after it, before the rule of `e-ilova`.

`technical_abbreviation` also splits two capitals or more that `foreign_word` keeps
(`CRMga`) and the names of `tables.MIXED_CASE_NAMES` (`iPhoneni`) from a suffix. What is a
suffix there is `rules._is_ending`: `STEM_ENDINGS`, the endings that `stems` takes off, or
one more after `-dagi`, read in the 1995 spelling. Lowercase letters that are none leave
the word whole, after the abbreviations of the closed list too (`HTTPd`). After the names
it is `rules.suffix_of_name`, the `STEM_SUFFIXES` of a token, so that a suffix `protect`
leaves out of the span (`_token_head`) is the one the rules convert. `_word` passes what
stays before a suffix through `kept_in_cyrillic`, which drops the mark after these two
kinds and no other: `PDFʼга` has kept it since 0.12.0.

`rules.unit_of_measurement`, which `_word` asks next, writes `tables.UNITS` between the two
scripts only. For the four of `tables.UNITS_BESIDE_A_NUMBER` it asks for a number before
the word (`rules.after_number`: at most `rules._REACH` characters of the text before it,
also from the piece before a protected span), or for a comma or a bracket before it and
nothing but the end of a cell after it. `_word` calls it only for a word that begins as a
unit does (`rules.UNIT_BEGINNINGS`). `protect._is_converted` tells `_find_token` that such a
word, and a name with a mark and a suffix, is no token. `normalize` reads none of the lists:
the search keys are as they were, `50 gs` for `50 Гц`.

Six more known limits were lifted in 0.19.0, each where its rule is. `_roman_numerals` links a
series to a last word that `roman_numeral_suffix` reads; the word itself is converted as
before. `numeral_abbreviation` has `MIX` and `DIV` beside `DXX` and `MXX`, and the words that
make them numerals in both scripts. `technical_abbreviation` has the names of
`TECHNICAL_NAMES` in capitals. `_proper_names` drops the marks between a name and its suffix.
`protect._UZBEK_ABBREVIATION_RE` takes more small letters before `DU`. `_latin_date` asks
`_YEARS_COUNTED_RE` about the text after the number.

## Normalization

`normalize` runs these steps in order:

1. Empty or whitespace-only text gives `""`.
2. U+00B4 becomes U+02BC (`ʼ`); NFKC would make it a space and an accent.
3. NFKC, then lowercase, and the combining diacritical marks that are left go
   (`_DIACRITICS_RE`; 0.10.0): a stress mark, or the dot that `İ` has in
   lower case. They go before the words are read, so that they split none.
   U+034F, which is in the block but is invisible, stays, and is a space at
   the end.
4. If any character is in U+0400–U+052F, the words go through
   `cyrillic_word_to_latin_1995` with `map_words`, so the positional rules
   reach the key (`Чоршанбиев` gives `chorshanbiyev`). It is the 0.3.1
   reading: the word-final `ц` and the month names of 0.3.2 are
   `convert_cyrillic_word`'s, so `марганец` and `сентябрь` still give
   `marganets` and `sentyabr` here, while `convert` writes `marganes` and
   `sentabr`.
5. Every apostrophe variant and both canonical marks are removed, and so are
   the signs of romanization and of stress, `_SIGNS` (0.10.0): `ʾ ʿ ʽ ˀ ˁ ʔ ʕ
   Ɂ ɂ ʺ ′ ″ ˈ ˌ` (`ʹ` is an apostrophe variant). By now NFKC has made `″` two
   `′`, `‴` three, and U+02E4 `ʕ`. Here and not in step 3, so that they act in
   a Cyrillic word as `ʼ` does. Not `′`: it is punctuation, the others are
   letters to Unicode, so step 4 reads the letters on each side of it as two
   words, as with two ASCII apostrophes. The key is still one word, but an `е`
   after it is `ye`, as after the `ъ` or `ь` it stands for (`об″ект` and
   `объект` give `obyekt`, `обʺект` `obekt`). `_MARKS` is as it was.
6. `fold_latin_2026`: `ş` → `sh`, `ç` → `ch`, `ğ` → `g`, `ö` → `o`, and the
   other input forms the same way (o with macron and o with caron → `o`, s
   with comma below → `sh`).
7. The letters of other living Cyrillic alphabets, which step 8 would drop
   (0.10.0), in one pass. A letter and a mark becomes the letter, which step 8
   folds (`_cyrillic_bases`, from NFD: `ӑ` → `а`, `ӧ` → `о`; not `й ё ў ї ѓ
   ќ`, which `_CYRILLIC_FOLD` reads whole). The others are in
   `_CYRILLIC_LETTERS` (`ә` → `a`, `ң` → `n`, `љ` → `lj`, `ӕ` → `ae`). It is a
   table of its own because `fold_cyrillic` is public and keeps its output.
   After step 4, so the Uzbek rules see these letters as letters they do not
   know: `ӗ` is `e`, never `ye`.
8. `fold_cyrillic` maps leftover Cyrillic and drops any other character in
   U+0400–U+052F: the signs `ъ ь ӏ ҍ` and the historic letters
   (`tests/test_changes_0_10_0.py` has the whole list).
9. NFKD, and the diacritics go (0.10.0): `é` → `e`. After step 8, since NFKD
   would take `й` and `ў` apart, and after step 6, so that `ş ç ğ ö` are
   Uzbek letters. Then `_LATIN_LETTERS` folds the letters NFKD does not take
   apart (`ı` → `i`, `ł` → `l`, `ß` → `ss`, `ə` → `a`), and those of Latin
   Extended-B and IPA Extensions that have a capital, so that some alphabet
   writes them (`ɓ` → `b`, `ɔ` → `o`). A letter of the two blocks with no one
   ASCII letter near it (`ɯ`, `ʌ`, the tone letters) and the letters of
   phonetic transcription only are in no table, and a space; the glottal
   stops went in step 5.
10. Every character other than `a`–`z` and `0`–`9` becomes a space; runs of
    whitespace become one space, and the ends are stripped.

The port has the same tables (`CYRILLIC_LETTERS`, `LATIN_LETTERS` and `SIGNS`
in `js/src/normalize.js`), compared with Python's in `js/test/api.test.js`,
and the key of each letter of eight blocks is compared with Python's
(`normalize.keys` in `tables-<version>.json`).

Romanization variants (`kh`/`x`, `zh`/`j`) are not folded; the module
docstring says why. [Versioning](development.md#versioning) promises that `normalize`
output does not change in a patch release: search indexes are built on it.

## Sorting and detection

`sort_key(text, orthography)` needs one of `SCRIPTS` or a language tag for
one; there is no default.
It puts the text in NFC, strips it, lowercases a working copy, reads the
other input forms of `ö` and `ş` as those letters for `latin_2026`, and
canonicalises the marks with `map_words`.
The weights are one `0` for a run of whitespace, `1`–`10` for the digits,
`11 + k` for the `k`-th unit of the orthography's alphabet, in `latin_1995`
and `latin_2026` the tutuq belgisi right after the last unit (`_weights`,
`_TUTUQ_LAST`; 0.6.0), and `1000 + code point` for any other letter. In
`latin_1995`, `oʻ`, `gʻ`, `sh` and `ch` are single units. Punctuation, the
other marks, and in `cyrillic` every mark, are not counted. The key is
`(weights, NFC text)`, so ties are broken by the text.

- `detect_script` (in `__init__.py`) composes the text (NFC) as `convert`
  does, then returns `cyrillic` if any character is in U+0400–U+052F, `latin_2026` if any character is in `_REFORM_LETTERS`
  (among them `ş ç ğ ö` in either case and the other input forms of `ö` and
  `ş`),
  and `latin_1995` otherwise. A `latin_2026` text without them reads as
  `latin_1995`, which matters for a real s + h: pass `source` when known.
- `script_class` (in `detection.py`) counts a letter as Cyrillic if it is in
  U+0400–U+052F, and as Latin if its Unicode name starts with `LATIN`. Both
  kinds give `mixed`, only Cyrillic gives `cyrillic`, and anything else,
  including text without letters, gives `latin`.
- `cyrillic_language` looks only for `ў қ ғ ҳ` (Uzbek) and `щ ы` (Russian),
  in either case, so short text is often `unknown`; it is a routing
  heuristic, not a language identifier.
- `script_spans` (in `scripts.py`) splits the text with `_WORD_RE` and names
  each word by `word_class`: `cyrillic` for `C`, or `mixed` if the word also
  has a Latin letter; `latin_2026` for `N` and `D`; `latin_1995` for `O`;
  `latin` for `W` and `-`. The text between words is `None`.
- `fold_homoglyphs` takes each word with both Latin and Cyrillic letters (by
  the two tests of `script_class`), keeps the alphabet with more letters in
  it, and replaces each letter of the other by its pair in `HOMOGLYPHS`. A tie,
  or a letter without a pair, leaves the word as it is. In a Latin word it
  also writes s with comma below as `ş`. A word that `rules.kept_and_suffix`
  splits into a technical abbreviation, a name or a Roman numeral and a suffix
  (0.12.0) is read as two words, so `PPTнинг` stays; the text before it is read
  as already folded, so folding twice changes nothing. `homoglyph_spans` gives
  `(start, stop, word)` for each word it changes, and `fold_homoglyphs`
  splices them in. `convert(..., fold=True)` (0.8.0; `to_latin`,
  `to_cyrillic`, the command line's `convert --fold`) runs it on each piece
  between the protected spans after NFC (`_unprotected`), before the words
  are read; it changes one letter for one, so the pieces keep their length.

Every function takes Cyrillic to be U+0400–U+052F, the Cyrillic and
Cyrillic Supplement blocks: `CYRILLIC_FIRST` and `CYRILLIC_LAST` in
`tables.py`. `script_spans`, `homoglyph_spans`, `fold_homoglyphs`,
`segments` and `normalize_apostrophes` do not compose the text: their pieces
join to the input as it was.

## Checking

`validate(text, orthography)` reads `orthography` with `tags._orthography`
(`"auto"` is an error) and `protect` with `protect._settings`, then goes over
the pieces of text between the protected spans:

1. each run of `_INVISIBLE_RE` (the characters `strip_invisible` removes) is
   an `invisible` finding;
2. each character followed by one or more characters of Unicode category `M`
   is a `decomposed` finding if NFC changes the run;
3. each word of `_WORD_RE`, unless it is made of marks only, goes to
   `_check_word`, which returns the first row of the table in
   [Check a text](validating.md#check-a-text) that applies, or nothing. Of a word that
   `rules.kept_and_suffix` splits (`PDFга`, `IIIда`; 0.12.0) it checks the
   suffix only, and puts the kept part before the suggestion. The row is chosen by
   `word_class` and by the characters of the word (the look-alikes of `ö`
   and `ğ`, the other forms of `ö` and `ş`, `sh`, `ch`, `sʼh`); the
   suggestion is `convert` of the word with `protect=False`. In 1995 text a
   word with a 2026 letter goes to `latin_2026` and back, so that an `sh`
   beside it stays `sh` (`Qashqadaryö` → `Qashqadaryoʻ`). The suggestion for
   a Latin word is put in NFC (0.10.0): words are converted in lower case,
   where `İ` is `i` and a combining dot, so it would be `I` and the dot, and
   `İzmir` would differ from its own suggestion. For a Latin word
   that no earlier row takes but that its suggestion changes, `_check_word`
   compares the word in NFC (which may change its length) with the
   suggestion: it is `wrong-mark` if a changed character is `ʻ` or `ʼ`,
   `mark-form` if it is another form of a mark, and otherwise `decomposed`,
   for the whole word, if NFC changes it (U+212A KELVIN SIGN). So
   the codes cover every Latin word that its suggestion changes. The
   suggestion is made from lower case, and five capitals do not come back
   from it (`_CASE_LOST`: `ẞ`, and `ǅ ǈ ǋ ǲ`, which are neither case): they
   are held by a letter without a case (`_NO_CASE`) while the word is read,
   and put back in the suggestion (0.13.0). Before, such a word differed
   from its own suggestion and was `decomposed`.

The findings are sorted by `(start, end, code)`.

`codes` (0.7.0) is read by `_codes` into a frozenset before the text is: a
list, tuple, set or frozenset of codes of `CODES`; a `str`, another kind of
collection or a code that is not a `str` is a `TypeError`, an unknown code a
`ValueError`. The steps above run as without it, and the sorted findings
are then filtered, so a word still has at most one finding and a word whose
finding is filtered out has none. `validate` and `validate_counts` both call
`_validate`, so that the warning for the tag `uz` points at their caller;
`validate_counts` counts the findings by code, in the order of `CODES`.
`migration_report` calls `validate` without `codes`.

`migration_report` converts the text to `latin_2026` and back with the same
`protect`, takes `validate(text, "latin_1995")`, and goes over the words
again: it counts them and the ones that change, and adds `round-trip` for a
word without a finding that does not come back from `latin_2026` as it was,
and `separator` for one with `sʼh`.

Neither looks at the separator between the number and the word of a date.
`convert` keeps it within one script (0.3.2), so `1956 yil` in Latin text is
not a `validate` finding and the report's `result` has `1956 yil` too.

## Command line

`cli.main` parses the arguments with `argparse`. A command reads its
orthography arguments first, with `tags._orthography`, so that a bad one is
an error before standard input is read. It then reads the file, or
standard input, as bytes and decodes them as strict UTF-8, calls the library,
and writes the result encoded as UTF-8 to `sys.stdout.buffer`, so line ends
are not translated. The library's warnings are caught with
`warnings.catch_warnings` and written to standard error after the output. A
`ValueError` from the library, a file that cannot be read and input that is
not UTF-8 are `argparse` errors: exit code 2. For `validate` and `report`,
line and column are counted from the `\n` characters before each finding.
`validate --codes` and `--ignore` make the `codes` argument of `validate`
(0.7.0), and `--counts` calls `validate_counts` instead.

`document IN OUT` (0.11.0) is the one command that writes a file. It opens
`OUT` after the conversion, with mode `xb`, so that a file that exists is not
written over, or `wb` with `--force`; `IN` is refused as `OUT`, also under
another name (`samefile`). The report goes to standard error, with the
characters that do not print escaped, since a word or the name of a part comes
from the document.

## Documents

A DOCX, PPTX, XLSX, ODT, ODP, ODS or EPUB is a ZIP file of XML parts. Seven modules,
each with its port in `js/src/`:

- `archive.py` reads the ZIP file, checks it and writes it. It uses `zlib`
  only. `zipfile` is not used, because an entry that does not change keeps
  its compressed bytes, because every fault is a `DocumentError` with a code,
  and because the port then takes and refuses the same files. The central
  directory is the authority: each entry has to have the same name before its
  data, share no byte with another, and be as long as it says and have its
  CRC-32 once unpacked; unpacking stops at the first piece over that length.
  All of the entries are unpacked once, those that are only copied too. The
  sum of the lengths is compared with `max_unpacked` before anything is
  unpacked. Names are compared and never used as paths.
- `markup.py` cuts an XML part into tokens, `(kind, start, end, name)`, and
  never puts it together again: the parts are changed by replacing pieces of
  their text. It is no general XML parser: it checks what the converter
  relies on (tags that match, one root, attributes with quotes, known
  references) and refuses a declaration (`<!DOCTYPE`; in the contents of an
  EPUB, where old files have one, it is passed over), so no entity is ever
  defined or expanded and nothing outside is read. `Namespaces` gives each name
  the prefix the tables use, whatever prefix the part has. Each regular
  expression is linear.
- `parts.py` (in `documents.py` until 0.12.0) reads one part. It has an opener
  for each element that matters (`_OOXML`, `_ODF`). Any other element is
  passed over: what is in it is read as if it were not there. But in a
  paragraph of ODF an element of another known namespace, such as a frame, is
  an object.
- `documents.py` has the public functions and the content types of the parts
  that are read (`_MAIN_TYPES`, `_TEXT_TYPES`, `_PROMPT_TYPES`,
  `_SHEET_TYPES`; in ODF `content.xml`, `styles.xml` and `meta.xml`).
- `spreadsheets.py` (0.12.0) has what a workbook needs besides, and is loaded
  for one only.
- `pages.py` (0.12.0) reads HTML, and the parts of an EPUB, and is loaded for
  them only.
- `texts.py` (0.12.0) reads SRT, WebVTT, PO and JSON, and is loaded for them only.
- `words.py` (0.14.0) has what `document_texts` and `replace_in_document` do with
  a text, and is loaded for them only.

A `_Part` asks one object about each text: a `_Rewriting`, whose `changes` gives
what is written in it, and which has the counts of the report. `_Conversion`,
for `convert_document`, is one. In its place `words.py` has `_Reading`, which
changes nothing and keeps the texts (`collects`), and `_Replacement`, which looks
each word up in a dict. So the three functions read the same texts by the same
code, and `documents._run` does the rest for all of them. Two attributes tell a
part what else to do: with `script` `None` the language tags stay, and with
`deleted` false a text marked as deleted is passed over. `_Replacement` cuts a
text into words as `suggest_spelling` does, so what that finds is what is
replaced. It has two dicts (0.15.0): the keys as they are given, and the keys
composed (NFC) with every apostrophe as one character, for a word that the file
spells differently. A text with letters of two characters is composed to find its
words, and `detailed.nfc_bounds` gives their places in the file. And a word with a letter, a digit or a combining mark beside it, also
behind a soft hyphen, is a part of a longer one and stays.
`test_document_words.py` has the properties, on every sample of the other tests:
the texts are as many as `convert_document` counts, the words too; after a
replacement the texts are those of before with the words replaced; and the
words put back give the file of before.

`_Part` goes over a part once. A paragraph is a `_Block`: a list of texts,
each with its place in the part, and of gaps, which stand for a tab, a break
or an object and end a word. Deleted and moved text (`w:del`, `w:moveFrom`) is
a stream of its own in the block. A text box in a paragraph is a block inside
a block; it is in `mc:AlternateContent` twice, and `_Part.is_first` tells the
second text from the first, so that it is counted once (0.12.0). When the block ends, `_Conversion.changes` converts the joined text
with `_convert_text` and its `records`, as `convert_detailed` does, so each
word comes with its place; a word in one piece is replaced in it, and a word
over several is cut by `_cuts`: at each place, the letters before it,
converted, have to begin the result, or those after it end it, and where
neither is so the place is inside a letter and the next one is tried. So the
pieces join to `convert` of the paragraph, but for one character: a space at
the edge of a `w:t` without `xml:space="preserve"`, which Word trims, is
written as U+00A0.

With `mend=True` (0.18.0) the text of a block is mended before it is converted: a line
break of the paragraph is a newline in it, `mend.py` gives the changes, `_Conversion.changes`
converts what they make, and the two lists of changes are put together into one, so
the runs join to `convert(mend(...))` of the paragraph. A letter and a mark stay in the
runs that they were in. When a divided word is put together, the element of the break
goes with the hyphen. What stands for a page or column break, a
picture, a note or a field stops the mending there.

A formula (`m:oMath`, 0.18.0) is a block of its own, also inside a paragraph, and its texts
go to `equation` of the rewriting object, not to `changes`: `_Reading` and `_Replacement`
return nothing there. Runs of a formula with the same properties are read together, as
Word cuts them anywhere. `_is_formula_word` says which words are converted, by the letters
alone, and for `va` by the spaces around it; its docstring has the rule. No hyphen of a
date is written in a formula, where it would be a minus.

Before a part that changed is written, `documents._written` reads it once more
(`_Part.strict`): it has to be well-formed, with no attribute twice in a tag, and
`_Part.result` refuses changes that lie over one another. A fault of the library
is so a `DocumentError` (`damaged`), not a file that Word or Excel cannot open.
This costs 3.5 % of the time of a DOCX of 100,000 words, and 6 % of a workbook of
100,000 texts. A space at the edge of a text of a workbook needs
`xml:space="preserve"` in its tag: `_Part.preserving` puts it there once, or
changes the value that is there.

Only a word that changes is written again; the escapes of the text around it
stay. If no text of the document changes, the bytes given are returned, with
their language tags; if one does, the script of every Uzbek tag becomes the
target's.

A document has the same words many times, so `_Conversion` keeps what each
step gave for each word (`transforms` and `to_cyrillic_notes` of
`_convert_text`) until the document is done: 100,000 words into Cyrillic took
4.1 s with it and 7.3 s without (0.11.0). Two inputs would take quadratic time and are cut short: a word
of more than 64 characters is not cut (it goes whole to the first piece), and
a paragraph with more than 100 combining marks in a row is left as it is,
since NFC sorts them in quadratic time.

### Workbooks

In a workbook a text is looked up by others, so `_Workbook` stands between the
parts and `_Conversion`. It converts each text once, on its own, and gives the
same changes wherever the text is; runs with formats take the changes of the
whole text through `_cuts`, as in a paragraph. The work has three steps.

1. **Read.** Every part is read once. Texts of cells, names of columns, items
   and fields of pivot tables, values of lists go into the map (`cells`) and are
   converted on the spot. What looks for one (a formula, a filter, a rule) is put
   by, in `later`, with its place.
2. **Clash.** The columns of a table, the fields of the pivot tables and the
   items of a field must differ, without regard to case. Two that would become
   one are kept, both, in the whole workbook, and the parts are read again from
   their texts, with those texts not changed. Keeping a text may make a new clash
   with a text that becomes it, so this goes on until nothing is added, or after
   ten rounds keeps every name that changes.
3. **Settle.** The readers of `later` run: `_formula` goes over a formula mark by
   mark, with a stack of the functions that are open, so that the format in
   `TEXT(A1,"йил")` is told from a text; `_columns` reads `Table[Column]` with its
   escapes. A text is changed when it is one of the map, whole, or is but for case,
   with the sign of a criterion before it or without. Another text that conversion
   would change is named in `formula-text`.

**What a formula gives** (0.18.0). `_given` reads the formula of a cell once more,
with a tree of its places: an argument of a function, a group in parentheses, the
formula itself. A place gives the result if the one around it does, `_gives` says
that the function gives that argument, and no `=`, `<` or `>` stands in it. Whether an
argument of `SWITCH` is the last one, and whether a place is compared, is known only at
the end, so the places are settled then, in the order they were opened, in linear time.
The texts found go to `given`, and at the start of the third step, whole ones into the
map; the parts that `&` or `CONCATENATE` joins do not, since no cell has them. The
formulas of names, of rules of formats and of validations give no cell a text, and are
read as before.

The formats of numbers are read by `_format_code` of `parts.py`, for `styles.xml` and
for a chart, also that of a DOCX or PPTX, and by `_ods_format` for `number:text`. The
texts of formulas and formats are counted in `words` and `changed` once each, and are no
paragraphs; `_Rewriting.results` is false for `document_texts` and `replace_in_document`,
which leave them out.

`_xHHHH_`, the escape of SpreadsheetML, is read as the character it stands
for, and never made: a text whose conversion would look like one is kept.
A space that comes to the edge of a `t` gets `xml:space="preserve"`, and not the
no-break space of Word, since the formula that looks for the text has a plain
one. `calcPr` gets `fullCalcOnLoad="1"` when anything changed and there is a
formula: with `xml:space` the only change that is not of a text.

The workbook of a chart is found through the relations of the chart part, and
converted by the same function, one level deep, with what is left of
`max_unpacked`. Its texts are not counted, since the chart has them. If it
cannot be converted, it stays, with the warning it had before 0.12.0.

### Pages

HTML is not XML, so `_Page` does not use `markup.tokens`: it finds the tags with
the rules of the HTML standard for their ends (quotes, values without them,
comments, `script` with a comment in it), and never puts the page together
again. It keeps the paragraphs, the cuts and the counts of `_Part`. Reading a
page is never an error: `test_pages.py` changes pages at random and expects a
result for each.

A `<` that begins no tag is a part of the text, and what is written after it may make it
one: `а<б` is text, `a<b` is not. `_Page.change` keeps the place of each change right after
a `<`, and `_Page.result` looks at what stands there in the end, past the characters that
mending took away: before a Latin letter, `/`, `!` or `?` the `<` is written `&lt;`
(0.18.0). Any other `<` stays, and so does one before a letter that did not change.

It does not build the tree that a browser builds. Three things are known of the
elements that are open: whether one of them hides the text (`code`, `pre`),
whether the place is in `svg` or `math`, where `/>` ends an element, and whether
it is in `del`. An end tag ends the last open element of its name with those in
it, so a `code` that has no end tag hides the text up to the end of the block it
is in. The tags of a sentence (`b`, `a`, `span`, and any that is not in a table
of `pages.py`) are not followed at all: they do not end a word.

References are read with the 217 names that can be a part of a word, or stand
beside one (letters, apostrophes, quotes, dashes, spaces), and by number. Any
other of the 2,125 names is read as U+FFFC, which ends a word and is not
changed. `test_pages.py` compares the names with `html.entities`.

In an EPUB, `META-INF/container.xml` names the package documents, and their
lists the pages; a path is looked for among the names of the archive and never
used as one. `META-INF/encryption.xml` may name the two methods that hide a font.
Any other means DRM.

### Text files

A text file has no mark that says what it is, so `format` has to
(`TEXT_FORMATS`), and `document_format` gives `None` for it. The command line
goes by the end of the name.

`texts.py` has a reader for each kind, a `_Part` whose `read` finds the texts and
whose `written` knows the escapes. They take a file whole or refuse it
(`damaged`, with the line), since a file that is not of its format would be
converted in the wrong places without a word: JSON by its grammar, with a list
of what is open in place of a recursion; PO by its tokens; subtitles by a first
time, or `WEBVTT`. No expression goes over a string of JSON or PO in one step:
each stops at the next escape or quote.

The strings of a `msgstr` and the lines of a subtitle are pieces of one text, as
runs are of a paragraph. The break between two lines is a space of that text;
where a date makes it a hyphen, the hyphen is written before the break
(`22`, `сентябрь` → `22-`, `sentabr`). An escape that stands for no character of
the text (`\x41` of PO, a lone surrogate) is read as U+FFFC, and stays.

Of the signs between two words, only the one that changes is written: the space
in `&hearts; 1991-yil` and the reference before it are one piece of text to
`_convert_text`, and the reference has to stay.

## Stability and compatibility

- The public API is the 58 names in `__all__` in `__init__.py`, the 11 in
  `__all__` in `documents.py`, and the command line as
  [command-line.md](command-line.md) describes it.
- `golden/` holds the output of the public functions on 1441 fixed inputs,
  `inputs.json`, and of the tag functions on 57 tags and 6 names,
  `tag-inputs.json` (both append-only), one file per release from
  `golden-0.1.1.json` on (when inputs are added, the files
  of earlier releases are made again from their tagged code with `--src`),
  and
  `SHA256SUMS`. From 0.3.0 the files have schema 2: 30 fields (listed in
  `fields()` in `tools/golden.py`; `convert` for all nine pairs, `segments`,
  `to_ascii`, `script_spans`, `fold_homoglyphs` and `validate` in the three
  orthographies among them), from 0.8.0 37 (`convert_fold_to_*`,
  `russian_spans` and `convert_detailed_to_*`, which `--check` does not
  count as conversion output, since it holds the reasons too), from 0.9.0
  40 (`convert_nodates_to_*`, `dates=False`), from 0.12.0 43
  (`convert_name_to_*`, which are not counted either, since 0.13.0:
  `RULES_VERSION` is of `convert`, `to_latin` and `to_cyrillic`), from 0.13.0
  44 (`hyphenate`, with `|` for a mark), from 0.18.0 45 (`mend`), the tag results and
  `RULES_VERSION`.
  `tools/golden.py` writes them (`--write`, from another `src/` with `--src`),
  checks them against `src/` and checks that a change to conversion output
  comes with a new rules version (`--check`), and lists what changed between
  two releases (`--diff`). `tests/test_golden.py` and CI run the check.
- Some code outside this repository imports module-level names, including
  private ones such as `normalize._MARKS`. `tests/test_public_api_compat.py`
  copies those import statements verbatim and checks that they still work;
  removing or renaming one of those names needs a major version.

## Tests

`pyproject.toml` runs pytest over `tests/` and `src/` with
`--doctest-modules` and puts `src/` on the path, so the docstring examples
run and no install is needed.

- Conversion: `test_to_latin.py`, `test_to_cyrillic.py` (letters, context
  rules, apostrophe variants), `test_roundtrip.py` (round-trip tiers, lossy
  letters), `test_alphabets.py` (the alphabets and their order).
- Normalization and helpers: `test_normalize.py` (the key contract and
  `detect_script`), `test_collation.py`, `test_apostrophes.py` (with
  `strip_invisible` and `strip_stress`), `test_detection.py`.
- Protected spans and ASCII: `test_protect.py` (each kind, what stays text,
  the shapes that are not tokens, each protected piece unchanged in all nine
  conversions, `protect=False` against the output from before),
  `test_ascii.py`.
- Words and homoglyphs: `test_scripts.py` (`script_spans`, `homoglyph_spans`,
  `fold_homoglyphs`, the `HOMOGLYPHS` table).
- Checking and the command line: `test_checks.py` (`validate`, its codes on
  every golden input, `migration_report`), `test_cli.py` (each command in
  this process with `main(argv)`, exit codes, line ends, and
  `python -m akademtranslit --version` in a subprocess, with `PYTHONPATH` set
  to wherever the imported package is, `src/` or an installed wheel).
- Behaviour changes: `test_regressions.py` (0.1.1 fixes),
  `test_changes_0_2_0.py` (0.2.0 rule changes), `test_changes_0_3_0.py`
  (0.3.0: the other input forms of `ö` and `ş`, the Cyrillic range, language tags, the `e` and
  `ьо` rules, `ValueError` for a non-string orthography, case per letter
  unit, abbreviations with a suffix, s with comma below, word-level `auto`,
  decomposed letters), `test_changes_0_3_1.py` (0.3.1: the inputs on which
  protected spans took quadratic time, timed, and the new code against the
  0.3.0 code on random inputs), `test_changes_0_3_2.py` (0.3.2: Roman
  numerals, month names, dates and the word-final `ц`, each with its
  boundaries, the other direction, `source="auto"` and a protected span; the
  golden inputs added for them; and that `normalize` keeps its key), and so
  on for each release; `test_changes_0_10_0.py` (0.10.0: `normalize` on the
  letters Uzbek does not have: each letter of four Latin blocks with an ASCII
  base and of both tables as a property, the letters of 29 Cyrillic
  alphabets, and the signs; `validate` on `İ`); `test_changes_0_11_0.py`
  (0.11.0: `english_spans` and `skip_english`, and the measurement);
  `test_changes_0_12_0.py` (0.12.0: the technical abbreviations and names, in
  every direction, and the names that `english_spans` finds);
  `test_names.py` (0.12.0: `convert_name`; 0.13.0: the `ь`, on the names of
  `name_samples.py`);
  `test_changes_0_13_0.py` (0.13.0: `validate` on the capitals that lower
  case loses); `test_changes_0_14_0.py` (0.14.0: the loanwords of the table, and
  the words that stay); `test_changes_0_15_0.py` (0.15.0: the names of places
  and people); `test_changes_0_16_0.py` (0.16.0: the abbreviations of
  Uzbek, the new stems, the misspellings that `derived=True` read, abbreviations
  of two letters, and a Russian word in an Uzbek sentence);
  `test_changes_0_17_0.py` (0.17.0: the roots of scientific terms, on the 462 of
  `evaluation/terms-2026-12/terms.tsv` and on words in no file; т + с;
  `suggest_marks(u=True)`; the five new abbreviations; `linear` itself);
  `test_changes_0_17_1.py` (0.17.1: `-sit` and `s` for `z`, on the 155 words of
  `evaluation/misspellings-2026-12/sz.tsv`; `linear` with a clock of its own; a long
  word of `ц`; `STEM_ENDINGS`, and the borders of words that were left in 0.17.0);
  `test_changes_0_18_0.py` (0.18.0: the terms in `-oz` and `-oza` with `s`, on the 97 words
  of `evaluation/misspellings-2026-12/oz.tsv`); `test_changes_0_19_0.py` (0.19.0: what
  stays in Latin and the units, on `kept_samples.py`; a word in `-ni` in `stems`; the
  known limits that are no more, on `limit_samples.py`).
- Mending: `test_mend.py` (`mend` and `mend_detailed` on `mend_samples.py` and on
  `evaluation/mend-2026-12/`: what is mended, what stays, that a mended text does not
  change again, and that no letter is lost in texts made at random).
- The table of stems and the forms of words: `test_lexicon.py` (`Lexicon`,
  and that `lexicon_data.py` is what `tools/build_lexicon.py` makes),
  `test_medical_stems.py`, `test_official_spellings.py`; `test_spelling.py`
  (`WordList`, `suggest_spelling`; 0.14.0: `mistakes`, `suggest_near`,
  `cyrillic_spelling`; 0.15.0: `Mistakes`, `suggest_marks`, `suggest_x_h`);
  `test_forms.py` (`stems` and `is_form` on
  the words of `form_samples.py`, and that the grammar is whole).
- Syllables: `test_hyphenation.py` (`syllables` and `hyphenate` on the words and
  texts of `hyphenation_samples.py`; the files of `hyphenation/` against the tool
  that makes them, and the patterns against `hyphenate`).
- Time: `timing.py` has `linear`, which the tests of time use: a
  text eight times as long may take 24 times as long, and no more (0.13.0):
  quadratic work takes 64 times. The two sizes
  are timed in turn, by the time the processor spent on this process (on
  Windows by the clock) and without the garbage collector, and the least of
  each counts, so that neither other programs nor other tests fail one.
  Since 0.17.0 a ratio of short times fails nothing: the work is repeated until the
  shorter of the two takes more than 20 ms, and that ratio decides. Since 0.17.1 a
  ratio that is still too large is measured again after 0.5, 1, 2, 4 and 8 seconds,
  for 20 seconds in all, and the least of each size over all of that counts: a machine
  can be slow for seconds on end, which failed a test by chance. Only quadratic work is
  too slow every time.
  `js/test/support.js` has the same, but for the garbage collector.
- Documents: `test_documents.py` makes a file with `zipfile` of each of the
  samples of `document_samples.py`, which are XML written by hand with
  invented texts; no document of anyone is in the repository. On each sample
  it checks, with `zipfile`, `ElementTree` and expressions of its own, that
  nothing but the texts, the alternative texts and the language tags changes,
  and that the runs join to `convert` of the paragraph. It changes documents
  at random, with a fixed seed, and only a `DocumentError` may come out; it
  compares the time of long inputs of many kinds with that of shorter ones. `test_workbooks.py` and `test_pages.py`
  (0.12.0) do the same with `workbook_samples.py` and `page_samples.py`; in the
  second each page has what it becomes, written by hand, and `html.parser`
  reads it before and after. `test_texts.py` has the text files of
  `text_samples.py`, and asks `json` which of 4,000 broken files are JSON.
  `test_written_parts.py` looks at what is written: `program_workbooks.py`
  makes workbooks at random in the forms that openpyxl, LibreOffice and Excel
  write (every state of `calcPr`, texts with spaces at their edges), the samples
  of every kind are changed at random, and the tags of each part are those it had.
  `test_document_mend.py` (0.18.0) has the documents of `mend_documents.py`, with
  `mend=True`, and `test_formulas.py` the formulas. The port does the same (`js/test/documents.test.js`).
- Contracts: `test_golden.py`, `test_public_api_compat.py`, `test_readme.py`
  (the examples of the README and of `docs/`, via doctest, the lines of the
  console blocks, the links, and each row of the table of `limits.md`),
  `test_api_page.py` (the names and signatures of `api.md` are those of the
  library; `js/test/api.test.js` has the names of the port), `test_privacy.py` (no I/O in the library;
  the command-line tool imports only what it may and opens files only to
  read them, but for the `OUT` of `document`).
- The CLDR check: `test_check_cldr.py` (which golden file
  `cldr/tools/check_cldr.py` takes, and which inputs it leaves out: those that
  test `normalize`, a word list or `convert_name`; the check itself needs PyICU
  and is not run by the tests).

The measurements of these pages are made by `tools/evaluate.py` (conversion, on
the word pairs of `evaluation/lexuz-2026-12/`), `evaluate_russian.py`,
`evaluate_english.py` and `evaluate_forms.py`; `tools/bench.py` measures the
speed. The tests do not run them. `tools/check_classifiers.py` checks the
classifiers of `pyproject.toml`, in CI.

## Build and release

- `pyproject.toml` builds with setuptools. The version is read from
  `akademtranslit.__version__`, the package is found under `src/`, `py.typed`
  ships with it, and there are no runtime dependencies. `[project.scripts]`
  installs the console script `akademtranslit`, which runs
  `akademtranslit.cli:main`. `MANIFEST.in` adds
  the changelog, `PRIVACY.md`, `docs/`, `hyphenation/`, `tests/`, `golden/`,
  `tools/` and the smaller folders of `evaluation/` (not the word lists of lex.uz) to the
  sdist, and leaves `js/` out.
- `ci.yml` runs on pushes to `main` and on pull requests: the tests and the
  golden check on Ubuntu with Python 3.9 to 3.14 and on Windows
  with 3.14, the JavaScript port's tests on Node 20.12, the oldest that
  `engines` allows, and on Node 24, after a check that its
  fixtures match the library (`js/tools/make-fixtures.py --check` on
  Python 3.12, the minor version that made them), and a build job that
  validates the classifiers, builds the sdist
  and wheel, runs `twine check --strict` and tests the wheel in Python 3.9.
- `macos.yml` runs the tests and the golden check on macOS with Python 3.14
  once a week, and by hand. It is not in `ci.yml`, so that no pull request
  waits for a macOS runner.
- `release.yml` runs on `v*` tags. Its build job checks that the tag matches
  `__version__` and repeats the golden, classifier, build, `twine check` and
  wheel steps; it builds with `SOURCE_DATE_EPOCH` set to the time of the
  commit. Since 0.15.0 it also packs `js/` with `npm pack`, as
  `npm/akademtranslit-<version>.tgz`. It writes the SHA-256 of the three packages
  to `SHA256SUMS-dist`. That file and `npm/` are outside `dist/`, for all of
  `dist/` goes to PyPI; nothing goes to the npm registry. The publish job runs
  in the `pypi` environment and uploads `dist/` with PyPI Trusted Publishing,
  with no API token in the workflow; the workflow's header comment says that
  environment needs approval. A last job
  checks the packages against `SHA256SUMS-dist` and creates the GitHub
  release with notes from `CHANGELOG.md`, the packages, `SHA256SUMS-dist`,
  `inputs.json`, `golden-<version>.json` and `golden/SHA256SUMS`, which lists
  every golden file, not only those two ([Release files](development.md#release-files)
  checks it with `--ignore-missing`). Run by hand, the workflow only builds.
- Actions are pinned to commit hashes, and the workflows default to
  read-only repository permissions.

## The JavaScript port

`js/` is a port of `src/akademtranslit/` to JavaScript, module by module, with
no dependencies. Like the library, it uses no network and stores nothing. Its
tests check it byte for byte against the same golden vectors, and against
fixtures that `js/tools/make-fixtures.py` makes from the library; see
[js/README.md](../js/README.md). `js/test/changes-0.3.2.test.js` has the
tables of `tests/test_changes_0_3_2.py`, and `js/test/readme.test.js` runs
the JavaScript examples of the README and of `docs/`, as `test_readme.py` runs the
Python ones. The table of stems is `js/src/lexicon.js`, written by
`tools/build_lexicon.py` with `lexicon_data.py`; `index.js` does not import
it, and `convert`, `toCyrillic`, `validate` and `validateCounts` take it as
`options.lexicon`.
The JS tests that compare with Python's output pass it, since Python uses it
by default; `options-<version>.json` holds Python's `lexicon=False` output,
which the port gives without it. The spelling suggestions of 0.5.0 and 0.14.0
(`spelling.py`) are not ported: `js/test/api.test.js` lists their names as
Python only.

Since 0.9.0 the port has `russianSpans`, `skipRussian` and
`convertDetailed` (`js/src/russian.js`, `js/src/detailed.js`). They work in
UTF-16 offsets, as `convertText` cuts the text, and give code points, as
Python does (`codePointIndexer`): a `Word` of the port has Python's `start`
and `end`. What JavaScript lacks is in `js/src/unicode.js`: `isAlnum`
(`str.isalnum`, a sentence end) and `isCombining`, a table of the code
points whose canonical combining class is not 0 (`nfc_bounds`), both
checked on every code point against `unicode-<version>.json`. The fixtures
hold `convert_detailed` in full (`start`, `end`, `alternatives`, which the
golden file leaves out) on every golden and trap input, and the 100
sentences of `evaluation/russian-2026-12/`, since 0.16.0 with the 335 of
`one-word.tsv` there (`russian-<version>.json`).

`englishSpans` and `skipEnglish` (0.11.0, `js/src/english.js`) are the same:
UTF-16 offsets inside, code points outside. The words and names it knows are
in the tables fixture, and `english-<version>.json` has Python's passages for
the sentences of `evaluation/english-2026-12/`, and since 0.18.0 what each
call with `skip_english=True` gives for the texts of `tests/english_samples.py`.

`stems` and `isForm` (0.12.0) are the entry `akademtranslit/forms`
(`js/src/forms.js`), which `index.js` does not import: a site that only
converts does not load the grammar. The grammar is one text, the same in both
ports; what stands beside it (`ENDS` and the closed classes) is written out in
JavaScript too, and `js/test/forms.test.js` compares each with
`forms-<version>.json`, which has the grammar, the classes and Python's
answers for the words of `tests/form_samples.py`.

`mend` and `mendDetailed` (0.18.0) are the entry `akademtranslit/mend`
(`js/src/mend.js`), which `index.js` does not import either. `documents.js` loads it with
`import()`, the only one in the port, when `options.mend` is true.
`mend-<version>.json` has the closed classes and Python's records for the texts of
`tests/mend_samples.py`.

`syllables` and `hyphenate` (0.13.0) are in `index.js`, since a site that shows
text needs them beside `convert`. `hyphenation-<version>.json` has Python's
answers for the samples of the tests and every 60th word of lex.uz in the three
orthographies.

Documents (0.11.0) are the entry `akademtranslit/documents`
(`js/src/documents.js`, `parts.js`, `spreadsheets.js`, `pages.js`, `texts.js`,
`words.js`, `markup.js`, `archive.js`), which `index.js` does not import. `convertDocument` is async, because the platform has `deflate` only as
a stream (`DecompressionStream`, `CompressionStream`, format `deflate-raw`).
`documents-<version>.json` has the parts of the samples of
`tests/document_samples.py`, `workbook_samples.py`, `page_samples.py` and
`text_samples.py` as text, of which the test makes the ZIP files,
with the converted parts and the report, or the error, of Python, and since
0.14.0 its texts, and the parts and the report after a replacement. The packed
bytes are not compared: two versions of zlib may pack one
part in two ways. A deflate stream with bytes after its end is damaged in
Python; a platform may let it pass.
