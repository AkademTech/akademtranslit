# Russian passages in Cyrillic text, December 2026

One file, `sentences.tsv`: 100 short sentences written for akademtranslit
0.8.0, to measure `russian_spans`, the heuristic that `convert(...,
skip_russian=True)` uses to keep Russian passages of a Cyrillic text as they
are. They were written by the project for this file; none is taken from
another text.

| Kind | Rows | What |
| --- | ---: | --- |
| `ru` | 30 | a Russian sentence |
| `ru-quote` | 10 | an Uzbek sentence with a Russian quote in it (`«…»`, `"…"`, `„…“`) |
| `uz` | 60 | an Uzbek Cyrillic sentence, many with Russian loanwords (`автомобиль`, `компьютер`, `объект`, `съезд`, `концерт`) and some with Uzbek words that are Russian function words too (`она`, `от`, `из`) |

| Column | Content |
| --- | --- |
| `id` | `r001` … `r100` |
| `kind` | `ru`, `ru-quote` or `uz` |
| `text` | the sentence |
| `russian` | the Russian passage: the sentence, or the inside of the quote; empty (and its tab left out) for `uz` |

## The measurement

`python tools/evaluate_russian.py` (and `tests/test_changes_0_8_0.py`). A
passage is *found* when `russian_spans(text)` has exactly its span; a
*false signal* is a span in an Uzbek sentence, or one in a `ru-quote` row
other than its quote. With akademtranslit 0.8.0:

| | |
| --- | ---: |
| Russian passages found | 24 of 40 (60 %) |
| — Russian sentences | 18 of 30 |
| — Russian quotes in Uzbek sentences | 6 of 10 |
| false signals in Uzbek sentences | 1 of 60 |
| false signals around the quotes | 0 of 10 |

The passages missed have neither `щ` nor `ы` and fewer than two different
function words (`Погода сегодня тёплая и солнечная.`, `Кўргазма «Искусство
и время» деб аталади.`). The false signal is `Оркестр классик музыка ижро
этди.`: `музыка` is written with `ы`, as Russian writes it. No golden input
of the library but the ones tagged `russian-0.8.0` has a span.

`russian_spans` is a heuristic, not language identification: it reads the
letters `ў қ ғ ҳ`, `щ ы` and 28 Russian function words, and nothing else.
