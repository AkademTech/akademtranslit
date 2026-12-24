"""First names, patronymics and surnames for the tests of ``convert_name``:
tests/test_names.py and, through js/tools/make-fixtures.py,
js/test/names.test.js. Not a test file itself. Each is a common name on its
own, and no person's."""

# (latin_1995, Cyrillic): the ь of Russian names, and names that must not have one.
PAIRS = [
    # -yev after a consonant
    ("Vasilyev", "Васильев"), ("Vasilyeva", "Васильева"), ("Vasilyevich", "Васильевич"), ("Vasilyevna", "Васильевна"),
    ("Grigoryev", "Григорьев"), ("Grigoryevna", "Григорьевна"), ("Yuryevich", "Юрьевич"), ("Yuryevna", "Юрьевна"),
    ("Valeryevich", "Валерьевич"), ("Arkadyevich", "Аркадьевич"), ("Anatolyevich", "Анатольевич"),
    ("Yevgenyevich", "Евгеньевич"), ("Evgenyevna", "Евгеньевна"), ("Gennadyevich", "Геннадьевич"),
    ("Vitalyevich", "Витальевич"), ("Afanasyev", "Афанасьев"), ("Ignatyeva", "Игнатьева"), ("Leontyev", "Леонтьев"),
    ("Artemyev", "Артемьев"), ("Savelyeva", "Савельева"), ("Prokofyev", "Прокофьев"), ("Zinovyevna", "Зиновьевна"),
    # -yov after v and b, and after other consonants
    ("Solovyov", "Соловьёв"), ("Solovyova", "Соловьёва"), ("Vorobyov", "Воробьёв"), ("Muravyova", "Муравьёва"),
    ("Kovalyov", "Ковалёв"), ("Korolyov", "Королёв"), ("Kiselyova", "Киселёва"), ("Ognyov", "Огнёв"), ("Zveryov", "Зверёв"),
    ("Semyonov", "Семёнов"), ("Artyom", "Артём"), ("Pyotr", "Пётр"), ("Fyodor", "Фёдор"), ("Alyona", "Алёна"),
    # the closed lists
    ("Ilya", "Илья"), ("Ilyich", "Ильич"), ("Ilich", "Ильич"), ("Ilyin", "Ильин"), ("Ilyina", "Ильина"),
    ("Ilyinichna", "Ильинична"), ("Ilyos", "Илёс"), ("Olga", "Ольга"), ("Igor", "Игорь"), ("Igorevich", "Игоревич"),
    ("Igorevna", "Игоревна"), ("Lyubov", "Любовь"), ("Natalya", "Наталья"), ("Nataliya", "Наталия"),
    ("Tatyana", "Татьяна"), ("Darya", "Дарья"), ("Ulyana", "Ульяна"), ("Ulyanov", "Ульянов"), ("Sofya", "Софья"),
    ("Marya", "Марья"), ("Mariya", "Мария"), ("Kuzma", "Кузьма"), ("Kuzmin", "Кузьмин"), ("Kuzmina", "Кузьмина"),
    ("Kuzmich", "Кузьмич"), ("Lukyanov", "Лукьянов"), ("Yemelyanov", "Емельянов"), ("Emelyanova", "Емельянова"),
    ("Tretyakov", "Третьяков"), ("Dyakov", "Дьяков"), ("Dyachenko", "Дьяченко"),
    ("Melnikov", "Мельников"), ("Melnik", "Мельник"), ("Kovalchuk", "Ковальчук"), ("Gogol", "Гоголь"),
    ("Ravil", "Равиль"), ("Shamil", "Шамиль"), ("Kamil", "Камиль"), ("Marsel", "Марсель"), ("Emil", "Эмиль"),
    ("Rafael", "Рафаэль"),
    # -lsk-, -lshansk-, -lshevsk-
    ("Belskiy", "Бельский"), ("Kovalskaya", "Ковальская"), ("Podolskiy", "Подольский"), ("Olshanskiy", "Ольшанский"),
    ("Olshevskaya", "Ольшевская"),
    # Е at the beginning
    ("Ermolov", "Ермолов"), ("Ermolova", "Ермолова"), ("Ermolayev", "Ермолаев"),
    # no ь
    ("Volkov", "Волков"), ("Tolstoy", "Толстой"), ("Sokolov", "Соколов"), ("Chaykovskiy", "Чайковский"),
    ("Komil", "Комил"), ("Jamil", "Жамил"), ("Ismoil", "Исмоил"), ("Gulnora", "Гулнора"), ("Gulchehra", "Гулчеҳра"),
    ("Elchin", "Элчин"), ("Elyor", "Элёр"), ("Dilshod", "Дилшод"), ("Muhyiddin", "Муҳйиддин"), ("Hojiyev", "Ҳожиев"),
    ("Ziyoyev", "Зиёев"), ("To\u02bbxtayev", "Тўхтаев"), ("Yunusaliyev", "Юнусалиев"), ("Abdulla", "Абдулла"),
    ("O\u02bblmas", "Ўлмас"), ("Belgiboy", "Белгибой"), ("Elmurod", "Элмурод"), ("San\u02bcatjon", "Санъатжон"),
]

# More of what the rules must leave as it was in 0.12.0, and their edges.
OTHERS = [
    ("Maryam", "Марям"), ("Maryamxon", "Марямхон"), ("Kuzmamat", "Кузмамат"), ("Daryoxon", "Дарёхон"), ("Dunyo", "Дунё"),
    ("Komilov", "Комилов"), ("Kamilov", "Камилов"), ("Ravilevich", "Равилевич"), ("Ravilyevich", "Равильевич"),
    ("Lyubova", "Любова"), ("Emiliya", "Эмилия"), ("Gulshan", "Гулшан"), ("Odilsher", "Одилшер"),
    ("Yeva", "Ева"), ("Lyev", "Лев"), ("To\u02bbyev", "Тўев"), ("Tog\u02bbyev", "Тоғев"), ("Fayzullohyev", "Файзуллоҳев"),
    ("Is\u02bcyev", "Исъев"), ("Boyyev", "Бойев"), ("Qosimyor", "Қосимёр"), ("Alimyov", "Алимёв"), ("Ermakov", "Ермаков"),
    ("Erkinov", "Эркинов"), ("Ermatov", "Эрматов"), ("Eldorov", "Элдоров"), ("Ilyinskiy", "Илйинский"),
    # with a case ending; a ь at the end goes before it
    ("Vasilyevga", "Васильевга"), ("Vasilyevaning", "Васильеванинг"), ("Grigoryevnadan", "Григорьевнадан"),
    ("Vasilyevlarning", "Васильевларнинг"), ("Solovyovni", "Соловьёвни"), ("Muravyovaga", "Муравьёвага"),
    ("Olgaga", "Ольгага"), ("Kuzminaning", "Кузьминанинг"), ("Kovalchukka", "Ковальчукка"), ("Kovalskayaga", "Ковальскаяга"),
    ("Igorga", "Игорга"), ("Gogolning", "Гоголнинг"), ("Emildan", "Эмилдан"), ("Maryada", "Марьяда"),
    # in capitals, with a small ending, in small letters, with a hyphen
    ("VASILYEVA", "ВАСИЛЬЕВА"), ("SOLOVYOV", "СОЛОВЬЁВ"), ("BELSKIY", "БЕЛЬСКИЙ"), ("IGOR", "ИГОРЬ"), ("KUZMINga", "КУЗЬМИНга"),
    ("IGORga", "ИГОРга"), ("vasilyev igor", "васильев игорь"), ("Karimova-Vasilyeva", "Каримова-Васильева"),
    ("Kuzmin-Belskiy Igor I.", "Кузьмин-Бельский Игорь И."),
    # degrees
    ("Karimov I, PhD", "Каримов И, PhD"), ("Karimov I. DSc, MBA", "Каримов И. DSc, MBA"), ("Vasilyeva O., MD", "Васильева О., MD"),
    ("PhD Karimov", "PhD Каримов"), ("Karimov I., PhDga", "Каримов И., PhDга"), ("Karimov I., PHD", "Каримов И., ПҲД"),
    ("Karimov I., MDS", "Каримов И., МДС"), ("KARIMOV MD", "КАРИМОВ MD"),
]
