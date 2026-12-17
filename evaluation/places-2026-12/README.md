# Official foreign place names, December 2026

Two files: `classifier-check.tsv`, the short names of a state classifier with
what akademtranslit 0.7.0 writes for them in Cyrillic, and `proper-names.tsv`,
the names the Latin → Cyrillic table takes from it.

## Source

The classifier of the countries of the world: annex 5 to the decision of the
State Customs Committee of 29.02.2016 No. 01-02/15-07, registered by the
Ministry of Justice on 06.04.2016 under No. 2773. Its official texts are on
lex.uz: Latin <https://lex.uz/docs/-2924955>, Cyrillic
<https://lex.uz/docs/2924955>. Official documents are not objects of
copyright (Law of the Republic of Uzbekistan "On Copyright and Related
Rights", Article 8). The rows were read from the two pages in December 2026,
249 short names with both scripts; names that the classifier prints in
capitals are kept so in `classifier-check.tsv`.

## classifier-check.tsv

| Column | Content |
| --- | --- |
| `latin` | the short Latin name, its apostrophes as `normalize_apostrophes` writes them |
| `cyrillic_official` | the short Cyrillic name of the classifier |
| `cyrillic_0_7_0` | `convert(latin, "latin_1995", "cyrillic")` of akademtranslit 0.7.0 |
| `class` | `same`, `ts-or-s`, `soft-sign`, `e-or-yo` or `other` |

The counts at 0.7.0: `same` 221, `soft-sign` 14, `e-or-yo` 4, `ts-or-s` 4,
`other` 6 (another form of the name in the other script, an elision
apostrophe, a Russian word, ц for Latin s).

## proper-names.tsv

Only the `ts-or-s` rows: the Latin name writes `ts` or `s` for the letters
тс or с, and the rules write ц, which no rule can tell apart. The other
classes stay with the rules on purpose: the Latin name carries no sign of a
soft sign, э or йо, and the converter writes the Uzbek Cyrillic of the
1995 rules for it.

| Column | Content |
| --- | --- |
| `latin_1995` | the name as one writes it in a sentence, first letters capital |
| `cyrillic` | its Cyrillic, the classifier's letters in the same case |
| `source` | `classifier-2016` |
