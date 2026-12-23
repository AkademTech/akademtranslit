# English passages in Uzbek text, December 2026

One file, `sentences.tsv`: 170 short texts written for akademtranslit 0.11.0,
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
its quote. With akademtranslit 0.11.0:

| | |
| --- | ---: |
| English passages found | 57 of 80 (71 %) |
| — sentences of abstracts | 19 of 20 |
| — names | 9 of 14 |
| — addresses | 3 of 6 |
| — references | 3 of 8 |
| — titles | 10 of 14 |
| — other sentences | 5 of 8 |
| — quotes in Uzbek sentences | 8 of 10 |
| false signals in Uzbek texts | 0 of 90 |
| false signals around the quotes | 0 of 10 |

The limits of `english_spans` were chosen on this file and on the sentences
below, so these numbers are not those of a text it has not seen.

The passages missed have no function word that Uzbek has not (`World Health
Organization`, `Tashkent State University`, `All rights reserved.`), or too
few for their length (`Teaching English through games`). Of three references,
a part is found or nothing: a sentence of a reference with no function word
(`Newtown: School Books.`) is read on its own.

## No false signal in Uzbek sentences

`evaluation/` has no Uzbek running text, so the tool makes sentences of 3 to
12 words of `lexuz-2026-12`, drawn as often as they occur there, with a fixed
seed, 20,000 of each sort in each of the two Latin orthographies:

| Sort | Sentences | False signals |
| --- | ---: | ---: |
| plain | 40,000 | 0 |
| salted: one to three of the Uzbek words that English has too (`of`, `and`, `but`, `in`) | 40,000 | 0 |
| named: one of 29 English names (`The New York Times`, `Bank of America`, `Microsoft Word for Mac`) | 40,000 | 0 |
| the Latin cells of the other files of `evaluation/` | 389 | 0 |

No English word that `english_spans` needs (`STRONG_WORDS`) is a word of
`lexuz-2026-12`, so a plain sentence cannot be found by one; the named
sentences are the test of those words. The words are drawn at random: these
are not sentences that someone wrote.
