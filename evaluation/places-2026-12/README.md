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
apostrophe, a Russian word, ц for Latin s). With the table of
`proper-names.tsv` the library writes the official Cyrillic of 225 (0.8.0)
and 245 (0.9.0) of the 249.

## proper-names.tsv

The names the Latin → Cyrillic table takes from `classifier-check.tsv`:
the classifier's official Cyrillic, which no rule of the 1995 Latin can
give back; and one from lex.uz.

- 0.8.0 — the `ts-or-s` rows (4): the Latin name writes `ts` or `s` for the
  letters тс or с, and the rules write ц.
- 0.9.0 — the `soft-sign` rows (14) and the `e-or-yo` rows (4): the official
  Cyrillic writes ь, э or й where the Latin name carries no sign of it
  (`Polsha` → `Польша`, `Pitkern` → `Питкэрн`); and two `other` rows,
  `Fransiya` and `Shveysariya`, whose official Cyrillic writes ц for the
  Latin s (`Франция`, `Швейцария`).
- 0.14.0 — `Sent-Kits` on its own, not from the classifier: lex.uz writes
  `Сент-Китс` (8 times in 7 documents, `evaluation/lexuz-2026-12/`), and the
  rules read its `ts` as ц.

The four other `other` rows stay with the rules: the official name is
another form of it (`БРУНЕЙ-ДОРУССАЛОМ`, `СЕНТ-ВИНСЕНТ ВА ГРЕНАДИН`), has a
Russian word (`И`), or an apostrophe whose Cyrillic the classifier writes
as `'` (`КОТ Д'ИВУАР`).

| Column | Content |
| --- | --- |
| `latin_1995` | the name as one writes it in a sentence, first letters capital (`va`, `oroli` small) |
| `cyrillic` | its Cyrillic, the classifier's letters in the same case |
| `source` | `classifier-2016`, or `lexuz-2026-12` for `Sent-Kits` |
