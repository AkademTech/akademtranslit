// The Latin -> Cyrillic exceptions table, made from lex.uz word pairs, a list
// of medical stems and a review of the table.
//
// Made by tools/build_lexicon.py from evaluation/lexuz-2026-12/lexuz-core-2026-12-06.tsv.gz,
// evaluation/medical-2026-12/stems.tsv and
// evaluation/lexicon-review-2026-12/review.tsv, with the prefixes of
// evaluation/lexicon-review-2026-12/prefixes.tsv and the names of
// evaluation/places-2026-12/proper-names.tsv:
// do not edit, run `python tools/build_lexicon.py --write`. The same entries
// as src/akademtranslit/lexicon_data.py: one stem a line, its Cyrillic alone
// and, if it differs, before a suffix; + after a stem that takes suffixes only.
// Then the source, the first parts of compound words, after which a stem of
// the table is found, and official foreign names with their Cyrillic (0.8.0;
// 24 since 0.9.0).
//
// index.js does not import this module. Pass it to the functions that convert
// to Cyrillic: convert(text, source, "cyrillic", { lexicon }),
// toCyrillic(text, { lexicon }), validate(text, "cyrillic", { lexicon }).

import { Lexicon } from "./rules.js";

/** The table made from lex.uz, the medical stems and the review (1082 stems). */
export const lexicon = new Lexicon(
  `\
absess абцесс
absses абсцес
abssess абсцесс
adrenalektomiya адреналэктомия
adsorbsion адсорбцион
adyektiv адъектив
adyuvant адъювант
agentstva агентства
agentstve агентстве
agentstvo агентство
agentstvom агентством
agentstvu агентству
aksent акцент
aksept акцепт
akseptlangan акцептланган
akseptlangun акцептлангун
akseptlanmasa акцептланмаса
akseptlayd акцептлайд
aksioner акционер
aksionernogo акционерного
aksiy акций
aksiya акция
aksiz акциз
aksizost акцизост
akvakultura аквакультура
albinizm альбинизм
albom альбом
albumin+ альбумин
albuminat альбуминат
aldegid альдегид
alkogol алкоголь алкогол
alkogolnogo алкогольного
almanax альманах
alpinist альпинист
alpinizm альпинизм
alsgeymer альцгеймер
alternativ альтернатив
amalgama амальгама
andezibazalt андезибазальт
anensefaliya анэнцефалия
anoftalm анофтальм
ansambl ансамбль ансамбл
antimonopolnogo антимонопольного
apelsin апельсин
apostil апостиль апостил
aryergard арьергард
aryerssena арьерсцена
asfalt асфальт
asfaltbeton асфальтбетон
asfaltit асфальтит
asfaltlangan асфальтланган
asfaltobeton асфальтобетон
assit асцит
asyenda асьенда
asyento асьенто
atelye ателье
atsga атсга
atslar атслар
atsning атснинг
attraksion аттракцион
auksion аукцион
auskultatsiya аускультация
autsors аутсорс
autsorser аутсорсер
autstaff аутстафф
avtombil автомбиль автомбил
avtomobil автомобиль автомобил
avtomobilnogo автомобильного
avtopatrul автопатруль автопатрул
avtossepka автосцепка
avtostansiya автостанция
balzam бальзам
barelyef барельеф
barofunksiya барофункция
baryer барьер
batalyon батальон
bazalt базальт
belorus белорусь белорус
belyo бельё
benzolsulfonat бензолсульфонат
bezopasnostyu безопасностью
bilyard бильярд
binokl бинокль бинокл
bolshe больше
bolshoy большой
borbe борьбе
bove бовэ
brakonyer браконьер
brakonyerlikka браконьерликка
bryussel брюссель брюссел
bset бсэт
btst бтст
buldozer бульдозер
bulteryer бультерьер
bulvar бульвар
bulyon бульон
byef бьеф
byulleten бюллетень бюллетен
chast часть част
chastyu частью
cherepitsa черепица
chislennost численность численност
dalneyshemu дальнейшему
dalnomer дальномер
dekalkomaniya декалькомания
delfin дельфин
delta дельта
deltametrin дельтаметрин
deltaplan дельтаплан
demensiya деменция
destruksiya деструкция
detsil дециль децил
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
dibrometil дибромэтил
dibromtetraftoretan дибромтетрафторэтан
dietiletilfosfonat диэтилэтилфосфонат
differensi дифференци
differensial дифференциал
differensiatsiya дифференциация
differensiya дифференция
diffraksiya диффракция
diftoretan дифторэтан
dikalsiy дикальций
dikalsiya дикальция
direksiya дирекция
disfunksional дисфункционал
disfunksiya дисфункция
disol дисоль дисол
disproporsional диспропорционал
disseksiya диссекция
dissirkulyator дисциркулятор
distansion дистанцион
distansiya дистанция
distribyuter дистрибьютер
dixloretan дихлорэтан
dixlorftoretan дихлорфторэтан
dixlortetraftoretan дихлортетрафторэтан
dixlortriftoretan дихлортрифторэтан
dizenfeksiya дизенфекция
doljnost должность должност
dopolnitelno дополнительно
dopolnitelnogo дополнительного
dopuskayetsya допускается
doshkolnogo дошкольного
dosye досье
drel дрель дрел
drob дробь дроб
dsenm дсэнм
dyuar дьюар
dyubel дюбель дюбел
efiroaldegid эфироальдегид
ekoaksiya экоакция
ekokultura экокультура
ekssentrik эксцентрик
eksteryer экстерьер
ekstraksion экстракцион
ekstraksiya экстракция
ekstraksiyalangan экстракцияланган
ekzoftalm экзофтальм
elektrenergiya электрэнергия
elektrodrel электродрель электродрел
elektrodvigatel электродвигатель электродвигател
elektroensefalograf электроэнцефалограф
elektroensefalografiya электроэнцефалография
elektromobil электромобиль электромобил
elektrostansiya электростанция
elektrstansiya электрстанция
emulgator эмульгатор
emulgatsiyalanmagan эмульгацияланмаган
emulsion эмульсион
emulsiya эмульсия
endarterektomiya эндартерэктомия
ensefalit энцефалит
ensefalomiyelit энцефаломиелит
ensefalopatiya энцефалопатия
ensiklopedik энциклопедик
ensiklopediya энциклопедия
esparset эспарцет
essensial эссенциал
essensiya эссенция
etinilestradiol этинилэстрадиол
fakultativ факультатив
fakultet факультет
falshbort фальшборт
falsovka фальцовка
fassiya фасция
feldeger фельдегер
feldsher фельдшер
feldyeger фельдъегер
felyeton фельетон
festival фестиваль фестивал
film фильм
filtr фильтр
filtratsiya фильтрация
filtrlangan фильтрланган
filtrlov фильтрлов
filyer фильер
flans фланц
fluoressensiya флуоресценция
folgoizol фольгоизол
folklor фольклор
folklorshunos фольклоршунос
forel форель форел
foreskiz форэскиз
fotoalbom фотоальбом
fotogalvanik фотогальваник
foye фойе
fraksion фракцион
fraksiya фракция
fransuz француз
friksion фрикцион
frityurnitsa фритюрница
fruits фруитс
fruts фрутс
funksi функци
funksional функционал
funksiy функций
funksiya функция
funksiyaviy функциявий
furyer фурьер
fyuchers фьючерс
gastrol гастроль гастрол
gayana гайана
gazgolder газгольдер
gej гэж
geksaxlorsiklogeksan гексахлорциклогексан
gelmintologiya гельминтология
gelmintoz гельминтоз
gemikolektomiya гемиколэктомия
generalnogo генерального
geraldika геральдика
gesdan гэсдан
gesi гэси
geslar гэслар
gesni гэсни
gesning гэснинг
gidroelektrostansiya гидроэлектростанция
gidroelektrstansiya гидроэлектрстанция
gidrogel гидрогель гидрогел
gigagers гигагерц
gilza гильза
giperaldosteronizm гиперальдостеронизм
giperfunksiya гиперфункция
gisterektomiya гистерэктомия
glushitel глушитель глушител
gorelyef горельеф
grifel грифель грифел
gruzopodyemnostyu грузоподъемностью
gts гтс
gusenitsa гусеница
hetk ҳэтк
hetkka ҳэткка
idensifikatsiya иденцификация
imet иметь имет
impotensiya импотенция
impuls импульс
individualnogo индивидуального
individualnoye индивидуальное
induksion индукцион
induksiya индукция
inersion инерцион
inersiya инерция
infeksion инфекцион
infeksionist инфекционист
infeksiya инфекция
infeksiyalangan инфекцияланган
infiltrat инфильтрат
infiltratsiya инфильтрация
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
intervensiya интервенция
intervyu интервью
intervyuyer интервьюер
interyer интерьер
introduksiya интродукция
introdyuserlar интродьюсерлар
inyeksion инъекцион
inyeksiya инъекция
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
izgotovitel изготовитель изготовител
jilya жилья
jitelstva жительства
jitelstvo жительство
jomye жомъе
kabel кабель кабел
kalendar календарь календар
kalka калька
kalkulyator калькулятор
kalkulyatsiya калькуляция
kalsiy кальций
kalsiya кальция
kalsiylangan кальцийланган
kalsiylanmagan кальцийланмаган
kalvados кальвадос
kanselyariya канцелярия
kanserogen канцероген
kapitalnogo капитального
karakatitsa каракатица
karate каратэ
karboksimetilsellyuloza карбоксиметилцеллюлоза
karsinoma карцинома
karusel карусель карусел
karyer карьер
karyera карьера
karyeraviy карьеравий
kegl кегль кегл
keratokonyuktivit кератоконъюктивит
keratokonyunktivit кератоконъюнктивит
keshyu кешью
kge кгэ
kges кгэс
kilka килька
kilovolt киловольт
kinofestival кинофестиваль кинофестивал
kinofilm кинофильм
kinokonser киноконцер
kinokonsert киноконцерт
knyaz князь княз
koksidoidoz кокцидоидоз
kolektomiya колэктомия
kolleksion коллекцион
kolleksiya коллекция
kolposkopiya кольпоскопия
kolproktektomiya колпроктэктомия
kolye колье
kommunalnoy коммунальной
kompetensi компетенци
kompetensiya компетенция
kompetensiyaviy компетенциявий
kompetentnost компетентность компетентност
kompyuter компьютер
konferansye конферансье
konferens конференц
konferensaloqa конференцалоқа
konferensiya конференция
konfidensial конфиденциал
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
konseptual концептуал
konsern концерн
konsert концерт
konsertmeyster концертмейстер
konsession концессион
konsessioner концессионер
konsessiya концессия
konsistensiya консистенция
konslager концлагер
konsorsium консорциум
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
kontratsepsiya контрацепция
kontretiketka контрэтикетка
konveksion конвекцион
konvension конвенцион
konvensiya конвенция
konvergensiya конвергенция
konveyer конвейер
konvulsiya конвульсия
konyak коньяк
konyuktival конъюктивал
konyuktivit конъюктивит
konyuktura конъюктура
konyunktiva конъюнктива
konyunktival конъюнктивал
konyunktivit конъюнктивит
konyunktura конъюнктура
konyuntival конъюнтивал
korreksion коррекцион
korreksiya коррекция
korreksiyalangan коррекцияланган
korreksiyalov коррекциялов
korrespondensiyalanuv корреспонденцияланув
korrupsiogen коррупциоген
korrupsion коррупцион
korrupsiya коррупция
korrupsiyaviy коррупциявий
krapivnitsa крапивница
kronsirku кронцирку
kronsirkul кронциркул
kultivator культиватор
kultivatsiya культивация
kultura культура
kulturnogo культурного
kuryer курьер
kvartiryer квартирьер
kvass квасц
kvintil квинтиль квинтил
kvitansiya квитанция
lager лагерь лагер
lagoftalm лагофтальм
laminektomiya ламинэктомия
lazanya лазанья
leksiya лекция
leykoplastr лейкопластрь лейкопластр
leyomioma лейомиома
leysit лейцит
lgot льгот
lichnost личность личност
limfadenektomiya лимфаденэктомия
limfangioleyomiomatoz лимфангиолейомиоматоз
litsa лица
litsam лицам
lyuminessent люминесцент
makroprudensial макропруденциал
maksimalnaya максимальная
malabsorbsiya мальабсорбция
maltodekstrin мальтодекстрин
mangold мангольд
manifold манифольд
mantilya мантилья
manyerizm маньеризм
marselyeza марсельеза
mastektomiya мастэктомия
materialnogo материального
matritsa матрица
mayolika майолика
mayonez майонез
mayor майор
mebel мебель мебел
medalyon медальон
mejregionalnaya межрегиональная
meningoensefalit менингоэнцефалит
meniskektomiya менискэктомия
menyer меньер
mesyatsa месяца
metallokonstruksiya металлоконструкция
meteostansiya метеостанция
mev+ мэв
meyotik мейотик
mgs мгц
mhtekm мҳтэкм
mikroalbuminuriya микроальбуминурия
mikroges микрогэс
mikrokalkulyator микрокалькулятор
mikroproyeksiya микропроекция
mikrorayon микрорайон
mitralyeza митральеза
mkmol мкмоль
mmol ммоль ммол
mnojitel множитель множител
modelyer модельер
mojjevelnik можжевельник
molbert мольберт
molva мольва
motokultivator мотокультиватор
mozaitsizm мозаицизм
moʻjiza мўъжиза
moʻtabar мўътабар
moʻtadil мўътадил
mukovissedoz муковисцедоз
mukovissidoz муковисцидоз
multfilm мультфильм
multi+ мульти
multibiometrik мультибиометрик
multidissiplinar мультидисциплинар
multiindikator мультииндикатор
multilift мультилифт
multilist мультилист
multimedia мультимедиа
multimediya мультимедия
multimodal мультимодал
multiplikativ мультипликатив
multiplikator мультипликатор
multiplikatsion мультипликацион
multiplikatsiya мультипликация
multisessiya мультисессия
multispektral мультиспектрал
multispiral мультиспирал
mustye мустье
nachalnik начальник
nachalnika начальника
nachalnikom начальником
nachalnikov начальников
nanositsya наносится
napravlyayetsya направляется
napravlyayutsya направляются
natsionalnaya национальная
natsionalnogo национального
natsionalnoy национальной
naxoditsya находиться
nefrektomiya нефрэктомия
nefrossintigrafiya нефросцинтиграфия
nimstansiya нимстанция
noinfeksion ноинфекцион
noinyeksion ноинъекцион
nol ноль нол
norefedrin норэфедрин
norepinefrin норэпинефрин
nspeksiya нспекция
nyukasl ньюкасл
obespechit обеспечить обеспечит
oblast область област
obrazsa образца
obrazsov образцов
obstruksiya обструкция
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
oftalmologiya офтальмология
oftalmoskop офтальмоскоп
oftalmoskopiya офтальмоскопия
oits оитс
okonchatelnaya окончательная
oktabrom октабром
oktabromdifenil октабромдифенил
oktabromobifenil октабромобифенил
olivye оливье
opredelit определить определит
opredelyayetsya определяется
opsion опцион
opsiya опция
ossillograf осциллограф
ossillografiya осциллография
ossilogramma осцилограмма
osvobodit освободить освободит
otel отель отел
otsek отсек
otsutstvi отсутстви
otsutstviya отсутствия
otsutstviye отсутствие
otvetstvennogo ответственного
otvetstvennost ответственность ответственност
oʻzdeuavto ўздэуавто
oʻznaslelita ўзнаслэлита
palpator пальпатор
palto пальто
panensefalit панэнцефалит
papye папье
paraformaldegid параформальдегид
paralel паралель паралел
paskal паскаль паскал
pastel пастель пастел
patrul патруль патрул
pavilyon павильон
pechat печать печат
pechenye печенье
pelyad пелядь пеляд
penitensiar пенитенциар
pentabrometilbenzol пентабромэтилбензол
pentaftoretan пентафторэтан
pentaftoroktansulfon пентафтороктансульфон
peredayetsya передается
perftoroktansulfon перфтороктансульфон
perftoroktansulfonamid перфтороктансульфонамид
perftoroktansulfonilftorid перфтороктансульфонилфторид
peroksosulfat пероксосульфат
persulfat персульфат
peryodat перйодат
pinset пинцет
plener пленэр
pnevmonektomiya пневмонэктомия
podpis подпись подпис
podstansiya подстанция
podyezd подъезд
pokazatel показатель показател
polipektomiya полипэктомия
polnostyu полностью
poluchatel получатель получател
polzovaniya пользования
polzovaniye пользование
polzovatel пользователь пользовател
porsiya порция
portlandsement портландцемент
portsigar портсигар
postrezeksion пострезекцион
potensial потенциал
potensiala потенциала
potensiometr потенциометр
potrebitelskix потребительских
potrebnost потребность потребност
poyabzal пойабзал
poyafzal пойафзал
pravitelstva правительства
predelnaya предельная
predelnoy предельной
predostavlyayetsya предоставляется
predprinimatelskoy предпринимательской
predprinimatelstva предпринимательства
predsedatel председатель председател
predstavitel представитель представител
predstavlyat представлять представлят
predstavlyayutsya представляются
predvaritelnogo предварительного
preferensiya преференция
premyer премьер
premyera премьера
prepodavatel преподаватель преподавател
prezumpsiya презумпция
prilagayutsya прилагаются
primenyayetsya применяется
primenyayutsya применяются
prinimayetsya принимается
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
professionalnogo профессионального
professionalnoy профессиональной
proporsional пропорционал
proporsiya пропорция
provinsiya провинция
provoditsya проводится
proyeksion проекцион
proyeksiya проекция
proyeksiyaviy проекциявий
prudensial пруденциал
psixokorreksion психокоррекцион
psixokorreksiya психокоррекция
pulmonektomiya пульмонэктомия
pulmonolog пульмонолог
pulmonologik пульмонологик
pulmonologiya пульмонология
pulpit пульпит
puls+ пульс
pulsar пульсар
pulsatsiya пульсация
pulsoksimetriya пульсоксиметрия
pult+ пульт
punksion пункцион
punksiya пункция
putsolansement пуцоланцемент
pyesa пьеса
pyezo пьезо
pyezoelektrik пьезоэлектрик
pyezometr пьезометр
qozoqkentsoy қозоқкентсой
rabitsa рабица
radiostansiya радиостанция
raketamodel ракетамодель ракетамодел
raketnitsa ракетница
rantye рантье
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
reanimobil реанимобиль реанимобил
reduksion редукцион
reduksiya редукция
refraksion рефракцион
refraksiya рефракция
reintroduksiya реинтродукция
rekognossirovka рекогносцировка
rekonstruksi реконструкци
rekonstruksiya реконструкция
rekonstruksiyaqilish реконструкцияқилиш
rekonstuksiya реконстукция
rekonsturksiya реконстуркция
rekostruksiya рекострукция
rektopeksiya ректопекция
rekultivatsiya рекультивация
rels рельс
relyef рельеф
remen ремень ремен
rentgenendovaskulyar рентгенэндоваскуляр
reoensefalografiya реоэнцефалография
reproduksion репродукцион
reproduksiya репродукция
retraksiya ретракция
revaksinatsiya ревакцинация
revalvatsiya ревальвация
revni рэвни
revolver револьвер
rezeksiya резекция
rezidensiya резиденция
rezultat результат
rezultatam результатам
rezultate результате
rezultatov результатов
rikketsioz риккетсиоз
rogulka рогулька
rubilnik рубильник
rubl рубль рубл
rukavitsa рукавица
rukovitsa руковица
rukovoditel руководитель руководител
sake сакэ
saldo сальдо
salto сальто
samolyotsoz самолётсоз
samostoyatelno самостоятельно
samostoyatelnogo самостоятельного
sanksiya санкция
sanksiyalanmagan санкцияланмаган
sanksiyaviy санкциявий
sefalosporin цефалоспорин
sefazolin цефазолин
sefep цефеп
sefozalin цефозалин
seftriakson цефтриаксон
sekretar секретарь секретар
seksiya секция
seld+ сельд
seleksion селекцион
seleksioner селекционер
seleksiya селекция
selevoy целевой
selevoye целевое
seley целей
sellofan целлофан
selluloid целлулоид
sellyuloza целлюлоза
selofan целофан
selsiy цельсий
selskogo сельского
selskom сельском
selskoxozyaystvennoy сельскохозяйственной
selyax целях
sement цемент
sementbeton цементбетон
sementobeton цементобетон
sennostey ценностей
senti+ центи
sentner центнер
sentr+ центр
sentra центра
sentralnogo центрального
sentrax центрах
sentre центре
sentrifu центрифу
sentrom центром
sentrov центров
sentrovka центровка
sentru центру
senzura цензура
seolit цеолит
serebral церебрал
serebro+ церебро
sesarka цесарка
sex+ цех
sexlari цехлари
seziy цезий
sherst шерсть шерст
shifonyer шифоньер
shlakoportlandsement шлакопортландцемент
shoʻba шўъба
shpindel шпиндель шпиндел
shtapel штапель штапел
shtempel штемпель штемпел
sian циан
sianid цианид
siano циано
sianokobalamin цианокобаламин
sianoz цианоз
sidenya сиденья
siflutrin цифлутрин
sifrovoy цифровой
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
silastatin циластатин
silikagel силикагель силикагел
silindr цилиндр
silindrik цилиндрик
silindrov цилиндров
silindrsimon цилиндрсимон
sink цинк
sinka цинка
sinklangan цинкланган
sinklin синклин
sinkop синкоп
sinkret синкрет
sirk+ цирк
sirkoniy цирконий
sirkul циркул
sirkulyar циркуляр
sirkulyatsion циркуляцион
sirkulyatsiya циркуляция
sirrotik цирротик
sirroz цирроз
sista циста
sistanxe цистанхе
sisterna цистерна
sistit цистит
sistografiya цистография
sistoskop цистоскоп
sistoskopiya цистоскопия
sistostoma цистостома
sistouretroskopiya цистоуретроскопия
sitoembriologiya цитоэмбриология
sitogenetik цитогенетик
sitologik цитологик
sitologiya цитология
sitomegalovirus цитомегаловирус
sitopenik цитопеник
sitoreduktiv циторедуктив
sitostatik цитостатик
sitrat цитрат
sitrus цитрус
sivetta циветта
sivilizatsiya цивилизация
skalpel скальпель скальпел
skorost скорость скорост
skulptura скульптура
sledovatel следователь следовател
smesitel смеситель смесител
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
soxranyayetsya сохраняется
spektakl спектакль спектакл
spetsialnogo специального
spetsialnom специальном
spetsialnoy специальной
spetsialnuyu специальную
spitsa спица
splenektomiya спленэктомия
ssenarist сценарист
ssenariy сценарий
ssepleniya сцепления
ssepleniye сцепление
ssintigrafik сцинтиграфик
stansi станци
stansion станцион
stansionar станционар
stansiy станций
stansiya станция
statya статья
stepen степень степен
stoimost стоимость стоимост
stroitelnoy строительной
stroitelnuyu строительную
stroitelstva строительства
stroitelstvo строительство
stroitelstvu строительству
stronsiy стронций
stronsiya стронция
substansiya субстанция
subvensiya субвенция
subyekt субъект
subyektiv субъектив
subyektov субъектов
sudya судья
sudyalikka судьяликка
sulbaktam сульбактам
sulfat сульфат
sulfata сульфата
sulfatlangan сульфатланган
sulfid сульфид
sulfinlangan сульфинланган
sulfirlangan сульфирланган
sulfoazot сульфоазот
sulfoksilat сульфоксилат
sulfonilkarbamid сульфонилкарбамид
sulfurinlangan сульфуринланган
sultamitsillin сультамициллин
superelita суперэлита
superkompyuter суперкомпьютер
supersulfat суперсульфат
sutemizuv сутэмизув
svetilnik светильник
svidetelstva свидетельства
svidetelstvo свидетельство
syezd съезд
syurveyer сюрвейер
tangensial тангенциал
tantyema тантьема
tashgres ташгрэс
tayer тайер
tedda тэдда
teddagi тэддаги
tedni тэдни
tedning тэднинг
telefilm телефильм
telekonferensiya телеконференция
tendensiya тенденция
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
tolko только
traksion тракцион
transaksiya трансакция
tranzaksion транзакцион
tranzaksiya транзакция
triftoretan трифторэтан
trisulfid трисульфид
trixloretilen трихлорэтилен
trixlortriftoretan трихлортрифторэтан
trombektomiya тромбэктомия
tryufel трюфель трюфел
tsoyaeat тсояэат
tstb тстб
turistskoy туристской
tyul тюль тюл
tyutor тьютор
udostoveryayetsya удостоверяется
ugol уголь угол
ugor угорь угор
ukazat указать указат
ulnar ульнар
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
utochnyatsya уточняться
utverjdayetsya утверждается
utverjdayutsya утверждаются
uzrtsb узртсб
vaksina вакцина
vaksinatsiya вакцинация
varyete варьете
vernyer верньер
videofilm видеофильм
videokolposkop видеокольпоскоп
videokonferens видеоконференц
videokonferensaloqa видеоконференцалоқа
videokonferensiya видеоконференция
videozapis видеозапись видеозапис
viklyuchatel виключатель виключател
vinyetka виньетка
violonchel виолончель виолончел
visseral висцерал
vitrektomiya витрэктомия
vklyuchayutsya включаются
vklyuchitelno включительно
vladelsa владельца
vladelsev владельцев
vnosit вносить вносит
vnov вновь внов
voditel водитель водител
volfram вольфрам
volt+ вольт
volyer вольер
vorobyevit воробьевит
vozlojit возложить возложит
vozmojnost возможность возможност
vulvit вульвит
vyez въез
vzimayetsya взимается
xlopya хлопья
xlordiftoretan хлордифторэтан
xloretilfosfon хлорэтилфосфон
xloretok хлорэток
xlorpentaftoretan хлорпентафторэтан
xlorsulfon хлорсульфон
xmel хмель хмел
xoletsistektomiya холецистэктомия
xolodilnik холодильник
xorionepitelioma хорионэпителиома
yachmen ячмень ячмен
yavlyayetsya является
yavlyayutsya являются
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
  "lexuz-core-2026-12-06+medical-2026-12+review-2026-12",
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
    ["Sent-Kits va Nevis", "Сент-Китс ва Невис"],
    ["Shpitsbergen va Yan-Mayen", "Шпицберген ва Ян-Майен"],
    ["Shveysariya", "Швейцария"],
    ["Syerra-Leone", "Сьерра-Леоне"],
    ["Tayvan", "Тайвань"],
    ["Vyetnam", "Вьетнам"],
    ["Xerd va Makdonald", "Херд ва Макдональд"],
  ],
);
