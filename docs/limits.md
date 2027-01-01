# Guarantees and known limitations

- [Guarantees, and their limits](#guarantees-and-their-limits): what comes back, case,
  protected spans, composed text
- [Known lossy mappings](#known-lossy-mappings)
- [Script detection is a heuristic](#script-detection-is-a-heuristic)
- [Out of scope](#out-of-scope)
- [Known limitations](#known-limitations)
- [The 2026 spelling rules](#the-2026-spelling-rules)
- [Rules version](#rules-version)

## Guarantees, and their limits

**Lossless.** `latin_1995` ↔ `latin_2026` round-trips exactly for text in
canonical form: marks written as `ʻ` and `ʼ`, and each word, or each letter
unit of it (`ToshDU`, `OʻzBEKISTON`; see Case below), in lower case, with an
initial capital, or in all caps (`OʻZBEKISTON` included); protected spans,
such as `McDonald`, come back as they were, and so does a word with a
letter Uzbek does not have -- `c`, `w`, `ó`, `ı` (0.5.0) -- its marks
included. Other input comes back
canonicalised — `o'zbek` as `oʻzbek`, `AQSh` as `AQSH`, `MCHJ` as `MChJ`, which
is how the list of abbreviations has it (0.16.0). `migration_report`
checks one text and lists the words that do not come back (see
[Migrate an existing corpus to the 2026 alphabet](converting.md#migrate-an-existing-corpus-to-the-2026-alphabet)).
Cyrillic → Latin → Cyrillic round-trips exactly over the native Uzbek letter
inventory, with two gaps: `т` followed by `с` comes back as `ц` unless the `s`
starts a suffix the `ts` rule knows (`ўтсўндиргич`, `тижоратсарой`; see
[Context-dependent rules](orthographies.md#context-dependent-rules)), and `ъ` after `ў` does not come back (`мўъжиза` →
`moʻjiza` → `мўжиза`). Both are enforced by the test suite. That is with
`lexicon=False`. With the [table of stems](table-of-stems.md), the default, a word whose stem is
in the table comes back as the table has it -- as lex.uz writes it most
often, or as the medical list or the review does -- which may not be how it
was written:
`мебел` → `mebel` → `мебель`, while `мўъжиза` now comes back. A date written
with a hyphen in Cyrillic comes back as the 1956 rules write it, without one
(`2026-йил` → `2026-yil` → `2026 йил`; see
[Dates and month names](orthographies.md#dates-and-month-names)).

**Case.** Case is kept per letter unit, not re-applied to the whole word. A
word is split where a lowercase letter is followed by a capital, and each part
keeps its own case. `Sh` and `Ch` are one letter in `latin_1995`, so the `h`
after a capital `S` or `C` counts as a capital when the word has another
capital. A word is also split where two or more capitals are followed by a
lowercase letter, so an abbreviation keeps its case before a suffix:
`AQSh|da`, `Tosh|DU|ga`. Each unit is cased by its own letters: the `Sh` of
`TerSh` has no other capital, so it is an initial capital, `TerŞ` in 2026. A
word with irregular case keeps it letter by letter when the output is as long
as the input:

```python
>>> from akademtranslit import to_cyrillic, to_latin
>>> to_latin("«AKADEMTECH» MChJ, AQSh va ToshDU")
'«AKADEMTEÇ» MÇJ, AQŞ va ToşDU'
>>> to_cyrillic("OʻzMU va AQSh"), to_latin("OʻzBEKISTON", variant="latin_1995")
('ЎзМУ ва АҚШ', 'OʻzBEKISTON')
>>> to_latin("AQShda va ToshDUga"), to_cyrillic("MChJning")
('AQŞda va ToşDUga', 'МЧЖнинг')

```

A word typed with broken case keeps it too: `OʻzBEKISTON` gives `ÖzBEKISTON`,
as the CLDR transform does. One known limitation: `АҚШ` and `AQŞ` have a
single letter for `Sh`, so they give `AQSH` in `latin_1995`, and `АҚШда` gives
`AQSHda`, where the official spelling is `AQSh`, `AQShda`. Telling the two
apart takes a list: `МЧЖ` is in that of 0.16.0, and gives `MChJ`.

**Protected spans.** Every span that `segments` finds — a URL, an e-mail
address, a DOI, markup, a placeholder, a path, a term, a token — comes out of
`convert`, `to_latin` and `to_cyrillic` byte for byte, for every source and
target; the test suite checks this on every golden input. Since 0.5.0 an
Uzbek suffix after a term, or after a token that ends in a digit or in two
capitals, is not part of its span, and is converted.

**Composed text.** `convert`, `to_latin` and `to_cyrillic` compose the text
outside protected spans (Unicode NFC) before they convert it. A letter typed
as a base letter and a combining mark — `O` followed by U+0308 COMBINING
DIAERESIS — is converted as the one letter, `Ö`, and the converted text comes
out in NFC; protected spans still come out byte for byte. `detect_script`
reads the text in NFC too. `script_spans`, `homoglyph_spans`,
`fold_homoglyphs`, `segments` and `normalize_apostrophes` do not compose:
their pieces join to the input exactly as it was. `validate` reports such a
letter as `decomposed`.

## Known lossy mappings

Four Cyrillic letters occur only in Russian
loanwords, and folding them is deliberate; `ъ` is dropped where the 1995
spelling drops it:

| Letter | Behaviour | Reason |
| --- | --- | --- |
| щ | merges with ш → `sh` | no distinct sound in Uzbek |
| ы | merges with и → `i` | no distinct sound in Uzbek |
| ь | dropped, except `y` before `о` (`бульон` → `bulyon`); not reversible by the rules, except in a month name standing alone (`iyun` → `июнь`); the table of stems has the common words (`avtomobil` → `автомобиль`) | not represented in either Latin alphabet |
| ц | `s` at the end of a word and before Uzbek suffixes only, `ts` after a vowel elsewhere, `s` otherwise; not reversible by the rules (`марганец` → `marganes` → `марганес`); the table of stems has the common words (`rekonstruksiya` → `реконструкция`) | a heuristic; loanword spelling is genuinely inconsistent |
| ъ | dropped after a consonant before `е ё ю я` and after `ў` (`объект` → `obyekt`, `мўъжиза` → `moʻjiza`), `ʼ` elsewhere; not reversible by the rules; the table of stems has the common words (`obyekt` → `объект`) | the 1995 spelling writes no mark there, so the Latin side has nothing to restore it from |

The [table of stems](table-of-stems.md) restores these
letters in the words that lex.uz writes them in; other words come back by
the rules.

## Script detection is a heuristic

A `latin_2026` word containing none of
the four reformed letters is indistinguishable from a `latin_1995` one. That is
harmless for nearly every word — the two orthographies write them identically —
but not for a separated s+h: `Ishoq` is Исҳоқ in `latin_2026` and Ишоқ in
`latin_1995`. With `source="auto"` such a word is read as the words around it
show (see [Text in more than one orthography](converting.md#text-in-more-than-one-orthography)),
and a short text may show too
little. Pass `source` explicitly when the orthography is known from context.

## Out of scope

`normalize` folds orthography, not romanization choice. It
does not treat `Xomidov` and `Khomidov`, or `Jasur` and `Zhasur`, as the same
string — those are different transcription conventions, and collapsing them
would merge names belonging to different people. Handle them upstream as scored
candidates. Translation matching and fuzzy or edit-distance matching are
likewise out of scope.

## Known limitations

What the letters of a text do not tell, and what the library does then.
Each is a choice, not an accident; the tests hold the library to it.

- **A word in two scripts.** A word typed with letters of both alphabets --
  a Cyrillic `Е` (U+0415) in `IgE`, a Latin `e` in `Тошкeнт` -- has a
  Cyrillic letter, so it is read as Cyrillic: `IgЕ` gives `IgYe` in
  `latin_1995`. Pass `fold=True` (since 0.8.0), or run `fold_homoglyphs`
  first, to read it in the alphabet most of its letters are in (see
  [Detect what you were handed](converting.md#detect-what-you-were-handed)). It is not the default: a word with as many
  letters of each, or with a letter that has no look-alike, cannot be told,
  and `fold` leaves it as it is.
- **A mark at the end of a word.** After `o` or `g`, a mark at the end of a
  word is a closing quote when it pairs with a quote that opens before it on
  its line (since 0.9.0; see [The two modifier marks](orthographies.md#the-two-modifier-marks)): `'ma'no'` gives
  `'маъно'`, but `'bog'` gives `'бог'` too, though it may be `bogʻ` with its
  closing quote missing. A closing `ʻ` pairs only with the same opening `ʻ`:
  in `'Sogʻ boʻlingʻ dedi` it does not pair with `'`, so the mark at the end
  of the first word is the closing one, the reading of 0.8.0: `'Сог' бўлинғ
  деди`, not `'Соғ бўлинг' деди`. `convert_detailed` marks such a word
  `closing-quote`, with the other reading.
- **One 2026 word in a short text read with `auto`.** `source="auto"` reads a
  whole text as `latin_2026` when its words with a 2026 letter -- `ş ç ğ ö`,
  or `ș`, as Romanian names have it -- are no fewer than those with `sh` or
  `ch` and none has `oʻ` or `gʻ` (see
  [Text in more than one orthography](converting.md#text-in-more-than-one-orthography)),
  and then `sh` is s and h: `Brașov va Toshkent` → `Брашов ва Тосҳкент`.
  When the text is known to be 1995, pass `source="latin_1995"`: `Brașov`
  is then foreign and stays as it is (since 0.9.0), `Brașov ва Тошкент`.
- **`ts` and `s` in foreign proper names.** The rules write `ц` for `ts`
  (see [Context-dependent rules](orthographies.md#context-dependent-rules)), and the table of stems has common words.
  Of names it has the official ones of countries and territories
  whose official Cyrillic no rule gives back, four since 0.8.0 with `тс`
  or `с` there (`Botsvana` → `Ботсвана`) and 20 since 0.9.0, and since 0.15.0
  a list of places and people, now 101 (`Irkutsk` → `Иркутск`; see the next
  item and [Names of places and people](table-of-stems.md#names-of-places-and-people)). Any other name is
  written by the rules; keep one as it is written with
  `Protect(terms=...)`. `convert_detailed` marks each `ц` the rules wrote
  for `ts` as `ts-split`, with the form with `тс`.
- **`ь`, `э` and `йо` that the Latin does not show.** The 1995 Latin
  alphabet has no letter for `ь`, for `э` inside a word, or for `йо` apart
  from `yo`; where a Latin word gives no sign of them, they are not put back
  (`Olga` → `Олга`, `Igor` → `Игор`, for Ольга, Игорь). This is on
  purpose: the library writes the Cyrillic of the 1995 rules, and the table
  restores these letters only in the words lex.uz writes them in and, since
  0.9.0, in the 20 official names of the classifier that have them
  (`Belgiya` → `Бельгия`, `Pitkern` → `Питкэрн`, `Mayotta` → `Майотта`;
  0.8.0 wrote `Белгия`, `Питкерн`, `Маётта`), and, since 0.15.0, in the
  names of its list of places and people. An official name of the table keeps
  its Cyrillic before a suffix as it is: `Belarusda` → `Беларусьда`,
  `Tayvanga` → `Тайваньга`; whether official Cyrillic writes the `ь` there
  is an open question. `Men oroli` with its suffixes is the name (`Men
  orolida` → `Мэн оролида`), even in a sentence that begins with the
  pronoun `Men` and goes on with `oroli...`.
- **A name, then an apostrophe and a suffix.** After an abbreviation Cyrillic
  drops the mark since 0.16.0 (`BMT'ga` → `БМТга`), but `Botsvanaʼga` is read by
  the rules for now, as one word with the tutuq belgisi in it: `Боцванаъга` (a
  name of the table is not found with a mark after it). Keep such a word as it
  is written with `Protect(terms=...)`. After a technical abbreviation or name,
  which stays in Latin (0.12.0), the mark stays: `PDF'ga` → `PDFʼга`.
- **Abbreviations that are not in the list.** `RMK`, `BMT` and most others need no
  list. One whose Cyrillic has a letter that the Latin does not show, `REV`
  for `РЭВ`, is read by the rules (`РЕВ`) until it is in
  `UZBEK_ABBREVIATIONS`. In a word of six capitals or more `TS` is `Ц`, also when
  it is an abbreviation with its suffix in capitals (`RTSLAR` → `РЦЛАР`).
- **A part beside a technical abbreviation.** The rule sees capitals, not
  words: `PDF-FAYL` stays, though `FAYL` is Uzbek, and `PDF/A-2b` gives
  `PDF/A-2б`, since it keeps one part and no more. `Google` and the other names
  are read in their own spelling only: `GOOGLE` gives `ГООГЛЕ`.
- **`e-` and a hyphen.** `e-pochta` and `e-hukumat` give `е-почта` and
  `е-ҳукумат`: the prefix is the Cyrillic `е` with its hyphen, as official
  texts write it. This is on purpose.
- **Russian passages.** Cyrillic text is converted as Uzbek, Russian
  passages included: `щ` becomes `sh` and `ы` `i` (see
  [Known lossy mappings](#known-lossy-mappings)). `skip_russian=True` (since 0.8.0; in JavaScript since
  0.9.0) keeps the passages `russian_spans` finds, but that is a
  heuristic: it finds 24 of 40 Russian passages of its test set (see
  [Russian passages](passages.md#russian-passages)). A short Russian sentence, or one without `щ`,
  `ы` and two function words, is converted. An Uzbek sentence of three
  words or more without `ў қ ғ ҳ` is kept if it has two words such as `она`
  and `от`, or if it has `щ` or `ы` and no other word that the library knows to
  be Uzbek (`Чемпион лыжани ечди.`).
- **Words with two readings.** Some Latin words are two words in Cyrillic, and
  the library writes one of them, whatever the text is about. `yod` is `ёд`
  (memory) and `йод` (iodine): it gives `ёд`, and `yodli tuz` gives `ёдли туз`,
  while `yodlangan` gives `йодланган`, as lex.uz has it. To Latin both are `yod`.
  `mol` is `мол` (cattle) and `моль` (the unit of chemistry): it gives `мол`.
  `convert_detailed` does not mark these words: read a text about chemistry by
  eye.
- **English passages.** English in a text is converted as Uzbek. Into the
  1995 alphabet that changes little, but `The` gives `Тҳе` in Cyrillic, and
  `She` gives `Şe` in the 2026 alphabet. `skip_english=True` (since 0.11.0)
  keeps the passages `english_spans` finds, 70 of 80 of its test set and
  none in 90 Uzbek texts, and since 0.18.0 single words of a list (see
  [English passages](passages.md#english-passages)). It is off by default, but for documents. A name in an Uzbek
  sentence, outside quotes, and a title with no small word of English are
  missed; keep them with `Protect(terms=...)`.
- **Codes and numbers of models.** `SH-200` and `CHM-7` are read as abbreviations:
  `Ş-200` in the 2026 alphabet, `Ш-200` in Cyrillic. If it is the code of a
  model, it should stay: `convert_detailed` marks it (`code-or-abbreviation`,
  0.18.0), and `Protect(terms=...)` keeps it. A code of three parts or more with
  a number, `ID-CH-0045`, stays by itself when it has `SH` or `CH`; `UZ-AB-0045` is
  `УЗ-АБ-0045` in Cyrillic, and `ID-AB-0045` is `ID-АБ-0045`, since `ID` stays.
- **`Ц` at the start of a name.** `Цой` is `Soy` in Latin and `Эргашев Ц.` has `S.`,
  by the rule for `ц`. A passport may have `Tsoy`: `convert_detailed` marks such a name
  and such an initial (`name-with-ts`, 0.18.0), but no common word, `Цирк` or `Цемент`.
- **Documents.** What `convert_document` does not convert, and the two places
  where a paragraph differs from `convert`, are listed in [documents.md](documents.md).

Limits of one part of the library are where that part is described:
[dates](orthographies.md#dates-and-month-names),
[Roman numerals](orthographies.md#roman-numerals),
[abbreviations, codes and units](protecting.md#known-limitations),
[spelling suggestions](spelling.md#known-limitations).

## The 2026 spelling rules

Law No. O'RQ-1184 fixes the 2026 alphabet.
Detailed spelling rules for it have not been adopted yet (December 2026). Until
they are, the library applies the 1995 rules with the four letters replaced,
and writes a real s + h without the separator. When official rules are
published, the outputs they change will change in a minor release, with a
golden diff.

## Rules version

`RULES_VERSION` names the rules the conversion functions
follow:

```python
>>> from akademtranslit import RULES_VERSION
>>> RULES_VERSION
'uz-2026-alphabet+project-2027.01'

```

The part before `+` is the official basis: `uz-2026-alphabet` is the 2026
alphabet of Law No. O'RQ-1184, without official spelling rules. The part after
it is this project's rule set, named by the year and month of the release that
last changed the output of `convert`, `to_latin` or `to_cyrillic`. When that
release is the second or a later one in its month to change the output, its
number in the month follows: 0.3.0 was `2026.11`, 0.3.2 `2026.11.2`, 0.4.0,
with the table of stems, `2026.12`, 0.4.1 `2026.12.2`, 0.5.0 `2026.12.3`,
0.6.1, with the quote marks around a word, `2026.12.4`, 0.8.0, with the
quote that closes a word after `o` or `g` and the official names,
`2026.12.5`, 0.9.0, with 20 more official names, the closing mark in
Cyrillic, the quote that pairs on its line and the foreign words of
`latin_1995`, `2026.12.6`, and 0.12.0, with the technical abbreviations and
names that stay as they are, is `2026.12.7`. That of 0.14.0, with the loanwords of
the table of stems, is `2026.12.8`, and that of 0.15.0, with the names of places
and people, the misspelt loanwords and the double `ц`, is `2026.12.9`. That of
0.16.0, with the abbreviations of Uzbek and 14 more stems, is `2026.12.10`, and that
of 0.17.0, with the roots of scientific terms, is `2026.12.11`; that of 0.17.1, with the
names of cells and the loanwords with `s` for `z`, is `2026.12.12`, and that of 0.18.0,
with the terms in `-oz` and `-oza` written with `s`, the codes with `SH` or `CH` that stay
and the unit `°F`, is `2026.12.13`. That of 0.19.0, with more of what stays in Latin and the
units of measurement, is `2027.01`. A release
that changes none of their output keeps the value, as 0.7.0 does, and 0.11.0, whose
`skip_english` is off by default, and 0.13.0; so does one that changes only what
`Protect(terms=...)` keeps, as 0.5.1 does, or only the order of `sort_key`,
as 0.6.0 does, or only the key of `normalize`, as 0.10.0 does. The table is
part of the rules: a new table is a new value. Store it next to converted
text to know which rules produced it.
