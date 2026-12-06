# Official spellings

`rasmiy-yozuvlar.tsv` lists 36 words whose spelling the library should get
right, and whether each is a headword in two official spelling dictionaries:

- `katta`: «Oʻzbek tilining katta imlo lugʻati» (Kafolat print, 2023);
- `oquv`: «Oʻzbek tilining oʻquv imlo lugʻati» (Kafolat print, 2023).

Each word is a headword in at least one of them. The file has only the words
and `yes` or `no` for each dictionary: no text of the dictionaries.

`tests/test_official_spellings.py` checks that each word converts to Cyrillic
and back unchanged, and, where lex.uz writes it in both scripts
(`evaluation/lexuz-2026-12/`, in at least 3 documents), that the library
converts it to lex.uz's Cyrillic and back (`byudjet` ↔ бюджет, `obyekt` ↔
объект, `pavilyon` ↔ павильон). Two words are the known exception: the
library writes the month names in Latin as the Katta lugʻat does, `sentabr`
and `oktabr`, so `sentyabr` and `oktyabr` come back as those.

The comment line at the top of the file is in Uzbek, as it came.

## License

The same as the repository: MIT.
