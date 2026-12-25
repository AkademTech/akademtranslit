# Russian passages in Cyrillic text, December 2026

Two files. `one-word.tsv` (0.16.0) is described at the end.

`sentences.tsv`: 100 short sentences written for akademtranslit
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
other than its quote.

| | 0.8.0 to 0.15.0 | 0.16.0 |
| --- | ---: | ---: |
| Russian passages found | 24 of 40 (60 %) | 24 of 40 |
| — Russian sentences | 18 of 30 | 18 of 30 |
| — Russian quotes in Uzbek sentences | 6 of 10 | 6 of 10 |
| false signals in Uzbek sentences | 1 of 60 | 0 of 60 |
| false signals around the quotes | 0 of 10 | 0 of 10 |

The passages missed have neither `щ` nor `ы` and fewer than two different
function words (`Погода сегодня тёплая и солнечная.`, `Кўргазма «Искусство
и время» деб аталади.`). The false signal was `Оркестр классик музыка ижро
этди.`: `музыка` is written with `ы`, as Russian writes it. No golden input
of the library but the ones tagged `russian-0.8.0` has a span.

`russian_spans` is a heuristic, not language identification: it reads the
letters `ў қ ғ ҳ`, `щ ы`, 28 Russian function words and, since 0.16.0, Uzbek
words and endings, and nothing else.

## One Russian word in an Uzbek sentence

`one-word.tsv` was written by the project for 0.16.0. Until then one word with
`щ` or `ы` made a whole Uzbek sentence Russian (`Дадам борщ пиширди.`).

| Kind | Rows | What |
| --- | ---: | --- |
| `uz` | 200 | an Uzbek sentence of three words or more without `ў қ ғ ҳ`, with one word, a loanword or a name, that has `щ` or `ы`; the column `word` names it |
| `ru` | 100 | a Russian sentence with `щ` or `ы`, most with fewer than two function words, and many with a name of Uzbekistan or a word that ends like an Uzbek one (`найди`, `чемодан`, `тренинг`) |

What `python tools/evaluate_russian.py` counts:

| | 0.15.0 | 0.16.0 |
| --- | ---: | ---: |
| Uzbek words (not counting the one) taken for Russian | 549 of 549 | 3 of 549 |
| — sentences they are in | 200 of 200 | 1 of 200 |
| Russian sentences found whole | 100 of 100 | 99 of 100 |

The sentence is `Иван Грозный даврини эсланг.`; the Russian one that is lost is
`Дима Билан выступил вчера.`, a name that is the Uzbek word for "with".

The first number is better than what to expect elsewhere. The lists of words and
endings were made with these sentences at hand: the first version, made before
its misses were looked at, took 81 of the 549 words. Of 53 other
sentences, written when the lists were ready and not used to change them, 12 are
still read as Russian (31 of 143 words). The Russian side was checked on a larger
text too, the 192,397 Russian strings of the programs of a computer: 97,431 of
the 97,433 passages that 0.15.0 finds there are found. The strings are not
in this repository.
