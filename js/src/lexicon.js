// The Latin -> Cyrillic exceptions table, made from lex.uz word pairs, a list
// of medical stems, a review of the table, lists of loanwords and of misspelt
// ones, and scientific terms.
//
// Made by tools/build_lexicon.py from evaluation/lexuz-2026-12/lexuz-core-2026-12-06.tsv.gz,
// evaluation/medical-2026-12/stems.tsv,
// evaluation/lexicon-review-2026-12/review.tsv,
// evaluation/loanwords-2026-12/stems.tsv,
// evaluation/misspellings-2026-12/stems.tsv and
// evaluation/terms-2026-12/stems.tsv, with the prefixes of
// evaluation/lexicon-review-2026-12/prefixes.tsv, the names of
// evaluation/places-2026-12/proper-names.tsv and the families of
// evaluation/terms-2026-12/families.tsv:
// do not edit, run `python tools/build_lexicon.py --write`. The same entries
// as src/akademtranslit/lexicon_data.py: one stem a line, its Cyrillic alone
// and, if it differs, before a suffix; + after a stem that takes suffixes only.
// Then the source, the first parts of compound words, after which a stem of
// the table is found, and official foreign names with their Cyrillic (0.8.0);
// the names of KNOWN_NAMES of tables.js come after them (0.15.0). Last the
// roots of scientific terms and their Cyrillic, found inside a word too
// (0.17.0); ~ is Uzbek suffixes, or nothing, up to the end of the word.
//
// index.js does not import this module. Pass it to the functions that convert
// to Cyrillic: convert(text, source, "cyrillic", { lexicon }),
// toCyrillic(text, { lexicon }), validate(text, "cyrillic", { lexicon }).

import { Lexicon } from "./rules.js";
import { KNOWN_NAMES } from "./tables.js";

/** The table made from lex.uz, the medical stems, the review, the loanwords and the terms (2011 stems). */
export const lexicon = new Lexicon(
  `\
abduksiya абдукция
absess абсцесс
absorbsion абсорбцион
absorbsiya абсорбция
absses абсцес
abssess абсцесс
abssissa абсцисса
abstinensiya абстиненция
abstraksionist абстракционист
abstraksionizm абстракционизм
abstraksiya абстракция
abzas+ абзац
adenomektomiya аденомэктомия
adrenalektomiya адреналэктомия
adsorbsion адсорбцион
adsorbsiya адсорбция
adveksiya адвекция
adyektiv адъектив
adyulter адюльтер
adyunkt адъюнкт
adyutant адъютант
adyuvant адъювант
aerofotosyomka аэрофотосъёмка
aerogel аэрогель аэрогел
aerosyomka аэросъёмка
aerozol аэрозоль аэрозол
agentstva агентства
agentstve агентстве
agentstvo агентство
agentstvom агентством
agentstvu агентству
agrikultura агрикультура
akropol акрополь акропол
akselbant аксельбант
aksent акцент
aksept акцепт
akseptlangan акцептланган
akseptlangun акцептлангун
akseptlanmasa акцептланмаса
akseptlayd акцептлайд
aksidensiya акциденция
aksioner акционер
aksionernogo акционерного
aksiy акций
aksiya акция
aksiz акциз
aksizost акцизост
aksolotl аксолотль аксолотл
akvakultura аквакультура
akvarel акварель акварел
albatros альбатрос
albedo альбедо
albinizm альбинизм
albinos альбинос
albit+ альбит
albom альбом
albuminat альбуминат
albuminuriya альбуминурия
aldegid альдегид
aldosteron альдостерон
alfa+ альфа
alginat альгинат
algologiya альгология
alkalos+ алкалоз
alkogol алкоголь алкогол
alkogolnogo алкогольного
almanax альманах
almandin альмандин
alpaka альпака
alpari альпари
alpinist альпинист
alpinizm альпинизм
alsgeymer альцгеймер
alteratsiya альтерация
alternativ альтернатив
alternatsiya альтернация
altimetr альтиметр
altruist альтруист
altruizm альтруизм
aluminiy алюминий
alveol альвеол
alveolyar альвеоляр
alyans альянс
amalgama амальгама
ampervoltmetr ампервольтметр
analget анальгет
analgin анальгин
analgiya анальгия
analis+ анализ
analisator анализатор
andezibazalt андезибазальт
anensefaliya анэнцефалия
anoftalm анофтальм
ansambl ансамбль ансамбл
antiklinal антиклиналь антиклинал
antimonopolnogo антимонопольного
antresol антресоль антресол
apellatsion апелляцион
apellatsiya апелляция
apelsin апельсин
apostil апостиль апостил
appersepsiya апперцепция
artel+ артель артел
artikl артикль артикл
artralgiya артралгия
artros+ артроз
aryergard арьергард
aryerssena арьерсцена
asfalt асфальт
asfaltbeton асфальтбетон
asfaltit асфальтит
asfaltlangan асфальтланган
asfaltobeton асфальтобетон
askaridos+ аскаридоз
assit асцит
asyenda асьенда
asyento асьенто
atelye ателье
ateroskleros+ атеросклероз
atsetilsellyuloza ацетилцеллюлоза
atsga атсга
atsidos+ ацидоз
atslar атслар
atsning атснинг
attraksion аттракцион
attraksiya аттракция
audiensiya аудиенция
audiyensiya аудиенция
auksion аукцион
auskultatsiya аускультация
autoinfeksiya аутоинфекция
autsayder аутсайдер
autsors аутсорс
autsorser аутсорсер
autstaff аутстафф
aval+ аваль авал
avanssena авансцена
aviaeskadrilya авиаэскадрилья
aviamodel авиамодель авиамодел
avianoses авианосец
aviasyomka авиасъёмка
avitaminos+ авитаминоз
avtombil автомбиль автомбил
avtomobil автомобиль автомобил
avtomobilnogo автомобильного
avtopatrul автопатруль автопатрул
avtossepka автосцепка
avtostansiya автостанция
badya+ бадья
bakteremiya бактериемия
bakteriotsin бактериоцин
balneolog бальнеолог
balneoterapiya бальнеотерапия
balzam бальзам
banyan баньян
barelyef барельеф
barofunksiya барофункция
barrel баррель баррел
baryer барьер
basa+ база
batalon батальон
batalyon батальон
batsitratsin бацитрацин
bazalt базальт
bekgraund бэкграунд
bekkerel беккерель беккерел
belarus беларусь беларус
belflyor бельфлёр
belgiya бельгия
belkanto бельканто
belorus белорусь белорус
belveder бельведер
belyo бельё
bemol+ бемоль бемол
bensin бензин
benzaldegid бензальдегид
benzolsulfonat бензолсульфонат
beshamel бешамель бешамел
bestseller бестселлер
betel+ бетель бетел
bezopasnostyu безопасностью
bilobektomiya билобэктомия
bilyard бильярд
binokl бинокль бинокл
biodizel биодизель биодизел
biolyuminessensiya биолюминесценция
bolonya болонья
bolshe больше
bolshoy большой
borbe борьбе
bove бовэ
brakonyer браконьер
brakonyerlikka браконьерликка
brashpil брашпиль брашпил
brilyant брильянт
brometil бромэтил
broneavtomobil бронеавтомобиль бронеавтомобил
bronenoses броненосец
brutsellos+ бруцеллоз
bryussel брюссель брюссел
bset бсэт
btst бтст
budilnik будильник
budjet бюджет
bugel+ бугель бугел
buldog бульдог
buldozer бульдозер
bulteryer бультерьер
bulvar бульвар
bulyon бульон
bushel бушель бушел
bussol буссоль буссол
butsi+ бутси
byef бьеф
byennale бьеннале
byulleten бюллетень бюллетен
byustgalter бюстгальтер
charlston чарльстон
chast часть част
chastyu частью
cheremuxa черёмуха
cherepitsa черепица
chislennost численность численност
daktil дактиль дактил
dalneyshemu дальнейшему
dalnomer дальномер
daltonik дальтоник
daltonizm дальтонизм
deduksiya дедукция
degelmintizatsiya дегельминтизация
dekalkomaniya декалькомания
dekalsinatsiya декальцинация
dekolte декольте
dekompositsi декомпозици
dekonstruksiya деконструкция
delfin дельфин
delta дельта
deltametrin дельтаметрин
deltaplan дельтаплан
demensiya деменция
deposit депозит
dermatomiosit дерматомиозит
dermatos+ дерматоз
desinfeksi дезинфекци
desinfektsi дезинфекци
deskripsiya дескрипция
desodorant дезодорант
desorbsiya десорбция
destruksiya деструкция
detsad детсад
detsil дециль децил
detskiy детский
detskogo детского
devalvatsiya девальвация
deyatelnost деятельность деятельност
deystvitelno действительно
dezinfeksion дезинфекцион
dezinfeksiya дезинфекция
dezinfeksiyalanad дезинфекцияланад
dezinfeksiyalangan дезинфекцияланган
dezinfeksiyalov дезинфекциялов
dezinseksiya дезинсекция
dezoksiribosa дезоксирибоза
diafilm диафильм
diagnos+ диагноз
dibrometil дибромэтил
dibromtetraftoretan дибромтетрафторэтан
dieta+ диета
dietik диетик
dietiletilfosfonat диэтилэтилфосфонат
dietolog диетолог
differensi дифференци
differensial дифференциал
differensiatsiya дифференциация
differensiya дифференция
diffraksiya диффракция
difraksion дифракцион
difraksiya дифракция
diftoretan дифторэтан
dikalsiy дикальций
dikalsiya дикальция
diksiya дикция
dipol+ диполь дипол
direksiya дирекция
dirijor дирижёр
disayn дизайн
diseksiya диссекция
disfunksional дисфункционал
disfunksiya дисфункция
disol дисоль дисол
dispositsi диспозици
disproporsional диспропорционал
disproporsiya диспропорция
disseksiya диссекция
dissiplina дисциплина
dissirkulyator дисциркулятор
distansion дистанцион
distansiya дистанция
distraksiya дистракция
distribyuter дистрибьютер
distribyutor дистрибьютор
divergensiya дивергенция
dixloretan дихлорэтан
dixlorftoretan дихлорфторэтан
dixlortetraftoretan дихлортетрафторэтан
dixlortriftoretan дихлортрифторэтан
dizel дизель дизел
dizenfeksiya дизенфекция
dizyunksiya дизъюнкция
djentlmen джентльмен
djoul+ джоуль джоул
doljnost должность должност
dopolnitelno дополнительно
dopolnitelnogo дополнительного
dopuskayetsya допускается
dosa+ доза
doshkolnogo дошкольного
dosimetr дозиметр
dosye досье
drel дрель дрел
drob дробь дроб
dsenm дсэнм
dubl+ дубль дубл
duel+ дуэль дуэл
duym+ дюйм
dvigatel двигатель двигател
dyakon дьякон
dyuar дьюар
dyubel дюбель дюбел
dyugon дюгонь дюгон
dyural дюраль дюрал
edelveys эдельвейс
efiroaldegid эфироальдегид
ekoaksiya экоакция
ekokultura экокультура
eksamen экзамен
ekspertisa экспертиза
ekspositsi экспозици
ekssentrik эксцентрик
ekssentrisitet эксцентриситет
ekssess эксцесс
eksteryer экстерьер
ekstraksion экстракцион
ekstraksiya экстракция
ekstraksiyalangan экстракцияланган
ekzaltatsiya экзальтация
ekzistensialist экзистенциалист
ekzistensializm экзистенциализм
ekzistensiya экзистенция
ekzoftalm экзофтальм
elektrenergiya электрэнергия
elektrodrel электродрель электродрел
elektrodvigatel электродвигатель электродвигател
elektroensefalograf электроэнцефалограф
elektroensefalografiya электроэнцефалография
elektroensefalogramma электроэнцефалограмма
elektrolyuminessensiya электролюминесценция
elektromobil электромобиль электромобил
elektropech электропечь электропеч
elektrostansiya электростанция
elektrstansiya электрстанция
elf+ эльф
emal+ эмаль эмал
emulgator эмульгатор
emulgatsiyalanmagan эмульгацияланмаган
emulsin эмульсин
emulsion эмульсион
emulsiya эмульсия
endarterektomiya эндартерэктомия
endoftalm эндофтальм
endometrios+ эндометриоз
endshpil эндшпиль эндшпил
ensefalit энцефалит
ensefalografiya энцефалография
ensefalogramma энцефалограмма
ensefalomiyelit энцефаломиелит
ensefalopatiya энцефалопатия
ensefalotsele энцефалоцеле
ensiklika энциклика
ensiklopedik энциклопедик
ensiklopedist энциклопедист
ensiklopediya энциклопедия
ensiklopedizm энциклопедизм
entalpiya энтальпия
ereksiya эрекция
eskadrilya эскадрилья
esmines эсминец
esparset эспарцет
essensial эссенциал
essensiya эссенция
etilenglikol этиленгликоль этиленгликол
etilsellyuloza этилцеллюлоза
etinilestradiol этинилэстрадиол
etnofolklor этнофольклор
evisseratsiya эвисцерация
evolventa эвольвента
ezofagektomiya эзофагэктомия
fakultativ факультатив
fakultet факультет
fals+ фальц
falset фальцет
falshbort фальшборт
falsifikator фальсификатор
falsifikatsiya фальсификация
falsovka фальцовка
falstart фальстарт
fantasiya фантазия
fasa+ фаза
fassial фасциал
fassikulyatsiya фасцикуляция
fassiya фасция
feldeger фельдегер
feldfebel фельдфебель фельдфебел
feldmarshal фельдмаршал
feldsher фельдшер
feldyeger фельдъегер
felyeton фельетон
fensiklidin фенциклидин
fentezi фэнтези
fenxel фенхель фенхел
ferromarganes ферромарганец
ferz+ ферзь ферз
festival фестиваль фестивал
fibros+ фиброз
fiksiya фикция
film фильм
filtr фильтр
filtratsiya фильтрация
filtrlangan фильтрланган
filtrlov фильтрлов
filyer фильер
fisik физик
fisiolog физиолог
fizkultura физкультура
flanel фланель фланел
flanes фланец
flans фланц
fleshbek флешбэк
fluoressensiya флуоресценция
flyuoressensiya флюоресценция
foksteryer фокстерьер
folga+ фольга
folgoizol фольгоизол
folklor фольклор
folklorshunos фольклоршунос
folksvagen фольксваген
forel форель форел
foreskiz форэскиз
formaldegid формальдегид
fortepyano фортепьяно
forzas форзац
fosforessensiya фосфоресценция
fotoalbom фотоальбом
fotogalvanik фотогальваник
fotolyuminessensiya фотолюминесценция
fotosyomka фотосъёмка
foye фойе
fraksion фракцион
fraksiya фракция
fransiy франций
fransuz француз
frikadelka фрикаделька
friksion фрикцион
fris+ фриц
frityurnitsa фритюрница
fruits фруитс
fruktosa фруктоза
fruts фрутс
fulminant фульминант
funksi функци
funksional функционал
funksiy функций
funksiya функция
funksiyaviy функциявий
furunkulyos+ фурункулёз
furyer фурьер
fyuchers фьючерс
gafel+ гафель гафел
galaktosa галактоза
galtel галтель галтел
galvanik гальваник
galvanizatsiya гальванизация
galvanizm гальванизм
galvanometr гальванометр
galvanoplastika гальванопластика
galvanotexnika гальванотехника
gamiltonian гамильтониан
gastrektomiya гастрэктомия
gastrol гастроль гастрол
gaubitsa гаубица
gavan+ гавань гаван
gayana гайана
gazgolder газгольдер
gazoyl газойль газойл
gej гэж
geksaxlorsiklogeksan гексахлорциклогексан
gel+ гель гел
gelmint гельминт
gelmintologiya гельминтология
gelmintoz гельминтоз
gemifassial гемифасциал
gemigepatektomiya гемигепатэктомия
gemikolektomiya гемиколэктомия
gemorroidektomiya геморроидэктомия
generalnogo генерального
gepatokarsinoma гепатокарцинома
geraldika геральдика
gers+ герц
gersog герцог
gesdan гэсдан
geshtalt гештальт
gesi гэси
geslar гэслар
gesni гэсни
gesning гэснинг
gidroelektrostansiya гидроэлектростанция
gidroelektrstansiya гидроэлектрстанция
gidrogel гидрогель гидрогел
gidrozol гидрозоль гидрозол
gigagers гигагерц
gigiena гигиена
gigienik гигиеник
gigienist гигиенист
gilbert гильберт
gildiya гильдия
gilosh+ гильош
gilotina гильотина
gilyotina гильотина
gilza гильза
gilzoteka гильзотека
gimnasiya гимназия
giperaldosteronizm гиперальдостеронизм
giperalgeziya гиперальгезия
giperfunksiya гиперфункция
gipnos+ гипноз
gipotesa гипотеза
gisterektomiya гистерэктомия
glagolitsa глаголица
glemping глэмпинг
glukosa глюкоза
glukoza глюкоза
glukozamin глюкозамин
glushitel глушитель глушител
glyukosa глюкоза
golf+ гольф
golfstrim гольфстрим
golshteyn гольштейн
gomindan гоминьдан
gorchitsa горчица
gorelyef горельеф
gospital госпиталь госпитал
gradient градиент
grifel грифель грифел
gril+ гриль грил
grizayl гризайль гризайл
gruzopodyemnostyu грузоподъемностью
gts гтс
guash+ гуашь гуаш
gusenitsa гусеница
hetk ҳэтк
hetkka ҳэткка
idalgo идальго
idensifikatsiya иденцификация
ierarxik иерархик
ierarxiya иерархия
ieroglif иероглиф
iezuit иезуит
illustrator иллюстратор
illustratsiya иллюстрация
ilmenit ильменит
imbir+ имбирь имбир
imet иметь имет
impotensiya импотенция
impuls импульс
individualnogo индивидуального
individualnoye индивидуальное
induksion индукцион
induksiya индукция
indulgensiya индульгенция
inersion инерцион
inersiya инерция
infeksion инфекцион
infeksionist инфекционист
infeksiya инфекция
infeksiyalangan инфекцияланган
infiltr инфильтр
infiltrat инфильтрат
infiltratsiya инфильтрация
inflatsion инфляцион
inflatsiya инфляция
ingredient ингредиент
injeksiya инжекция
inkvisi инквизи
inosit инозит
insident инцидент
inspeksi инспекци
inspeksion инспекцион
inspeksiya инспекция
inspeksiyu инспекцию
inssenirovka инсценировка
instansiya инстанция
instruksiya инструкция
insult инсульт
intellektualnoy интеллектуальной
intelligensiya интеллигенция
intension интенцион
intensiya интенция
interferensiya интерференция
internetsayt интернетсайт
intervension интервенцион
intervensiya интервенция
intervyu интервью
intervyuyer интервьюер
interyer интерьер
introduksiya интродукция
introdyuserlar интродьюсерлар
introspeksiya интроспекция
inventar инвентарь инвентар
inyeksion инъекцион
inyeksiya инъекция
inyektor инъектор
iobyekt иобъект
isklyuchitelno исключительно
ispolnitelnogo исполнительного
ispolnitelnoy исполнительной
ispolzovani использовани
ispolzovaniya использования
ispolzovaniye использование
ispolzovaniyem использованием
ispolzovaniyu использованию
ispolzovat использовать использоват
ispolzovatsya использоваться
ispolzuyemogo используемого
issledovatelskiy исследовательский
italyan итальян
izgotovitel изготовитель изготовител
izoglukoza изоглюкоза
izolatsiya изоляция
jenshen женьшень женьшен
jilya жилья
jitelstva жительства
jitelstvo жительство
jitsu житсу
jomye жомъе
kabel кабель кабел
kadensiya каденция
kadril кадриль кадрил
kafel кафель кафел
kaldera кальдера
kalendar календарь календар
kalka калька
kalkulatsiya калькуляция
kalkulyator калькулятор
kalkulyatsiya калькуляция
kalmar+ кальмар
kalomel каломель каломел
kalsifikatsiya кальцификация
kalsinatsiya кальцинация
kalsiy кальций
kalsiya кальция
kalsiylangan кальцийланган
kalsiylanmagan кальцийланмаган
kalson+ кальсон
kalvados кальвадос
kalvinizm кальвинизм
kalyan кальян
kamarilya камарилья
kamed+ камедь камед
kandidos+ кандидоз
kanifol канифоль канифол
kanselyariya канцелярия
kanser канцер
kanserogen канцероген
kansler канцлер
kanyon каньон
kapelmeyster капельмейстер
kapelnitsa капельница
kapitalnogo капитального
kapitel капитель капител
kapsulektomiya капсулэктомия
kapsyul капсюль капсюл
kaputsin капуцин
karakatitsa каракатица
karate каратэ
karboksimetilsellyuloza карбоксиметилцеллюлоза
kardioskleros+ кардиосклероз
kariera карьера
karser карцер
karsinologiya карцинология
karsinoma карцинома
kartech картечь картеч
kartel картель картел
kartofel картофель картофел
karusel карусель карусел
karyer карьер
karyera карьера
karyeraviy карьеравий
kasino казино
kastanyet кастаньет
kastryulka кастрюлька
katapulta катапульта
kavalkada кавалькада
kegelban кегельбан
kegl кегль кегл
kelvin+ кельвин
keratokonyuktivit кератоконъюктивит
keratokonyunktivit кератоконъюнктивит
kervel кервель кервел
keshyu кешью
ketoatsidos+ кетоацидоз
kge кгэ
kges кгэс
kibersportsmen киберспортсмен
kilka килька
kilogers килогерц
kilovolt киловольт
kilvater кильватер
kinofestival кинофестиваль кинофестивал
kinofilm кинофильм
kinokonser киноконцер
kinokonsert киноконцерт
kinorejissor кинорежиссёр
kinosyomka киносъёмка
kinovar киноварь киновар
kirillitsa кириллица
kislitsa кислица
kitel+ китель кител
kizelgur кизельгур
klient клиент
knyaz князь княз
kobalt кобальт
koeffitsient коэффициент
koinfeksiya коинфекция
koksidioz кокцидиоз
koksidoidoz кокцидоидоз
kokteyl коктейль коктейл
kolektomiya колэктомия
kolleksion коллекцион
kolleksiya коллекция
kolpit+ кольпит
kolposkopiya кольпоскопия
kolproktektomiya колпроктэктомия
kolrabi кольраби
kolt+ кольт
kolxitsin колхицин
kolye колье
kommersializatsiya коммерциализация
kommersiya коммерция
kommunalnoy коммунальной
kompanyon компаньон
kompetensi компетенци
kompetensiya компетенция
kompetensiyaviy компетенциявий
kompetentnost компетентность компетентност
komplaens комплаенс
kompleksiya комплекция
komposit композит
kompositsi композици
kompyuter компьютер
konfeksion конфекцион
konferansye конферансье
konferens конференц
konferensaloqa конференцалоқа
konferensiya конференция
konfidensial конфиденциал
kongruensiya конгруэнция
konki коньки
konkistador конкистадор
konkurensi конкуренци
konselyariya концелярия
konsentrat концентрат
konsentrator концентратор
konsentratsi концентраци
konsentratsiya концентрация
konsentratsiyalangan концентрацияланган
konsentratsiyalanmagan концентрацияланмаган
konsentrik концентрик
konsentrlangan концентрланган
konsepsiya концепция
konsept концепт
konseptual концептуал
konsern концерн
konsert концерт
konsertmeyster концертмейстер
konsession концессион
konsessioner концессионер
konsessiya концессия
konsistensiya консистенция
konslager концлагерь концлагер
konsol консоль консол
konsorsium консорциум
konstebl констебль констебл
konstitusiya конституция
konstruksi конструкци
konstruksion конструкцион
konstruksiya конструкция
konstruksiyalangan конструкцияланган
konstruksiyaviy конструкциявий
konsult консульт
konsultant консультант
konsultativ консультатив
konsultatsion консультацион
konsultatsiya консультация
konsyerj консьерж
kontralto контральто
kontratsepsiya контрацепция
kontretiketka контрэтикетка
kontrol+ контроль контрол
konveksion конвекцион
konveksiya конвекция
konvension конвенцион
konvensiya конвенция
konvergensiya конвергенция
konveyer конвейер
konvulsiya конвульсия
konyak коньяк
konyugatsiya конъюгация
konyuktival конъюктивал
konyuktivit конъюктивит
konyuktura конъюктура
konyunksiya конъюнкция
konyunktiva конъюнктива
konyunktival конъюнктивал
konyunktivit конъюнктивит
konyunktura конъюнктура
konyuntival конъюнтивал
korol+ король корол
korreksion коррекцион
korreksiya коррекция
korreksiyalangan коррекцияланган
korreksiyalov коррекциялов
korrespondensiya корреспонденция
korrespondensiyalanuv корреспонденцияланув
korrupsiogen коррупциоген
korrupsion коррупцион
korrupsiya коррупция
korrupsiyaviy коррупциявий
kostum костюм
kozir+ козирь козир
krapivnitsa крапивница
kremen кремень кремен
kreml+ кремль кремл
krendel крендель крендел
krisis кризис
krol+ кроль крол
kronsirku кронцирку
kronsirkul кронциркуль кронциркул
krupye крупье
ksilosa ксилоза
kulbit кульбит
kulminatsiya кульминация
kult+ культ
kultivator культиватор
kultivatsiya культивация
kultura культура
kulturizm культуризм
kulturnogo культурного
kulturolog культуролог
kulturologiya культурология
kuryer курьер
kvars кварц
kvarsit кварцит
kvartiryer квартирьер
kvass квасц
kvintessensiya квинтэссенция
kvintil квинтиль квинтил
kvitansiya квитанция
lager лагерь лагер
lagoftalm лагофтальм
laktosa лактоза
laminektomiya ламинэктомия
lanset ланцет
latun+ латунь латун
lazanya лазанья
leksiya лекция
leykoensefal лейкоэнцефал
leykoplastir лейкопластирь лейкопластир
leykoplastr лейкопластрь лейкопластр
leykos+ лейкоз
leyomioma лейомиома
leysin лейцин
leysit лейцит
lgot льгот
lichnost личность личност
limfadenektomiya лимфаденэктомия
limfangioleyomiomatoz лимфангиолейомиоматоз
limfodisseksiya лимфодиссекция
limusin лимузин
lipofussin липофусцин
liposaksiya липосакция
lisenziya лицензия
lisey лицей
litoekstraksiya литоэкстракция
litoral литораль литорал
litsa лица
litsam лицам
litsensiat лиценциат
lobektomiya лобэктомия
lokomobil локомобиль локомобил
loson лосьон
losos лосось лосос
losyon лосьон
lyuminessensiya люминесценция
lyuminessent люминесцент
mademuazel мадемуазель мадемуазел
magasin магазин
magnitostriksiya магнитострикция
makrel макрель макрел
makroprudensial макропруденциал
makrosyomka макросъёмка
maksimalnaya максимальная
malabsorbsiya мальабсорбция
malformatsiya мальформация
malnutritiv мальнутритив
maltodekstrin мальтодекстрин
maltosa мальтоза
malva+ мальва
mangold мангольд
manifold манифольд
manipulatsiya манипуляция
mantilya мантилья
manyak маньяк
manyerizm маньеризм
margansovka марганцовка
marselyeza марсельеза
marsipan марципан
mastektomiya мастэктомия
materialnogo материального
matritsa матрица
mayolika майолика
mayonez майонез
mayor майор
maz+ мазь маз
mebel мебель мебел
medal медаль медал
medalon медальон
medalyon медальон
megapiksel мегапиксель мегапиксел
mejregionalnaya межрегиональная
melxior мельхиор
menestrel менестрель менестрел
meningoensefalit менингоэнцефалит
meniskektomiya менискэктомия
menshevizm меньшевизм
menyer меньер
mergel+ мергель мергел
meriya мэрия
mesyatsa месяца
metallokonstruksiya металлоконструкция
meteostansiya метеостанция
metiletilketon метилэтилкетон
mev+ мэв
meyotik мейотик
meyoz мейоз
mezalyans мезальянс
mezomeriya мезомерия
mgs мгц
mhtekm мҳтэкм
migren+ мигрень мигрен
mikos+ микоз
mikroalbuminuriya микроальбуминурия
mikroftalm микрофтальм
mikroges микрогэс
mikrokalkulyator микрокалькулятор
mikrokalsit микрокальцит
mikromodul микромодуль микромодул
mikroproyeksiya микропроекция
mikrorayon микрорайон
mikrosyomka микросъёмка
millivolt милливольт
miniatura миниатюра
minonoses миноносец
miomektomiya миомэктомия
mishyak мишьяк
mitralyeza митральеза
mittelshpil миттельшпиль миттельшпил
mizanssena мизансцена
mkmol мкмоль
mmol ммоль ммол
mnojitel множитель множител
model модель модел
modelyer модельер
modernisatsi модернизаци
mojjevelnik можжевельник
molbert мольберт
molva мольва
monastir монастирь монастир
monokl монокль монокл
moral+ мораль морал
motodeltaplan мотодельтаплан
motokultivator мотокультиватор
motosikl мотоцикл
mozaitsizm мозаицизм
moʻjiza мўъжиза
moʻtabar мўътабар
moʻtadil мўътадил
mukovissedoz муковисцедоз
mukovissidoz муковисцидоз
mulda+ мульда
multfilm мультфильм
multi+ мульти
multibiometrik мультибиометрик
multidissiplinar мультидисциплинар
multifokal мультифокал
multiindikator мультииндикатор
multik+ мультик
multilift мультилифт
multilist мультилист
multimedia мультимедиа
multimediya мультимедия
multimetr мультиметр
multimillioner мультимиллионер
multimodal мультимодал
multiparametr мультипараметр
multipleksor мультиплексор
multiplet мультиплет
multiplikativ мультипликатив
multiplikator мультипликатор
multiplikatsion мультипликацион
multiplikatsiya мультипликация
multiservis мультисервис
multisessiya мультисессия
multispektral мультиспектрал
multispiral мультиспирал
multivibrator мультивибратор
mundial мундиаль мундиал
musey музей
mustye мустье
nachalnik начальник
nachalnika начальника
nachalnikom начальником
nachalnikov начальников
nanositsya наносится
napravlyayetsya направляется
napravlyayutsya направляются
narkos+ наркоз
narsissizm нарциссизм
nastursiya настурция
natsionalnaya национальная
natsionalnogo национального
natsionalnoy национальной
naxoditsya находиться
nefrektomiya нефрэктомия
nefros+ нефроз
nefrossintigrafiya нефросцинтиграфия
nefrureterektomiya нефруретерэктомия
neft нефть нефт
nekrektomiya некрэктомия
nekropol некрополь некропол
nekros+ некроз
nelma+ нельма
nevros+ невроз
niatsin ниацин
nikel никель никел
nimstansiya нимстанция
nippel ниппель ниппел
noadyuvant ноадъювант
noinfeksion ноинфекцион
noinyeksion ноинъекцион
nol ноль нол
norefedrin норэфедрин
norentabel норентабель норентабел
norepinefrin норэпинефрин
nostalgiya ностальгия
nspeksiya нспекция
nyukasl ньюкасл
nyuton+ ньютон
obekt объект
obektiv объектив
obespechit обеспечить обеспечит
oblast область област
obrazsa образца
obrazsov образцов
obstruksiya обструкция
obtekatel обтекатель обтекател
obuv обувь обув
obyazatelnomu обязательному
obyazatelstv обязательств
obyazatelstva обязательства
obyazatelstvo обязательство
obyedineniya объединения
obyekt объект
obyekta объекта
obyektiv объектив
obyektivka объективка
obyektov объектов
obyem объем
obyema объема
obyeme объеме
obyemom объемом
obyemov объемов
obyusson обьюссон
ofitsialnogo официального
ofitsialnom официальном
oftalm офтальм
oftalmologiya офтальмология
oftalmoskop офтальмоскоп
oftalmoskopiya офтальмоскопия
oits оитс
okkultizm оккультизм
okonchatelnaya окончательная
oktabrom октабром
oktabromdifenil октабромдифенил
oktabromobifenil октабромобифенил
okun+ окунь окун
olivye оливье
omentektomiya оментэктомия
opalessensiya опалесценция
oppositsi оппозици
opredelit определить определит
opredelyayetsya определяется
opsion опцион
opsiya опция
opunsiya опунция
ordinares ординарец
organisa организа
organizasiya организация
orientalist ориенталист
orientatsion ориентацион
orientatsiya ориентация
orientir ориентир
ossillograf осциллограф
ossillografiya осциллография
ossillogramma осциллограмма
ossillyator осциллятор
ossillyatsiya осцилляция
ossilogramma осцилограмма
osteoporos+ остеопороз
osteoxondros+ остеохондроз
osvobodit освободить освободит
otel отель отел
otelyer отельер
otsek отсек
otsoqol отсоқол
otsos отсос
otstavka отставка
otsutstvi отсутстви
otsutstviya отсутствия
otsutstviye отсутствие
otvetstvennogo ответственного
otvetstvennost ответственность ответственност
ovarektomiya оварэктомия
oʻtsochar ўтсочар
oʻzdeuavto ўздэуавто
oʻznaslelita ўзнаслэлита
palma+ пальма
palmetta пальметта
palmitin пальмитин
palpator пальпатор
palpatsiya пальпация
palto пальто
panensefalit панэнцефалит
panoftalm панофтальм
pansir панцирь панцир
paparatsi папарацци
paparatssi папарацци
papye папье
paraformaldegid параформальдегид
paralel паралель паралел
parashut парашют
parasit паразит
parol+ пароль парол
parsellyatsiya парцелляция
parsial парциал
pasient пациент
paskal паскаль паскал
paskvil пасквиль пасквил
passakalya пассакалья
pastel пастель пастел
pastoral пастораль пасторал
pasyans пасьянс
patrul патруль патрул
patsient пациент
pavilon павильон
pavilyon павильон
pechat печать печат
pechenye печенье
pelagial пелагиаль пелагиал
pelmen пельмень пельмен
pelyad пелядь пеляд
penalti пенальти
penitensiar пенитенциар
pentabrometilbenzol пентабромэтилбензол
pentaftoretan пентафторэтан
pentaftoroktansulfon пентафтороктансульфон
pentosa пентоза
penyuar пеньюар
peredayetsya передается
pereklyuchatel переключатель переключател
perftoroktansulfon перфтороктансульфон
perftoroktansulfonamid перфтороктансульфонамид
perftoroktansulfonilftorid перфтороктансульфонилфторид
pergidrol пергидроль пергидрол
peristaltika перистальтика
peroksosulfat пероксосульфат
persepsiya перцепция
persulfat персульфат
peryodat перйодат
petlitsa петлица
pietet пиетет
pinset пинцет
pitsa+ пицца
pitseriya пиццерия
pitssa пицца
pitsseriya пиццерия
plasma+ плазма
plebissit плебисцит
plener пленэр
pnevmonektomiya пневмонэктомия
pochtalyon почтальон
podpis подпись подпис
podstansiya подстанция
podyezd подъезд
podyomnik подъёмник
poesiya поэзия
pokazatel показатель показател
polimeriya полимерия
polioensefalit полиоэнцефалит
polipektomiya полипэктомия
polnostyu полностью
polsha польша
poluchatel получатель получател
poludizel полудизель полудизел
polzovaniya пользования
polzovaniye пользование
polzovatel пользователь пользовател
pornofilm порнофильм
porsiya порция
portfel портфель портфел
portlandsement портландцемент
portsigar портсигар
portye портье
portyera портьера
positiv позитив
positron позитрон
positsi позици
postrezeksion пострезекцион
postskriptum постскриптум
postsovet постсовет
postsovetsk постсоветск
potensial потенциал
potensiala потенциала
potensiometr потенциометр
potensiya потенция
potrebitelskix потребительских
potrebnost потребность потребност
povest повесть повест
poyabzal пойабзал
poyafzal пойафзал
pravitelstva правительства
predelnaya предельная
predelnoy предельной
predostavlyayetsya предоставляется
predoxranitel предохранитель предохранител
predprinimatelskoy предпринимательской
predprinimatelstva предпринимательства
predsedatel председатель председател
predstavitel представитель представител
predstavlyat представлять представлят
predstavlyayutsya представляются
predvaritelnogo предварительного
preferensiya преференция
prekanseroz преканцероз
premyer премьер
premyera премьера
prepodavatel преподаватель преподавател
presentatsi презентаци
president президент
presidium президиум
prevyu превью
prezumpsiya презумпция
prilagayutsya прилагаются
primenyayetsya применяется
primenyayutsya применяются
prinimayetsya принимается
prins+ принц
prinsessa принцесса
prinsip принцип
prinsipal принципал
prinsipial принципиал
prinsipu принципу
prinuditelnogo принудительного
prodoljitelnost продолжительность продолжительност
prodovolstvennogo продовольственного
prodovolstvennoy продовольственной
produksi продукци
produksiya продукция
produksiyu продукцию
proeksion проекцион
proeksiya проекция
proekt проект
professionalnogo профессионального
professionalnoy профессиональной
prognos+ прогноз
propilenglikol пропиленгликоль пропиленгликол
proporsional пропорционал
proporsiya пропорция
prosent процент
prosess процесс
prostatektomiya простатэктомия
proteksionist протекционист
proteksionizm протекционизм
proteksiya протекция
protes+ протез
protuberanes протуберанец
provinsial провинциал
provinsiya провинция
provisor провизор
provoditsya проводится
proyavitel проявитель проявител
proyeksion проекцион
proyeksiya проекция
proyeksiyaviy проекциявий
prudensial пруденциал
psevdobulbar псевдобульбар
psixokorreksion психокоррекцион
psixokorreksiya психокоррекция
psixos+ психоз
pudel+ пудель пудел
pulmonektomiya пульмонэктомия
pulmonolog пульмонолог
pulmonologik пульмонологик
pulmonologiya пульмонология
pulpa+ пульпа
pulpit пульпит
puls+ пульс
pulsar пульсар
pulsator пульсатор
pulsatsiya пульсация
pulsoksimetr пульсоксиметр
pulsoksimetriya пульсоксиметрия
pulsometr пульсометр
pult+ пульт
pulverizator пульверизатор
pulverizatsiya пульверизация
punksion пункцион
punksiya пункция
putsolansement пуцоланцемент
pyedestal пьедестал
pyesa пьеса
pyezo пьезо
pyezoelektrik пьезоэлектрик
pyezometr пьезометр
qozoqkentsoy қозоқкентсой
rabitsa рабица
radiodetal радиодеталь радиодетал
radiostansiya радиостанция
radioyod радиойод
raketamodel ракетамодель ракетамодел
raketnitsa ракетница
ranes+ ранец
rantye рантье
rashpil рашпиль рашпил
rasprostranyayetsya распространяется
rastitelnogo растительного
rastitelnoye растительное
rastvoritel растворитель растворител
rayon район
rayona района
rayone районе
rayonnogo районного
rayonov районов
razreshayetsya разрешается
razyezd разъезд
reaksion реакцион
reaksiya реакция
realgar реальгар
reanimobil реанимобиль реанимобил
reduksion редукцион
reduksiya редукция
reestr реестр
reevakuatsiya реэвакуация
referensiya референция
refraksion рефракцион
refraksiya рефракция
regulator регулятор
reintroduksiya реинтродукция
rejissor режиссёр
reket+ рэкет
rekognossirovka рекогносцировка
rekonstruksi реконструкци
rekonstruksiya реконструкция
rekonstruksiyaqilish реконструкцияқилиш
rekonstuksiya реконстукция
rekonsturksiya реконстуркция
rekostruksiya рекострукция
rektopeksiya ректопекция
rekultivatsiya рекультивация
rekvisit реквизит
rels рельс
relyef рельеф
remen ремень ремен
reminissensiya реминисценция
renking рэнкинг
rentabel рентабель рентабел
rentgenendobiliar рентгенэндобилиар
rentgenendovaskulyar рентгенэндоваскуляр
reoensefalografiya реоэнцефалография
rep+ рэп
repositori репозитори
reproduksion репродукцион
reproduksiya репродукция
reseksi резекци
resept рецепт
reserv резерв
residensi резиденци
resident резидент
residentsi резиденци
resina резина
resist резист
resolyutsi резолюци
resonan резонан
resonator резонатор
restriksiya рестрикция
resultat результат
retensiya ретенция
retraksiya ретракция
retsepsiya рецепция
revaksinatsiya ревакцинация
revalvatsiya ревальвация
revisi ревизи
revisor ревизор
revni рэвни
revolver револьвер
reyxskansler рейхсканцлер
rezba+ резьба
rezeksion резекцион
rezeksiya резекция
rezidensiya резиденция
rezolventa резольвента
rezorbsiya резорбция
rezorsin резорцин
rezultat результат
rezultatam результатам
rezultate результате
rezultatov результатов
ribosa рибоза
rigel+ ригель ригел
rikketsioz риккетсиоз
ritsar рицарь рицар
riturnel ритурнель ритурнел
rogulka рогулька
rol+ роль рол
rosetka розетка
rubilnik рубильник
rubl рубль рубл
rukavitsa рукавица
rukovitsa руковица
rukovoditel руководитель руководител
rul+ руль рул
rumpel румпель румпел
sake сакэ
saldo сальдо
salmonella сальмонелла
salmonellos+ сальмонеллоз
salnik+ сальник
salpingit сальпингит
salsa+ сальса
salto сальто
salvarsan сальварсан
samostoyatelno самостоятельно
samostoyatelnogo самостоятельного
sanksiya санкция
sanksiyalanmagan санкцияланмаган
sanksiyaviy санкциявий
sapfa+ цапфа
sapropel сапропель сапропел
saxarosa сахароза
sedra+ цедра
sefalosporin цефалоспорин
sefazolin цефазолин
sefep цефеп
sefozalin цефозалин
seftriakson цефтриаксон
sekretar секретарь секретар
seksiya секция
sektorektomiya секторэктомия
seld+ сельд
selderey сельдерей
seleksion селекцион
seleksioner селекционер
seleksiya селекция
selestin целестин
selevoy целевой
selevoye целевое
seley целей
selibat целибат
sellofan целлофан
selluloid целлулоид
sellulosa целлюлоза
selluloza целлюлоза
sellyulosa целлюлоза
sellyuloza целлюлоза
selofan целлофан
selsin сельсин
selsiy цельсий
selskogo сельского
selskom сельском
selskoxozyaystvennoy сельскохозяйственной
selyax целях
sement цемент
sementbeton цементбетон
sementobeton цементобетон
sendvich сэндвич
sennostey ценностей
senogenez ценогенез
sentensiya сентенция
senti+ центи
sentner центнер
sentr+ центр
sentra центра
sentralnogo центрального
sentrax центрах
sentre центре
sentrifu центрифу
sentrizm центризм
sentrom центром
sentroplan центроплан
sentrov центров
sentrovka центровка
sentru центру
senyor сеньор
senz+ ценз
senzura цензура
seolit цеолит
seppelin цеппелин
serebral церебрал
serebro+ церебро
serebrovaskulyar цереброваскуляр
serezin церезин
seriy+ церий
serussit церуссит
servikalgiya цервикалгия
sesarka цесарка
setirizin цетиризин
setse+ цеце
sex+ цех
sexlari цехлари
seysmostansiya сейсмостанция
seytnot цейтнот
sezd+ съезд
sezdi сезди
seziy цезий
sezura цезура
shagren шагрень шагрен
shal+ шаль шал
shampinyon шампиньон
shampun шампунь шампун
shansonye шансонье
shekel шекель шекел
shelf+ шельф
sherst шерсть шерст
shifonyer шифоньер
shinel шинель шинел
shinyon шиньон
shlakoportlandsement шлакопортландцемент
shnitsel шницель шницел
shoʻba шўъба
shpatel шпатель шпател
shpil+ шпиль шпил
shpilka шпилька
shpindel шпиндель шпиндел
shpris шприц
shrapnel шрапнель шрапнел
shtangensirkul штангенциркуль штангенциркул
shtapel штапель штапел
shtempel штемпель штемпел
shtepsel штепсель штепсел
shtil+ штиль штил
shtixel штихель штихел
shtolnya штольня
sian циан
sianid цианид
siano циано
sianokobalamin цианокобаламин
sianos+ цианоз
sianoz цианоз
sidenya сиденья
siesta сиеста
siferblat циферблат
siflutrin цифлутрин
sifra+ цифра
sifrovoy цифровой
sigalotrin цигалотрин
sigan+ циган
sikada цикада
sikl цикл
siklik циклик
siklogeksan циклогексан
siklogeksen циклогексен
siklogeksilaminospiro циклогексиламиноспиро
siklon циклон
siklopentolat циклопентолат
sikloplegiya циклоплегия
siklosporin циклоспорин
siklotimiya циклотимия
siklotron циклотрон
sikoriy цикорий
sikuta цикута
silastatin циластатин
siliar цилиар
silikagel силикагель силикагел
silindr цилиндр
silindrik цилиндрик
silindrov цилиндров
silindrsimon цилиндрсимон
silvin сильвин
simbios+ симбиоз
simpatektomiya симпатэктомия
simposium симпозиум
sinerariya цинерария
sinizm цинизм
sink цинк
sinka цинка
sinklangan цинкланган
sinklin синклин
sinklinal синклиналь синклинал
sinkop синкоп
sinkret синкрет
sinniya цинния
sinsitiy синцитий
sintes+ синтез
sinyor синьор
sipermetrin циперметрин
siprofloksatsin ципрофлоксацин
siren+ сирень сирен
sirk+ цирк
sirkon циркон
sirkoniy цирконий
sirkul циркул
sirkulyar циркуляр
sirkulyatsion циркуляцион
sirkulyatsiya циркуляция
sirros+ цирроз
sirrotik цирротик
sirroz цирроз
sista циста
sistanxe цистанхе
sistein цистеин
sistektomiya цистэктомия
sisterna цистерна
sistit цистит
sistitserkoz цистицеркоз
sistografiya цистография
sistolitotripsiya цистолитотрипсия
sistometriya цистометрия
sistoskop цистоскоп
sistoskopiya цистоскопия
sistostoma цистостома
sistostomiya цистостомия
sistotsele цистоцеле
sistouretroskopiya цистоуретроскопия
sitata цитата
sitodiagnostika цитодиагностика
sitoembriologiya цитоэмбриология
sitogenetik цитогенетик
sitoliz цитолиз
sitologik цитологик
sitologiya цитология
sitomegalovirus цитомегаловирус
sitomorfologiya цитоморфология
sitopatologiya цитопатология
sitopenik цитопеник
sitopeniya цитопения
sitoplazma цитоплазма
sitoreduktiv циторедуктив
sitostatik цитостатик
sitotoksik цитотоксик
sitoximiya цитохимия
sitoxrom цитохром
sitozin цитозин
sitozol цитозоль цитозол
sitra+ цитра
sitral цитрал
sitrat цитрат
sitrin цитрин
sitron цитрон
sitrus цитрус
sitsero цицеро
sivetta циветта
sivilist цивилист
sivilizator цивилизатор
sivilizatsiya цивилизация
skald+ скальд
skalp+ скальп
skalpel скальпель скальпел
skerso скерцо
skleros+ склероз
skolios+ сколиоз
skorost скорость скорост
skulptor скульптор
skulptura скульптура
slans+ сланц
sledovatel следователь следовател
slesar слесарь слесар
smalta смальта
smesitel смеситель смесител
sobol+ соболь собол
sokol+ цоколь цокол
solvatatsiya сольватация
solvent сольвент
sootvetstvenno соответственно
sootvetstvi соответстви
sootvetstviya соответствия
sootvetstviye соответствие
sootvetstvovat соответствовать соответствоват
sootvetstvuyet соответствует
sorbsion сорбцион
sorbsiya сорбция
sostavlyat составлять составлят
sotsialnogo социального
sotsialnoy социальной
sovetsk советск
soxranyayetsya сохраняется
spaniyel спаниель спаниел
spektakl спектакль спектакл
spetseffekt спецэффект
spetsialnogo специального
spetsialnom специальном
spetsialnoy специальной
spetsialnuyu специальную
spitsa спица
splenektomiya спленэктомия
sportsmen спортсмен
ssena+ сцена
ssenarist сценарист
ssenariy сценарий
ssenograf сценограф
ssepleniya сцепления
ssepleniye сцепление
ssintigrafik сцинтиграфик
ssintillyatsiya сцинтилляция
stajor стажёр
stanitsa станица
stansi станци
stansion станцион
stansionar станционар
stansiy станций
stansiya станция
stapel стапель стапел
statya статья
stenos+ стеноз
stepen степень степен
sterlyad стерлядь стерляд
stoimost стоимость стоимост
stroitelnoy строительной
stroitelnuyu строительную
stroitelstva строительства
stroitelstvo строительство
stroitelstvu строительству
stronsiy стронций
stronsiya стронция
studentskiy студентский
subekt субъект
subektiv субъектив
subkultura субкультура
sublitoral сублитораль сублиторал
substansiya субстанция
subvensiya субвенция
subyekt субъект
subyektiv субъектив
subyektov субъектов
sudya судья
sudyalikka судьяликка
suflor суфлёр
sugsvang цугцванг
sukat+ цукат
sulbaktam сульбактам
sulfanil сульфанил
sulfat сульфат
sulfata сульфата
sulfatlangan сульфатланган
sulfid сульфид
sulfinlangan сульфинланган
sulfirlangan сульфирланган
sulfit сульфит
sulfoazot сульфоазот
sulfoksid сульфоксид
sulfoksilat сульфоксилат
sulfonamid сульфонамид
sulfonat сульфонат
sulfonilkarbamid сульфонилкарбамид
sulfurinlangan сульфуринланган
sultamitsillin сультамициллин
sunami цунами
superelita суперэлита
superkompyuter суперкомпьютер
superpositsi суперпозици
supersulfat суперсульфат
suppositori суппозитори
surepitsa сурепица
sutemizuv сутэмизув
svetilnik светильник
svetofiltr светофильтр
svidetelstva свидетельства
svidetelstvo свидетельство
syezd съезд
syomka съёмка
syurveyer сюрвейер
tabel табель табел
talk+ тальк
tangensial тангенциал
tantyema тантьема
tashgres ташгрэс
tayer тайер
tedda тэдда
teddagi тэддаги
tedni тэдни
tedning тэднинг
tekstil текстиль текстил
telefilm телефильм
telekonferensiya телеконференция
telesyomka телесъёмка
televis телевиз
telfer+ тельфер
temporalektomiya темпоралэктомия
tendensiya тенденция
terset терцет
tersiya терция
teryer терьер
tetrabromsiklooktan тетрабромциклооктан
tetraftoretan тетрафторэтан
tetraxloretilen тетрахлорэтилен
tigel тигель тигел
timektomiya тимэктомия
tiosulfat тиосульфат
tireoidektomiya тиреоидэктомия
tkan ткань ткан
tmek тмэк
tokar токарь токар
toksikoinfeksiya токсикоинфекция
toksikos+ токсикоз
toksoplazmos+ токсоплазмоз
tolko только
tonnel тоннель тоннел
torakalgiya торакалгия
tradeskansiya традесканция
traektoriya траектория
traksion тракцион
traksiya тракция
transaksiya трансакция
transduksiya трансдукция
transistor транзистор
transit транзит
transkripsiya транскрипция
translatsiya трансляция
transpositsi транспозици
transsendent трансцендент
tranzaksion транзакцион
tranzaksiya транзакция
trelyaj трельяж
trepanopunksiya трепанопункция
triftoretan трифторэтан
trisulfid трисульфид
trixloretilen трихлорэтилен
trixlortriftoretan трихлортрифторэтан
troll+ тролль тролл
trombektomiya тромбэктомия
trombokonsentrat тромбоконцентрат
trombos+ тромбоз
tryufel трюфель трюфел
tsoyaeat тсояэат
tstb тстб
tuberkulos+ туберкулёз
tuberkuloz+ туберкулёз
tuberkulyos+ туберкулёз
tunes+ тунец
turel+ турель турел
turistskoy туристской
tyul тюль тюл
tyulen+ тюлень тюлен
tyulpan тюльпан
tyutor тьютор
udilshik удильшик
udostoveryayetsya удостоверяется
ugol уголь угол
ugor угорь угор
ukazat указать указат
ulnar ульнар
ultimatum ультиматум
ultra ультра
ultrabinafsha ультрабинафша
ultratovush ультратовуш
umivalnik умивальник
umumekologik умумэкологик
umumeʼtirof умумэътироф
umumyurisdiksiya умумюрисдикция
uns+ унц
unsiya унция
uplachivayutsya уплачиваются
ustanavlivat устанавливать устанавливат
ustanavlivayetsya устанавливается
ustanavlivayutsya устанавливаются
ustanovit установить установит
ustritsa устрица
util+ утиль утил
utochnyatsya уточняться
utverjdayetsya утверждается
utverjdayutsya утверждаются
uvelichitel увеличитель увеличител
uzrtsb узртсб
vafel вафель вафел
vaksina вакцина
vaksinatsiya вакцинация
vaksinoprofilaktika вакцинопрофилактика
vaksinoterapiya вакцинотерапия
vakuol вакуоль вакуол
valdshnep вальдшнеп
valeryana валерьяна
valeryanka валерьянка
vals+ вальс
valvuloplastika вальвулопластика
varyete варьете
velbot вельбот
velvet вельвет
venepunksiya венепункция
ventilatsiya вентиляция
venzel вензель вензел
verf+ верфь верф
vermishel вермишель вермишел
vernyer верньер
vestibyul вестибюль вестибюл
videofilm видеофильм
videokolposkop видеокольпоскоп
videokonferens видеоконференц
videokonferensaloqa видеоконференцалоқа
videokonferensiya видеоконференция
videozapis видеозапись видеозапис
viklyuchatel виключатель виключател
vinyetka виньетка
violonchel виолончель виолончел
visa+ виза
visit визит
visseral висцерал
visual визуал
vitrektomiya витрэктомия
viviseksiya вивисекция
vixuxol вихухоль вихухол
vizir+ визирь визир
vklyuchayutsya включаются
vklyuchitelno включительно
vladelsa владельца
vladelsev владельцев
vnosit вносить вносит
vnov вновь внов
vodevil водевиль водевил
voditel водитель водител
volfram вольфрам
volost волость волост
volt+ вольт
voltaj вольтаж
voltampermetr вольтамперметр
voltmetr вольтметр
volyer вольер
vorobyevit воробьевит
vozlojit возложить возложит
vozmojnost возможность возможност
vual+ вуаль вуал
vulgarizm вульгаризм
vulva+ вульва
vulvektomiya вульвэктомия
vulvit вульвит
vyetnam вьетнам
vyez въез
vzimayetsya взимается
xalkopirit халькопирит
xalkozin халькозин
xemilyuminessensiya хемилюминесценция
xlopya хлопья
xlordiftoretan хлордифторэтан
xloretilfosfon хлорэтилфосфон
xloretok хлорэток
xlorpentaftoretan хлорпентафторэтан
xlorsulfon хлорсульфон
xmel хмель хмел
xolenergik холенэргик
xoletsistektomiya холецистэктомия
xolodilnik холодильник
xorionepitelioma хорионэпителиома
yachmen ячмень ячмен
yakor+ якорь якор
yavlyayetsya является
yavlyayutsya являются
yaxtsmen яхтсмен
yena йена
yildekabr йилдекабрь йилдекабр
yiliyun йилиюнь йилиюн
yilnoyabr йилноябрь йилноябр
yodat йодат
yodid+ йодид
yodlangan йодланган
yoga йога
yogurt йогурт
yul+ йул
yuqotgan йуқотган
yurisdiksiya юрисдикция
yuriskonsult юрисконсульт
yurisprudensiya юриспруденция
yuristkonsult юристконсульт
zadoljennost задолженность задолженност
zakonodatelstva законодательства
zakonodatelstvom законодательством
zamestitel заместитель заместител
zapolnyayetsya заполняется
zayavitel заявитель заявител
zdorovya здоровья
zdorovye здоровье
zdorovyu здоровью
zemelnogo земельного
zmeevik змеэвик
zvenya звенья
`,
  "lexuz-core-2026-12-06+medical-2026-12+review-2026-12+loanwords-2026-12+misspellings-2026-12+terms-2026-12",
  [
    "aero", "agro", "angio", "anti", "audio", "avia", "avto", "bio", "ekstra",
    "elektro", "fizio", "foto", "gastro", "gemo", "geo", "gidro", "giper", "gipo",
    "immuno", "infra", "inter", "kardio", "kino", "kontr", "makro", "mega", "mezo",
    "mikro", "mini", "mono", "multi", "nano", "neo", "neyro", "onko", "pato",
    "poli", "post", "psevdo", "psixo", "radio", "stereo", "super", "tele", "termo",
    "topo", "trans", "ultra", "video",
  ],
  [
    ["Angilya", "Ангилья"],
    ["Belarus", "Беларусь"],
    ["Belgiya", "Бельгия"],
    ["Botsvana", "Ботсвана"],
    ["Fransiya", "Франция"],
    ["Maldiv", "Мальдив"],
    ["Malta", "Мальта"],
    ["Mayotta", "Майотта"],
    ["Men oroli", "Мэн ороли"],
    ["Montserrat", "Монтсеррат"],
    ["Myanma", "Мьянма"],
    ["Pitkern", "Питкэрн"],
    ["Polsha", "Польша"],
    ["Reyunon", "Реюньон"],
    ["Salvador", "Сальвадор"],
    ["San-Tome va Prinsipi", "Сан-Томе ва Принсипи"],
    ["Sen-Pyer va Mikelon", "Сен-Пьер ва Микелон"],
    ["Sent-Kits", "Сент-Китс"],
    ["Sent-Kits va Nevis", "Сент-Китс ва Невис"],
    ["Shpitsbergen va Yan-Mayen", "Шпицберген ва Ян-Майен"],
    ["Shveysariya", "Швейцария"],
    ["Syerra-Leone", "Сьерра-Леоне"],
    ["Tayvan", "Тайвань"],
    ["Vyetnam", "Вьетнам"],
    ["Xerd va Makdonald", "Херд ва Макдональд"],
    ...KNOWN_NAMES,
  ],
  [
    ["(?:(?<=^)|(?<=^pan)|(?<=trombo)|(?<=[dl]ipo)|(?<=[aioy])(?<![bpv]o))", "sito", "(?!r(?!e)|va?(?:$|[^aeiou])|n(?!ekr)|l(?!i[tz]|og|em)|ster|gaz|gʻ|kreat|(?:lar|ga|da|dan|si|m)?$)", "цито"],
    ["(?:(?<=[a-z][a-z][ac-oq-uw-z]o)|(?<=^[bm]io)|(?<=[dl]ipo)|(?<=trombo))", "sit", "(?!et|iv|u(?!r)|o(?!z(?!or)))", "цит"],
    ["(?:(?<=^oo)|(?<=^ovo)|(?<=amebo))", "sit", "(?!et|iv|u(?!r)|o(?!z(?!or)))", "цит"],
    ["(?<=^peri)", "sit", "(?!et|iv|u(?!r)|o)", "цит"],
    ["(?<=trans)", "sit", "(?=oz)", "цит"],
    ["^", "sit", "(?=idin)", "цит"],
    ["^", "sitrul", "(?!l)", "цитрулл"],
    ["^", "sitr", "(?=[aiu])", "цитр"],
    ["(?:(?<=^)|(?<=[aioey]))", "sikl", "(?=e[a-z]|o(?!v)[a-z]|in(?![gio])|idin|it|iz(?!or)|[b-df-hj-np-tv-z]|$)", "цикл"],
    ["(?:(?<=^re)|(?<=tra|ksi|ino|ige|eta|ime|klo|ava|ada|are))", "sikl", "(?=in)", "цикл"],
    ["(?:(?<=^)|(?<=[io]))", "siklik", "", "циклик"],
    ["", "siklovir", "", "цикловир"],
    ["^", "sisplat", "", "цисплат"],
    ["^", "seliak", "", "целиак"],
    ["^", "selenter", "", "целентер"],
    ["", "sirk", "(?=ul|um|adi(?:an|y))", "цирк"],
    ["", "sirr", "(?=oz|ot)", "цирр"],
    ["", "serebr", "(?=al|um|it|o(?:[aei]|va|pat|pl|sp|st|sit|t[eo]|kor|li[tz]|gen|me|re|z(?!or)))", "церебр"],
    ["", "serebell", "", "церебелл"],
    ["", "servit?sit", "", "цервицит"],
    ["", "servik", "", "цервик"],
    ["", "ent?sefal", "", "энцефал"],
    ["", "sefal", "", "цефал"],
    ["^", "sef", "(?=azol|iks|tri|tra|taz|tar|otak|oper|uro|epim|akl|podo|aman|dini|oksit)", "цеф"],
    ["", "sistiserk", "", "цистицерк"],
    ["(?<=[ioy])", "sist", "(?=it|is(?!h)|ein|o[a-km-z]|ek)", "цист"],
    ["(?<=[oy])", "sist", "(?=in)", "цист"],
    ["(?<=ole)", "sist", "", "цист"],
    ["(?<=til)", "sist", "(?=ein)", "цист"],
    ["^", "sist", "(?=it|in|ein|o[a-km-z]|ek|aden)", "цист"],
    ["", "kalt?semi", "(?=ya|k)", "кальциеми"],
    ["", "kalt?s", "(?=i(?:[aefoty]|n(?:oz|at|asi|id(?!a|ir|ek)|er|e[uvy]|ir)|di?ol|m(?:imet|et)|ko|gen|p[eo]|ur)|et)", "кальц"],
    ["(?<=[aeo])(?<!^lapla)", "sian", "(?=oz|ot|at|o[bgk]|id(?!a|ek|ir)|in(?![gi]))", "циан"],
    ["(?:(?<=anto|fiko|mero|talo|gemo|akto|arbo)|(?<=^pio|izo))", "sian", "(?=in)", "циан"],
    ["^", "eksentr", "", "эксцентр"],
    ["", "sentr", "(?!oq|ogʻ)", "центр"],
    ["", "sellyu", "", "целлю"],
    ["", "sello", "(?=bi|fan)", "целло"],
    ["^", "selom", "(?=ik)", "целом"],
    ["^", "set", "(?=il(?![ai]|ov)|iriz|uks|rim)", "цет"],
    ["^", "seremon", "", "церемон"],
    ["^", "serkari", "", "церкари"],
    ["^", "ser", "(?=umen|ulo)", "цер"],
    ["^", "sinnar", "", "циннар"],
    ["^", "simetid", "", "циметид"],
    ["(?:^|(?<=izo|nor)|(?<=poli|allo))", "leysin", "", "лейцин"],
    ["", "floksasin", "", "флоксацин"],
    ["(?<=[eoa])(?<!^ka)", "misin", "(?!i)(?=~|cha|simon|roq)", "мицин"],
    ["(?:(?<=nta|tro|ira|osa|nda|nko|reo|leo|neo|bra|ndo|ino|kso|gro|sfo|ito|uro|sto|asa|ivo|lbo|ido|era|igo|ixo|nia|^bio|^geo|^vio)|(?<=kana|rapa|itra|etra|tina|lika|suga|epto|apto|sizo|mono|romo|^nata))", "misin", "", "мицин"],
    ["(?<=[bmnpst]i)", "sillin", "", "циллин"],
    ["", "aset", "(?=il|on|aldeg|amin|amid)", "ацет"],
    ["(?<!q)", "asid", "(?=oz|ofil|emi|uri|ogen)", "ацид"],
    ["(?<!n)(?<!olo)", "glis", "(?=er|irr|ira|id[io]l|in(?![gi]))", "глиц"],
    ["(?:^|(?<=[dr]i|il)|(?<=poli)|(?<=beta))", "glis", "(?=i[nd])", "глиц"],
    ["(?:(?<=bakteri)|(?<=insekti)|(?<=fungi)|(?<=pesti)|(?<=gerbi)|(?<=akari)|(?<=spermi)|(?<=geno)|(?<=strepto))", "sid", "", "цид"],
    ["^", "suisid", "", "суицид"],
    ["^", "antasid", "", "антацид"],
    ["", "seno", "(?=z(?!o)|tip)", "цено"],
    ["", "salisil", "", "салицил"],
    ["", "basill", "", "бацилл"],
    ["", "resess", "", "рецесс"],
    ["", "residiv", "", "рецидив"],
    ["", "spesif", "", "специф"],
    ["", "spesial", "", "специал"],
    ["", "septisem", "", "септицем"],
    ["", "nosi", "(?=sep)", "ноци"],
    ["(?<=pa)", "rasetam", "", "рацетам"],
    ["", "plasent", "", "плацент"],
    ["", "lesitin", "", "лецитин"],
    ["(?<!tu)(?<!gʻo)", "vaksin", "", "вакцин"],
    ["", "suksin", "", "сукцин"],
    ["", "presipit", "", "преципит"],
    ["", "misell", "", "мицелл"],
    ["", "insident", "", "инцидент"],
    ["", "koinsid", "(?=e|ir)", "коинцид"],
    ["^", "pasi", "(?=y?ent)", "паци"],
    ["", "siz", "(?=iya|ion)", "циз"],
    ["(?<!j)", "insiz", "(?=iv|or)", "инциз"],
    ["", "eks?siz", "(?=iya|ion)", "эксциз"],
    ["", "ekss?ess", "(?!u)", "эксцесс"],
    ["", "viss", "(?=er)", "висц"],
    ["", "fass", "(?=i[aiokty])", "фасц"],
    ["", "ssin", "(?=ti[gl])", "сцин"],
    ["", "ssiatik", "", "сциатик"],
    ["", "dissiplin", "", "дисциплин"],
    ["(?:^|(?<=[aio]))", "s?sint", "(?=igr|ill)", "сцинт"],
    ["^", "abss?", "(?=ess|iss|(?<=ss)int|izin(?!g(?:$|i(?!na))))", "абсц"],
    ["(?<=[flnrv]e)", "s?sens", "(?=iya)", "сценц"],
    ["(?<=[flnrv]e)", "ss", "(?=en[st]|ein)", "сц"],
    ["(?<=uore|mine)", "sent", "", "сцент"],
    ["(?:^|(?<=ko))", "sili", "(?=ya|ar|at|of)", "цили"],
    ["", "inflyuen(?:ts|s)a", "", "инфлюэнца"],
    ["", "influen(?:ts|s)a", "", "инфлюэнца"],
    ["(?:(?<=[dgjnv])|(?<=fer)|(?<=ist)|(?<=[ip][oei]t))", "ens", "(?=iya|iat)", "енц"],
    ["(?<=iva)", "lens", "(?=iya)", "ленц"],
    ["(?<=i)", "y?ens", "(?=iya)", "енц"],
    ["", "ensial", "", "енциал"],
    ["(?<=v)", "ension", "", "енцион"],
    ["", "stans", "(?=iya|ion)", "станц"],
    ["(?<=toler)", "ans", "(?=iya)", "анц"],
    ["(?:(?<=^)|(?<=inter))", "aks", "(?=iya|ion)", "акц"],
    ["(?<![ap])(?<!ft)", "raks", "(?=iya|ion)", "ракц"],
    ["", "duks", "(?=iya|ion)", "дукц"],
    ["", "feks", "(?=iya|ion)", "фекц"],
    ["", "seks", "(?=iya|ion)", "секц"],
    ["", "zeks", "(?=iya|ion)", "зекц"],
    ["(?:(?<=^)|(?<=^e)|(?<=se)|(?<=ol)|(?<=tel))", "leks", "(?=iya|ion)", "лекц"],
    ["", "kompleks", "(?=iya)", "комплекц"],
    ["(?:(?<=[kr]or)|(?<=di)|(?<=sur))", "reks", "(?=iya|ion)", "рекц"],
    ["^", "ereks", "(?=iya|ion)", "эрекц"],
    ["", "teks", "(?=iya|ion)", "текц"],
    ["(?<=kon)", "neks", "(?=iya)", "некц"],
    ["", "inyeks", "(?=iya|ion)", "инъекц"],
    ["(?<=[aeo])", "yeks", "(?=iya|ion)", "екц"],
    ["", "speks", "(?=iya|ion)", "спекц"],
    ["", "veks", "(?=iya|ion)", "векц"],
    ["", "riks", "(?=iya|ion)", "рикц"],
    ["(?<!e)", "diks", "(?=iya|ion)", "дикц"],
    ["(?<=tr)", "uks", "(?=iya|ion)", "укц"],
    ["^", "auks", "(?=ion)", "аукц"],
    ["", "unks", "(?=iya|ion)", "ункц"],
    ["(?<!f)", "inks", "(?=iya)", "инкц"],
    ["", "sanks", "(?=iya|ion)", "санкц"],
    ["(?<!anti)(?<!^a)(?<=[a-z])", "seps", "(?=iya|ion)", "цепц"],
    ["(?<!anti)(?<!^a)(?<=[a-z])", "tseps", "(?=iya|ion)", "цепц"],
    ["(?<=[a-z])", "sept", "(?=iv|or)", "цепт"],
    ["(?<=re)", "sept", "", "цепт"],
    ["", "konsept", "", "концепт"],
    ["", "rbs", "(?=iya|ion)", "рбц"],
    ["", "skrips", "(?=iya|ion)", "скрипц"],
    ["", "rups", "(?=iya|ion)", "рупц"],
    ["", "miel", "(?=i|o|~)", "миел"],
    ["", "piel", "(?=it|o)", "пиел"],
    ["", "ient", "(?!er|ro(?!q|gʻ)|om|od)", "иент"],
    ["", "iemi", "(?=ya|k)", "иеми"],
    ["", "gigien", "", "гигиен"],
    ["^", "diet", "(?=olog|oter)", "диет"],
    ["", "karies", "", "кариес"],
    ["", "riet", "(?=al|et)", "риет"],
    ["", "ektomi", "", "эктоми"],
    ["(?<!at[ei]l)", "ektaz", "(?![ao])", "эктаз"],
    ["", "esteraz", "", "эстераз"],
    ["", "epiteli", "", "эпители"],
    ["", "epiderm", "", "эпидерм"],
    ["", "ezofag", "", "эзофаг"],
    ["", "embol", "(?=i|o|e)", "эмбол"],
    ["", "mult", "(?=i|o[a-z]|fil)", "мульт"],
    ["^", "malnutr", "", "мальнутр"],
    ["^", "silfon", "", "сильфон"],
    ["^", "silvestr", "", "сильвестр"],
    ["^", "altern", "(?=[aio])", "альтерн"],
    ["^", "altmetr", "", "альтметр"],
    ["", "simultan", "", "симультан"],
    ["", "sulf", "(?!uru|iqh)", "сульф"],
    ["", "valv", "(?=u|o|e|a(?!la(?!r(?!o[qg]))))", "вальв"],
    ["^", "valg", "(?=us|iz|at?si[yo])", "вальг"],
    ["^", "valpro", "", "вальпро"],
    ["", "salmonell", "", "сальмонелл"],
    ["", "salpin", "(?=g[eio]|ks)", "сальпин"],
    ["", "albumin", "", "альбумин"],
    ["^", "alb", "(?=in[io]|it|end)", "альб"],
    ["^", "algolog", "", "альголог"],
    ["^", "algin", "(?!a(?!t))", "альгин"],
    ["", "analg", "(?=e[tz])", "анальг"],
    ["^", "analgin", "(?!a)", "анальгин"],
    ["", "aldeg", "", "альдег"],
    ["", "aldoster", "", "альдостер"],
    ["^", "aldo", "(?=z[ai]|la)", "альдо"],
    ["^", "alfa", "(?=[a-z]{3})(?!vit|lar)", "альфа"],
    ["", "alveol", "", "альвеол"],
    ["(?<!^ort)", "oftalm", "", "офтальм"],
    ["", "pulm", "(?=on)", "пульм"],
    ["", "pulp", "(?=a(?![rxy])|it|ekt|o(?:s(?!h)|[tz]|vo))", "пульп"],
    ["", "pulver", "(?=iz)", "пульвер"],
    ["", "puls", "(?=at|ar~|asiy|i(?:on|ro)|o(?:ks|met|ter|gr))", "пульс"],
    ["(?<=im)", "puls", "", "пульс"],
    ["", "uls", "(?=iya|ion|iv)", "ульс"],
    ["", "emul", "(?=g|s)", "эмуль"],
    ["", "kult", "(?=ur|iv)", "культ"],
    ["(?:(?<=^o)|(?<=^ok))", "kult", "", "культ"],
    ["", "skulpt", "", "скульпт"],
    ["", "kulmin", "", "кульмин"],
    ["", "delt", "(?=a|oi)", "дельт"],
    ["", "galvan", "", "гальван"],
    ["", "filtr", "", "фильтр"],
    ["^", "falsif", "", "фальсиф"],
    ["", "malt", "(?=oz|az(?!o)|ode)", "мальт"],
    ["^", "malform", "", "мальформ"],
    ["", "gelmint", "", "гельминт"],
    ["", "volt", "(?![ei]r)", "вольт"],
    ["", "vulv", "(?=a|it|o[a-z]|ek)", "вульв"],
    ["", "vulg", "(?=ar)", "вульг"],
    ["", "bulb", "(?=ar(?!o[qg])|it|iya|o(?:sp|ka|ur|to|mem|ven))", "бульб"],
    ["", "kolp", "(?=it(?!s)|o[a-z])", "кольп"],
    ["", "kalkul", "", "калькул"],
    ["", "kalmodul", "", "кальмодул"],
    ["(?<!y)", "palm", "(?=it|ar(?!o[qg]))", "пальм"],
    ["", "palpat", "", "пальпат"],
    ["", "solv", "(?=at|ent|ol)", "сольв"],
    ["", "pelv", "(?=i|ek)", "пельв"],
    ["", "ultra", "(?=[a-z])", "ультра"],
  ],
);
