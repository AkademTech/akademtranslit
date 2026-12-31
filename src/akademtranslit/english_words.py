"""English words that conversion harms in an Uzbek text (0.18.0): data.

Each has ``sh`` or ``ch``, which the 2026 alphabet writes ``ş`` and ``ç``:
``search`` would be ``searç``. A word with ``w``, or with ``c`` not in ``ch``,
needs no list, since no Uzbek word has one. None of these is an Uzbek word,
alone or before a suffix: ``chat``, ``match``, ``finish``, ``marshal`` and
others that Uzbek has are left out.

The list was made for this library and is no copy of another. What is read as
one of its words is said by :mod:`akademtranslit.english`.
"""

#: Words in any case, without the regular endings of English: ``search`` is
#: ``searches``, ``searched``, ``searching`` and ``searchable`` too.
WORDS = (
    "abolish achieve admonish afresh airbrush airship alchemy ambush anarchist anarchy anchor anchorage anguish approach "
    "archaeologist archaeology archangel archbishop arched archery archive archivist armchair artichoke ashamed ashes "
    "ashore ashtray astonish asynchronous attach authorship avalanche bachelor banish bashful batch battleship beach "
    "bedsheet beech benches birch bishop bleach blemish bloodshed blush bookish bookshelf bookshop botched brainchild "
    "branch breach british broach brochure bronchial bronchitis brooch brunch brush bullshit bunch burnish butcher chain "
    "chair chairman chairperson chalk challenge chamber chameleon champagne champion championship chandelier change "
    "changelog changeover channel chaos chapel chaplain chapter charge charity charlatan charts chase chassis chauffeur "
    "chauvinism cheap cheapen cheat cheddar cheek cheeky cheer cheerleader cheese cheeseburger cheetah chef chemist "
    "chemistry chemotherapy cheque cherish cherry cherub chess chessboard chest chestnut chief chieftain child childbirth "
    "childhood childish childlike children chilly chimney chimpanzee chipset chisel chlorine choir choke cholera "
    "cholesterol choose chore choreograph choreography chorus chose chosen christ christian christianity christmas chrome "
    "chromium chromosome chronology chubby chunk church churchyard churn dashboard dealership demolish detach devilish "
    "diminish discharge dish dishonest dishonor dishonour dispatch distinguish ditch drench duchess dutch each earache "
    "earthshaking echo eggshell embellish enchant english englishman enrich entrepreneurship epoch establish etching "
    "exchange extinguish eyelash fashion fetch finished finishes fishermen fishery fishes flagship flash flashlight "
    "flashy flinch flourish flush foolish foreshore franchise franchisee freshman freshmen freshness friendship furnish "
    "garnish geochemistry gibberish girlish glitch gnash goldfish grandchild grandchildren grasshopper greenish grouch "
    "guardianship gunshot hairbrush handkerchief handshake hardship harsh hashed hashes hashing hashtag haunch headache "
    "heartache hellish henchman hierarchy hitchhike homeschool horseshoe hypochondria impeach impoverish inch "
    "indistinguishable inshore interchange internship itch itchy jellyfish kinship kitchen kitsch languish lashes launch "
    "launchpad leach leadership leash leech lichen lordship lunch lunchbox lunchtime lurch machine machinery machinist "
    "malnourished march masochist matched matches matchmaker matriarch mechanism mechanize membership merchandise "
    "merchant mischief mischievous mishandle mishap mismatch monarch monarchy monochrome moreish moustache much mulch "
    "munch mushroom mustache nanotechnology niche nightshade nightshift nourish nutshell offshoot offshore oligarch "
    "onshore orchard orchestra orchestral orchestrate orchestration orchid ostrich outreach outshine overachieve "
    "overcharge overreach overshoot paintbrush parachute parchment parish parishioner partnership patched patches "
    "patriarch peach penchant perish phishing photoshoot pinch pinkish pistachio pitched pitcher pitchfork ploughshare "
    "plush poach polish pooch porch pouch preach premiership preschool professorship psyche psychiatrist psychiatry "
    "psychoanalysis psychologist psychology psychopath psychosis psychotherapy publish punch punish purchase pushbutton "
    "pushed pushes pushup quench quiche radish ranch rapprochement rash reach readership recharge reddish refresh "
    "refurbish rehash relationship relinquish relish replenish reproach republish reschedule research reshape reshuffle "
    "retouch rich richest roach rubbish rush satchel schedule scheme schizophrenia scholar scholarship school schoolboy "
    "schoolchild schoolchildren schoolgirl schoolteacher schooner search searchlight seashell seashore selfish shabby "
    "shade shady shaft shake shaken shaky shall shame shampoo shape share shareholder sharepoint shark sharp sharpen "
    "shatter shave shear sheath shed sheep sheer sheet sheikh shell shellfish shelves shepherd sherbet sheriff sherry "
    "shield shifted shine shiny shipbuilding shipment shipped shipping shipyard shiver shoddy shoe shoemaker shone shook "
    "shoot shopkeeper shoplifting shopper shopping shore shoreline short shortage shorten shortest shorthand shortlist "
    "shot shotgun should shout shove shovel shred shredder shriek shrill shrimp shrine shrink shrivel shrub shrug shudder "
    "shuffle shut shutter shuttle shy shyness sketches skirmish slash sluggish slush smash snapshot snatch snobbish "
    "spanish speech spinach splash sponsorship spreadsheet squash squish starch starfish stash stitch stomach stretch "
    "stylish such sunshine surcharge synchronisation synchronise synchronization synchronize synchronous tarnish teach "
    "technique technologies technology thatch thrash thresh threshold thrush timeshare toothache toothbrush torch "
    "torchlight touch touchpad touchy trachea trash treacherous treachery trench troubleshoot turkish unabashed "
    "unattached unchallenged unchanged unfinished unleash unmatched unpublished unscheduled unselfish untouched upshot "
    "usher vanish vanquish varnish vouch yacht zilch"
)

#: Names, in lowercase here: read only with a capital letter, or all in capitals.
NAMES = (
    "archie ashley ashton bach berkshire blanche bosch buchanan chanel charles charlie charlotte charlton chelsea "
    "cheltenham chery cheryl cheshire chester chevrolet chevron chevy china chopard chris christian christie christina "
    "christine christopher chromebook chrysler churchill deutsche dorchester fischer fletcher foucher french hampshire "
    "hershey hitachi hutchinson hutchison irish joshua kirsch lynch marshall michael michaela michelangelo michelin "
    "michelle michigan mitchell mitsubishi munich nietzsche photoshop pinochet porsche rachel richard richards richardson "
    "richie richmond richter rochelle rochester rothschild schengen schiller schmidt schneider schopenhauer schrodinger "
    "schubert schultz schumacher schumann shakespeare shanghai shannon sharon shaun shazam sheffield sheila shelby "
    "sheldon shell shelley sheraton sherman shetland shopify shropshire snapchat toshiba vichy yorkshire zurich"
)

#: Abbreviations: read only in capitals.
ABBREVIATIONS = "SHA CHF FSH MCH SHBG OHCHR"
