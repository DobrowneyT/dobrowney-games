# Credits

Dobrowney Games are original games. Their code, text, characters and drawings were made
for this project. It does not use anything from other games.

## Klondike Bound: history

The places, routes, dates and the real people in the stories (Sam Steele, Martha Black,
Jack London, Skookum Jim, Kate Carmack, Dawson Charlie, Chief Isaac, Belinda Mulrooney,
Soapy Smith) come from the public historical record of the Klondike Gold Rush. Game
numbers (prices, speeds, chances) are simplified for play.

## Art and sound

| File | Source | Licence |
| --- | --- | --- |
| `assets/klondike/icon.png`, `assets/launchpad/icon.png` | Drawn in code for these games | Same as the games |
| Map | Drawn in code from place coordinates | Same as the game |
| Font | DejaVu Serif, installed by the system (`fonts-dejavu-core`) | Bitstream Vera / public domain |
| `tests/core/data/tone.ogg` (test file, not in the games) | A 440 Hz tone made with ffmpeg's sine generator for these tests | Same as the games |

### Klondike Bound sounds (`assets/klondike/sounds/`)

Every sound is cut, mixed and levelled from the recordings below by
`tools/make_klondike_sounds.py` (which also says how to get the recordings). That
script also makes the water splashes and the steam hiss itself from noise ("made
here", same licence as the games). All the recordings are CC0 or public domain.

| File | Made from |
| --- | --- |
| `train_leave.ogg` | Whistle: A; chuffing: B |
| `train_arrive.ogg` | Whistle: A; steam hiss made here |
| `train.ogg` | B (loop) |
| `ship_leave.ogg`, `ship_arrive.ogg` | C |
| `steamer.ogg` | B slowed down (the engine), D (the water) |
| `riverboat_leave.ogg`, `riverboat_arrive.ogg` | E |
| `riverboat.ogg` | B slowed down, D, paddle splashes made here |
| `rowing.ogg` | D, oar creak from K1 (`creak1`), oar splashes made here |
| `walk.ogg` | K2 (`footstep_grass_000`–`004`), pack straps from K1 (`beltHandle1`, `2`) |
| `climb.ogg` | K1 (`footstep00`–`09`, `beltHandle1`, `2`) |
| `walk_snow.ogg` | K2 (`footstep_snow_000`–`004`), wind: F |
| `coins.ogg` | K1 (`handleCoins`) |
| `page.ogg` | K1 (`bookFlip2`) |
| `popup.ogg` | K3 (`maximize_009`) |

| | Recording | By | Licence |
| --- | --- | --- | --- |
| A | [Parovoz sound](https://commons.wikimedia.org/wiki/File:Parovoz_sound.ogg) (a steam locomotive whistle), Wikimedia Commons | Alex Alex Lep | Public domain |
| B | [Steam engine](https://commons.wikimedia.org/wiki/File:Steam_engine.ogg) (a narrow-gauge steam engine at Huntsville, Ontario, 2008), Wikimedia Commons, from pdsounds.org | aradlaw (David Lawrence) | Public domain |
| C | [Cruise ship Albatros ship horn](https://commons.wikimedia.org/wiki/File:Cruise_ship_Albatros_ship_horn.ogg), Wikimedia Commons | Tvabutzku1234 | CC0 |
| D | [Shallow small river with stony riverbed](https://commons.wikimedia.org/wiki/File:Shallow_small_river_with_stony_riverbed.ogg), Wikimedia Commons, from pdsounds.org | stephan | Public domain |
| E | [Blümlisalp Horn](https://commons.wikimedia.org/wiki/File:Bl%C3%BCmlisalp_Horn.ogg) (the paddle steamer Blümlisalp), Wikimedia Commons | Nachtbold | CC0 |
| F | [Howling wind](https://commons.wikimedia.org/wiki/File:Howling_wind.ogg), Wikimedia Commons | Tvabutzku1234 | CC0 |
| K1 | [RPG Audio](https://kenney.nl/assets/rpg-audio) | Kenney (kenney.nl) | CC0 |
| K2 | [Impact Sounds](https://kenney.nl/assets/impact-sounds) | Kenney (kenney.nl) | CC0 |
| K3 | [Interface Sounds](https://kenney.nl/assets/interface-sounds) | Kenney (kenney.nl) | CC0 |

### Klondike Bound music (`assets/klondike/music/`)

Each tune is a public-domain or CC0 recording of a public-domain piece (written before
1902), cut, levelled and faded by `tools/make_klondike_sounds.py` (the `MUSIC` table
there says which part of each recording is used).

| File | Plays | Music | Recording (Wikimedia Commons) | By | Licence |
| --- | --- | --- | --- | --- | --- |
| `title.ogg` | title screen | *Maple Leaf Rag*, Scott Joplin (1899) | [Scott Joplin - Maple Leaf Rag (1899)](https://commons.wikimedia.org/wiki/File:Scott_Joplin_-_Maple_Leaf_Rag_(1899).ogg) | Gnissah (piano) | Public domain |
| `prairie.ogg` | Winnipeg to Calgary and Edmonton | *Red River Valley*, traditional | [Red River Valley, version for two violins and strings](https://commons.wikimedia.org/wiki/File:Anonimo,_%C2%ABRed_River_Valley%C2%BB_-_Versione_per_2_violini_e_strumenti_a_corde.ogg) | Pracchia-78 (synthesizer) | Public domain |
| `coast.ogg` | the Rockies, British Columbia, the coast | *Morning Mood* from *Peer Gynt*, Edvard Grieg (1875) | [Musopen - Morning](https://commons.wikimedia.org/wiki/File:Musopen_-_Morning.ogg) | Musopen Symphony Orchestra | Public domain |
| `passes.ogg` | the passes and the hard trails | *In the Hall of the Mountain King*, Edvard Grieg (1875) | [Musopen - In the Hall Of The Mountain King](https://commons.wikimedia.org/wiki/File:Musopen_-_In_the_Hall_Of_The_Mountain_King.ogg) | Musopen Symphony Orchestra | Public domain |
| `river.ogg` | the lakes and rivers | *Vltava (The Moldau)*, Bedřich Smetana (1874) | [Smetana, Má vlast - Vltava - The Moldau](https://commons.wikimedia.org/wiki/File:Smetana,_M%C3%A1_vlast_-_Vltava_-_The_Moldau.ogg) | Musopen Symphony Orchestra | CC0 |
| `winter.ogg` | winter (November to March) | *Gymnopédie No. 1*, Erik Satie (1888) | [Gymnopedie No. 1.](https://commons.wikimedia.org/wiki/File:Gymnopedie_No._1..ogg) | Teknopazzo (piano) | CC0 |
| `dawson.ogg` | Dawson City | *Peacherine Rag*, Scott Joplin (1901) | [Scott Joplin - Peacherine Rag (1901)](https://commons.wikimedia.org/wiki/File:Scott_Joplin_-_Peacherine_Rag_(1901).ogg) | Gnissah (piano) | Public domain |
| `ending.ogg` | the end of the game | *Goin' Home* (the Largo of the *New World Symphony*), Antonín Dvořák (1893) | [Goin' Home - Concert Band](https://commons.wikimedia.org/wiki/File:Goin%27_Home_-_Concert_Band_-_United_States_Air_Force_Band.mp3) | Concert Band of the United States Air Force | Public domain (US government work) |

Planned additions will be listed here with their source and licence before they are
committed: 1897–98 maps from the Library of Congress (public domain), period
photographs (public domain).
