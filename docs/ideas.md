# Ideas

Original games only: same genres as the classics we loved, with our own names, stories,
art and rules. Tracked as issues labelled `new-game`.

## Games

| Working title | Kind of game | What you learn |
| --- | --- | --- |
| **Klondike Bound** (playing) | trail journey | history, geography, budgeting, reading |
| **Trans-Canada Haul** | drive a truck coast to coast, pick loads, plan fuel and routes on a real map | Canadian geography, provinces and capitals, map reading, money |
| **Mountie on the Case** | chase a thief across Canada with clues about places, history and people | geography, research, reading |
| **Voyageur Brigade** | paddle a fur-trade canoe from Montreal to the Red River, portages, trade, rapids (reuses Klondike's engine) | fur-trade history, Indigenous nations, French |
| **Prairie Town** | grow a town from a railway stop in 1880 to a city today: roads, grain elevator, school, power, taxes | civics, economics, planning |
| **Little Lives** | a family life sim: build a house, care for needs, jobs, hobbies, pets | life skills, budgeting, creativity |
| **Fun Fair Tycoon** | build a fair: rides, food stands, prices, happy visitors | money, maths, design |
| **Zoo Keeper** | design habitats, feed animals, learn what each needs | biology, ecosystems |
| **Gopher Gobble** | a quick arcade game: steer a gopher to eat the right answers on a grid | maths facts, words |
| **Contraption Workshop** | physics puzzles with ramps, balls, pulleys and fans | physics, logic |
| **Story Hill** | interactive read-aloud picture books where everything you click does something | early reading |
| **Doodle Studio** | a paint program with silly stamps, sounds and effects | art, creativity |
| **Star Hopper** | fly between planets and moons, land and explore | astronomy |

## Shared pieces worth building once (core/)

Sound and music player; character portraits and simple animation; a dialogue box with
voices; "slideshow cut-scenes"; mini-games (hunting, fishing, river rapids) usable by any
trail game; maps on old paper; diary/journal; save slots; a settings screen (volume,
text size, full screen).

## Pictures, video and voices

- **Cut-scenes: start with moving pictures, not video.** Slow pans and zooms across
  public-domain 1897–98 photographs and paintings (the "documentary" look), with music
  and a narrator, run inside Pygame. No video files to decode, small, fast on the old
  laptop, true to the period. Short animated scenes (a train crossing the prairie, a
  steamer leaving port) can be drawn as layered sprites that scroll.
- **Generated video (later, if wanted):** tools like Runway, Kling or Google Veo can make
  short clips. Check each tool's terms allow use in a published project, keep the
  prompt and source in CREDITS.md, and convert clips to image sequences or very small
  files. Pygame 2.5 has no built-in video player, so a clip would play as frames.
- **Voices:** Piper (open-source, runs offline on the computer) turns dialogue text into
  natural speech; the audio files are generated once and shipped with the game. Even
  better for some characters: family members recording lines.
- **Music:** public-domain recordings of period tunes (e.g. Musopen), CC0 music, or
  simple pieces we compose; looping per place (prairie, coast, mountains, Dawson).
- **Sound effects:** CC0 packs (Kenney, Freesound CC0): train whistle, steamer horn,
  footsteps, river, wind, gold pan.
- **Portraits and scenes:** public-domain photographs (Library of Congress, Library and
  Archives Canada), or drawn pixel art; every file recorded in CREDITS.md.
