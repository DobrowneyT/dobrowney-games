# Klondike Bound: game design (v0)

An educational trail game for a kid. It's 1897. Gold has been found in the Klondike,
and your party leaves **Winnipeg** to reach **Dawson City** before the money, food or
luck runs out. You choose your own way north, keep a **diary**, collect the
**stories** of the people you meet, and try to strike it rich (or die trying).

Built with Python + Pygame, runs offline on the kid's laptop (launched by `kidgames`).

## The three ways north

Everyone starts in Winnipeg and takes the **Canadian Pacific Railway** west. Where you
get off decides your route.

| Route | Way | Real history | In the game |
| --- | --- | --- | --- |
| **Skagway: White Pass** | Train to Vancouver, steamer to Skagway, pack trail over the White Pass to Lake Bennett | The busiest way. The pass became "Dead Horse Trail": thousands of pack horses died. Skagway was run by the con man Soapy Smith | Fastest overall. Costly. Crosses through Alaska (US) |
| **Skagway: Chilkoot Pass** | Steamer to Dyea, climb the "Golden Stairs" to Lake Bennett, carrying your goods up in dozens of trips | The famous photos of a line of people climbing the snow. Tlingit packers carried loads for pay | Hard and slow, but cheap. Avalanche risk in spring |
| **All-Canadian: Ashcroft Trail** | Get off the train at Ashcroft, BC; overland north via Quesnel and Hazelton to Telegraph Creek, then Teslin Lake | Advertised as the all-Canadian route; about 1,600 km of trail, mud and swamp | Long, stays in Canada. Hard on horses and food |
| **All-Canadian: Stikine River** | Steamer from Vancouver to the Stikine River mouth, riverboat up to Telegraph Creek, then overland to Teslin Lake | The river mouth (Wrangell) is in Alaska, so it crosses the border once | Medium. Joins the Ashcroft Trail at Telegraph Creek |
| **Edmonton: overland or Mackenzie River** | Train via Calgary to Edmonton, then north by trail (Peace River, Liard) or by river (Athabasca, Mackenzie, over the mountains to the Yukon) | Edmonton merchants sold it as the easy all-Canadian route. It often took over a year; many gave up or died, and few of those who set out reached Dawson | The hardest, most dangerous, very long. A true adventure for an expert player |

Real rules the game uses:

- **The start: 20 July 1897.** Gold was found on Bonanza Creek in August 1896, but the
  world only heard a year later, when the steamships *Excelsior* (San Francisco, 14-15
  July 1897) and *Portland* (Seattle, 17 July, "a ton of gold") brought the first rich
  miners home. The game starts in Winnipeg the week the news is in the papers. The
  fastest parties (White Pass, fall 1897) reach Dawson over the ice in early December;
  the all-Canadian routes in the fall of 1898; the Mackenzie in 1899.

- **The ton of goods.** The North-West Mounted Police at the passes turned back anyone without about a year's supplies (roughly 1,150 lb of food plus gear). On the Skagway routes you can't pass the summit without it.
- **The seasons.** Lakes and rivers freeze from October to late May. Arrive at a lake in the fall and you build a cabin and wait for spring.
- **The rapids.** Miles Canyon and the White Horse Rapids wrecked boats; from 1898 the Mounties made boats take a pilot. Pay one, walk around (portage), or risk it.

## Flowchart

```mermaid
flowchart TD
    W["Winnipeg, 20 July 1897<br/>Outfitter: buy food, gear, tools, animals<br/>Diary begins"] --> T["CPR train west<br/>stops: Brandon, Regina, Medicine Hat"]
    T --> C{"Where do you get off?"}

    C -->|Calgary| E["Edmonton"]
    C -->|Ashcroft| A["Ashcroft Trail<br/>Quesnel → Hazelton"]
    C -->|Vancouver| V["Vancouver<br/>shops, harbour"]

    E --> EC{"Trail or river?"}
    EC -->|Overland| EO["Peace River → Liard<br/>forests, swamps"]
    EC -->|River| ER["Athabasca → Mackenzie River<br/>→ cross the mountains"]
    EO --> WIN["Winter camp<br/>cold, scurvy, short food"]
    ER --> WIN
    WIN --> Y["Yukon River"]

    V --> VC{"Which boat?"}
    VC -->|Steamer to Skagway| S["Skagway<br/>Soapy Smith's town"]
    VC -->|Steamer to Dyea| D["Dyea"]
    VC -->|Stikine riverboat| SK["Up the Stikine River"]

    S --> WP["White Pass<br/>Dead Horse Trail"]
    D --> CP["Chilkoot Pass<br/>Golden Stairs"]
    WP --> NWMP{"NWMP at the summit:<br/>a ton of goods?"}
    CP --> NWMP
    NWMP -->|No| BACK["Turned back:<br/>buy more or go home"]
    BACK --> S
    NWMP -->|Yes| B["Lake Bennett<br/>build a boat, wait for ice-out"]

    A --> TC["Telegraph Creek"]
    SK --> TC
    TC --> TL["Teslin Lake<br/>build a boat"]

    B --> MC{"Miles Canyon &<br/>White Horse Rapids"}
    MC -->|Pilot / portage / risk it| Y
    TL --> Y

    Y --> DC["Dawson City"]
    DC --> END{"How do you get rich?"}
    END --> G1["Stake or buy a claim<br/>and mine for gold"]
    END --> G2["Work for wages: 12 weeks<br/>shovel, firewood, freight, cabins<br/>(Dawson's bills come out of the pay)"]
    END --> G3["Open a business: 12 weeks<br/>bakery, laundry, store, roadhouse, newspaper<br/>(set prices, buy stock, the busy hour)"]
    G1 --> SCORE["The end: score =<br/>gold + money + party health<br/>+ stories collected"]
    G2 --> SCORE
    G3 --> SCORE

    LOST(["Party lost on the trail<br/>(starvation, cold, rapids, avalanche)"])
    WIN -.-> LOST
    WP -.-> LOST
    CP -.-> LOST
    MC -.-> LOST
    A -.-> LOST
```

Dotted lines are where things can go badly wrong. "Turned back" and "lost on the trail" both end the trip, with a gentle ending screen and the diary so far.

## How a turn works

Each day (or several days, when you choose to travel faster):

1. **Travel** (or rest, hunt/fish, trade, repair). Pace and rations are your choice.
2. **Use up** food; health and morale change with weather, pace, rations and the season.
3. **Something may happen**: weather, injury, a river crossing, a lost animal, a stranger, a bargain, a con man.
4. **The diary** writes a line about the day automatically, and the player can add their own words.

Places (towns, posts, lakes) are stops with a shop, people to talk to and choices.

## The diary and stories

- **Diary**: automatic entries ("June 3, 1898. Reached Lake Bennett. Built our boat.") plus anything the player types. Saved with the game and can be printed or exported as a text file at the end.
- **Stories**: at each stop you can talk to people. Each person tells a short story about who they are and why they came north. Stories are collected in the diary's back pages, and finding them all adds to the score.
- Real people the stories can feature (respectfully, from history): Sam Steele (NWMP), Martha Black (climbed the Chilkoot in 1898), Jack London (went north in 1897), Skookum Jim, Kate Carmack and Dawson Charlie (part of the discovery of Klondike gold), Tlingit packers, Hän people of the Dawson area, Soapy Smith (from a safe distance).

## The train west

Every route starts on the Canadian Pacific Railway. The train stops at Brandon, Regina and
Medicine Hat before Calgary (`train.py`; each stop is a place on the map, a day apart).
At each stop the party can talk to people, buy a few things and look around:

- **Brandon**: the conductor (the railway's story, and a warning about swindlers) and a
  homesteading family from Galicia.
- **Regina**: a man selling "The Complete Guide to the Klondike" for $1: a three-question
  quiz, good advice or nonsense? A reporter heading north can join the party.
- **Medicine Hat**: the station's lunch counter (gas found while drilling for water; the
  town's name).

On board, once each: the conductor checks tickets (Winnipeg to Brandon), sights from the
window (wheat, antelope, bison bones, a sod house, a far-off prairie fire, and the day's
weather), and on the last stretch a con man selling a fake gold claim. Saying no is
always safe. If the party buys, a sharp-eyed traveller may spot the trick (a reporter
most likely, then an older traveller), or the conductor (if the party talked to him) or
another passenger may stop him; otherwise he takes the $40 and maybe a medicine kit or
warm clothes. The lesson: if a deal sounds too good to be true, it probably is.

## Working for wages in Dawson

"Work for wages" is a season of SEASON_WEEKS (12) weeks (`wages.py`, `ui/wages.py`). Each
week the party picks a job: **shovel** on a claim (about $15 a day, very tiring), **cut
firewood** ($10 a cord, tiring), **carry freight** ($12 a load, more loads some weeks, and
horses carry more), **build cabins** ($11 a day, $16 with a carpenter), **a week in town**
(odd jobs, a little rest, and something to see), or **rest**. Pay goes down for travellers
who are worn out (under 50: half; under 30: they can't work). Every week Dawson's bill
comes out of the pay: rent ($15 each), and food once the party's own runs out, at Dawson's
price ($1 a pound before the boats come in July 1898, then 25 cents). The pay book on the
screen shows each week's pay, bill and what was kept; at the end, what's left is what you
take home. The lesson: high pay in a dear town doesn't go as far as it looks.

Firewood can be stacked yourself (`core/woodpile.py`, `core/stack_scene.py`): split logs
1 to 3 spaces long drop into a rack against the clock; each rests on the highest log
beneath it, so a careless drop leaves a gap. Buyers pay for the space the wood fills: a
full, neat stack pays up to 40% more, a gappy one less. The quick way is an ordinary
week. Things happen: a sore back, half pay when a claim runs out of gold, a bonus from a
steamboat captain, food prices up or down.

A week in town (on wages, "go to town" on a claim, or a business's week off) shows one of Dawson's sights
(`dawson.py`): Swiftwater Bill buying every egg in town, the cat man, the first steamboat,
the post office line, the Mounties' woodpile, the mud on Front Street.

Balance (`autoplay.wages_step`): wages are steady (every game pays something, in a narrow
range) and below a careful miner (`tests/klondike/test_wages.py`).

## Running a business in Dawson

"Open a business" offers five (`business.py`, `ui/business.py`), each set up for a price
(the bank lends what the party is short, with 10% interest, paid back from the takings):

- **Bakery**: bread from flour (the party's extra food becomes the first flour; more is
  bought at Dawson's price). Sells fast when food is scarce.
- **Laundry**: washing for miners: no stock, steady money.
- **General store**: goods bought from a steamboat (only on weeks a boat is in) and sold in
  town. Big profits when food is scarce, a crash when the boats bring plenty; when the river
  freezes no boats come, so the goods must last.
- **Roadhouse**: meals for miners (like Belinda Mulrooney's): food and $30 of wood a week.
- **Newspaper**: copies of the news: every story the party collected on the way makes it
  sell better, and a reporter most of all.

Each week of the 12: set the price (- and +, beside what most places charge), buy stock,
then open (the quick way, or serving the **busy hour** yourself: customers come to the
counter wanting things, and you click the right one before they give up,
`core/serving.py`, `core/serve_scene.py`, a look for each business), close for a week to
rest (and see a Dawson sight), or close the business for good and work for wages for the
weeks left. Customers fall with the square of the price (twice the price, a quarter of the
customers); sales are the fewest of customers, what the party can make or serve, and the
stock. The week's news says what to do: people went away (charge more), things didn't sell
(the price may be too high), or the stock ran out. A season's market number moves food
prices (steamboats down, late boats up); fires spoil stock, and stampedes empty the town
(but sell newspapers). The shopkeeper brings 25% more customers. The account book shows each
week's takings, costs and what was kept.

Balance (`autoplay.business_step`, `tests/klondike/test_business.py`): the careful
shopkeeper (prices from last week's customers, stock kept up, a store's goods rationed
when the boats stop) beats wages and beats a careless one (double prices, no new stock).
The food businesses boom in the hungry winter of 1897-98 and are a fair living after the
boats come; the store is the riskiest.

## Easter eggs (all from real gold-rush tales)

- **The cat seller of Dawson**: a man who brought a load of cats north and sold them to lonely miners for gold.
- **Swiftwater Bill**: bought up every egg in Dawson.
- **Soapy Smith's telegraph office** in Skagway: it charges you to send a message home, but the wire doesn't go anywhere.
- **A sled dog** that adopts the party.
- More as we find them: the playtester can suggest some.

## Art and sound

- **Map**: public-domain sources, never Google Maps imagery (its terms don't allow it): NASA/USGS satellite imagery and shaded relief, and real 1897–98 Klondike route maps (Library of Congress), filtered in Python (Pillow) to look like old paper: sepia, paper texture, ink lines, worn edges. The route is drawn on as you travel.
- **Pictures**: real 1897–98 photographs (public domain), plus simple drawn scenes.
- **Sound and music**: CC0 sound effects (Kenney, Freesound) and public-domain recordings of 1890s tunes.
- Every file is listed in `CREDITS.md` with its source and licence. Nothing from the original MECC games is used.

## Ending and score

The game ends when you reach Dawson and play out your first season there (by summer 1899), or when the trip ends early. Score: gold and money, the party's health, days taken, stories collected, and a bonus for the harder routes.

## First playable version (v0.1)

1. Game logic in plain Python with unit tests (no graphics): party, supplies, money, dates and seasons, the route graph, travel, daily events, diary, save/load.
2. Pygame screens with simple shapes and text: title, Winnipeg outfitter, map, travel, event pop-ups, diary.
3. The Vancouver → Skagway → White Pass/Chilkoot → Bennett → Dawson path first, then the Ashcroft/Stikine routes, then Edmonton.
4. Then the art: the paper map, photos and sounds.

Game numbers (prices, distances, days) are approximate and tuned for fun, but based on the real ones.
