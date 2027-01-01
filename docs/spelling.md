# Suggest spellings (Python only)

Three slips are common in Uzbek Latin text, and the letters cannot tell
them: `e` for `ye` after a vowel (`patsient` for `patsiyent`), `s` for `ts`
after a vowel (`nitrogliserin` for `nitroglitserin`), and the tutuq belgisi
left out between a vowel and a consonant (`taqib` for `taʼqib`). A list of
correctly spelt words can tell them (0.5.0). The library ships no list: give
it yours as a `WordList`.

- [With your list of words](#with-your-list-of-words): `WordList`, `suggest_spelling`, `apply_spelling`
- [Your own table of mistakes](#your-own-table-of-mistakes): `Mistakes`
- [A word near an unknown one](#a-word-near-an-unknown-one): `suggest_near`
- [One kind of mistake, at any number of places](#one-kind-of-mistake-at-any-number-of-places): `suggest_marks`, `suggest_x_h`
- [A word in Cyrillic](#a-word-in-cyrillic): `cyrillic_spelling`, with no list
- [Known limitations](#known-limitations)

## With your list of words

```python
>>> from akademtranslit import WordList, apply_spelling, suggest_spelling
>>> words = WordList(["patsiyent", "taʼqib", "aʼzo", "statut", "kitob"])
>>> suggest_spelling("Patsientga taqib, azolar va statusi", words)  # doctest: +NORMALIZE_WHITESPACE
[Suggestion(start=0, end=10, word='Patsientga', suggestions=('Patsiyentga',), rules=('ye',)),
 Suggestion(start=11, end=16, word='taqib', suggestions=('taʼqib',), rules=('tutuq',)),
 Suggestion(start=18, end=24, word='azolar', suggestions=('aʼzolar',), rules=('tutuq',))]
>>> apply_spelling("Patsientga taqib", words)  # doctest: +NORMALIZE_WHITESPACE
('Patsiyentga taʼqib',
 [Change(start=0, end=10, old='Patsientga', new='Patsiyentga', rule='ye'),
  Change(start=11, end=16, old='taqib', new='taʼqib', rule='tutuq')])

```

- **`WordList(words)`**, **`WordList.from_file(fp)`**: the list, from strings
  or from the lines of a text file you have opened, one word a line (`#`
  lines and empty lines left out; any iterable of lines will do). The
  library opens no file:

  ```python
  with open("sozlar.txt", encoding="utf-8") as f:
      words = WordList.from_file(f)
  ```

  Words are kept in lowercase and NFC, with the marks as the library
  writes them (`a'zo` is `aʼzo`); a word with a space is left out and
  counted in `skipped`. `a | b` and `WordList.union(a, b, …)` join lists;
  `len()` and `in` work. `known(word)` is true for a word of the list, and
  for one that begins with a word of the list of three letters or more
  followed only by Uzbek suffixes (`kitoblar`). After an abbreviation that ends
  in a capital `K` or `Q` they are `-ka` and `-qa` too (`DNKka`; 0.16.0). An
  abbreviation of two letters is read before a suffix when both are capitals and
  the suffix is in small letters: with `pq` in the list, `PQda` and `ПҚда`, not
  `pqda` or `PQDA` (0.16.0). Apart from that form it does not look for a word in
  Cyrillic in a list in Latin, so `китоблар` and `ПҚ` are not known there: convert
  the word first.
- **`suggest_spelling(text, words, *, protect=True, tutuq_min_length=5, mistakes=None)`**
  checks each word of the text outside the protected spans (`protect` as for
  `convert`; each part of a hyphenated word on its own) that is `latin_1995`:
  not one with a Cyrillic or a 2026 letter, a digit beside it, or a letter
  Uzbek does not have (`c`, `w`, `ó`, as conversion reads them), and not
  one the list knows; nor one more than 40 characters longer than the longest
  word of the list (0.12.0), the room for its suffixes. It tries one or two fixes -- `ye` (`e` after
  `a e i o u`), `ts` (`s` after a vowel, not the `s` of `sh`), `tutuq` (`ʼ`
  between a vowel and a consonant, not `y`, not beside `oʻ`, `gʻ` or another
  mark, only in a word of `tutuq_min_length` letters or more) -- and
  suggests the spellings the list knows, where each fix is inside the word of
  the list, not in its suffixes: `statusi` is not `statutsi` (`statut` +
  `si`). Each `Suggestion` has the place of the word, the word, the
  suggestions (sorted, in the case of the word: `PATSIENT` -> `PATSIYENT`)
  and the names of the fixes.
- **`apply_spelling(...)`** makes the suggestion where a word has only one,
  and returns the text and a list of `Change(start, end, old, new, rule)`,
  in the order of the text; a word with two suggestions or more is left as
  it is.

## Your own table of mistakes

`mistakes` is a dict of the wrong spellings you
know, each with the right one (0.14.0); the library has none. A word of the
table is suggested as the table says, and so is a word that the list does not
know whose stem is in it, with its suffixes. The rule is then `mistake`. A verb
is in the table as its `-moq` word.

```python
>>> mistakes = {"kitop": "kitob", "qishlok": "qishloq", "oʻqmoq": "oʻqimoq"}
>>> suggest_spelling("Kitoplar", words, mistakes=mistakes)
[Suggestion(start=0, end=8, word='Kitoplar', suggestions=('Kitoblar',), rules=('mistake',))]
>>> apply_spelling("qishlokka kitop, taqib, oʻqdi", words, mistakes=mistakes)[0]
'qishloqqa kitob, taʼqib, oʻqidi'

```

The dict is read at each call. If you check many texts, or one word at a time,
read it once with `Mistakes(table)` and give that (0.15.0): with a table of 1,000
words, a call for one word is then some 45 times as fast, and with a longer table
more.

```python
>>> from akademtranslit import Mistakes
>>> ready = Mistakes({"shaxar": "shahar", "kitop": "kitob"})
>>> [suggest_spelling(word, words, mistakes=ready)[0].suggestions for word in ("shaxri", "kitopi")]
[('shahri',), ('kitobi',)]

```

## A word near an unknown one

`suggest_near(word, words, *, most=3,
budget=None)` gives the spellings the list knows that differ from one word by
one mistake, the likeliest first (0.14.0): `x` for `h`; a consonant once for
twice, `e` for `ye`, `s` for `ts`, a tutuq left out, since 0.15.0 at any place
(`meyor`, `hayat`); letters whose sounds are
near (`k` and `q`, `b` and `p`, `o` and `a`), a vowel left out; a letter too
many, or two that changed places. A word the list knows, itself or by its stem
as `stems` reads it, has none; nor has a word of another orthography or with a
letter Uzbek does not have. A consonant that is missing and is not one of a pair
is not looked for, nor are two mistakes.

```python
>>> from akademtranslit import Budget, suggest_near
>>> words = WordList(["hafta", "mutaxassis", "universitet", "kitob", "kelmoq"])
>>> [suggest_near(word, words) for word in ("Xaftada", "mutaxasis", "universtet", "kelyabdi", "kitob")]
[['Haftada'], ['mutaxassis'], ['universitet'], ['kelyapti'], []]

```

A word takes about 1 ms with a list of 87,000 words. For a whole text give all
its calls one `Budget(n)`: it counts the spellings that the list is asked about,
up to about 100 for a word, and when it runs out the answers are empty.

## One kind of mistake, at any number of places

Two functions with the same
arguments look for the words of the list that are typed like the given one
(0.15.0). `suggest_marks` puts in the marks that were left out: `oʻ` and `gʻ` for
`o` and `g`, and in Cyrillic `ў`, `қ`, `ғ` and `ҳ` for `у`, `к`, `г` and `х`.
`suggest_x_h` has `x` and `h` in each other's place. The list is in `latin_1995`
for both scripts.

```python
>>> from akademtranslit import suggest_marks, suggest_x_h
>>> words = WordList(["toʻgʻri", "oʻzbek", "oʻquvchi", "ogʻil", "oʻgʻil", "rahmat", "xursand"])
>>> [suggest_marks(word, words) for word in ("togri", "Ozbeklar", "укувчи", "ogil", "oʻzbek")]
[['toʻgʻri'], ['Oʻzbeklar'], ['ўқувчи'], ['ogʻil', 'oʻgʻil'], []]
>>> [suggest_x_h(word, words) for word in ("Raxmat", "hursandman", "рахмат", "rahmat")]
[['Rahmat'], ['xursandman'], ['раҳмат'], []]

```

The word with the longest stem comes first. A mark that is there stays, and the
`h` of `sh` and `ch` is not touched. A word that the list knows has no
suggestion, though another may have been meant (`oz` for `oʻz`). On words of
lex.uz with all their marks left out, or with every `x` and `h` in the other's
place, the right word came first for 98 to 99 %. A call takes about 0.1 ms and
one or two of the `Budget`, however many letters may be wrong; the first call
with a list of 87,000 words takes 0.2 s more, to put them in order.

Some write `u` for `oʻ` in Latin: `tulov`, `uqituvchi`, `kursatish`. With `u=True`
(0.17.0) `suggest_marks` looks for those too, along with `g` for `gʻ`, in a word of
at least four letters and only if it finds nothing with `o`:

```python
>>> words = WordList(["toʻlov", "oʻqituvchi", "toʻgʻri", "koʻrsatmoq", "sutka", "boʻlmoq", "bulamoq"])
>>> [suggest_marks(word, words, u=True) for word in ("tulov", "Uqituvchilar", "tugri", "kursatish", "sutka")]
[['toʻlov'], ['Oʻqituvchilar'], ['toʻgʻri'], ['koʻrsatish'], []]
>>> suggest_marks("tulov", words), suggest_marks("buladi", words, u=True)
([], [])

```

Use it for a short text, a search or a message, that has no marks in it at all. In a
text that has some, a `u` is most often a `u`: of the words of lex.uz that a list of
87,000 words does not know, `kurilish` is `qurilish` and not `koʻrilish`. For a word
that the list knows the function gives nothing, here as before: `buladi` may be
`boʻladi`, but it is a form of `bulamoq` too. Of the words of that list with `oʻ`,
typed with `u`, the right one came first for 92 %, and 5 % were words as they were
typed. The longest words take 1.3 times as long as without `u`.

## A word in Cyrillic

`cyrillic_spelling(word)` gives a word that lacks a
`ь`, `ъ`, `ц` or `э` with it, and `None` for one that is right or that the
library cannot tell to be wrong (0.14.0). It needs no list: it knows the
loanwords of the
[table of stems](table-of-stems.md), and
since 0.15.0 its names.

```python
>>> from akademtranslit import cyrillic_spelling
>>> [cyrillic_spelling(word) for word in ("албом", "Аксия", "патсиентлар", "альбом", "АТС")]
['альбом', 'Акция', 'пациентлар', None, None]
>>> [cyrillic_spelling(word) for word in ("Марсел", "Ню-Йорк", "Марсель", "Иркутск")]
['Марсель', 'Нью-Йорк', None, None]
>>> [cyrillic_spelling(word) for word in ("спорцмен", "Вацон", "спортсмен", "автоматсоз")]
['спортсмен', 'Ватсон', None, None]
>>> [cyrillic_spelling(word) for word in ("айцайдим", "ҳаёциз", "сервикал", "лицей", "концерт")]
['айтсайдим', 'ҳаётсиз', 'цервикал', None, None]
>>> [cyrillic_spelling(word) for word in ("депосит", "магасинлар", "ресурс", "висит", "сокол")]
['депозит', 'магазинлар', None, None, None]

```

It adds those letters, writes `з` for `с` in the loanwords that the table has so
(`депосит`; 0.17.1; not in `висит` and `сокол`, which are words of their own), writes
`тс` for a `ц` where the table has a stem or a name with `тс` (0.16.0) or where the
word ends as a form in `т` + `с` does (`айцайдим`; 0.17.0), writes the roots of
scientific terms (0.17.0), and changes nothing else, so
`обьект` (for `объект`) is `None`. So is a word with a capital after its first
letter, which may be an abbreviation: give the words of a heading in lowercase. In a
word of less than five letters `тс` is `ц` only at the start (`тсех`, but not `атс`;
0.15.0). A longer word with `тс` that is two parts of a compound, or an abbreviation in
lowercase, can be read wrong (`ўтсўндиргич`).

## Known limitations

The fixes are tried on the letters alone, so a word
the list knows in another sense can be suggested. A word written without
the `ʻ` of `gʻ` may read as a short word with the tutuq and a suffix:
`tamga` (for `tamgʻa`) gets `taʼmga` when the list has `taʼm` (`taʼm` +
`ga`), and `apply_spelling` makes it. The `ʻ` of `oʻ` and `gʻ` is not one
of the fixes of `suggest_spelling`: tried on real text, it suggested far more
wrong spellings than right ones (`oyda` → `oʻyda`). `suggest_marks` tries it for
one word, and `apply_spelling` does not use that. The suggestions are for a reader
to accept.

`WordList.from_file` reads the lines it is given and opens no file itself,
and `Suggestion` and `Change` are plain immutable classes: the library still
reads and writes no files and imports only `re`, `unicodedata` and
`warnings`, and `zlib` for documents (see [PRIVACY.md](../PRIVACY.md)). The JavaScript port has no
spelling functions.
