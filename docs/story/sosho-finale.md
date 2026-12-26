# Part D: AV05 (Reppa Sosho Choji), AV06 (Kingo Island), AV07 (Seiki, finale), AV09 (opening)

**Speaker prefixes are wrong for the hero.** In `script/*.json` the hero's lines have no name plate, so the dump repeats the
last plate. In AV05 a line tagged with somebody else but using オレ/オレさま, ぜ, ねえ, じいさん, 相棒 is the hero's. The same
happens to him in AV06-07 (tagged 楊喘, 黄飛虎, 四不象, 姫昌...). Check for a real `name` entry just before the line.
**[name]** below is the code `[0a 0100050000]`, the hero's nickname (up to 60 px). The read files drop it, so 「ちゃん」,
「はん」, 「クン」 or 「っち」 at the start of a line follow it: `[0a 0100050000]-chan`. Never write out a fixed nickname.

### AV05_00
- .00 Genshi Tenson reveals a secret second disciple, Reppa Sosho Choji, to a shocked Hakutsuru Doji. Mission: spy on Kingo
  Island. He gets a paope and a partner, the fish Hotengyo, and is won over by being called "Master". Last lines: Genshi
  hints that only he can do this and that he will find out why (first plant of the secret).
- .01-.02 Choka's gate is shut. Posing as a comedy duo fails; the hero turns invisible (不影の術 / Stealth) and scares the guard
  into talking: Dakki's orders, Buseio (Hiko) is said to have betrayed Yin. Stealth drains his strength, so it has a time limit. .07 Again, into the palace.
- .09 Tails Bunchu. King Chu mourns Hiko; Bunchu grieves over Kashi, the only friend he trusted being Hiko. The Maka Yonsho
  take the hit on Tsuten Kyoshu's order. Bunchu secretly sends Kokukirin to "them" (the Four Saints, not yet named).
  Dakki sees through Stealth; Okijin poisons him with moth powder; Hotengyo breathes fire and they flee. Optional order.
- .08 After the escape Hotengyo proposes a nickname; from here he is [name]-han. .0b Kingo Island: Yokai Graveyard, training ground of the Unsho Sisters, who call themselves Venus, Queen and Madonna. They like him.
- .0c The checkpoint yokai dies asking "what ARE you?"; the hero does not get it, Hotengyo dodges (plant).
- .0e Kokukirin asks the Four Saints to kill Hiko before the Maka Yonsho can do it by foul means.
- .14 Bunchu spots him at once, beats him with the Kinben (win or lose), senses his "ki", and spares him: Level 5 prison. The hero thinks his
  acting did it; Hotengyo doubts that and goes silent when asked what he knows.

### AV05_01
- .01 Cellmate Igo, a Kongrong doshi on a rescue mission. Puzzled that an undisguised Kongrong doshi was never noticed (plant).
  Igo coaches him on charming the wardens, the three sisters: call them by their stage names, never the real ones.
- .02 Three choice scenes, one per sister; one right answer each: Venus "かたじけないのう、ビーナス" (Taikobo's way of talking),
  Queen "きれいだね、クイーン", Madonna the mouth-ulcer medicine. Any one success frees them; the sisters join.
- .02 end: he refuses to leave without the other prisoners: 4 people on 10 maze-linked prison islands. .0f rescues.
- .07 At the exit Kyuin and Chinki. Both are beaten; dying Kyuin asks why he is on Kongrong's side, "we look forward to the day
  you join us" (plant). Loss branch: Unsho pulls him to the training ground while Igo holds the line; then a rematch.

### AV05_02, _04, _05
- .01 Report to Genshi Tenson. The hero asks "What am I?"; Genshi dodges with jokes; the hero quits the Hoshin Project. Alone,
  Hotengyo tells Genshi he should have explained and swears to support him. Caption 翌日.
- .01 Sisters: Hakutsuru, sent out in the hero's place, is being followed. Choice: refuse (she pleads again) or "make the old man
  pay a travel fee" = he goes. Hakutsuru is near Suiren Village. .03 Unsho has rushed ahead; .05 and AV05_04: the tunnel maze (a still-warm crane feather).
- .06 Hakutsuru is safe. Koyuken of the Four Saints says it aloud: **the hero is half yokai, half human** (yokai sennin father,
  human mother), Kongrong hid it out of fear, and Hotengyo is his watcher. He refuses the offer and fights. Win or lose,
  Koyuken: "you have no place to go back to, monster". He breaks down.
- .06 Unsho comforts him although **Chokomei has just been sealed**. Bukichi brings Taikobo's word: "I'll wait at Shisui Pass".

### AV06_00
- .01 Tsuten Kyoshu frets; a shadow (Otenkun) boasts he will crush Taikobo, then adds in a thought that he may crush others too
  (Tsuten). At Shisui Pass all five heroes meet. Plan: join Sho Ki of Seiki against Yin.
- .01 Kingo Island appears in the sky. Otenkun seals the pass under a barrier dome and shows a hostage: Ryukitsu Koshu, who can
  live only in purified air. Taikobo orders everyone to get ready first. .07 the choice to start.

### AV06_01 (Team A: Taikobo, Hiko, Nataku)
- .02 Split into A and B (Yozen, hero). B is one short; Tenka turns up. The later chunks here are team A only.
- .07 A pig yokai tries to warn them (it is Dotoku Shinkun, transformed); Taikobo half understands.
- .09 Unsho runs training and claims to be Taikobo's fiancee. .0a Crow soldiers.
- .11 Sontenkun, a stuffed capybara, in his space 化血陣: find the real one, 3 tries. Each failure turns someone into a pig
  (Nataku, Hiko, Taikobo). All failing: as pigs they can understand each other, he sulks and throws them out.
- .13 Otenkun sets Yotenkun and Kinko Seibo on them; Kinko Seibo dies asking Otenkun to finish it. Loss: Igo buys time.
- .15 The teams meet; Otenkun is already dead. Taikobo lets Yozen know that he knows about his father.
- .16 Tsuten Kyoshu surrenders: too many dead, no more lies to his son. **Yozen openly calls him Father**, declines to go with him
  and says before all that he is a yokai and a Kongrong doshi for life. Kingo withdraws. .1b back at Shisui, on to Seiki.

### AV06_02 (Team B: Yozen, hero, Tenka)
- .02 Sengyoku, an ex-Kingo spy, explains: this is the decoy Eternal Dungeon; the emergency exit unlocks from the core.
- .17 The unlock code. Chotenkun, Totenkun, Entenkun: Chotenkun hints politely that Yozen is a yokai and nods at "the redhead"
  (the hero). Yozen hides it from the other two; the hero is rattled, Tenka misses it.
- .1a Otenkun's story: 200 years ago, when Dakki betrayed Kingo, Tsuten and Genshi swapped **Yozen for Genshi's first disciple Oeki**;
  Oeki was locked up and broke: he is Otenkun. He forces the hero's yokai blood awake. Yozen explains the half blood.
- .1a Choice: "you're not alone" / "I don't want to be a yokai again". In the end **Yozen shows his half-yokai form** and talks him
  back. The hero returns joking: not a "half", a "double". .1c Otenkun dies; thanks both ways; the taiyaki joke.

### AV07_00
- .00 Dakki has taken Hoyu Castle and Sho Ki. .01 News by Shinyo. **Bunchu** steps in: he set Kongrong and Kingo on each other.
- .09 The Bunchu battle: Hiko shields the others (loss branch). Beaten, he breaks off at "what I really wanted to
  protect was..." (his ghost finishes it in .5f: the Yin that had Hiko in it) and dies; Kokukirin follows. Hiko will weep later.
- .02 Shinkohyo, "witness of history", tries to put them to sleep rather than let Dakki kill them. Beaten, he goes gracefully.
- .04 Hoyu: the Twelve Sennin free the city. Taikobo lets each one choose; "toilet" is his cover for going after Fugen.
- .05 Fugen meant to face Dakki alone; they go together ("Golden Trio" with Supushan). Hostages: Sho Ki, **Hakuyuko (alive in this
  game)**, Katsu Nankyu. Dakki wants the Hoshindai's souls to wake **Joka**, a power from space buried under Hoyu. Taikobo pretends
  to defect; she demands Fugen's death; Fugen "kills" Taikobo and joins her: a trick (fake soul). Then he sets off his paope.
- .08 Fugen's goodbye to Taikobo; he blows himself up and dies. Dakki calls his life cheap; Taikobo is furious; the rest arrive.
- .06-.07 Three sisters; Okijin and Kokibi die; Dakki takes in Joka's power (half-yokai form). Taikobo ends it alone.
- .0a-.14, .28-.2c Town helpers, quizzes and training lines. .5d Nataku's battle and memory lines (Bagen, mother, father).
- Epilogues, a month after: .5e Hotengyo and Supushan argue over being No. 1 spirit beast; .5f Bunchu's ghost and Hiko;
  .60 Nataku and Taiitsu; .61 Yozen and Otenkun's voice; .62 Shinkohyo (joke: "weren't we sealed?"), then **Fugen's ghost and
  Taikobo**; .63 Zhou is founded, everybody claims the credit, Genshi sneezes.

### AV09_00
- .01 Opening narration: 11th century BC, Yin, King Chu, Dakki, Temptation, Genshi's plan. Then Taikobo and Supushan at Choka.
- .02-.06 A test menu and debug strings (.04 a glued list of paope and items). .07 the title menu: 封神開始 / 封神再開.

### People
- **Reppa Sosho Choji** ([name]): male, teens (ガキ, 小僧, うら若き少年), red hair (赤毛, AV06_02.17). オレ/オレさま. Calls Genshi じいさん,
  Taikobo 兄弟子, Igo おっさん, Hotengyo サカナ early, then 相棒. To him: Hotengyo 御主人さま, then [name]はん/あんさん; the sisters ちゃん;
  Bunchu 小僧; Sengyoku クン; Tenka [name]っち; Taikobo and Yozen the bare name; Otenkun 烈破, ガキ.
- **Hotengyo**: male (わて, 御主人さま), adult, fish. Everyone is はん. Knows the hero's secret from the start.
- **Genshi Tenson**: old man (わし, じゃ). **Hakutsuru Doji**: young, polite to Genshi, plain and friendly to the hero (キミ).
- **Unsho/Venus, Keisho/Queen, Hekisho/Madonna**: women (長女...), of uncertain age (Queen hates おばさん). Venus loves Taikobo
  (太公望さま, ダーリン). Madonna only eats and moans. Brother: お兄さま (Chokomei).
- **Igo**: adult man, オヤジ jokes, オレ/俺; hero is おまえ, おまえさん. **Koyuken** (俺), **Kyuin** (ネ/でショ), **Chinki** (くくく): men, enemies.
- **Bunchu**: man, older than Hiko (私の方が年長), 私, キサマ/おまえ, calls Hiko 飛虎 when soft, 武成王 when hard.
- **Dakki**: わらわ, everybody is ちゃん. **Okijin**: her sister (妲己姉様), 私. **Kokibi**: 喜媚は.
- **Taikobo**: わし, のう; 武成王 for Hiko, おぬし. **Yozen**: 僕, polite, 師叔; キミ to the hero. **Hiko**: 俺/俺様, オメー, 太公望どの.
  **Nataku**: オレ, キサマ. **Tenka**: 俺っち, オヤジ to Hiko, スース to Taikobo, お師匠さま to Dotoku. **Supushan**: ボク, 御主人.
- **Otenkun**: オレ/オレら, キサマ/テメェ. **Chotenkun**: courteous man, Yozen is あなた, hero 小僧. **Sontenkun**: ボクちゃん, childish.
- **Tsuten Kyoshu**: old man, わし, 息子よ. **Ryukitsu Koshu**: woman, じゃ. **Sengyoku**: あたし, young woman; ダーリン = Dokoson (.14).
- **Fugen**: 僕, 望ちゃん. **Shinkohyo**: 私, です/ます to everybody. **Kokutenko**: plain, childlike, 申公豹 without honorific.
- **Sho Ki**: old lord, 太公望殿. **Tensho**: young boy, ボク, お父さん. **Bukichi**: ぼく, 師匠 for Taikobo, です/ます.
- **Kokuko Su**: 俺, calls Taikobo あんさん (rough respect, not Hotengyo's Kansai). **Raishinshi**: オレさま, Nataku's rival.

### Voices
| name | JP markers seen | English device to use | JP line -> English |
|---|---|---|---|
| Reppa Sosho Choji | オレさま, ぜ, ねえ/ねぇ, っつーの, チッ/へへっ | cocky teen: dropped g's, "ain't", "old man", brags then blames; no swearing | へへっ、ちょろいちょろい -> "Heh, piece of cake." |
| Hotengyo | わて, でっせ, まんねん, あきまへん, はん, ほな, ごっつ | chatty street salesman: "ain't", "y'know", "I tell ya", quick asides; keep "-han"; あんさん = "boss" | 大事なのは中身でっせ -> "It's what's inside that counts, y'know!" |
| Genshi Tenson | わし, じゃ, のう, おぬし, かな... dodges | grand old man, full sentences, sly; "my boy", "hmm?" | きっかけを与えてやることぐらい -> "All I can do is give him a push." |
| Unsho | ですわ, ことよ, ちゃん, よくってよ, 鶚 | theatrical lady: "darling", "I do declare", squeals; "-chan" stays | ナイスクリアですわ -> "A splendid clear, [name]-chan!" |
| Hekisho | あああー, バフー, モグモグ | sounds only: "Munch munch...", "Baffoo!" | あ～おいぢぃ -> "Mmm... shoo tashty..." |
| Igo | ぜ, ってヤツだ, puns (同行, みてくれ) | laid-back uncle who stops for his own puns, "pal" | 以後よろしく -> see Jokes |
| Bunchu | 私, キサマ, だ, no contractions | cold, short, formal, no contractions; softens only with "Hiko" | 図に乗るな、小僧 -> "Do not presume, boy!" |
| Kyuin | でショ, ネ, キミたち | tag on "yes?" / "no?", oily and sing-song | 覚悟するといいネ -> "Better prepare yourselves, yes?" |
| Chinki | くくくくく, 哀しむよ | soft creepy chuckle, long pauses | 関係ないか -> "Kukuku... I suppose it hardly matters." |
| Dakki | ～ん, わん, のん, 鶚, わらわ | purr: stretched last word + `♥`, plain "I" for わらわ; when her sisters die she drops the purr and screams | よくってよ、よくってよ鶚 -> "Oh, very good, very gooood ♥" |
| Kokibi | りっ★, 喜媚は | third person, star after the verb | やられりっ★ -> "Kokibi is... beaten-ri ★" (match the other routes) |
| Taikobo | わし, のう, だっつーの, ぬ | old-man phrasing on a lazy youth, then bare and serious | 心中は禁止だっつーの -> "I said no dying together!" |
| Supushan | っス | eager junior: "Master!", "yessir", clipped | やったっスよ、御主人 -> "We did it, Master!" |
| Yozen | 僕, です/ます, 師叔 | cool, exact, complete sentences, dry | 話は後です -> "We can talk later." |
| Hiko | 俺ぁ, ぜ, オメー, ちまう | big warm bruiser: "Aw, hell" level at most, "buddy" | 俺ぁ、さみしいぜ -> "It makes me sad, Bunchu." |
| Nataku | short, no particles, 殺す, 強いニオイ | 2-6 word sentences, no contractions, no small talk | つまらん……弱すぎる -> "Boring. Too weak." |
| Tenka | さ, っさ, 俺っち, っち | breezy: trailing "y'know", "yeah?" | 俺っちがいるさあ -> "You've got me, don't ya!" |
| Otenkun | クソ, だせっ, よぉ, ククク, 壊れる | sneering punk: "lame", "crap", drawn "Yozeeen"; key word "broken" kept the same each time | だせっ -> "Lame." |
| Sontenkun | ボクちゃん, よーん, わはー, だよーん | spoiled kid host: "yay!", stretched vowels | ハズレ、ハズレー -> "Wrong, wro-o-ong!" |
| Shinkohyo | です/ます, フフフ, おや | silky, amused, never raises his voice | 奇遇ですね -> "My, what a coincidence." |
| Fugen | 望ちゃん, だよ, よね | gentle, plain, warm; no jokes in his death lines | さよなら、望ちゃん -> "Goodbye, Bo-chan!" |
| Doko Tenson | でちゅ, ひみちゅ | baby lisp: s -> sh/th | 大正解でちゅ -> "Dat'sh right!" |
| Dotoku Shinkun | 修行だっ, ナイスバッティング | sports coach: "Nice batting!", "Train, train, train!" | ３、４も、５、６も修行だっ -> "Three and four: training! Five and six: training!" |

### Jokes and puns
- AV05_00.01 - the invisible hero plays a ghost: ……殺す！！……ってか？？ - he drops the act mid-line - "...I'll KILL you! ...Just kidding."
- AV05_00.00 - ビジュアル系に生まれたかってん - a fish wanting to be a glam-rock pretty boy - "I'd have liked to be born a rock star, too!"
- AV05_00.09 - う～～マンボウッ！！ - "Uh! Mambo!" + manbo (sunfish) - "Uuuuh... MAMBO-FISH!" The art: "Spirit Beast Ninja Art: Tornado Fire Breath!"
- AV05_00.0b - ちがいのわかる男 - instant-coffee ad line; comes back in AV07_00.2c - "a man of discerning taste", same words each time.
- AV05_01.01 - 起きないと沖に流されちまうぜ - oki "wake"/"open sea" - "Rise and brine, or the tide'll take you!"
- AV05_01.01 - 道行天尊...『同行』してる - Doko / doko "travel with" - "Igo-han of Doko's, eh? Well, where he go, I go!"; Igo: "N-not bad..."
- AV05_01.01, AV06_01.13 - 韋護...以後よろしく / 以後...ないように - his name = "from now on" - "Igo's the name. Here I go!" Reuse "I go".
- AV05_01.02 - 太公望さまにクリソツ - backwards slang for そっくり, she corrects herself - "the spitting im-- the very image of him!"
- AV05_01.02 - 一粒で地球一周できるキャラメル - Glico caramel ad (300 m a piece) - "a caramel that'll run you around the world?" / キャベポン - parody of the stomach medicine Kyabejin - "Cabbage-Pon".
- AV05_02.01 - 聞仲とブンチュウ（文通） - Bunchu / buntsu "be pen pals" - "Then why not drop Bunchu a line? A Bunch o' letters... heh heh."
- AV06_00.01 - 十天君だかノーテンキ君だか - Juttenkun / no-tenki "airhead" - "Juttenkun, Nuttenkun, whatever!"
- AV06_01.07, .11 - **pig speech keeps the vowels and turns the consonants into b**: ビボブヘボ = 気をつけろ, ボベバ、ベビババイ = 俺は、敵じゃない,
  ビババ、ボベボ、ボボビボボベ = 貴様、俺を、元に戻せ, ブバビバッビバッバベ = 豚になっちまったぜ. Do the same in English ("Be bareful!", "Burn be back!");
  add the bracketed meaning only where the Japanese has one.
- AV06_01.11 - カピカピカピ……ファイヤー - capybara + "Fire!" - "Capi-capi-capi... FIRE!" / バカし合い = trickery with バカ - "a battle of witlessness".
- AV06_01.13 - 『みてくれ』はボロでも...『見てくれ』 - mitekure "looks"/"look at this", said to the player - "I may not be much to look at... so LOOK at this, players!"
- AV06_02.17 - １１４０９１ = イイヨウカイ - digits read as "good yokai" (i-i-yo-u-ka-i) - keep the digits (door code): "114091... reads 'ii yokai,' a good yokai. Cute."
- AV06_02.1a - ハーフじゃない...ダブル - half vs double, a proud claim - "I'm no half! I'm a double!" So use "half" in AV05_02.06.
- AV06_02.1c - たいやき...共食い - a fish that loves fish-shaped cakes - "That's cannibalism!" Keep "taiyaki".
- AV07_00.5e - カバ生まれ, バカバ (馬鹿 + カバ), アホサカナ - "hippo" insults for Supushan - "dumbo hippo" / "fool fish"; the hero insults both.
- AV07_00.62 - Kokutenko: we were sealed, why are we here? - fourth wall - "the fans will like it... call it a 'mystery of history'."

### Terms
- ビーナス / クイーン, クィーン / マドンナ -> Venus / Queen / Madonna (so on Wikipedia, too). Both spellings of Queen are one name. Not in the glossary.
- 不影の術（ステルス） -> Stealth (Art of Stealth on first use). 妖怪墓場 -> Yokai Graveyard. 魂魄 -> soul.
- 太上老君 -> Taijo Rokun (spelling in the Viz list). 蘇妲己 -> Dakki So (Western order). 王奕 -> Oeki (Otenkun's old name). 崇黒虎 as in glossary.
- 大極符印 -> Taikyoku Fuin (Fugen's paope; the game writes 大, the usual form is 太). 元始砲 -> Genshi Cannon. 化血陣 -> Kaketsujin.
- 半妖態 -> half-yokai form (glossary has only the battle names). ハーフ / ダブル -> half / double.
- 十二仙, 崑崙十二仙 -> the Twelve Sennin / Twelve Sennin of Kongrong. 浄界 -> purified air (Ryukitsu Koshu can only live in it). 封印牢 -> sealed prison.
- 永久ダンジョン -> Eternal Dungeon. 金鰲島中枢部 -> Kingo Island core. 緊急脱出口, 非常口 -> emergency exit. 収容所 -> prison camp; レベル５ -> Level 5.
- 歴史の道標 -> Guidepost of History; 歴史の立会人 -> witness of history. スーパー宝貝 -> super paope.
- 開国武成王 -> Kaikoku Buseio (Hiko's title in Zhou; the glossary has 鎮国武成王 for it, both exist). 西伯候 -> Lord of the West (Sho Ki).
- 清源妙道真君 -> Seigen Myodo Shinkun (Yozen's full title). 霧露乾坤網 -> Muro Kenkonmo (in AV09_00.04, missing from the glossary).
- 『ひみつ』 / ひみちゅ -> 'Secret' / 'Shecret': the password quiz at save points; one English word for all speakers (also 合言葉 -> password).
- 封神開始 / 封神再開 -> Begin Hoshin / Resume Hoshin (title menu). 気 -> ki. コンロン in the AV09 narration = Kongrong.
- スース (Tenka) = 師叔 -> Susu; add the katakana to the glossary row.
- 銘菓・金鰲糖 -> Kingo Candy (pun on 金平糖, konpeito). 趙公明パフェ -> Chokomei Parfait. Glossary rows that are wrong: none seen.
