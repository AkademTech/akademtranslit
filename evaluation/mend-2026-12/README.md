# Text copied from a PDF, December 2026

What `mend` (0.18.0) is measured with. Four files:

- `tiklash.tsv`, 66 texts with the damage that copying from a PDF does, and what
  each was;
- `tegilmasin.txt`, 37 texts that look damaged and are not, or are in another
  language: `mend` must give them back byte for byte;
- `juftlar.tsv`, 348 words with a hyphen at the end of a line: 221 pairs that keep
  it and 127 divided words that do not;
- `sozlar.tsv`, 17 such words with a list of words that has their halves.

## Source

Written for this purpose by AkademTech, December 2026. The sentences are made up;
the damage is of the kinds seen in text copied from PDF files.

## Format

UTF-8, a text in each line. In the TSV files a line end in a text is `\n`, two
characters, and the first line is a header. `tiklash.tsv`:

| Column | Content |
| --- | --- |
| `buzuq` | the text as it was copied |
| `togri` | the text as it was |
| `guruh` | what is damaged: `belgi`, a mark apart from its letter; `ichki`, a word divided within a line; `kochirish`, a word divided at the end of a line; `belgi-harf`, glyphs for two letters and characters that do not show; `satr`, the lines of a paragraph |

Rows of `ichki` are mended only with `words`, and the test gives it the words of
the column `togri`; those of `satr` with `lines=True`; the others without
options.

`juftlar.tsv` has `matn`, the text; `kutilgan`, what it is; and `guruh`: `juft`, a pair,
or `bolinma`, a divided word. `sozlar.tsv` has `matn`, `words`, the words of the list
with spaces between them, and `kutilgan`.

A mark that is not mended stays as the text has it: `ma’nosi` in `Bu so ‘ zning
ma’nosi keng.`

## Measure

| | 0.18.0 |
| --- | ---: |
| `tiklash.tsv` | 66 of 66 |
| `tegilmasin.txt`, without options, with `lines=True`, with `words` and with both | 37 of 37 |
| `juftlar.tsv`, `juft`, in Latin and in Cyrillic | 221 of 221 |
| `juftlar.tsv`, `bolinma`, in Latin and in Cyrillic | 127 of 127 |
| `sozlar.tsv`, with a set, a function and a `WordList` | 17 of 17 |

The texts were known while the rules were written, so this is a check and not an
estimate. `tests/test_mend.py` also takes the frequent words of
`evaluation/lexuz-2026-12/` apart and mends them, and texts made at random.

## License

The same as the repository: MIT.
