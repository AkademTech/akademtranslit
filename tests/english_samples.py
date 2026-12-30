"""Texts with English words in Uzbek sentences (0.18.0): the data of ``tests/test_english_words.py``, and of the
fixture that ``js/tools/make-fixtures.py`` makes of them for the JavaScript port."""

from __future__ import annotations

from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "evaluation" / "english-2026-12"

# (text, what english_spans finds in it).
WORDS = [
    # A word of the list, in any case, with a regular ending of English.
    ("search va SEARCH va Search", ["search", "SEARCH", "Search"]),
    ("searches va searched va searching va searchable", ["searches", "searched", "searching", "searchable"]),
    ("changes va changed va changer va unleashed", ["changes", "changed", "changer", "unleashed"]),
    ("hierarchies va churches va shredding va publishers", ["hierarchies", "churches", "shredding", "publishers"]),
    ("cheaply va chainless va cheerful va sharpness", ["cheaply", "chainless", "cheerful", "sharpness"]),
    ("establishment va teachings va shipments", ["establishment", "teachings", "shipments"]),
    ("shreding va chasd va churchies", []),  # as English does not write them
    # A name with a capital letter, an abbreviation in capitals.
    ("Chelsea CHELSEA chelsea CHElsea", ["Chelsea", "CHELSEA"]),
    ("SHA Sha sha CHF chf", ["SHA", "CHF"]),
    ("SHA-256 yoki 100 CHF", ["SHA", "CHF"]),
    # The Uzbek suffix is not of the word.
    ("Chromega Chromening Chromelarda Chromesiz", ["Chrome", "Chrome", "Chrome", "Chrome"]),
    ("Englishcha Englishchani Englishça Englishçada", ["English", "English", "English", "English"]),
    ("Hashtaglashtirish branchlarimizdan", ["Hashtag", "branch"]),
    ("Photoshopʼni Shell'ning Bach’ga SHAʼni CHF'da", ["Photoshop", "Shell", "Bach", "SHA", "CHF"]),
    ("Michael's va Richards’s", ["Michael's", "Richards’s"]),
    ("English-oʻzbekcha rus-English", ["English", "English"]),
    # Without a mark only after five letters, in lowercase, and not -i and -chi.
    ("Bachga chefni CHFga SEARCHGA", []),
    ("torchi Torchilar torchini torchining torchimiz torchchi", []),
    ("Chromei Englishchi", []),
    # Uzbek words that look like a form or a name.
    ("sharing changing shaking shaming choking shining shoring", []),
    ("drencher shortlari short-trek short", []),
    ("SHAʼNI SHAʼN", []),
    ("Marshall orollari MARSHALL OROLLARI Shetland orollarida", []),
    ("Marshall rejasi", ["Marshall"]),
    # A quote beside it is not of it.
    ("'Chrome' va `Search` va “English” va (Share)", ["Chrome", "Search", "English", "Share"]),
    ("Chrome, Search", ["Chrome, Search"]),  # nothing but English: a passage
    ("Chrome браузери Chromeга мactab", ["Chrome"]),
    # A passage: a word of the list is a sign, as a function word is.
    ("The guide speaks English.", ["The guide speaks English."]),
    ("Machine Learning for Speech", ["Machine Learning for Speech"]),
    ("Teaching English to children", ["Teaching English to children"]),
    ("Search history", ["Search history"]),
    ("«Purchase history» sahifasi", ["Purchase history"]),
    ("«Purchase it» sahifasi", ["Purchase"]),
    ("Machine Learning", ["Machine"]),
    ("The Shell kompaniyasi ochildi.", ["Shell"]),
    # In an Uzbek sentence, with no quotes, when both ends are clear.
    ("U The guide speaks English deb yozibdi.", ["The guide speaks English"]),
    ("Darsda Teaching English to children mavzusi oʻtildi.", ["Teaching English to children"]),
    ("Kitobda how the machine works haqida yozilgan.", ["how the machine works"]),
    ("Уда The guide speaks English деб ёзилган.", ["The guide speaks English"]),
    ("«U The guide speaks English deb yozibdi» dedi.", ["The guide speaks English"]),
    # ... and not when one is not: the words are kept each on its own.
    ("U The guide speaks English today deb yozibdi.", ["English"]),
    ("Kecha Save the Children tashkiloti keldi.", ["Children"]),
    ("U The guide, English va boshqalar", ["English"]),
    ("U THE GUIDE SPEAKS ENGLISH DEB YOZIBDI.", ["THE GUIDE SPEAKS ENGLISH"]),
    ("Biz The Economist va Chelsea haqida yozdik.", ["Chelsea"]),
    ("Ular Chrome bilan Search tugmasini koʻrdi.", ["Chrome", "Search"]),
]


def rows() -> list:
    """``(text, in latin_2026, in Cyrillic)`` of ``words.tsv``."""
    lines = (DATA / "words.tsv").read_text(encoding="utf-8").split("\n")
    return [tuple(line.split("\t")) for line in lines[1:] if line]


def uzbek() -> list:
    """The lines of ``words-uzbek.txt``, which hold nothing English."""
    return [line for line in (DATA / "words-uzbek.txt").read_text(encoding="utf-8").split("\n") if line]


def texts() -> list:
    """Every text of this file and of the two of ``evaluation/``."""
    return [text for text, _ in WORDS] + [text for text, _, _ in rows()] + uzbek() + ["", "\U0001f600 Chrome \U0001f600"]
