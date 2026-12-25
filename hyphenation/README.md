# Hyphenation patterns for Uzbek

Where an Uzbek word may be divided at the end of a line, for programs that read
patterns. They are made from the rules of `akademtranslit.hyphenate` by
`tools/make_hyphenation.py`; do not edit them by hand. MIT License.

| Orthography | TeX | LibreOffice |
| --- | --- | --- |
| Latin, 1995 | `hyph-uz-latn.tex` | `hyph_uz_Latn.dic` |
| Latin, 2026 | `hyph-uz-latn-2026.tex` | `hyph_uz_Latn_2026.dic` |
| Cyrillic | `hyph-uz-cyrl.tex` | `hyph_uz_Cyrl.dic` |

The files are UTF-8. In the 1995 alphabet the marks are the letters U+02BB
(`oʻ`, `gʻ`) and U+02BC (`maʼno`), not an ASCII apostrophe or a quotation mark:
`akademtranslit.normalize_apostrophes` writes them.

**What the patterns do.** They divide only where the rules are certain, so they
leave out places that a reader would find: `taklif` has none, since `kl` is
parted in that word and not in others. Before a suffix it is parted (0.15.0):
`tilak-lar`, `kerak-li`. They never leave one letter alone. What
they cannot see is that a word is an abbreviation: `hyphenate` leaves `BMTda` as
it is, and the patterns part `-da`; a program has its own setting for words with
capitals. A letter that Uzbek does not have is in no pattern.

**What they were checked with.** A small reader of the same algorithm, in
`tools/make_hyphenation.py`, against `hyphenate` (`tests/test_hyphenation.py`).
Also, once, in the programs, with the patterns of 0.13.0, on 20,000 words of
`evaluation/lexuz-2026-12/` in each orthography: LuaTeX 1.17 and LibreOffice 24.2
divided every one as that reader does.

**TeX.** LuaTeX loads patterns in a document. XeTeX does so only when its format
is made (`xetex -ini`), and otherwise stops at `\patterns`; pdfTeX has no
Unicode, so these files are not for it. The two marks are letters for TeX only if
they have a `\lccode`; without it, a word with one is not divided:

```tex
\newlanguage\uzbek \language=\uzbek
\lccode"02BB="02BB \lccode"02BC="02BC
\input hyph-uz-latn.tex
\lefthyphenmin=2 \righthyphenmin=2
```

**LibreOffice** reads a `.dic` file from an extension whose `dictionaries.xcu`
names it for a locale (`uz-UZ`, `uz-Cyrl-UZ`) with the format `DICT_HYPH`. The
`.dic` files have some patterns more than those for TeX: its reader takes one
pattern at each letter, not all that end there.
