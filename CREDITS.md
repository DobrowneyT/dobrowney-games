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
| Map routes, places and the fallback map | Drawn in code from place coordinates | Same as the game |
| Font | DejaVu Serif, installed by the system (`fonts-dejavu-core`) | Bitstream Vera / public domain |
| `tests/core/data/tone.ogg` (test file, not in the games) | A 440 Hz tone made with ffmpeg's sine generator for these tests | Same as the games |

### Klondike Bound sounds (`assets/klondike/sounds/`)

Every sound is cut, mixed and levelled from the recordings below by
`tools/make_klondike_sounds.py` (which also says how to get the recordings). That
script also makes the water splashes, the steam hiss and the log's thunk itself from noise ("made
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
| `shot.ogg` | Made here (the hunting mini-game's rifle, far off) |
| `splash.ogg` | Made here (a lure or a fish landing in the water) |
| `reel.ogg` | Made here (a fishing reel's ratchet, a loop) |
| `thunk.ogg` | Made here (a log laid on the woodpile) |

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

### Klondike Bound voices (`assets/klondike/voices/`)

The people's words (`people.py`, `says`), a few lines in pop-ups, the companions who
ask to join (`professions.py`) and the cut-scenes' narrator (`cutscenes.py`) are spoken. The clips
are made by `tools/make_klondike_voices.py` with [Piper](https://github.com/OHF-Voice/piper1-gpl)
text-to-speech (GPL; a tool used to make the clips, not part of the games), each voice a
little slower or faster, higher or lower (`voices.py`). Only voices whose recordings are
public domain or CC0 are used:

| Voice | Sounds like | Recordings | Licence |
| --- | --- | --- | --- |
| `en_GB-cori-high` | British woman | LibriVox | Public domain |
| `en_US-kristin-medium` | American woman | LibriVox | Public domain |
| `en_US-ljspeech-medium` | American woman | LJ Speech dataset | Public domain |
| `en_US-kathleen-medium` | American woman | OHF-Voice voice datasets | CC0 |
| `en_US-john-medium` | American man | LibriVox | Public domain |
| `en_US-norman-medium` | American man | LibriVox | Public domain |
| `en_US-bryce-medium` | American man | (see its model card) | Public domain |
| `en_US-joe-medium` | American man | OHF-Voice voice datasets | CC0 |
| `en_US-mike-medium` | American man | OHF-Voice voice datasets | CC0 |

Each voice's model card: `https://huggingface.co/rhasspy/piper-voices` (checked 2026-11-29).
The clips themselves are released under the same terms as the games.

### Launch pad music (`assets/launchpad/music/`)

| File | Music | Recording (Wikimedia Commons) | By | Licence |
| --- | --- | --- | --- | --- |
| `title.ogg` | *The Entertainer*, Scott Joplin (1902) | [Scott Joplin - The Entertainer (1902)](https://commons.wikimedia.org/wiki/File:Scott_Joplin_-_The_Entertainer_(1902).ogg) | Gnissah (piano) | Public domain |

Cut, levelled and faded by `tools/make_launchpad_music.py` (same settings as the Klondike
music).

### Klondike Bound maps (`assets/klondike/maps/`)

`whole.jpg`, `prairie.jpg`, `coast.jpg`, `yukon.jpg`, `north.jpg` and `overland.jpg` (the
journey map's close-ups) are made from two maps of 1897 by `tools/make_klondike_maps.py`:
warped so that their towns land on the game's places, laid together (Stanford's on top),
and printed in the same sepia with paper grain and worn edges.

| Map | Published | Scan | Licence |
| --- | --- | --- | --- |
| *Stanford's Map shewing the position of the Yukon Goldfields, North-West Territories, Dominion of Canada* | Edward Stanford, London, 1897 | [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Stanford%27s_Map,_shewing_the_position_of_the_Yukon_goldfields,_north_west_territories,_dominion_of_Canada,_1897_-_btv1b53029513k.jpg), from the Bibliothèque nationale de France (Gallica) | Public domain |
| *The Century Atlas: Manitoba, British Columbia and the Northwest Territories* | The Century Co., New York (Matthews-Northrup Co.), 1897 | [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:The_century_atlas._Manitoba,_British_Columba_and_the_Northwest_Territories_(12797058734).jpg), from UBC Library Rare Books and Special Collections | Public domain (published 1897); UBC Library: no known copyright restrictions |

### Klondike Bound portraits (`assets/klondike/portraits/`)

The people you meet and the faces to choose for your travellers are photographs (and one
painting) of the 1880s-1920s, almost all of the 1890s. The six real people (Martha Purdy,
later Martha Black; Sam Steele; Jack London; Skookum Jim; Chief Isaac; Belinda Mulrooney)
are pictures of themselves. Everyone else is invented: their pictures are of other people
of the time, some of them named in the original captions, given new names in the game.
`tools/make_klondike_portraits.py` crops each to head and shoulders and prints it in the
same sepia as the maps; `tools/klondike_portraits.json` has each crop box and source.

| File | Photograph | By | Date | Licence |
| --- | --- | --- | --- | --- |
| `extra/cat_seller.jpg` | [Portraits included with the Columbus Railway, Power & Light Company...](https://commons.wikimedia.org/wiki/File:Portraits_included_with_the_Columbus_Railway,_Power_%26_Light_Company_(CRP%26L)_collection,_photographs_-_DPLA_-_5e87d97861f96df0363af6288d6857da.jpg) | unknown | unknown | No restrictions |
| `extra/conman.jpg` | [Employees of Kistler's Grocery, ca. 1890 - DPLA - 3ba5ba78e01e3f448...](https://commons.wikimedia.org/wiki/File:Employees_of_Kistler%27s_Grocery,_ca._1890_-_DPLA_-_3ba5ba78e01e3f448405de8354072bba.jpg) | unknown | circa 1890 | Public domain |
| `party/man-grown-up-1.jpg` | [Claflin Brothers & Co. in Nome, Alaska, Sept. 28, 1899 - DPLA - 927...](https://commons.wikimedia.org/wiki/File:Claflin_Brothers_%26_Co._in_Nome,_Alaska,_Sept._28,_1899_-_DPLA_-_9279606701cd45d7581e2556f08019ca.jpg) | Pillsbury, Arthur C. (Arthur Clarence) | 28 September 1899 | Public domain |
| `party/man-grown-up-2.jpg` | [Claflin Brothers & Co. in Nome, Alaska, Sept. 28, 1899 - DPLA - 927...](https://commons.wikimedia.org/wiki/File:Claflin_Brothers_%26_Co._in_Nome,_Alaska,_Sept._28,_1899_-_DPLA_-_9279606701cd45d7581e2556f08019ca.jpg) | Pillsbury, Arthur C. (Arthur Clarence) | 28 September 1899 | Public domain |
| `party/man-grown-up-3.jpg` | [HITCHCOCK(1899) p377 DAWSON, A SHIPMENT OF GOLD, SEPTEMBER 14, 1898](https://commons.wikimedia.org/wiki/File:HITCHCOCK(1899)_p377_DAWSON,_A_SHIPMENT_OF_GOLD,_SEPTEMBER_14,_1898.jpg) | unknown | 1899 | Public domain |
| `party/man-grown-up-4.jpg` | [Unidentified man photograph - DPLA - 182340c1319b8f8c8f361fc6fbcdc393](https://commons.wikimedia.org/wiki/File:Unidentified_man_photograph_-_DPLA_-_182340c1319b8f8c8f361fc6fbcdc393.jpg) | J. M. Elliott studio, Columbus, Ohio (Columbus Metropolitan Library) | unknown | Public domain |
| `party/man-older-1.jpg` | [PhC 211 36](https://commons.wikimedia.org/wiki/File:PhC_211_36.jpg) | State Archives of North Carolina | 1890s | No restrictions |
| `party/man-older-2.jpg` | [Interior of Chief Lot's home, Wrangell, Alaska, ca. 1899 - DPLA - a...](https://commons.wikimedia.org/wiki/File:Interior_of_Chief_Lot%27s_home,_Wrangell,_Alaska,_ca._1899_-_DPLA_-_a290e74efead2f22a16592119e315b89.jpg) | Pillsbury, Arthur C. (Arthur Clarence) | circa 1899 | Public domain |
| `party/man-older-3.jpg` | [Group photograph of the 23rd Sikh Pioneer Regiment posing with Sikh...](https://commons.wikimedia.org/wiki/File:Group_photograph_of_the_23rd_Sikh_Pioneer_Regiment_posing_with_Sikh_war_veterans_of_the_Indian_Rebellion_of_1857,_circa_late_19th_century.jpg) | Unknown photographer | circa late 19th century | Public domain |
| `party/man-older-4.jpg` | [Three-quarter-length portrait of an unidentified elderly African Am...](https://commons.wikimedia.org/wiki/File:Three-quarter-length_portrait_of_an_unidentified_elderly_African_American_man_seated)_-_photographed_by_D._W._Bowdoin,_Downing_Block,_Salem_LCCN2010647810.jpg) | D. W. Bowdoin, Salem (Library of Congress) | between 1860 and 1870 | Public domain |
| `party/man-young-1.jpg` | [Unidentified boy photograph - DPLA - c3ee3d86b38c6a14c82a5c909df1b37d](https://commons.wikimedia.org/wiki/File:Unidentified_boy_photograph_-_DPLA_-_c3ee3d86b38c6a14c82a5c909df1b37d.jpg) | unknown | unknown | Public domain |
| `party/man-young-2.jpg` | [Unidentified boy photograph - DPLA - e9da7e2fd38c3670d37e742137c80040](https://commons.wikimedia.org/wiki/File:Unidentified_boy_photograph_-_DPLA_-_e9da7e2fd38c3670d37e742137c80040.jpg) | unknown | unknown | Public domain |
| `party/man-young-3.jpg` | [Unidentified boy photograph - DPLA - 41f672a771e886762747a9f46b6f01...](https://commons.wikimedia.org/wiki/File:Unidentified_boy_photograph_-_DPLA_-_41f672a771e886762747a9f46b6f01ac_(page_1).jpg) | unknown | unknown | Public domain |
| `party/man-young-4.jpg` | [Head-and-shoulders portrait of a young African American man facing ...](https://commons.wikimedia.org/wiki/File:Head-and-shoulders_portrait_of_a_young_African_American_man_facing_front)_-_Hardie_%26_Schadee,_Northampton,_Mass_LCCN2010647833.jpg) | Hardie & Schadee, Northampton, Mass. (Library of Congress) | between 1870 and 1880 | Public domain |
| `party/woman-grown-up-1.jpg` | [Employees of Kistler's Grocery, ca. 1890 - DPLA - 3ba5ba78e01e3f448...](https://commons.wikimedia.org/wiki/File:Employees_of_Kistler%27s_Grocery,_ca._1890_-_DPLA_-_3ba5ba78e01e3f448405de8354072bba.jpg) | unknown | circa 1890 | Public domain |
| `party/woman-grown-up-2.jpg` | [Three women from the Faust and Busch families with a Chinese man at...](https://commons.wikimedia.org/wiki/File:Three_women_from_the_Faust_and_Busch_families_with_a_Chinese_man_at_the_Chinese_exhibit_during_the_1904_World%27s_Fair._-_DPLA_-_b743b88b2e8344d7a4b101a860458c38_(page_1).jpg) | Unknown | unknown | No restrictions |
| `party/woman-grown-up-3.jpg` | [PH119 Bx1 008 Frazier A. Boutelle photographs - DPLA - 05c6242c3540...](https://commons.wikimedia.org/wiki/File:PH119_Bx1_008_Frazier_A._Boutelle_photographs_-_DPLA_-_05c6242c3540e7720fed9d491b6fdb0b.jpg) | Fastland | 1860/1924 | Public domain |
| `party/woman-grown-up-4.jpg` | [Portrait of an unidentified woman, taken by Brouse and Rawe, Ingers...](https://commons.wikimedia.org/wiki/File:Portrait_of_an_unidentified_woman,_taken_by_Brouse_and_Rawe,_Ingersoll,_Ontario_(I0027801).tiff) | Brouse and Rawe, Ingersoll, Ontario (Archives of Ontario) | 1890s | Public domain |
| `party/woman-older-1.jpg` | [Family standing atop stump, ca. 1895 - DPLA - 47743656b9a0060e22f4f...](https://commons.wikimedia.org/wiki/File:Family_standing_atop_stump,_ca._1895_-_DPLA_-_47743656b9a0060e22f4f660d9428a6b.jpg) | La Roche, Frank, 1853-1934 | circa 1895 | Public domain |
| `party/woman-older-2.jpg` | [Portrait of an elderly woman (I0027806)](https://commons.wikimedia.org/wiki/File:Portrait_of_an_elderly_woman_(I0027806).tiff) | unknown | [1890s] | Public domain |
| `party/woman-older-3.jpg` | [Elderly woman sitting in a chair holding a book, half-length portra...](https://commons.wikimedia.org/wiki/File:Elderly_woman_sitting_in_a_chair_holding_a_book,_half-length_portrait,_facing_front_LCCN2004676297.tif) | Bundy, H.L. (Horace L.), active 1860s-1890s, photographer | 1890 | Public domain |
| `party/woman-older-4.jpg` | [An unidentified woman wearing a frill collar - DPLA - 87dee610d8681...](https://commons.wikimedia.org/wiki/File:An_unidentified_woman_wearing_a_frill_collar_-_DPLA_-_87dee610d868157d2bb953f9058411de_(page_1).jpg) | Baker's Art Gallery, Columbus, Ohio (Columbus Metropolitan Library) | circa 1890s | Public domain |
| `party/woman-young-1.jpg` | [Cora Laparcerie. Odéon - btv1b53220384m](https://commons.wikimedia.org/wiki/File:Cora_Laparcerie._Od%C3%A9on_-_btv1b53220384m.jpg) | Atelier Nadar. Photographe | between 1890 and 1900 | Public domain |
| `party/woman-young-2.jpg` | [An unidentified girl wearing a striped dress - DPLA - 6d5ae0402a06b...](https://commons.wikimedia.org/wiki/File:An_unidentified_girl_wearing_a_striped_dress_-_DPLA_-_6d5ae0402a06b73dc90d63f78ad943f0_(page_1).jpg) | unknown | unknown | Public domain |
| `party/woman-young-3.jpg` | [Portraits included with the Columbus Railway, Power & Light Company...](https://commons.wikimedia.org/wiki/File:Portraits_included_with_the_Columbus_Railway,_Power_%26_Light_Company_(CRP%26L)_collection,_photographs_-_DPLA_-_010a809f6fe26407da10dd8653e54d02.jpg) | unknown | unknown | No restrictions |
| `party/woman-young-4.jpg` | [Head-and-shoulders portrait of a young woman, facing left LCCN99615...](https://commons.wikimedia.org/wiki/File:Head-and-shoulders_portrait_of_a_young_woman,_facing_left_LCCN99615653.jpg) | Unknown photographer (Library of Congress) | 1880 | Public domain |
| `people/belinda.jpg` | [Belinda Dome City Bank](https://commons.wikimedia.org/wiki/File:Belinda_Dome_City_Bank.tiff) | unknown | 1905 | Public domain |
| `people/clerk.jpg` | [Claflin Brothers & Co. in Nome, Alaska, Sept. 28, 1899 - DPLA - 927...](https://commons.wikimedia.org/wiki/File:Claflin_Brothers_%26_Co._in_Nome,_Alaska,_Sept._28,_1899_-_DPLA_-_9279606701cd45d7581e2556f08019ca.jpg) | Pillsbury, Arthur C. (Arthur Clarence) | 28 September 1899 | Public domain |
| `people/conductor.jpg` | [Donald A. Smith driving the Last Spike to complete the Canadian Pac...](https://commons.wikimedia.org/wiki/File:Donald_A._Smith_driving_the_Last_Spike_to_complete_the_Canadian_Pacific_Railway,_1885.jpg) | Alexander Ross | 7 November 1885 | Public domain |
| `people/destruction.jpg` | [Prospectors and log cabin at Derwent, Alaska, ca. 1899 - DPLA - 805...](https://commons.wikimedia.org/wiki/File:Prospectors_and_log_cabin_at_Derwent,_Alaska,_ca._1899_-_DPLA_-_805cd76975f05a03be8a90654cb39358.jpg) | Arthur Clarence Pillsbury | circa 1899 | Public domain |
| `people/five.jpg` | [Prospectors and log cabin at Derwent, Alaska, ca. 1899 - DPLA - 805...](https://commons.wikimedia.org/wiki/File:Prospectors_and_log_cabin_at_Derwent,_Alaska,_ca._1899_-_DPLA_-_805cd76975f05a03be8a90654cb39358.jpg) | Arthur Clarence Pillsbury | circa 1899 | Public domain |
| `people/gitxsan.jpg` | [Captain Jack or Grizzly Bear Paw, medicine man of Kisbyyoks, Wellco...](https://commons.wikimedia.org/wiki/File:Captain_Jack_or_Grizzly_Bear_Paw,_medicine_man_of_Kisbyyoks,_Wellcome_V0018130.jpg) | W. Langdon Kihn | 1924 | Public domain |
| `people/guide_seller.jpg` | [Employees of Kistler's Grocery, ca. 1890 - DPLA - 3ba5ba78e01e3f448...](https://commons.wikimedia.org/wiki/File:Employees_of_Kistler%27s_Grocery,_ca._1890_-_DPLA_-_3ba5ba78e01e3f448405de8354072bba.jpg) | unknown | circa 1890 | Public domain |
| `people/gwichin.jpg` | [Man outside house - Dene Gwich'in - NWT 1932](https://commons.wikimedia.org/wiki/File:Man_outside_house_-_Dene_Gwich%27in_-_NWT_1932.jpg) | RE Howell, NWT Archives | circa 1932 | Public domain |
| `people/hbc.jpg` | [Claflin Brothers & Co. in Nome, Alaska, Sept. 28, 1899 - DPLA - 927...](https://commons.wikimedia.org/wiki/File:Claflin_Brothers_%26_Co._in_Nome,_Alaska,_Sept._28,_1899_-_DPLA_-_9279606701cd45d7581e2556f08019ca.jpg) | Pillsbury, Arthur C. (Arthur Clarence) | 28 September 1899 | Public domain |
| `people/homesteader.jpg` | [Ruthenian settlers, Alberta (HS85-10-23668)](https://commons.wikimedia.org/wiki/File:Ruthenian_settlers,_Alberta_(HS85-10-23668).jpg) | Miriam Elstor | 1911 | Public domain |
| `people/isaac.jpg` | [Ice fishing by Chief Isaacs, ca. 1900 - DPLA - 68ea3482d18f31ab2fd0...](https://commons.wikimedia.org/wiki/File:Ice_fishing_by_Chief_Isaacs,_ca._1900_-_DPLA_-_68ea3482d18f31ab2fd048927fc25d3d.jpg) | Cantwell, George G | circa 1900 | Public domain |
| `people/jim.jpg` | [Skookum Jim Mason](https://commons.wikimedia.org/wiki/File:Skookum_Jim_Mason.png) | An untrimmed version of the same photo has the original phot | 1898 | Public domain |
| `people/london.jpg` | [Jack London by Arnold Genthe, c. 1900, gelatin silver print, from t...](https://commons.wikimedia.org/wiki/File:Jack_London_by_Arnold_Genthe,_c._1900,_gelatin_silver_print,_from_the_National_Portrait_Gallery_-_NPG-9800114C_1.jpg) | Arnold Genthe | circa 1900 | CC0 |
| `people/lunch.jpg` | [Family standing atop stump, ca. 1895 - DPLA - 47743656b9a0060e22f4f...](https://commons.wikimedia.org/wiki/File:Family_standing_atop_stump,_ca._1895_-_DPLA_-_47743656b9a0060e22f4f660d9428a6b.jpg) | La Roche, Frank, 1853-1934 | circa 1895 | Public domain |
| `people/martha.jpg` | [Martha Louise Black](https://commons.wikimedia.org/wiki/File:Martha_Louise_Black.jpg) | House of Commons | 1936 | Public domain |
| `people/merchant.jpg` | [Claflin Brothers & Co. in Nome, Alaska, Sept. 28, 1899 - DPLA - 927...](https://commons.wikimedia.org/wiki/File:Claflin_Brothers_%26_Co._in_Nome,_Alaska,_Sept._28,_1899_-_DPLA_-_9279606701cd45d7581e2556f08019ca.jpg) | Pillsbury, Arthur C. (Arthur Clarence) | 28 September 1899 | Public domain |
| `people/miner_q.jpg` | [Elderly man clasping a cane(?), head-and-shoulders portrait LCCN200...](https://commons.wikimedia.org/wiki/File:Elderly_man_clasping_a_cane(%3F),_head-and-shoulders_portrait_LCCN2004676227.tif) | Bundy, H.L. (Horace L.), active 1860s-1890s, photographer | 1900 | Public domain |
| `people/mountie_wp.jpg` | [Donald A. Smith driving the Last Spike to complete the Canadian Pac...](https://commons.wikimedia.org/wiki/File:Donald_A._Smith_driving_the_Last_Spike_to_complete_the_Canadian_Pacific_Railway,_1885.jpg) | Alexander Ross | 7 November 1885 | Public domain |
| `people/nelson.jpg` | [Prospectors and log cabin at Derwent, Alaska, ca. 1899 - DPLA - 805...](https://commons.wikimedia.org/wiki/File:Prospectors_and_log_cabin_at_Derwent,_Alaska,_ca._1899_-_DPLA_-_805cd76975f05a03be8a90654cb39358.jpg) | Arthur Clarence Pillsbury | circa 1899 | Public domain |
| `people/packer.jpg` | [Dance of the sticks at Klukwan Potlatch ceremony, Alaska, October 1...](https://commons.wikimedia.org/wiki/File:Dance_of_the_sticks_at_Klukwan_Potlatch_ceremony,_Alaska,_October_12,_1898_-_DPLA_-_66aa5b02aef74bbc4105910788707e6c.jpg) | Arthur Clarence Pillsbury | Taken on 12 October 1898 | Public domain |
| `people/pelly.jpg` | [Prospectors and log cabin at Derwent, Alaska, ca. 1899 - DPLA - 805...](https://commons.wikimedia.org/wiki/File:Prospectors_and_log_cabin_at_Derwent,_Alaska,_ca._1899_-_DPLA_-_805cd76975f05a03be8a90654cb39358.jpg) | Arthur Clarence Pillsbury | circa 1899 | Public domain |
| `people/pilot.jpg` | [Family standing atop stump, ca. 1895 - DPLA - 47743656b9a0060e22f4f...](https://commons.wikimedia.org/wiki/File:Family_standing_atop_stump,_ca._1895_-_DPLA_-_47743656b9a0060e22f4f660d9428a6b.jpg) | La Roche, Frank, 1853-1934 | circa 1895 | Public domain |
| `people/priest.jpg` | [Claflin Brothers & Co. in Nome, Alaska, Sept. 28, 1899 - DPLA - 927...](https://commons.wikimedia.org/wiki/File:Claflin_Brothers_%26_Co._in_Nome,_Alaska,_Sept._28,_1899_-_DPLA_-_9279606701cd45d7581e2556f08019ca.jpg) | Pillsbury, Arthur C. (Arthur Clarence) | 28 September 1899 | Public domain |
| `people/rancher.jpg` | [Cora Laparcerie. Odéon - btv1b532203852](https://commons.wikimedia.org/wiki/File:Cora_Laparcerie._Od%C3%A9on_-_btv1b532203852.jpg) | Atelier Nadar. Photographe | between 1890 and 1900 | Public domain |
| `people/sailor.jpg` | [Schjerfbeck](https://commons.wikimedia.org/wiki/File:Schjerfbeck.jpg) | AnonymousUnknown author / Centralarkivet för bildkonst | early 1890s | Public domain |
| `people/scow.jpg` | [Unidentified Métis Woman - Femme métisse non identifiée (24501008215)](https://commons.wikimedia.org/wiki/File:Unidentified_M%C3%A9tis_Woman_-_Femme_m%C3%A9tisse_non_identifi%C3%A9e_(24501008215).jpg) | William James Topley, Topley Studio (Library and Archives Canada, e011156893; LAC's scan shared as CC BY 2.0) | January 1886 | Public domain |
| `people/selkirk.jpg` | [Group taken at midnight at Yukon Police Barracks, Dawson, June 1899](https://commons.wikimedia.org/wiki/File:Group_taken_at_midnight_at_Yukon_Police_Barracks,_Dawson,_June_1899.jpg) | unknown | 1915 | Public domain |
| `people/simpson.jpg` | [Rose-Sanderson-Votes-for-Women](https://commons.wikimedia.org/wiki/File:Rose-Sanderson-Votes-for-Women.jpeg) | Bain News Service. Photographer unknown. | 1913-02-10 | Public domain |
| `people/soapy.jpg` | [Scene at the dock during Alaska gold rush, 1898 - DPLA - d7a64b50ba...](https://commons.wikimedia.org/wiki/File:Scene_at_the_dock_during_Alaska_gold_rush,_1898_-_DPLA_-_d7a64b50ba3bd9721c58be96a7fba740.jpg) | Webster &amp; Stevens | 1898 | Public domain |
| `people/steele.jpg` | [Col SB Steele, commanding Strathcona's Horse No 51312 (HS85-10-1135...](https://commons.wikimedia.org/wiki/File:Col_SB_Steele,_commanding_Strathcona%27s_Horse_No_51312_(HS85-10-11352)_original.tif) | Steele and Company | 1900 | Public domain |
| `people/stjohn.jpg` | [Beaver chief and family Peace River area Alberta NA-1440-8](https://commons.wikimedia.org/wiki/File:Beaver_chief_and_family_Peace_River_area_Alberta_NA-1440-8.jpg) | unknown | 1911 | Public domain |
| `people/teamster.jpg` | [Family standing atop stump, ca. 1895 - DPLA - 47743656b9a0060e22f4f...](https://commons.wikimedia.org/wiki/File:Family_standing_atop_stump,_ca._1895_-_DPLA_-_47743656b9a0060e22f4f660d9428a6b.jpg) | La Roche, Frank, 1853-1934 | circa 1895 | Public domain |
| `people/telegraph.jpg` | [Portraits included with the Columbus Railway, Power & Light Company...](https://commons.wikimedia.org/wiki/File:Portraits_included_with_the_Columbus_Railway,_Power_%26_Light_Company_(CRP%26L)_collection,_photographs_-_DPLA_-_5e87d97861f96df0363af6288d6857da.jpg) | unknown | unknown | No restrictions |
| `people/teslin.jpg` | [Porträtt, till dockskåp, av ung sittande man med skepparkrans, iklä...](https://commons.wikimedia.org/wiki/File:Portr%C3%A4tt,_till_docksk%C3%A5p,_av_ung_sittande_man_med_skepparkrans,_ikl%C3%A4dd_rock_och_v%C3%A4st_-_Nordiska_Museet_-_NMA.0052491.jpg) | unknown | between circa 1890 and circa 1 | CC0 |
| `people/trader_h.jpg` | [Prospectors and log cabin at Derwent, Alaska, ca. 1899 - DPLA - 805...](https://commons.wikimedia.org/wiki/File:Prospectors_and_log_cabin_at_Derwent,_Alaska,_ca._1899_-_DPLA_-_805cd76975f05a03be8a90654cb39358.jpg) | Arthur Clarence Pillsbury | circa 1899 | Public domain |
| `people/wrangell.jpg` | [Three women from the Faust and Busch families with a Chinese man at...](https://commons.wikimedia.org/wiki/File:Three_women_from_the_Faust_and_Busch_families_with_a_Chinese_man_at_the_Chinese_exhibit_during_the_1904_World%27s_Fair._-_DPLA_-_b743b88b2e8344d7a4b101a860458c38_(page_1).jpg) | Unknown | unknown | No restrictions |

### Klondike Bound cut-scenes (`assets/klondike/scenes/`)

The short cut-scenes between places pan slowly across photographs (and one bird's-eye
view) of the 1880s-1900s. `tools/make_klondike_scenes.py` crops each, prints it in the
same sepia as the maps and portraits, and saves it at the size it is shown;
`tools/klondike_scenes.json` has each crop box and source. The three Rocky Mountain views
are from the Rijksmuseum (CC0), marked "1903" on their cards; the railway they show was
built in the 1880s.

| File | Picture | By | Date | Licence |
| --- | --- | --- | --- | --- |
| `bennett_boats.jpg` | [Boats, scows and tent city along the shores of Bennett Lake, 1898 (...](https://commons.wikimedia.org/wiki/File:Boats,_scows_and_tent_city_along_the_shores_of_Bennett_Lake,_1898_(AL%2BCA_1441).jpg) | H. J. Goetzman | 1898 | Public domain |
| `bennett_lake.jpg` | [Bennett, British Columbia, May 1, 1899 - DPLA - 7d796eda0dee3ca4360...](https://commons.wikimedia.org/wiki/File:Bennett,_British_Columbia,_May_1,_1899_-_DPLA_-_7d796eda0dee3ca4360d870e2dab235b.jpg) | Arthur C. Pillsbury | May 1, 1899 | Public domain |
| `bow_valley.jpg` | [Gezicht over Bow valley in Alberta Bow Valley from Banff Springs Ho...](https://commons.wikimedia.org/wiki/File:Gezicht_over_Bow_valley_in_Alberta_Bow_Valley_from_Banff_Springs_Hotel_on_the_Canadian_Pacific_Railway_(titel_op_object),_RP-F-F16115-A.jpg) | Wm. Notman & Son (Rijksmuseum) | ca. 1903 | CC0 |
| `cpr_train.jpg` | [C.P.R. Train 167 Crossing Bridge over Nipigon River](https://commons.wikimedia.org/wiki/File:C.P.R._Train_167_Crossing_Bridge_over_Nipigon_River.jpg) | John F. Cooke | 1885 | Public domain |
| `dawson_front.jpg` | [1st Ave. and 2nd St. in Dawson City, Yukon, ca. 1899 - DPLA - ce845...](https://commons.wikimedia.org/wiki/File:1st_Ave._and_2nd_St._in_Dawson_City,_Yukon,_ca._1899_-_DPLA_-_ce845f84649e9fa27995ca012ba62d52.jpg) | Arthur C. Pillsbury | ca. 1899 | Public domain |
| `dawson_landing.jpg` | [Waterfront showing scows tied up to boat landing, Dawson, Yukon Ter...](https://commons.wikimedia.org/wiki/File:Waterfront_showing_scows_tied_up_to_boat_landing,_Dawson,_Yukon_Territory,_circa_1898_(AL%2BCA_1446).jpg) | H. J. Goetzman | ca. 1898 | Public domain |
| `golden_stairs.jpg` | [Miners climb Chilkoot](https://commons.wikimedia.org/wiki/File:Miners_climb_Chilkoot.jpg) | Eric A. Hegg | 1898 | Public domain |
| `illecillewaet.jpg` | [Illicilliwaet Valley en de loop van de Canadian Pacific Railway gei...](https://commons.wikimedia.org/wiki/File:Illicilliwaet_Valley_en_de_loop_van_de_Canadian_Pacific_Railway_geizen_vanaf_Mount_Abbot_Glacier_Illicilliwaet_Valley_from_Mt._Abbot_Glacier_(titel_op_object),_RP-F-F16127-B.jpg) | unknown (Rijksmuseum) | ca. 1903 | CC0 |
| `skagway_broadway.jpg` | [Broadway, Skagway, Alaska, May 20, 1898 (HEGG 223)](https://commons.wikimedia.org/wiki/File:Broadway,_Skagway,_Alaska,_May_20,_1898_(HEGG_223).jpeg) | Eric A. Hegg | 1898 | Public domain |
| `skagway_waterfront.jpg` | [Aerial view of Skagway waterfront, Alaska, ca. 1899 - DPLA - b25e7c...](https://commons.wikimedia.org/wiki/File:Aerial_view_of_Skagway_waterfront,_Alaska,_ca._1899_-_DPLA_-_b25e7c6e8c12bbfa46d4567b337eb296.jpg) | Arthur C. Pillsbury | ca. 1899 | Public domain |
| `the_loop.jpg` | [The Loop met de Canadian Pacific Railway in British Columbia The Lo...](https://commons.wikimedia.org/wiki/File:The_Loop_met_de_Canadian_Pacific_Railway_in_British_Columbia_The_Loop-Glacier_British_Columbia_(titel_op_object),_RP-F-F16127-A.jpg) | unknown (Rijksmuseum) | ca. 1903 | CC0 |
| `the_scales.jpg` | [PSM V55 D025 Prospectors climbing chilkoot pass 1898](https://commons.wikimedia.org/wiki/File:PSM_V55_D025_Prospectors_climbing_chilkoot_pass_1898.png) | unknown (Popular Science Monthly, 1899) | 1898 | Public domain |
| `whipsawing.jpg` | [Whipsawing lumber in the snow to build boats at Lake Bennett, Briti...](https://commons.wikimedia.org/wiki/File:Whipsawing_lumber_in_the_snow_to_build_boats_at_Lake_Bennett,_British_Columbia_(CURTIS_553).jpeg) | Asahel Curtis | ca. 1898 | Public domain |
| `winnipeg_view.jpg` | [Bird’s Eye View of Saint Boniface, Manitoba (1880) (2229269685)](https://commons.wikimedia.org/wiki/File:Bird%E2%80%99s_Eye_View_of_Saint_Boniface,_Manitoba_(1880)_(2229269685).jpg) | Thaddeus Mortimer Fowler | 1880 | Public domain |
