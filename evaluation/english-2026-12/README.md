# English passages in Uzbek text, December 2026

`sentences.tsv`: 170 short texts written for akademtranslit 0.11.0,
to measure `english_spans`, the heuristic that `convert(...,
skip_english=True)` uses to keep English passages of an Uzbek text as they
are. They were written by the project for this file; none is taken from
another text, and the people, the articles and the addresses in them are
invented.

| Kind | Rows | What |
| --- | ---: | --- |
| `en-abstract` | 20 | a sentence of an abstract |
| `en-name` | 14 | the name of an organisation |
| `en-address` | 6 | an address, or a line with one |
| `en-reference` | 8 | an entry of a list of references |
| `en-title` | 14 | a title, a heading, keywords |
| `en-sentence` | 8 | another English sentence |
| `en-quote` | 10 | an Uzbek sentence, in Latin or in Cyrillic, with an English quote or bracket in it |
| `uz` | 90 | an Uzbek text: with an English name in it (`The Lancet`, `World Bank`), with Uzbek words that are English function words too (`but`, `may`, `it`, `his`, `on`, `do`), or with neither |

| Column | Content |
| --- | --- |
| `id` | `e001` … `e170` |
| `kind` | one of the kinds above |
| `text` | the text |
| `english` | the English passage: the text, or the inside of the quote; empty (and its tab left out) for `uz` |

## The measurement

`python tools/evaluate_english.py` (and `tests/test_changes_0_11_0.py`). A
passage is *found* when `english_spans(text)` has exactly its span; a *false
signal* is a span in an Uzbek text, or one in an `en-quote` row other than
its quote. With akademtranslit 0.18.0, which has a list of words too; 0.12.0,
with the words of names (`NAME_WORDS`); and 0.11.0 before them:

| | 0.18.0 | 0.12.0 | 0.11.0 |
| --- | ---: | ---: | ---: |
| English passages found | 70 of 80 (88 %) | 68 of 80 (85 %) | 57 of 80 (71 %) |
| — sentences of abstracts | 19 of 20 | 19 of 20 | 19 of 20 |
| — names | 14 of 14 | 14 of 14 | 9 of 14 |
| — addresses | 6 of 6 | 6 of 6 | 3 of 6 |
| — references | 3 of 8 | 3 of 8 | 3 of 8 |
| — titles | 13 of 14 | 11 of 14 | 10 of 14 |
| — other sentences | 6 of 8 | 6 of 8 | 5 of 8 |
| — quotes in Uzbek sentences | 9 of 10 | 9 of 10 | 8 of 10 |
| false signals in Uzbek texts | 0 of 90 | 0 of 90 | 0 of 90 |
| false signals around the quotes | 0 of 10 | 0 of 10 | 0 of 10 |

Since 0.18.0 `english_spans` finds single English words too. In two of the 90
Uzbek texts it finds one, in an English name: the `Chrome` of `Google Chrome`
and the `School` of `Harvard Business School`. They are no false signals, nor
is the `School` of `Silk Road Business School` in the closed set below.

The limits of `english_spans` were chosen on this file and on the sentences
below, so these numbers are not those of a text it has not seen; those are in
the next section.

The passages missed have no function word that Uzbek has not, and no word of
names (`Modern problems of linguistics`, `Local breeds adapt better to hot
summers.`), or too few (`Water for Life`). Of
a reference, a part may be found or nothing: a sentence of it with no function
word (`Folk music of Central Asia.`) is read on its own.

## A closed set

`holdout.tsv`: 50 English texts and 30 Uzbek ones (columns: the id, `h001` …
`h080`; `en` or `uz`; the text), all invented, written apart from the rule and
not opened until the rule of 0.12.0 was finished. It was measured once, and
the rule was not changed after it. An English text counts as found when a
passage is found in it, and as whole when all of it is:

| | 0.18.0 | 0.12.0 | 0.11.0 |
| --- | ---: | ---: | ---: |
| English texts found | 42 of 50 (84 %) | 41 of 50 (82 %) | 26 of 50 (52 %) |
| — whole | 39 of 50 (78 %) | 38 of 50 (76 %) | 25 of 50 (50 %) |
| false signals in Uzbek texts | 0 of 30 | 0 of 30 | 0 of 30 |

A text with nothing but a single word found is not counted as found.

All of the names, the addresses and the lines of a form are found (`h001` …
`h016`). Of the six references, three are found in part and three not at all;
the others missed, six in 0.12.0 and five in 0.18.0, are sentences and titles
with few function words (`Improving water efficiency in cotton farming`). From
0.12.0 on the set is open: a later rule may have been chosen on it.

## Single words

`words.tsv` and `words-uzbek.txt` (0.18.0) measure what `skip_english=True`
keeps besides the passages: the words of the list in
`src/akademtranslit/english_words.py`. Both were written by the project, as the
sentences above were.

`words.tsv` has 48 Uzbek sentences with an English word, name, abbreviation or
short passage in them, one with nothing between it and an Uzbek suffix
(`Chromega`), one with a mark there (`Photoshopʼni`):

| Column | Content |
| --- | --- |
| `gap` | the sentence, in the 1995 alphabet |
| `2026` | `convert(gap, target="latin_2026", skip_english=True)` as it must be |
| `kirill` | the same with `target="cyrillic"` |

`words-uzbek.txt` has 52 Uzbek sentences, one in a line, whose words look like
English ones (`Finish`, `Match`, `Torchi`, `irishi`): there `skip_english=True`
must change nothing.

| | 0.18.0 | 0.17.1 |
| --- | ---: | ---: |
| `words.tsv` right in the 2026 alphabet | 48 of 48 | 2 of 48 |
| `words.tsv` right in Cyrillic | 48 of 48 | 2 of 48 |
| `words-uzbek.txt` as without `skip_english` | 52 of 52 | 52 of 52 |

Of the 105,832 words of `lexuz-2026-12`, `skip_english=True` keeps five:
`fashion`, `rich`, `shopping`, `sponsorship` and `road-shou`, English words that
the laws have in Cyrillic letters (the last one since 0.12.0).

## No false signal in Uzbek sentences

`evaluation/` has no Uzbek running text, so the tool makes sentences of 3 to
12 words of `lexuz-2026-12`, drawn as often as they occur there, with a fixed
seed, 20,000 of each sort in each of the two Latin orthographies:

| Sort | Sentences | False signals |
| --- | ---: | ---: |
| plain | 40,000 | 0 |
| salted: one to three of the Uzbek words that English has too (`of`, `and`, `but`, `in`) | 40,000 | 0 |
| named: one of 29 English names (`The New York Times`, `Bank of America`, `Microsoft Word for Mac`) | 40,000 | 0 |
| the Latin cells of the other files of `evaluation/` | 390 | 0 |

In 4,036 of the named sentences it finds a word of the name, `Chrome`, `School`
or `Children` (0.18.0): English, and no false signal.

No English word that `english_spans` needs (`STRONG_WORDS`) is a word of
`lexuz-2026-12`, so a plain sentence cannot be found by one; the named
sentences are the test of those words, and of `NAME_WORDS`, of which eight
(`trade`, `limited`, `development`, …) are in `lexuz-2026-12` too. The words
are drawn at random: these are not sentences that someone wrote.
