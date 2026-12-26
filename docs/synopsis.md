# Synopsis

China, 11th century B.C. The fox yokai Dakki has bewitched King Chu of Yin and rules through him. The sennin of Kongrong
start the Hoshin Project: 365 yokai and sennin are to be sealed in the Divine World. Genshi Tenson gives the job to
Taikobo, a lazy doshi whose clan Dakki had killed 60 years ago. The game tells it as five routes, each with its own hero, and two
closing chapters in which the heroes join up. Details, people and voices: `docs/story/*.md`; the glossary rules on names.

**Late reveals (never earlier than their scene):** peddler C is Chinto; "Daikobo" is a fake; the singing contest's and
quiz's hosts are Chokomei's side; Hotengyo has a secret of his own; Reppa Sosho Choji's real
nature and why Genshi chose him; Fugen's end; Otenkun's plan; who guides history (History's Guidepost, hinted only).

Chapters below are the story-pass units. Inside a file the chunk numbers are places, not story order. The `order:` lines
give the scenes in the order of `docs/story/*.md`; a place visited more than once stands at its first visit, and the
branch marks of `tools/flow.py` tell its visits apart. Scenes missing from a line are placed by no route note.

## 1.1 Taikobo - Choka and Kyo Village
scripts: AV/AV01_00.json
order: AV01_00 00 01 07 02 03 04 06 12 05 0f 11 13 09 0a 0b 0c 0d 0e 08
Taikobo gets the Hoshin List, Dashinben and Supushan, sneaks into the Forbidden Palace as a hippo showman, loses to Dakki while shielding
the boy Shunryo, is saved by Hiko Ko, and unmasks Chinto among three peddlers in Kyo Village.

## 1.2 Taikobo - Chinto Pass
scripts: AV/AV01_01.json
order: AV01_01 01 02 05 03 04 06 08 09 5a 5b
Looking for Nataku; Supushan falls under Temptation and turns lazy; the medicine to cure him; Raishinshi, the winged bandit;
Nataku fights Taikobo and joins in the end.

## 1.3 Taikobo - Bukichi and the road west
scripts: AV/AV01_02.json
order: AV01_02 01 02 03 04 07 05 09 0b 08 0a 0d 0e 0f 10
Bukichi the natural becomes Taikobo's self-appointed disciple.

## 1.4 Taikobo - Chokomei's quiz
scripts: AV/AV01_03.json EXE.json MAIN/S08.json
order: AV01_03 01 02 03 04 07 08 0b 09
Chokomei, his three sisters, the manga hero Satoru and the quiz; Supushan's "growing up". EXE.json also holds the program's
menus, battle and item texts; judge only its quiz and battle quotes as story.

## 2.1 Yozen - Kongrong and Rakan Village
scripts: AV/AV02_00.json
order: AV02_00 00 63 01 08 03 06 07 04 05 09 0a 0c 0d 0b
The genius doshi Yozen tests Taikobo and then goes his own way, master of transformation.

## 2.2 Yozen - Suiren Village
scripts: AV/AV02_01.json AV/AV02_05.json AV/AV02_06.json
order: AV02_01 01 02 03 07 04 AV02_06 05 04 AV02_01 05
Dokoson, who should have been digging a tunnel for ten years, and the spy Sengyoku, who falls for him.

## 2.3 Yozen - the body double contest
scripts: AV/AV02_02.json
order: AV02_02 01 02 03 04 05 06 07 08 09 0a 0b 0e
At Rindo Pass Yozen enters Dakki's Body Double Contest as "Uniyon".

## 2.4 Yozen - Senun Pass and Senun Wilds
scripts: AV/AV02_03.json AV/AV02_04.json
order: AV02_03 01 03 04 07 06 0a 05 AV02_04 0f 04 0e 0c
Igo, riddles and puns; the Shisei of Kingo Island; Bunchu's shadow.

## 3.1 Nataku - home and Lightning Peak
scripts: AV/AV03_00.json
order: AV03_00 00 63 03 05 07 09 01 0a 0c
The paope human Nataku, his mother Inshi, his hated father Sei Li; the fake "Daikobo"; Raishinshi.

## 3.2 Nataku - Rindo and Senun Pass
scripts: AV/AV03_01.json AV/AV03_02.json AV/AV03_03.json
order: AV03_01 01 02 08 09 0a AV03_02 01 02 AV03_03 01 04 05 0a 0b
Ryogaku's germ robots, Bagen, the Kakoten, the Shisei, Dakki's game.

## 4.1 Hiko Ko - leaving Yin
scripts: AV/AV04_00.json AV/AV04_01.json
order: AV04_00 00 14 15 16 17 18 02 03 04 05 06 07 01 08 09 0a 0b AV04_01 01 02 03 04 05 06 07 08 09
Dakki drives Hiko's wife Kashi to her death; the Ko family leaves Yin; drunken peaches, Yoka, the son Tenka.

## 4.2 Hiko Ko - the passes
scripts: AV/AV04_02.json AV/AV04_03.json AV/AV04_04.json AV/AV04_05.json AV/AV04_06.json
order: AV04_02 02 0b 04 05 03 0c AV04_03 01 0c 03 04 05 06 07 08 02 0f 0d 0e
Maka Yonsho take a hostage; the ramen duel, Iron Chef style; the waterfall cave.

## 5 Reppa Sosho Choji - the second disciple
scripts: AV/AV05_00.json AV/AV05_01.json AV/AV05_02.json AV/AV05_04.json AV/AV05_05.json
order: AV05_00 00 01 02 07 09 08 0b 0c 0e 14 AV05_01 01 02 0f 07 AV05_02 01 03 05 06
Genshi's secret second disciple, a cocky boy the player names, and his partner, the fish Hotengyo, spy on Kingo Island.

## 6.1 Kingo Island - Taikobo's team
scripts: AV/AV06_00.json AV/AV06_01.json
order: AV06_00 01 07 AV06_01 02 07 09 0a 11 13 15 16 1b
The attack on Kingo Island and the Juttenkun.

## 6.2 Kingo Island - Yozen's team
scripts: AV/AV06_02.json
order: AV06_02 02 17 1a 1c
The Juttenkun, Otenkun, Fugen's sacrifice.

## 7 Seiki - finale
scripts: AV/AV07_00.json AV/AV09_00.json
order: AV07_00 00 01 09 02 04 05 08 06 07 5e 5f 60 61 62 63
Dakki holds Seiki; the last battles; the endings (false endings included). AV09_00 is the opening and leftover test text.

## 8 Menus, maps and tests
scripts: MAIN/AMAP.json MAIN/S01.json MAIN/S07.json MAIN/S09.json MAIN/S1*.json MAIN/SED.json OVL/*.json
Not a story: save, map, CG browser, staff roll and test texts. Judge consistency of wording and of the names only.

## 9 Movies
movies: docs/re/movies.tsv
Voices, songs and burned-in text of the 47 movies, from the cue sheet.
