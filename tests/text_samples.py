"""Subtitles and files of translations for the tests of documents.py (0.12.0),
written by hand, with invented texts.

``TEXTS`` has ``(id, format, target, text, what it becomes)``, and ``REFUSED``
``(id, format, text, code, message)``.
"""

from __future__ import annotations

_T = "00:00:01,000 --> 00:00:02,500"
_V = "00:01.000 --> 00:02.500"

TEXTS = [
    # --- SRT ---
    ("srt", "srt", "latin_2026",
     f"1\n{_T}\nШаҳар ҳақида\nқисса.\n\n2\n{_T} X1:10 X2:20 Y1:30 Y2:40\n{{\\an8}}<i>Тош</i>кент <font color=\"#ff0000\">шаҳри</font>\n\n3\n{_T}\n- Ҳа.\n- Йўқ, 5 < 6 & <3!\n",
     f"1\n{_T}\nŞahar haqida\nqissa.\n\n2\n{_T} X1:10 X2:20 Y1:30 Y2:40\n{{\\an8}}<i>Toş</i>kent <font color=\"#ff0000\">şahri</font>\n\n3\n{_T}\n- Ha.\n- Yöq, 5 < 6 & <3!\n"),
    ("srt-crlf", "srt", "cyrillic", f"\ufeff1\r\n{_T}\r\nShahar\r\nhaqida\r\n\r\n\r\n2\r\n{_T}\r\nbog&#39; {{\\i1}}s{{\\i0}}hahar",
     f"\ufeff1\r\n{_T}\r\nШаҳар\r\nҳақида\r\n\r\n\r\n2\r\n{_T}\r\nбоғ {{\\i1}}ш{{\\i0}}аҳар"),
    # The two lines are read together: the first alone would be Russian.
    ("srt-line-breaks", "srt", "latin_2026", f"1\n{_T}\nшаҳар\\Nқиш<br>лоқ\n \nшаҳар\n2\n{_T}\nш", f"1\n{_T}\nşahar\\Nqiş<br>loq\n \nşahar\n2\n{_T}\nş"),
    # The hyphen of a date over two lines is at the end of the first.
    ("srt-date", "srt", "latin_2026", f"1\n{_T}\n1991 йил 5\nмай, 6\\Nиюн\n", f"1\n{_T}\n1991-yil 5-\nmay, 6-\\Niyun\n"),
    ("srt-before", "srt", "latin_2026", f"шаҳар\n\n1\n{_T}\nшаҳар --> қишлоқ\n", f"шаҳар\n\n1\n{_T}\nşahar --> qişloq\n"),
    ("srt-no-text", "srt", "latin_2026", f"1\n{_T}\n\n", f"1\n{_T}\n\n"),
    ("srt-empty", "srt", "latin_2026", "\n", "\n"),
    # --- WebVTT ---
    ("vtt", "vtt", "latin_2026",
     f"WEBVTT - Шаҳар\nKind: captions\nLanguage: uz-Cyrl\n\nNOTE\nшаҳар\n\nSTYLE\n::cue(.ш) {{ color: red }}\n\nREGION\nid:ш\n\nшаҳар-1\n{_V} position:10%,line-left align:left\n<v.ш Ғани>Тош<00:01.500>кент &amp; <c.сариқ>Чир</c>чиқ</v>\nшаҳри &lt;ш&gt;\n\n{_V}\n<lang uz-Cyrl>Чўл&nbsp;ш</lang> <lang en>ш <b ш\n",
     f"WEBVTT - Шаҳар\nKind: captions\nLanguage: uz-Latn\n\nNOTE\nшаҳар\n\nSTYLE\n::cue(.ш) {{ color: red }}\n\nREGION\nid:ш\n\nшаҳар-1\n{_V} position:10%,line-left align:left\n<v.ш Ғани>Toş<00:01.500>kent &amp; <c.сариқ>Çir</c>çiq</v>\nşahri &lt;ş&gt;\n\n{_V}\n<lang uz-Latn>Çöl&nbsp;ş</lang> <lang en>ş <b ш\n"),
    ("vtt-ends", "vtt", "cyrillic", f"WEBVTT\r\r{_V}\rshahar\r\rshahar\r{_V}\rshahar\rshahar --> shahar\rshahar", f"WEBVTT\r\r{_V}\rшаҳар\r\rshahar\r{_V}\rшаҳар\rshahar --> shahar\rshahar"),
    # --- PO ---
    ("po", "po", "latin_2026",
     '# Шаҳар\nmsgid ""\nmsgstr ""\n"Project-Id-Version: шаҳар 1\\n"\n"Language: uz_Cyrl\\n"\n"Content-Type: text/plain; charset=UTF-8\\n"\n\n'
     '#. шаҳар\n#: src/шаҳар.c:12\n#, c-format\n#| msgid "шаҳар"\nmsgctxt "шаҳар"\nmsgid "шаҳар"\nmsgstr "Шаҳар %s, {ном} ва %(ном)s\\n"\n"Тош"\n"кент \\"шаҳар\\"\\tқиш\\\\лоқ"\n\n'
     'msgid "%d шаҳар"\nmsgid_plural "%d шаҳар"\nmsgstr[0] "%d шаҳар"\nmsgstr[1]   "%d та" "шаҳар"\n\n#~ msgid "a"\n#~ msgstr "шаҳар"\n',
     '# Шаҳар\nmsgid ""\nmsgstr ""\n"Project-Id-Version: шаҳар 1\\n"\n"Language: uz_Latn\\n"\n"Content-Type: text/plain; charset=UTF-8\\n"\n\n'
     '#. шаҳар\n#: src/шаҳар.c:12\n#, c-format\n#| msgid "шаҳар"\nmsgctxt "шаҳар"\nmsgid "шаҳар"\nmsgstr "Şahar %s, {ном} va %(ном)s\\n"\n"Toş"\n"kent \\"şahar\\"\\tqiş\\\\loq"\n\n'
     'msgid "%d шаҳар"\nmsgid_plural "%d шаҳар"\nmsgstr[0] "%d şahar"\nmsgstr[1]   "%d ta" "şahar"\n\n#~ msgid "a"\n#~ msgstr "шаҳар"\n'),
    ("po-plain", "po", "cyrillic", 'msgid ""\nmsgstr "Language: uz\\nX-Generator: x\\n"\nmsgid "a"\nmsgstr "&Saqlash _Yopish\\nbog\' \\x41sh\\101 1991-" "yil"\n',
     'msgid ""\nmsgstr "Language: uz@cyrillic\\nX-Generator: x\\n"\nmsgid "a"\nmsgstr "&Сақлаш _Ёпиш\\nбоғ \\x41ш\\101 1991 " "йил"\n'),
    ("po-modifier", "po", "latin_1995", 'msgid ""\nmsgstr ""\n"Content-Type: text/plain; charset=CHARSET\\n"\n"Language: uz_UZ.UTF-8@cyrillic\\n"\n\nmsgid "a"\nmsgstr "Шаҳар"\n',
     'msgid ""\nmsgstr ""\n"Content-Type: text/plain; charset=CHARSET\\n"\n"Language: uz_UZ.UTF-8@latin\\n"\n\nmsgid "a"\nmsgstr "Shahar"\n'),
    ("po-other-language", "po", "latin_2026", 'msgid ""\nmsgstr "Language: ru\\n"\nmsgid "a"\nmsgstr "Шаҳар"', 'msgid ""\nmsgstr "Language: ru\\n"\nmsgid "a"\nmsgstr "Şahar"'),
    # An empty msgid with a msgctxt is no header.
    ("po-context", "po", "latin_2026", 'msgctxt "a"\nmsgid ""\nmsgstr "Language: шаҳар"\r\nmsgid ""\r\n"a"\r\nmsgstr "шаҳар"', 'msgctxt "a"\nmsgid ""\nmsgstr "Language: şahar"\r\nmsgid ""\r\n"a"\r\nmsgstr "şahar"'),
    ("po-untranslated", "po", "latin_2026", 'msgid ""\nmsgstr "Language: uz_Cyrl\\n"\nmsgid "шаҳар"\nmsgstr ""\n', 'msgid ""\nmsgstr "Language: uz_Cyrl\\n"\nmsgid "шаҳар"\nmsgstr ""\n'),
    ("po-empty", "po", "latin_2026", "", ""),
    # --- JSON ---
    ("json", "json", "latin_2026",
     '{\n  "шаҳар" : "Шаҳар",\n\t"menu":{"a":["Чўл", 1, -2.5e+3, true, null, {}, [], "" ],"шаҳар":"\\"Ч\\u0438рчиқ\\"\\nқиш\\/лоқ"},  "a": "\\\\шаҳар" }\r\n',
     '{\n  "шаҳар" : "Şahar",\n\t"menu":{"a":["Çöl", 1, -2.5e+3, true, null, {}, [], "" ],"шаҳар":"\\"\\u00c7ir\\u00e7iq\\"\\nqi\\u015f\\/loq"},  "a": "\\\\şahar" }\r\n'),
    ("json-ascii", "json", "latin_2026", '{"a": "\\u0428\\u0430\\u04b3\\u0430\\u0440 \\ud83d\\ude00 \\ud83d", "b": "Toshkent"}', '{"a": "\\u015eahar \\ud83d\\ude00 \\ud83d", "b": "To\\u015fkent"}'),
    ("json-ascii-capitals", "json", "cyrillic", '["To\\u02BBla g\\u02BBoya", "yo\'l"]', '["\\u0422\\u045E\\u043B\\u0430 \\u0493\\u043E\\u044F", "\\u0439\\u045E\\u043B"]'),
    ("json-latin", "json", "cyrillic", '{"title": "Toshkent", "o\'q": "o\'q"}', '{"title": "Тошкент", "o\'q": "ўқ"}'),
    ("json-placeholders", "json", "cyrillic",
     '["{count} ta shahar", "{{count}} ta", "%s va %1$d", "$t(menu.shahar) va $t(a, {\\"count\\": 1})", "$ISM$, salom", "@:menu.shahar yoki @.lower:shahar", "{n, plural, one {# kitob} other {# kitoblar}}", "<b>Tosh</b>kent"]',
     '["{count} та шаҳар", "{{count}} та", "%s ва %1$d", "$t(menu.shahar) ва $t(a, {\\"count\\": 1})", "$ISM$, салом", "@:menu.shahar ёки @.lower:shahar", "{n, plural, one {# китоб} other {# китоблар}}", "<b>Тош</b>кент"]'),
    ("json-arb", "json", "cyrillic",
     '{"@@locale": "uz_Latn", "salom": "Salom {ism}", "@salom": {"description": "Salom", "placeholders": {"ism": {"type": "String"}}, "a": ["a"]}, "x": "Ha", "@x": "Ha", "y": "Ha"}',
     '{"@@locale": "uz_Cyrl", "salom": "Салом {ism}", "@salom": {"description": "Salom", "placeholders": {"ism": {"type": "String"}}, "a": ["a"]}, "x": "Ҳа", "@x": "Ha", "y": "Ҳа"}'),
    ("json-tags", "json", "cyrillic", '["uz-Latn", "uz", "UZ", "uz_Latn_UZ", "uz-Cyrl", "uzum", "uz@latin"]', '["uz-Cyrl", "uz", "UZ", "uz_Cyrl_UZ", "uz-Cyrl", "узум", "uz@cyrillic"]'),
    ("json-text", "json", "latin_2026", '\ufeff "Шаҳар"', '\ufeff "Şahar"'),
    ("json-number", "json", "latin_2026", "0", "0"),
]

REFUSED = [
    ("srt-other", "srt", "Шаҳар\n", "damaged", "line 1: no time of a subtitle"),
    ("vtt-other", "vtt", f"1\n{_V}\nшаҳар", "damaged", "line 1: no WEBVTT"),
    ("vtt-signature", "vtt", "WEBVTTш\n", "damaged", "line 1: no WEBVTT"),
    ("po-other", "po", 'msgid "a"\nmsgstr "ш"\nшаҳар', "damaged", "line 3: not of a PO file"),
    ("po-keyword", "po", 'msgid "a"\nmsgtxt "ш"', "damaged", "line 2: an unknown keyword"),
    ("po-open", "po", 'msgid "a"\nmsgstr "ш\\"\n"', "damaged", "line 2: a string with no end"),
    ("po-string", "po", '# ш\n"ш"', "damaged", "line 2: a string with no keyword"),
    ("po-charset", "po", 'msgid ""\nmsgstr "Content-Type: text/plain; charset=CP1251\\n"', "not-utf-8", "the header names another encoding: CP1251"),
    *((f"json-{n}", "json", text, "damaged", message) for n, (text, message) in enumerate((
        ("", "line 1: JSON that is cut"),
        ('{"a": "ш"', "line 1: JSON that is cut"),
        ('{"a": "ш",}', "line 1: not JSON"),
        ('["ш",\n]', "line 2: not JSON"),
        ('{"a" "ш"}', "line 1: not JSON"),
        ('{"a"}', "line 1: not JSON"),
        ('["ш"}', "line 1: not JSON"),
        ('"ш" "ш"', "line 1: not JSON"),
        ("{'a': 1}", "line 1: not JSON"),
        ("[01]", "line 1: not JSON"),
        ("[1] // ш", "line 1: not JSON"),
        ('["ш\n"]', "line 1: a string that is not of JSON"),
        ('["\\ш"]', "line 1: a string that is not of JSON"),
        ('["\\u12"]', "line 1: a string that is not of JSON"),
        ('["ш', "line 1: a string that is not of JSON"),
        (",", "line 1: not JSON"),
        ("]", "line 1: not JSON"),
    ))),
]
