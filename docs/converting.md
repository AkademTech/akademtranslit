# Converting text

`convert`, `to_latin` and `to_cyrillic`: which orthography a text is read in, how to name
one, how to move a corpus to the 2026 alphabet, and the marks to put in order first. What
stays as it is (URLs, code, names) is in [protecting.md](protecting.md), Russian and English
in an Uzbek text in [passages.md](passages.md), the rules of the letters in
[orthographies.md](orthographies.md), and files in [documents.md](documents.md).

- [Convert between the three orthographies](#convert-between-the-three-orthographies)
- [Text in more than one orthography](#text-in-more-than-one-orthography)
- [Detect what you were handed](#detect-what-you-were-handed)
- [Name the orthography with a language tag](#name-the-orthography-with-a-language-tag)
- [Migrate an existing corpus to the 2026 alphabet](#migrate-an-existing-corpus-to-the-2026-alphabet)
- [Put the apostrophes in one form](#put-the-apostrophes-in-one-form)

## Convert between the three orthographies

```python
>>> from akademtranslit import convert
>>> convert("Тошкент", source="cyrillic", target="latin_2026")
'Toşkent'
>>> convert("Toshkent", source="latin_1995", target="latin_2026")
'Toşkent'
>>> convert("Toşkent", source="latin_2026", target="cyrillic")
'Тошкент'

```

`source` defaults to `"auto"`, which reads each word in the orthography it
shows (see the next section), and `target` defaults to `"latin_2026"`.

## Text in more than one orthography

With `source="auto"`, each word is read in the orthography it shows:

| A word with | is read as |
| --- | --- |
| a Cyrillic letter | `cyrillic` |
| `ş`, `ç`, `ğ` or `ö` (or `ș`, see [Other forms of `ö` and `ş`](orthographies.md#other-forms-of-ö-and-ş)) | `latin_2026` |
| `oʻ` or `gʻ`, with any apostrophe mark | `latin_1995` |
| o with macron or o with caron | `latin_2026`, without counting below |
| `sh` or `ch` only, or none of these | the Latin orthography of the text |

The Latin orthography of the text is `latin_2026` when the words with
`ş ç ğ ö` outnumber those with `oʻ`, `gʻ`, `sh` or `ch`, or equal them with no
`oʻ` or `gʻ` in the text; otherwise it is `latin_1995`. Words with o with
macron or o with caron are not counted, since foreign names carry them too.
So one foreign word does not turn a 1995 text into 2026, and the words of a
2026 text that show nothing are read as 2026:

```python
>>> from akademtranslit import to_cyrillic, to_latin
>>> to_cyrillic("Gödel teoremasi Toshkentda shu yil oʻqitiladi")
'Гўдел теоремаси Тошкентда шу йил ўқитилади'
>>> to_latin("Ishoq Şoşimov Toşkentda yaşaydi", variant="latin_1995")
'Isʼhoq Shoshimov Toshkentda yashaydi'

```

A Latin word in Cyrillic text is converted when it shows its orthography. A
text is mostly Cyrillic when it has a Cyrillic word and no more Latin words
than Cyrillic ones; converted to Cyrillic, it keeps the Latin words that show
nothing as they are, so a name such as Telegram stays:

```python
>>> to_cyrillic("Тошкент ŞAHAR")
'Тошкент ШАҲАР'
>>> to_cyrillic("Тошкентда Google ва Telegram хизматлари ишлайди")
'Тошкентда Google ва Telegram хизматлари ишлайди'
>>> to_latin("Тошкентда Google ва Telegram хизматлари ишлайди")
'Toşkentda Google va Telegram xizmatlari işlaydi'

```

Only the text outside [protected spans](protecting.md) is counted.
`detect_script` still names one orthography for the whole text (see the next
section).

**[Known limitation](limits.md#known-limitations).** A short text has little to go on. In `Toshkent Gödel`
the one 2026 word outweighs the one word with `sh`, so `Toshkent` is read as
2026 and `to_cyrillic` gives `Тосҳкент Гўдел`. And a word that shows nothing
is read as the text around it: `Ishoq` alone is 1995 and gives `Ишоқ`, while
in a 2026 text it is the name Исҳоқ. Pass `source` when the orthography is
known.

## Detect what you were handed

```python
>>> from akademtranslit import detect_script, script_class, cyrillic_language
>>> detect_script("Самарқанд"), detect_script("Oʻzbekiston"), detect_script("Özbekiston")
('cyrillic', 'latin_1995', 'latin_2026')
>>> script_class("Тошкент"), script_class("Toshkent"), script_class("Tоshkent")
('cyrillic', 'latin', 'mixed')
>>> cyrillic_language("Ўзбекистон"), cyrillic_language("Мы здесь"), cyrillic_language("бир")
('uz', 'ru', 'unknown')

```

`detect_script` names one orthography for the whole text, read in NFC as
`convert` reads it (`O` followed by U+0308 COMBINING DIAERESIS is `Ö`);
conversion with `source="auto"` reads each word instead. `script_class` answers a narrower
question with a closed set — `latin`, `cyrillic` or `mixed` — for the text as a
whole: the `о` in the third example is Cyrillic. `cyrillic_language` tells
Uzbek Cyrillic from Russian by the letters only one of them has (`ў қ ғ ҳ`
against `щ ы`); it is a routing heuristic, not a language identifier, and
short text is often `unknown`.

`script_spans` goes word by word. Each word gets the orthography it shows —
`cyrillic`, `latin_2026` (`ş ç ğ ö`), `latin_1995` (`oʻ`, `gʻ`), or `latin`
for a word written alike in both — and a word with letters from both alphabets
is `mixed`. Such a word is usually a slip: a Cyrillic `е` (U+0435) typed in a
Latin word looks right, matches nothing in a search, and makes the word
Cyrillic to `convert`. `fold_homoglyphs` writes each such word in the alphabet
most of its letters are in, replacing the others by their look-alikes
(`HOMOGLYPHS` in `tables.py`, chosen from the Unicode confusables); a word
with a letter that has no look-alike, or with as many letters of each, is left
alone. It also writes `ș`, s with comma below, as `ş` in a Latin word.
`homoglyph_spans` says which words it changes. Run text that people type
through `fold_homoglyphs` before `convert`:

```python
>>> from akademtranslit import fold_homoglyphs, homoglyph_spans, script_spans, to_cyrillic
>>> text = "Toshk" + chr(0x0435) + "nt shahri"  # U+0435 is a Cyrillic е
>>> [kind for piece, kind in script_spans(text)]
['mixed', None, 'latin']
>>> to_cyrillic(text) == text
True
>>> homoglyph_spans(text)
[(0, 8, 'Toshkent')]
>>> to_cyrillic(fold_homoglyphs(text))
'Тошкент шаҳри'

```

Since 0.8.0 `convert`, `to_latin` and `to_cyrillic` do this themselves with
`fold=True`: they run `fold_homoglyphs` on the text outside the protected
spans, after composing it, and leave the protected spans as they are. The
default is `fold=False`, the output of before; on the command line it is
`convert --fold`:

```python
>>> to_cyrillic(text, fold=True)
'Тошкент шаҳри'
>>> to_latin("Ig" + chr(0x0415), "latin_1995"), to_latin("Ig" + chr(0x0415), "latin_1995", fold=True)
('IgYe', 'IgE')

```

## Name the orthography with a language tag

Wherever a function takes an orthography, it also takes a BCP 47 language
tag:

```python
>>> from akademtranslit import convert, script_for_tag, tag_for_script
>>> convert("Тошкент", source="uz-Cyrl", target="uz-Latn-2026")
'Toşkent'
>>> script_for_tag("uz-Latn-1995")
'latin_1995'
>>> tag_for_script("latin_2026")
'uz-Latn-2026'

```

| Tag | Orthography |
| --- | --- |
| `uz-Cyrl` | `cyrillic` |
| `uz-Latn-1995`, `uz-1995` | `latin_1995` |
| `uz-Latn-2026`, `uz-2026` | `latin_2026` |
| `uz-Latn`, `uz` | `latin_1995` in 0.x, `latin_2026` from 1.0.0 |

Tags are matched without regard to case, and `_` is accepted in place of `-`.
A region (`uz-Latn-UZ`), extensions (`-t-…`, `-u-…`) and a private-use part
(`-x-…`) do not change the orthography and are ignored. Anything else raises
`ValueError`: another language or script, an unknown variant, a variant on
`uz-Cyrl`, a malformed tag. Nothing is guessed.

`uz-Latn` and `uz` name no orthography. In 0.x the library reads them as the
1995 orthography and raises a `FutureWarning`: version 1.0.0, due after Law
No. O'RQ-1184 takes effect on 22 April 2027, will read them as the 2026 one.
Name the variant to avoid both the warning and the change. The library never
decides by the date: a call gives the same output on any day.

The variant subtags `1995` and `2026` (prefixes `uz` and `uz-Latn`) are in the
[IANA Language Subtag Registry](https://www.iana.org/assignments/language-subtag-registry).
The Language Subtag Reviewer
[approved them](https://mailarchive.ietf.org/arch/msg/ietf-languages/ADDgtJg5pZ1GMiGsc3pa59aB-V4/)
after review on the ietf-languages list, and IANA added them on 18 November
2026. Tags that use them, such as `uz-Latn-1995` and `uz-Latn-2026`, are valid
BCP 47.

## Migrate an existing corpus to the 2026 alphabet

The 1995 ↔ 2026 conversion is lossless in both directions, so a migration can
be verified and, if needed, reversed.

```python
>>> old = "Mirzo Ulugʻbek nomidagi Oʻzbekiston Milliy universiteti"
>>> new = convert(old, source="latin_1995", target="latin_2026")
>>> new
'Mirzo Uluğbek nomidagi Özbekiston Milliy universiteti'
>>> convert(new, source="latin_2026", target="latin_1995") == old
True

```

`migration_report` does that check for one text and says what to look at
before the result is stored:

```python
>>> from akademtranslit import migration_report
>>> report = migration_report("Oʻzbekiston Respublikasi va AQSh")
>>> report["words"], report["changed"], report["protected"], report["round_trip"]
(4, 2, 0, False)
>>> report["check"]
[(28, 32, 'round-trip', 'AQSH')]
>>> report["result"]
'Özbekiston Respublikasi va AQŞ'

```

The report is a dict: `words` outside protected spans, how many of them
`changed`, how many spans are `protected`, whether the result converted back
gives the text (`round_trip`, with its marks in canonical form), the
`rules_version`, what to `check`, and the `result`. `check` holds the findings
of `validate(text, "latin_1995")` (see [Check a text](validating.md#check-a-text)) and two more codes for
the words without one: `round-trip`, a word that does not come back as it was
(the suggestion is what comes back), and `separator`, a word with `sʼh`
(`Isʼhoq`), which the 2026 alphabet writes as `sh` (`Ishoq`). A `separator`
word is converted correctly; it is listed because `validate` on the 2026 text
reports its `sh` as a `digraph`. `AQSh` comes back as `AQSH` (see Case, under
[Guarantees](limits.md#guarantees-and-their-limits)), so the report lists it as `round-trip`. `MChJ`
comes back as it is since 0.16.0, and `MCHJ` as `MChJ`.

## Put the apostrophes in one form

```python
>>> from akademtranslit import normalize_apostrophes
>>> normalize_apostrophes("O'zbekiston, ma'no, bog'")
'Oʻzbekiston, maʼno, bogʻ'
>>> normalize_apostrophes("Oʻzbekiston, maʼno", style="ascii")
"O'zbekiston, ma'no"

```

Only marks inside Latin words change; quotes around a word, digits,
punctuation and words with a Cyrillic letter are left as they are. It does not
convert anything, so it is safe on text whose orthography is unknown.

Text copied from web pages and documents also carries characters nobody can
see: a soft hyphen or a zero-width space splits a word in two, a byte order
mark sits before the first letter. `strip_invisible=True` removes them, all
4174 default-ignorable code points of Unicode 15.1, from the whole text.
`strip_stress=True` removes the combining acute accent (U+0301) after a letter,
the stress mark of dictionaries. Both are off by default:

```python
>>> text = "Tosh" + chr(0x00AD) + "kent"
>>> normalize_apostrophes(text, strip_invisible=True)
'Toshkent'
>>> normalize_apostrophes("То" + chr(0x0301) + "шкент", strip_stress=True)
'Тошкент'

```

Run it before `normalize` on such text: `normalize` reads a soft hyphen as a
space, so `text` above gives the key `tosh kent`.

A text copied from a PDF has more damage than that, words cut at the end of a line and
marks apart from their letters: [mend.md](mend.md).
