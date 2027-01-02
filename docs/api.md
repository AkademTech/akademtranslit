# Every public name

What `akademtranslit` and `akademtranslit.documents` have for your code, in one place: the
signature, what it does and gives, since which release, and the page that says more. A test
compares this page with the library, so a name or a parameter is not missing here.

- [Converting](#converting)
- [Looking at a text](#looking-at-a-text)
- [Searching, sorting, ASCII](#searching-sorting-ascii)
- [Checking](#checking)
- [Names of orthographies](#names-of-orthographies)
- [Words and their forms](#words-and-their-forms)
- [Spelling](#spelling)
- [Text from a PDF](#text-from-a-pdf)
- [Documents](#documents)
- [Options](#options)
- [Classes](#classes)
- [Constants](#constants)
- [Errors](#errors)
- [Only in JavaScript](#only-in-javascript)

How to read the tables:

- **Python.** The signature is the one `inspect.signature` gives. What stands after `*` is given by
  name. All names but those of [Documents](#documents) are imported from `akademtranslit`. The modules
  `akademtranslit.forms`, `.hyphenation`, `.mend` and `.spelling` have some of them too, the same
  objects.
- **JavaScript.** The name in the port, which is there since 0.3.1. It is imported from `akademtranslit`,
  or from the module in brackets, such as `akademtranslit/forms`. The arguments before `*` come in the
  same order, and the others are one object at the end, in camelCase: `{ skipEnglish: true }`. A dash
  means that the port does not have it.
- **Since.** The release that brought the name; for its parameters see [Options](#options).
- An orthography is `"cyrillic"`, `"latin_1995"`, `"latin_2026"` or a language tag for one, and a
  source may be `"auto"`.

## Converting

| Python | JavaScript | What it does | Returns | Since | More |
| --- | --- | --- | --- | --- | --- |
| `convert(text: str, source: str = 'auto', target: str = 'latin_2026', *, protect=True, lexicon=True, fold=False, skip_russian=False, skip_english=False, dates=True) -> str` | `convert` | converts a text from one orthography to another | the text | 0.1.0 | [converting](converting.md#convert-between-the-three-orthographies) |
| `to_latin(text: str, variant: str = 'latin_2026', *, protect=True, fold=False, skip_russian=False, skip_english=False, dates=True) -> str` | `toLatin` | converts a text to Latin, in either alphabet | the text | 0.1.0 | [converting](converting.md#convert-between-the-three-orthographies) |
| `to_cyrillic(text: str, *, protect=True, lexicon=True, fold=False, skip_english=False, dates=True) -> str` | `toCyrillic` | converts a text to Cyrillic | the text | 0.1.0 | [converting](converting.md#convert-between-the-three-orthographies) |
| `convert_detailed(text: str, source: str = 'auto', target: str = 'latin_2026', *, protect=True, lexicon=True, fold=False, skip_russian=False, skip_english=False, dates=True) -> list` | `convertDetailed` | converts as `convert` does, and says how sure each word is | a list of `Word`, whose results join to the text | 0.8.0 (JavaScript 0.9.0) | [validating](validating.md#see-how-sure-a-conversion-is) |
| `convert_name(name: str, source: str = 'auto', target: str = 'latin_2026') -> str` | `convertName` | converts the name of a person, as in the field of a form | the name | 0.12.0 | [names](names.md#the-name-in-a-field) |

## Looking at a text

| Python | JavaScript | What it does | Returns | Since | More |
| --- | --- | --- | --- | --- | --- |
| `detect_script(text: str) -> str` | `detectScript` | tells which orthography a text is in | one of `SCRIPTS`, `"latin_1995"` when nothing shows | 0.1.0 | [converting](converting.md#detect-what-you-were-handed) |
| `script_class(text: str) -> str` | `scriptClass` | tells which alphabets a text has | `"latin"`, `"cyrillic"` or `"mixed"` | 0.2.0 | [converting](converting.md#detect-what-you-were-handed) |
| `is_cyrillic(text: str) -> bool` | `isCyrillic` | tells whether a text has a Cyrillic letter | `True` or `False` | 0.1.0 | [converting](converting.md#detect-what-you-were-handed) |
| `cyrillic_language(text: str) -> str` | `cyrillicLanguage` | guesses the language of a Cyrillic text | `"uz"`, `"ru"`, `"mixed"` or `"unknown"` | 0.2.0 | [converting](converting.md#detect-what-you-were-handed) |
| `script_spans(text: str) -> list` | `scriptSpans` | cuts a text into words and what is between them | `(piece, kind)` pairs; the kind is an orthography, `"latin"`, `"mixed"` or `None` | 0.3.0 | [converting](converting.md#detect-what-you-were-handed) |
| `homoglyph_spans(text: str) -> list` | `homoglyphSpans` | finds the words typed with letters of two alphabets | `(start, end, word)` triples, with the word as it should be | 0.3.0 | [converting](converting.md#detect-what-you-were-handed) |
| `fold_homoglyphs(text: str) -> str` | `foldHomoglyphs` | writes those words in one alphabet | the text | 0.3.0 | [converting](converting.md#detect-what-you-were-handed) |
| `segments(text: str, protect=True) -> list` | `segments` | shows what conversion keeps: URLs, codes, terms | `(piece, kind)` pairs; `None` is text that is converted | 0.3.0 | [protecting](protecting.md#see-and-choose-what-is-protected) |
| `russian_spans(text: str) -> list` | `russianSpans` | finds the passages that look Russian | `(start, end)` pairs | 0.8.0 (JavaScript 0.9.0) | [passages](passages.md#russian-passages) |
| `english_spans(text: str) -> list` | `englishSpans` | finds the passages that look English, and single English words | `(start, end)` pairs | 0.11.0 | [passages](passages.md#english-passages) |

## Searching, sorting, ASCII

| Python | JavaScript | What it does | Returns | Since | More |
| --- | --- | --- | --- | --- | --- |
| `normalize(text: str) -> str` | `normalize` | makes the search key, the same for the three orthographies | the key; never show it | 0.1.0 | [search-key](search-key.md#build-a-cross-script-search-key) |
| `sort_key(text: str, orthography: str) -> tuple` | `sortKey` | makes the key that sorts in the order of an alphabet | a tuple, to compare with others of the same orthography | 0.2.0 | [search-key](search-key.md#sort-in-alphabetical-order) |
| `to_ascii(text: str) -> str` | `toAscii` | writes a name or a login in ASCII | the text | 0.3.0 | [names](names.md#ascii-for-names-and-logins) |
| `fold_cyrillic(text: str) -> str` | `foldCyrillic` | writes each Cyrillic letter as a Latin one, without the rules; for your own search key | the text | 0.1.0 | [search-key](search-key.md#build-a-cross-script-search-key) |
| `normalize_apostrophes(text: str, style: str = 'unicode', *, strip_invisible: bool = False, strip_stress: bool = False) -> str` | `normalizeApostrophes` | writes every apostrophe of a Latin text in one way | the text | 0.2.0 | [converting](converting.md#put-the-apostrophes-in-one-form) |

## Checking

| Python | JavaScript | What it does | Returns | Since | More |
| --- | --- | --- | --- | --- | --- |
| `validate(text: str, orthography: str, *, protect=True, lexicon=True, codes=None) -> list` | `validate` | finds what does not belong to an orthography | `(start, end, code, suggestion)` tuples; the suggestion may be `None` | 0.3.0 | [validating](validating.md#check-a-text) |
| `validate_counts(text: str, orthography: str, *, protect=True, lexicon=True, codes=None) -> dict` | `validateCounts` | counts those findings | a dict, code → number | 0.7.0 | [validating](validating.md#check-a-text) |
| `migration_report(text: str, *, protect=True, skip_english=False) -> dict` | `migrationReport` | converts a 1995 text to 2026 and says what to look at | a dict with `result`, `check`, `round_trip` and four more keys | 0.3.0 | [converting](converting.md#migrate-an-existing-corpus-to-the-2026-alphabet) |

## Names of orthographies

| Python | JavaScript | What it does | Returns | Since | More |
| --- | --- | --- | --- | --- | --- |
| `script_for_tag(tag: str) -> str` | `scriptForTag` | reads a language tag such as `uz-Latn-2026` | one of `SCRIPTS`; in JavaScript an object, `{ script, warning }` | 0.3.0 | [converting](converting.md#name-the-orthography-with-a-language-tag) |
| `tag_for_script(script: str) -> str` | `tagForScript` | gives the language tag of an orthography | the tag | 0.3.0 | [converting](converting.md#name-the-orthography-with-a-language-tag) |

## Words and their forms

| Python | JavaScript | What it does | Returns | Since | More |
| --- | --- | --- | --- | --- | --- |
| `stems(word: str, words, *, derived: bool = False) -> list` | `stems` (`akademtranslit/forms`) | finds the words of your list that a word may be a form of | a list, the longest first | 0.12.0 | [word-forms](word-forms.md) |
| `is_form(word: str, stem: str, *, derived: bool = False) -> bool` | `isForm` (`akademtranslit/forms`) | tells whether a word may be a form of another | `True` or `False` | 0.12.0 | [word-forms](word-forms.md) |
| `syllables(word: str)` | `syllables` | cuts a word into syllables | a list, or `None` where the rules do not tell | 0.13.0 | [hyphenation](hyphenation.md) |
| `hyphenate(text: str, mark: str = '\xad', *, protect=True) -> str` | `hyphenate` | puts a soft hyphen where a word may be divided | the text | 0.13.0 | [hyphenation](hyphenation.md) |

## Spelling

| Python | JavaScript | What it does | Returns | Since | More |
| --- | --- | --- | --- | --- | --- |
| `suggest_spelling(text: str, words: WordList, *, protect=True, tutuq_min_length: int = 5, mistakes=None) -> list` | — | finds the words that your list does not have, and how they may be spelt | a list of `Suggestion` | 0.5.0 | [spelling](spelling.md#with-your-list-of-words) |
| `apply_spelling(text: str, words: WordList, *, protect=True, tutuq_min_length: int = 5, mistakes=None) -> tuple` | — | makes the suggestions that are the only one for their word | the text and a list of `Change` | 0.5.0 | [spelling](spelling.md#with-your-list-of-words) |
| `suggest_near(word: str, words: WordList, *, most: int = 3, budget=None) -> list` | — | finds the words of your list near an unknown one | a list of words | 0.14.0 | [spelling](spelling.md#a-word-near-an-unknown-one) |
| `suggest_marks(word: str, words: WordList, *, most: int = 3, budget=None, u: bool = False) -> list` | — | finds the words that have the marks a word was typed without | a list of words | 0.15.0 | [spelling](spelling.md#one-kind-of-mistake-at-any-number-of-places) |
| `suggest_x_h(word: str, words: WordList, *, most: int = 3, budget=None) -> list` | — | finds the words with `x` for `h`, or `h` for `x` | a list of words | 0.15.0 | [spelling](spelling.md#one-kind-of-mistake-at-any-number-of-places) |
| `cyrillic_spelling(word: str)` | — | spells a Cyrillic word that lacks a `ь`, `ъ`, `ц`, `э` or `з` | the word, or `None` | 0.14.0 | [spelling](spelling.md#a-word-in-cyrillic) |

## Text from a PDF

| Python | JavaScript | What it does | Returns | Since | More |
| --- | --- | --- | --- | --- | --- |
| `mend(text: str, *, lines: bool = False, words=None) -> str` | `mend` (`akademtranslit/mend`) | puts marks, words and letters together again; do it before you convert | the text | 0.18.0 | [mend](mend.md) |
| `mend_detailed(text: str, *, lines: bool = False, words=None) -> list` | `mendDetailed` (`akademtranslit/mend`) | says what `mend` changes | a list of `Mended` | 0.18.0 | [mend](mend.md) |

## Documents

Import these from `akademtranslit.documents`, and in JavaScript from `akademtranslit/documents`, where the
functions give a promise. `data` is the bytes of a file; the library opens none itself.

| Python | JavaScript | What it does | Returns | Since | More |
| --- | --- | --- | --- | --- | --- |
| `convert_document(data: bytes, source: str = 'auto', target: str = 'latin_2026', *, protect=True, lexicon=True, fold=False, skip_russian=False, skip_english=True, dates=True, mend=False, max_unpacked: int = 536870912, format=None) -> DocumentResult` | `convertDocument` (`akademtranslit/documents`) | converts the text of a document and leaves the rest as it is | a `DocumentResult` | 0.11.0 | [documents](documents.md) |
| `document_format(data)` | `documentFormat` (`akademtranslit/documents`) | tells the format of a file from its bytes | one of `FORMATS`, or `None`, also for a text file | 0.11.0 | [documents](documents.md#the-report-the-warnings-and-the-errors) |
| `document_texts(data: bytes, *, format=None, max_unpacked: int = 536870912) -> list` | `documentTexts` (`akademtranslit/documents`) | reads the paragraphs of a document | a list of texts | 0.14.0 | [documents](documents.md#the-texts-of-a-document-and-words-in-them) |
| `replace_in_document(data: bytes, words: dict, *, format=None, max_unpacked: int = 536870912) -> DocumentResult` | `replaceInDocument` (`akademtranslit/documents`) | writes one word for another in a document | a `DocumentResult` | 0.14.0 | [documents](documents.md#the-texts-of-a-document-and-words-in-them) |

| Python | JavaScript | What it is | Since | More |
| --- | --- | --- | --- | --- |
| `DocumentResult(data: bytes, report: dict)` | an object, `{ data, report }` | the new document, `data`, and `report`, a dict with the counts and the warnings | 0.11.0 | [documents](documents.md#the-report-the-warnings-and-the-errors) |
| `DocumentError(code: str, message: str)` | `DocumentError` (`akademtranslit/documents`) | a `ValueError`, in JavaScript a `RangeError`: the file is not converted, and `code` says why | 0.11.0 | [documents](documents.md#the-report-the-warnings-and-the-errors) |
| `FORMATS` | `FORMATS` (`akademtranslit/documents`) | the formats, from `"docx"` to `"json"` | 0.11.0 | [documents](documents.md) |
| `TEXT_FORMATS` | `TEXT_FORMATS` (`akademtranslit/documents`) | those that are read only when `format` names them | 0.12.0 | [documents](documents.md) |
| `WARNINGS` | `WARNINGS` (`akademtranslit/documents`) | the codes of `report["warnings"]` | 0.11.0 | [documents](documents.md#the-report-the-warnings-and-the-errors) |
| `MAX_UNPACKED` | `MAX_UNPACKED` (`akademtranslit/documents`) | the largest document, unpacked, unless `max_unpacked` says otherwise: 512 MiB | 0.11.0 | [documents](documents.md#the-report-the-warnings-and-the-errors) |
| `MAX_ENTRIES` | `MAX_ENTRIES` (`akademtranslit/documents`) | the most files that a document may have inside: 20,000 | 0.11.0 | [documents](documents.md#the-report-the-warnings-and-the-errors) |

## Options

The parameters after `*`. One has the same meaning in every function that takes it.

| Python | JavaScript | What it says | Since |
| --- | --- | --- | --- |
| `protect` | `protect` | what is not converted: `True`, every kind; `False`, nothing; or a `Protect` | 0.3.0 |
| `lexicon` | `lexicon` | `True`: Cyrillic is written with the [table of stems](table-of-stems.md). In JavaScript it is the table itself, from `akademtranslit/lexicon`, and there is none unless you give it | 0.4.0 |
| `fold` | `fold` | `True`: words with letters of two alphabets are written in one first | 0.8.0 |
| `skip_russian` | `skipRussian` | `True`: Russian passages stay | 0.8.0 (JavaScript 0.9.0) |
| `skip_english` | `skipEnglish` | `True`: English passages and words stay; the default of `convert_document` | 0.11.0 |
| `dates` | `dates` | `False`: the hyphen or space after the number of a year or a day stays as it is | 0.9.0 |
| `codes` | `codes` | the codes of `validate` to give, all unless you name some | 0.7.0 |
| `strip_invisible` | `stripInvisible` | `True`: characters that do not show are taken out | 0.3.0 |
| `strip_stress` | `stripStress` | `True`: stress marks are taken out | 0.3.0 |
| `derived` | `derived` | `True`: suffixes that make a new word are read too, `aqlli` from `aql` | 0.12.0 |
| `lines` | `lines` | `True`: the lines of a paragraph are joined | 0.18.0 |
| `words` | `words` | a list of words, for the places where the letters do not tell | 0.18.0 |
| `mend` | `mend` | `True`: each paragraph of a document is mended before it is converted | 0.18.0 |
| `format` | `format` | the format of the file; a text file needs it | 0.12.0 |
| `max_unpacked` | `maxUnpacked` | the most bytes a document may have unpacked | 0.11.0 |
| `mistakes` | — | your own table of mistakes, a dict or a `Mistakes` | 0.14.0 |
| `tutuq_min_length` | — | the shortest word in which a left out `ʼ` is looked for | 0.5.0 |
| `most` | — | how many spellings to give at most | 0.14.0 |
| `budget` | — | a `Budget`: how many spellings may be tried in all | 0.14.0 |
| `u` | — | `True`: `u` may stand for `oʻ` too | 0.17.0 |

## Classes

| Python | JavaScript | What it is | Since | More |
| --- | --- | --- | --- | --- |
| `Protect(*, urls=True, emails=True, dois=True, placeholders=True, markup=True, paths=True, tokens=True, terms=(), case_insensitive=False)` | `Protect` | which spans stay as they are; its arguments are its attributes. `Protect.NONE` protects nothing. `case_insensitive` is there since 0.5.0 | 0.3.0 | [protecting](protecting.md#see-and-choose-what-is-protected) |
| `Word(start, end, source, result, confidence, reasons, alternatives)` | `Word` | a piece of `convert_detailed`, a named tuple | 0.8.0 (JavaScript 0.9.0) | [validating](validating.md#see-how-sure-a-conversion-is) |
| `Mended(start: int, end: int, old: str, new: str, kind: str)` | `Mended` (`akademtranslit/mend`) | a change of `mend_detailed` | 0.18.0 | [mend](mend.md) |
| `WordList(words=())` | — | your list of words, in `latin_1995`. `WordList.from_file` reads an open file, one word a line; `union` joins lists; `known` asks about a word; `skipped` is how many words were left out, those with a space in them | 0.5.0 | [spelling](spelling.md#with-your-list-of-words) |
| `Suggestion(start: int, end: int, word: str, suggestions: tuple, rules: tuple)` | — | a word that the list does not have, and how it may be spelt | 0.5.0 | [spelling](spelling.md#with-your-list-of-words) |
| `Change(start: int, end: int, old: str, new: str, rule: str)` | — | a change of `apply_spelling` | 0.5.0 | [spelling](spelling.md#with-your-list-of-words) |
| `Mistakes(table)` | — | a table of mistakes, wrong → right, read once for many texts | 0.15.0 | [spelling](spelling.md#your-own-table-of-mistakes) |
| `Budget(left: int)` | — | how many more spellings may be tried, in `left`; one for a whole text | 0.14.0 | [spelling](spelling.md#a-word-near-an-unknown-one) |

## Constants

| Python | JavaScript | What it is | Since | More |
| --- | --- | --- | --- | --- |
| `CYRILLIC` | `CYRILLIC` | `"cyrillic"` | 0.1.0 | [converting](converting.md#convert-between-the-three-orthographies) |
| `LATIN_1995` | `LATIN_1995` | `"latin_1995"` | 0.1.0 | [converting](converting.md#convert-between-the-three-orthographies) |
| `LATIN_2026` | `LATIN_2026` | `"latin_2026"` | 0.1.0 | [converting](converting.md#convert-between-the-three-orthographies) |
| `SCRIPTS` | `SCRIPTS` | the three of them | 0.1.0 | [converting](converting.md#convert-between-the-three-orthographies) |
| `CYRILLIC_ALPHABET` | `CYRILLIC_ALPHABET` | the letters, in their order | 0.2.0 | [orthographies](orthographies.md#the-alphabets) |
| `LATIN_1995_ALPHABET` | `LATIN_1995_ALPHABET` | the letters, in their order | 0.2.0 | [orthographies](orthographies.md#the-alphabets) |
| `LATIN_2026_ALPHABET` | `LATIN_2026_ALPHABET` | the letters, in their order | 0.1.0 | [orthographies](orthographies.md#the-alphabets) |
| `REFORM_PAIRS` | `REFORM_PAIRS` | what the reform writes in another way: `sh` and `ş`, and three more pairs | 0.1.0 | [orthographies](orthographies.md#the-alphabets) |
| `TURNED_COMMA` | `TURNED_COMMA` | `ʻ`, the mark of `oʻ` and `gʻ` | 0.1.0 | [orthographies](orthographies.md#the-two-modifier-marks) |
| `TUTUQ` | `TUTUQ` | `ʼ`, the tutuq belgisi | 0.1.0 | [orthographies](orthographies.md#the-two-modifier-marks) |
| `REASONS` | `REASONS` | the reasons that a `Word` may have | 0.8.0 (JavaScript 0.9.0) | [validating](validating.md#see-how-sure-a-conversion-is) |
| `RULES_VERSION` | `RULES_VERSION` | which rules conversion follows; store it beside a converted text | 0.3.0 | [limits](limits.md#rules-version) |
| `__version__` | `VERSION` | the version of the library | 0.1.0 | [development](development.md#versioning) |

## Errors

An unknown orthography, tag, code or style is a `ValueError`, and so is a `protect` that is neither
`True`, `False` nor a `Protect`. Any other option that is not `True` or `False` where it has to be is
a `TypeError`. A document that cannot be converted is a `DocumentError`. A text
has to be a string: the functions of Python do not all check it, so do it yourself where it may be
`None`. The port throws `RangeError` where Python raises `ValueError`, and `TypeError` for a text that
is not a string and for an option that it does not know.

Positions, `start` and `end`, count characters as Python does. So they do in the port: an emoji is
one character, not two.

## Only in JavaScript

| JavaScript | What it is | Since |
| --- | --- | --- |
| `lexicon` (`akademtranslit/lexicon`) | the table of stems, for the option `lexicon` | 0.4.0 |
| `KINDS` (`akademtranslit/mend`) | the kinds that a `Mended` may have | 0.18.0 |

These are exported for the other modules of the port and for its tests. They are not for your code,
and may change in any release:

| JavaScript | What it is | Since |
| --- | --- | --- |
| `MAX_WORD` (`akademtranslit/forms`) | the longest word that is read | 0.12.0 |
| `GRAMMAR` (`akademtranslit/forms`) | the grammar of the forms, as text | 0.12.0 |
| `DERIVED` (`akademtranslit/forms`) | what the option `derived` adds to it | 0.12.0 |
| `CLOSED` (`akademtranslit/forms`) | the closed lists of the grammar | 0.12.0 |
| `CLOSED` (`akademtranslit/mend`) | the closed lists of the rules of `mend` | 0.18.0 |
| `changesOf` (`akademtranslit/mend`) | the changes of a text, for `akademtranslit/documents` | 0.18.0 |
| `applied` (`akademtranslit/mend`) | the text with those changes | 0.18.0 |
| `composed` (`akademtranslit/mend`) | two lists of changes as one | 0.18.0 |
| `byCharacter` (`akademtranslit/mend`) | changes cut into characters | 0.18.0 |
