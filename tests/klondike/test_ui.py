"""Drive the real screens with synthetic clicks (no window: SDL's dummy driver)."""
import os
from datetime import date

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame  # noqa: E402
import pytest  # noqa: E402

from dobrowney.games.klondike import autoplay, engine, state, voices  # noqa: E402
from dobrowney.games.klondike.ui import screens  # noqa: E402
from dobrowney.games.klondike.ui.app import App  # noqa: E402
from dobrowney.games.klondike.ui.cutscene import CutsceneScreen  # noqa: E402
from dobrowney.games.klondike.ui.wages import StackScreen, WagesScreen  # noqa: E402


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))     # sound settings
    a = App(save_path=tmp_path / "save.json", seed=5, day_ms=0)
    a.fast_scenes = True                     # cut-scenes end at once (one has its own test)
    yield a
    pygame.quit()


def buttons(app):
    return app.popups[0].buttons if app.popups else app.screen.buttons


def click(app, key):
    if isinstance(app.screen, CutsceneScreen):
        app.frame([])                            # (fast_scenes: it ends at once)
    b = next((b for b in buttons(app) if b.key == key), None)
    assert b is not None, f"no button {key}: {[x.key for x in buttons(app)]}"
    assert b.enabled, f"button {key} is disabled ({b.hint})"
    app.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=b.rect.center))
    app.draw()


def type_text(app, s):
    for ch in s:
        app.handle(pygame.event.Event(pygame.TEXTINPUT, text=ch))


def start(app, names=("Ada", "Ben", "Cora")):
    click(app, "new")
    for f, n in zip(app.screen.fields, names):
        f.value = n
    click(app, "start")
    click(app, "popup:0")


def test_new_game_store_and_train(app):
    start(app)
    assert isinstance(app.screen, screens.ShopScreen)
    for _ in range(7):
        click(app, "food+10")
    click(app, "tools+")
    click(app, "buy")
    g = app.game
    assert g.supplies["food"] == 3500 and g.supplies["tools"] == 1
    assert isinstance(app.screen, screens.JourneyScreen)
    titles = []
    for stop in ("brandon", "regina", "medicine_hat", "calgary"):      # the train's stops
        click(app, f"go:{stop}")
        click(app, "keep")
        for _ in range(10):
            app.frame([])
        assert g.place == stop and app.popups
        while app.popups:
            titles.append(app.popups[0].title)
            labels = [b.label for b in app.popups[0].buttons]
            click(app, f"popup:{labels.index('No, thank you') if 'No, thank you' in labels else 0}")
    assert {"Tickets, please!", "From the window", "A bargain?", "Good thinking!",
            "Brandon", "Regina", "Medicine Hat", "Calgary"} <= set(titles)
    assert {"go:ashcroft", "go:edmonton"} <= {b.key for b in app.screen.buttons}


def choice_for(app):
    """Pick a sensible answer in a pop-up (the first is usually the safe one)."""
    if app.popups[0].buttons[0].key == "grave:goodbye":
        return "grave:goodbye"
    labels = [b.label for b in app.popups[0].buttons]
    for want in ("Let the others", "Carry everything", "Buy ", "Build a cabin", "Work for wages",
                 "Buy a kitten", "OK"):
        for i, label in enumerate(labels):
            if label.startswith(want):
                return f"popup:{i}"
    return "popup:0"


@pytest.mark.parametrize("route", ["chilkoot", "stikine", "mackenzie"])
def test_a_whole_game_by_clicking(app, route):
    start(app)
    app.game.supplies.update(autoplay.OUTFITS[route])
    app.set_screen(screens.JourneyScreen(app))
    plan = ["winnipeg"] + autoplay.ROUTE_PLANS[route]
    for _ in range(4000):
        g = app.game
        if isinstance(app.screen, screens.EndScreen):
            break
        if isinstance(app.screen, CutsceneScreen):
            app.frame([])
            continue
        if app.popups:
            click(app, choice_for(app))
            continue
        if isinstance(app.screen, WagesScreen):      # "Work for wages": a job each week
            click(app, "rest" if any(p.health < 50 for p in g.living) else "shovel")
            continue
        keys = {b.key: b for b in app.screen.buttons}
        if g.leg:
            if g.supplies["food"] < 7 * 3.2 * len(g.living) and "hunt" in keys:
                click(app, "hunt")
            elif any(p.health < 40 for p in g.living) and "rest" in keys:
                click(app, "rest")
            else:
                click(app, "travel")
            continue
        nxt = plan[plan.index(g.place) + 1]
        go = keys.get(f"go:{nxt}")
        week = 7 * 3.2 * len(g.living)
        if g.supplies["food"] < week and "hunt" in keys and not (go and go.enabled):
            click(app, "hunt")                       # (then "Let the others hunt and fish")
        elif g.place in ("dyea", "skagway") and "packers" in keys and keys["packers"].enabled:
            click(app, "packers")
        elif go and go.enabled:
            click(app, f"go:{nxt}")
        elif "camp" in keys:
            click(app, "camp")
        elif "build" in keys and keys["build"].enabled:
            click(app, "build")
        elif "buy_boat" in keys:
            click(app, "buy_boat")
        elif "hunt" in keys:
            click(app, "hunt")
        else:
            raise AssertionError(f"stuck at {g.place}: {go.hint if go else keys}")
    assert isinstance(app.screen, screens.EndScreen), app.game.diary[-1].text
    assert app.game.over == "won"
    assert app.game.scenes == {"chilkoot": ["winnipeg", "rockies", "golden_stairs", "bennett", "dawson"],
                               "stikine": ["winnipeg", "rockies", "dawson"],
                               "mackenzie": ["winnipeg", "dawson"]}[route]
    click(app, "export")
    assert screens.export_path(app.game).read_text().startswith("KLONDIKE BOUND")


def test_talking_and_the_diary(app):
    start(app)
    click(app, "leave")
    click(app, "talk")
    click(app, "talk:clerk")
    assert app.game.stories == ["clerk"]
    click(app, "done")
    click(app, "diary")
    app.screen.field.focus = True
    type_text(app, "We saw a moose!")
    click(app, "write")
    assert app.game.diary[-1].text == "We saw a moose!" and app.game.diary[-1].mine
    click(app, "tab:stories")
    click(app, "back")
    assert isinstance(app.screen, screens.JourneyScreen)


def test_menu_saves_and_continue_resumes(app, tmp_path):
    start(app)
    click(app, "leave")
    click(app, "go:brandon")
    app.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    assert app.popups[0].title == "Menu"
    click(app, "popup:2")                     # save and go to the start screen
    assert isinstance(app.screen, screens.TitleScreen)
    click(app, "continue")
    assert app.game.leg == ("winnipeg", "brandon")
    app.menu()
    click(app, "popup:3")                     # save and quit
    assert not app.running
    assert state.load(tmp_path / "save.json").leg == ("winnipeg", "brandon")


def test_a_waiting_decision_is_asked_again_after_loading(app, tmp_path):
    g = state.new_game(["A", "B", "C"])
    g.place, g.pending, g.boat = "miles_canyon", "rapids", True
    state.save(g, tmp_path / "save.json")
    app.set_screen(screens.TitleScreen(app))
    click(app, "continue")
    click(app, "popup:0")                     # "Welcome back"
    labels = [b.label for b in app.popups[0].buttons]
    assert labels[0] == "Hire a pilot"
    click(app, "popup:1")                     # carry around
    assert not app.game.pending


def test_steer_through_the_rapids_yourself(app):
    from dobrowney.games.klondike.ui.rapids import RapidsScreen
    start(app)
    g = app.game
    g.place, g.pending, g.boat, g.visited = "five_finger", "rapids", True, ["winnipeg", "five_finger"]
    g.supplies["food"] = 1000
    app.set_screen(screens.JourneyScreen(app))
    app.show([engine.Message("Five Finger Rapids!", "How?",
                             [("pilot", "x")] + engine.rapids_choices())])
    key = next(b.key for b in app.popups[0].buttons if "steer" in b.label)
    click(app, key)
    assert isinstance(app.screen, RapidsScreen) and g.pending == "rapids"
    app.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, unicode=""))
    assert app.popups and app.popups[0].title == "Menu"       # Esc: save and quit is there
    app.close_popup()
    run = app.screen.scene.run
    run.travelled = run.setup.length - 1
    app.screen.scene.step(0.1)
    app.screen.layout()
    app.draw()
    click(app, "rapids:done")
    assert isinstance(app.screen, screens.JourneyScreen) and not g.pending
    assert app.popups[0].title in ("Whoosh!", "Crash!", "Wrecked!")


def test_finished_games_are_not_continued(app, tmp_path):
    g = autoplay.play("white_pass", 0)
    state.save(g, tmp_path / "save.json")
    app.set_screen(screens.TitleScreen(app))
    assert not next(b for b in app.screen.buttons if b.key == "continue").enabled


def test_a_lost_game_shows_the_end(app):
    start(app)
    click(app, "leave")
    for p in app.game.party:
        p.health = 1
    app.game.supplies["food"] = 0
    click(app, "rest")
    while app.popups:
        click(app, app.popups[0].buttons[0].key)
    assert isinstance(app.screen, screens.EndScreen) and app.game.over == "lost"
    assert [gr.name for gr in app.game.graves] == ["Ada", "Ben", "Cora"]


def on_to_the_mountains(app):
    """At Calgary, the Rockies' cut-scene already seen."""
    g = app.game
    g.place, g.visited, g.scenes = "calgary", g.visited + ["calgary"], ["winnipeg", "rockies"]
    app.screen.layout()


# ---- sounds (the dummy audio driver plays them to nowhere; audio.played lists them) ----
def test_the_train_goes_toot_toot(app):
    start(app)
    assert "popup" in app.audio.played                  # the Winnipeg pop-up
    click(app, "food+10")
    click(app, "buy")
    assert app.audio.played[-1] == "coins"
    on_to_the_mountains(app)                       # a two-day train ride, no stops
    click(app, "go:ashcroft")
    assert app.audio.played[-1] == "train_leave"
    click(app, "keep")
    app.frame([])
    assert app.audio.looping == "train" and not app.popups     # chugging along
    for _ in range(40):
        if app.game.place == "ashcroft":
            break
        if app.popups:
            click(app, "popup:0")
        app.frame([])
    assert app.game.place == "ashcroft"
    assert "train_arrive" in app.audio.played
    app.frame([])
    assert app.audio.looping is None                    # the station is quiet


def test_one_day_of_walking_sounds_then_stops(app, monkeypatch):
    start(app)
    g = app.game
    g.place, g.leg, g.visited = None, ("dyea", "chilkoot"), ["winnipeg", "dyea"]
    g.supplies["food"] = 2000
    g.scenes = ["golden_stairs"]                        # (the cut-scene was seen)
    app.set_screen(screens.JourneyScreen(app))
    click(app, "travel")
    while app.popups:
        click(app, "popup:0")
    app.frame([])
    assert app.audio.looping == "climb"
    monkeypatch.setattr(screens.JourneyScreen, "TRAVEL_SOUND_MS", -1)
    app.screen.sound_until = 0
    app.frame([])
    assert app.audio.looping is None


def test_the_diary_rustles(app):
    start(app)
    click(app, "leave")
    click(app, "diary")
    assert app.audio.played[-1] == "page"
    click(app, "tab:stories")
    assert list(app.audio.played).count("page") == 2


def test_m_turns_the_sound_off_but_still_types_in_names(app):
    m = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_m)
    click(app, "new")
    app.handle(m)
    type_text(app, "Sam")
    assert not app.audio.muted and app.screen.fields[0].value == "Sam"
    app.screen.fields[0].value = "Ada"
    click(app, "start")
    click(app, "popup:0")
    click(app, "leave")
    app.handle(m)
    assert app.audio.muted
    app.draw()                                          # shows "sound off (M)"
    app.handle(m)
    assert not app.audio.muted


def test_music_for_the_title_the_journey_and_the_end(app):
    app.frame([])
    assert app.audio.playing_music == "title"
    start(app)
    app.frame([])
    assert app.audio.playing_music in ("title", "prairie")     # fading over to the prairie
    assert app.audio._music == "prairie"
    click(app, "leave")
    app.game.over, app.game.ending = "home", "We went home."
    app.check_over()
    app.frame([])
    assert isinstance(app.screen, screens.EndScreen) and app.audio._music == "ending"
    click(app, "title")
    app.frame([])
    assert app.audio._music == "title"


def test_settings_from_the_esc_menu(app):
    start(app)
    click(app, "leave")
    app.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    click(app, "popup:1")                     # Settings
    assert app.popups[0].title == "Settings"
    before = app.audio.music_volume
    click(app, "music-")
    assert app.audio.music_volume < before
    click(app, "text:large")
    app.draw()
    app.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    assert not app.popups                     # Esc closes it, back to the game
    app.menu()
    click(app, "popup:1")
    click(app, "settings:done")
    assert not app.popups and isinstance(app.screen, screens.JourneyScreen)


# ---- the graveside --------------------------------------------------------------------
def test_a_grave_with_words_on_the_stone(app):
    start(app)
    click(app, "leave")
    app.game.party[1].health = 1
    app.game.supplies["food"] = 0
    click(app, "rest")
    grave = next(p for p in app.popups if p.title == "In memory")
    while app.popups[0] is not grave:
        click(app, app.popups[0].buttons[0].key)
    assert grave.buttons[0].label == "Goodbye, Ben"
    m = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_m)
    grave.field.focus = True
    app.handle(m)                                   # M types, doesn't mute
    assert not app.audio.muted
    app.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    assert app.popups and app.popups[0] is grave    # a space is a space, not OK
    type_text(app, "A good friend")
    app.draw()                                      # the words show on the stone
    click(app, "grave:goodbye")
    g = app.game
    assert g.graves[0].name == "Ben" and g.graves[0].words == "A good friend"
    assert g.graves[0].where == "Winnipeg"
    assert g.diary[-1].text == 'On Ben\'s stone we wrote: "A good friend"' and g.diary[-1].mine
    assert state.load(app.save_path).graves[0].words == "A good friend"


def test_saying_goodbye_without_words(app):
    start(app)
    click(app, "leave")
    app.game.party[2].health = 1
    app.game.supplies["food"] = 0
    click(app, "rest")
    while app.popups:
        if app.popups[0].title == "In memory":
            app.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
        else:
            click(app, app.popups[0].buttons[0].key)
    assert app.game.graves[0].words == "" and not app.game.party[2].alive


# ---- party size -------------------------------------------------------------------------
def test_choose_2_to_5_travellers(app):
    click(app, "new")
    s = app.screen
    assert len(s.fields) == 3
    click(app, "remove")
    assert len(s.fields) == 2 and not next(b for b in s.buttons if b.key == "remove").enabled
    for _ in range(3):
        click(app, "add")
    assert len(s.fields) == 5 and not next(b for b in s.buttons if b.key == "add").enabled
    assert s.fields[-1].focus                       # type the new name straight away
    for f, name in zip(s.fields, ["Ada", "Ben", "Cora", "Dan", "Eve"]):
        f.value = name
    click(app, "start")
    g = app.game
    assert [p.name for p in g.party] == ["Ada", "Ben", "Cora", "Dan", "Eve"]
    from dobrowney.games.klondike import world
    assert g.money == world.start_money(5)
    click(app, "popup:0")
    click(app, "leave")
    app.draw()                                       # five travellers fit on the screen
    keys = [b.key for b in app.screen.buttons]
    assert "go:brandon" in keys and "diary" in keys


def test_the_map_shows_a_close_up_or_the_whole_journey(app):
    from dobrowney.games.klondike import regions
    start(app)
    click(app, "leave")
    s = app.screen
    assert s.map.region.key == "prairie" and s.map.picture("prairie") is not None
    click(app, "map")                                   # "Whole map"
    assert app.map_whole and s.map.region is regions.WHOLE
    assert next(b for b in s.buttons if b.key == "map").label == "Close-up"
    click(app, "diary")
    click(app, "back")                                  # still the whole journey
    assert app.screen.map.region is regions.WHOLE
    click(app, "map")
    assert app.screen.map.region.key == "prairie"


def test_the_train_scene_with_the_map_one_click_away(app):
    start(app)
    click(app, "food+10")
    click(app, "buy")
    on_to_the_mountains(app)                       # a two-day train ride, no stops
    click(app, "go:ashcroft")
    click(app, "keep")
    s = app.screen
    assert s.showing_scene()
    keys = [b.key for b in s.buttons]
    assert "scene" in keys and "map" not in keys          # no "Whole map" on the scene
    app.frame([])                                         # one day of two
    assert s.scene.kind == "train"
    click(app, "scene")                                   # "Show the map"
    assert app.prefer_map and not s.showing_scene()
    assert {"scene", "map"} <= {b.key for b in s.buttons}
    assert next(b for b in s.buttons if b.key == "scene").label == "Show the scene"
    click(app, "scene")
    assert s.showing_scene()
    for _ in range(40):                                   # to Ashcroft: the map again
        if app.game.place == "ashcroft":
            break
        if app.popups:
            click(app, "popup:0")
        app.frame([])
    assert app.game.place == "ashcroft" and not app.screen.showing_scene()
    assert "map" in {b.key for b in app.screen.buttons}


def test_a_cut_scene_plays_through_then_the_news(app):
    from dobrowney.games.klondike import cutscenes, voices
    app.fast_scenes = False
    start(app)
    click(app, "food+10")
    click(app, "buy")
    app.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1,
                                  pos=app.screen.button("go:brandon").rect.center))
    s = app.screen
    assert isinstance(s, CutsceneScreen) and s.scene.key == "winnipeg"
    assert app.game.scenes == ["winnipeg"]               # saved: it won't play again
    assert not s.buttons and not app.popups
    for e in (pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(640, 360)),
              pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE, unicode=" ")):
        app.handle(e)                                    # can't be skipped
    assert app.screen is s
    app.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, unicode=""))
    assert app.popups and app.popups[0].title == "Menu"  # Esc: the menu, and it waits
    t = s.t
    app.frame([])
    assert s.t == t
    app.close_popup()
    surf = pygame.Surface((1280, 720))
    while app.screen is s:
        s.advance(0.25)
        if app.screen is s:
            s.draw(surf)
    assert voices.line("scene_winnipeg") in app.audio.spoken
    assert s.t >= cutscenes.SCENES["winnipeg"].secs
    assert isinstance(app.screen, screens.JourneyScreen)
    assert app.game.leg == ("winnipeg", "brandon")
    click(app, "keep")                                   # on with the journey
    app.frame([])
    assert not isinstance(app.screen, CutsceneScreen)


def test_dawson_choices_come_after_its_cut_scene(app):
    start(app)
    g = app.game
    g.place, g.leg, g.visited = None, ("fort_selkirk", "dawson"), ["winnipeg", "fort_selkirk"]
    g.boat = True
    g.supplies["food"] = 2000
    g.km_done = g.current_leg().km - 1                  # one more day to Dawson
    app.fast_scenes = False
    app.set_screen(screens.JourneyScreen(app))
    click(app, "travel")
    assert g.place == "dawson" and isinstance(app.screen, CutsceneScreen)
    assert not app.popups                                # the news waits for the pictures
    app.screen.finish()
    assert isinstance(app.screen, screens.JourneyScreen)
    assert app.popups and app.popups[-1].title == "Dawson City!"


def to_the_creeks(app):
    from dobrowney.games.klondike.ui.goldfields import GoldfieldsScreen
    start(app)
    g = app.game
    g.place, g.leg, g.visited = "dawson", None, ["winnipeg", "dawson"]
    g.supplies.update(tools=1, food=3000)
    g.day = date(1898, 7, 1)
    g.pending = "dawson"
    g.scenes = ["dawson"]                               # (its cut-scene was seen)
    app.set_screen(screens.JourneyScreen(app))
    app.show([engine_message("Dawson City!", engine.dawson_choices(g))])
    click(app, "popup:0")                                # "Work a gold claim"
    assert isinstance(app.screen, GoldfieldsScreen) and g.mine
    click(app, "popup:0")                                # the creeks: OK
    return app.screen


def engine_message(title, choices):
    return engine.Message(title, "How will you strike it rich?", choices)


def click_claim(app, cid):
    from dobrowney.games.klondike import goldfields as gf
    c = gf.CLAIMS[cid]
    pos = app.screen.map.at(c.x, c.y)
    app.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))
    assert app.screen.selected == cid


def test_prospect_stake_and_work_a_claim_by_clicking(app):
    from dobrowney.games.klondike import goldfields as gf
    from dobrowney.games.klondike.ui.goldfields import GoldfieldsScreen, PanScreen
    s = to_the_creeks(app)
    g = app.game
    click_claim(app, "bonanza:3")                        # taken: no test holes, no staking
    assert not s.button("quick").enabled and not s.button("stake").enabled
    click_claim(app, "bonanza:8:L")                      # a bench: open
    click(app, "quick")
    assert len(gf.tests(g, "bonanza:8:L")) == 1
    assert app.popups[0].title == "Test hole"
    click(app, "popup:0")
    click_claim(app, "bonanza:20")
    click(app, "pan")                                    # pan it yourself
    assert isinstance(app.screen, PanScreen)
    app.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RIGHT, unicode=""))
    for _ in range(40 * 30):
        app.screen.scene.step(1 / 30)
        if app.screen.scene.pan.done:
            break
    app.screen.layout()
    app.draw()
    click(app, "pan:done")
    assert isinstance(app.screen, GoldfieldsScreen) and gf.tests(g, "bonanza:20")
    click(app, "stake")
    while app.popups:
        click(app, "popup:0")
    assert gf.staked_by(g, "bonanza:20") == "Ada"
    click(app, "start")
    while app.popups:
        click(app, "popup:0")
    assert gf.season_on(g)
    click(app, "helpers")
    assert g.mine["helpers"] == 1
    click(app, "helpers")
    click(app, "helpers")
    click(app, "helpers")
    assert g.mine["helpers"] == 0
    plan = ["sluice"] + ["dig"] * 6 + ["wash"] + ["dig"] * 3 + ["wash"] * 4
    for act in plan:
        if isinstance(app.screen, screens.EndScreen):
            break
        while app.popups:
            click(app, choice_for(app))
        if isinstance(app.screen, screens.EndScreen):
            break
        b = app.screen.button(act)
        click(app, act if b.enabled else "dig" if app.screen.button("dig").enabled else "rest")
    while app.popups:
        click(app, "popup:0")
    assert isinstance(app.screen, screens.EndScreen) and g.over == "won"
    assert "ounces" in g.ending


def test_the_creeks_after_continuing_a_saved_game(app, tmp_path):
    from dobrowney.games.klondike.ui.goldfields import GoldfieldsScreen
    to_the_creeks(app)
    app.save()
    app.to_title()
    click(app, "continue")
    assert isinstance(app.screen, GoldfieldsScreen)
    app.draw()


# ---- working for wages (#36) ----------------------------------------------------------------
def to_work(app, food=3000):
    start(app)
    g = app.game
    g.place, g.leg, g.visited = "dawson", None, ["winnipeg", "dawson"]
    g.supplies.update(tools=1, food=food)
    g.day = date(1898, 7, 1)
    g.pending = "dawson"
    g.scenes = ["dawson"]
    app.set_screen(screens.JourneyScreen(app))
    app.show([engine_message("Dawson City!", engine.dawson_choices(g))])
    click(app, "popup:1")                                # "Work for wages"
    assert isinstance(app.screen, WagesScreen) and g.work
    assert app.popups[0].title == "Work for wages"
    click(app, "popup:0")
    return app.screen


def test_work_a_season_for_wages_by_clicking(app):
    to_work(app, food=200)
    g = app.game
    app.draw()
    click(app, "shovel")
    assert g.work["week"] == 2 and app.popups[0].title.startswith("Week 1")
    while app.popups:
        click(app, "popup:0")
    assert app.screen.button("cabins").enabled and len(g.work["book"]) == 1
    for job in ["freight", "town", "cabins", "rest", "wood"] + ["shovel"] * 6:
        if isinstance(app.screen, screens.EndScreen):
            break
        while app.popups:
            click(app, choice_for(app))
        click(app, job if app.screen.button(job).enabled else "rest")
    while app.popups:
        click(app, "popup:0")
    assert isinstance(app.screen, screens.EndScreen) and g.over == "won"
    assert "take home" in g.ending and len(g.work["book"]) == 12
    assert g.work["food"] > 0                            # their own food ran out: they bought it


def test_stack_the_firewood_yourself(app):
    to_work(app)
    g = app.game
    click(app, "wood_stack")
    assert isinstance(app.screen, StackScreen)
    scene = app.screen.scene
    for _ in range(80):                                  # lay logs from the left, by keys
        if scene.stack.done:
            break
        st = scene.stack
        col = min((c for c in range(st.cols - st.current + 1) if st.landing(c) is not None),
                  key=lambda c: (st.landing(c), c))
        scene.cursor = col + (st.current - 1) // 2
        app.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE, unicode=" "))
    assert scene.stack.done and scene.stack.score() > 0.8
    app.screen.layout()
    app.draw()
    click(app, "stack:done")
    assert isinstance(app.screen, WagesScreen) and g.work["book"][0]["job"] == "wood"
    assert "so neat" in app.popups[0].body


def test_the_wage_screen_after_continuing_a_saved_game(app):
    to_work(app)
    click(app, "rest")
    app.save()
    app.to_title()
    click(app, "continue")
    assert isinstance(app.screen, WagesScreen) and app.game.work["week"] == 2
    app.draw()
    app.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, unicode=""))
    assert app.popups[0].title == "Menu"


# ---- running a business (#37) ------------------------------------------------------------------
def to_business(app, kind, food=0, money=500.0):
    from dobrowney.games.klondike import business as biz
    from dobrowney.games.klondike.ui.business import BusinessScreen
    start(app)
    g = app.game
    g.place, g.leg, g.visited = "dawson", None, ["winnipeg", "dawson"]
    g.supplies.update(tools=1, food=food)
    g.day, g.money = date(1898, 8, 1), money
    g.pending = "dawson"
    g.scenes = ["dawson"]
    app.set_screen(screens.JourneyScreen(app))
    app.show([engine_message("Dawson City!", engine.dawson_choices(g))])
    click(app, "popup:2")                                # "Open a business"
    assert app.popups[0].title == "Open a business"
    click(app, f"popup:{list(biz.KINDS).index(kind)}")
    assert isinstance(app.screen, BusinessScreen) and g.shop["kind"] == kind
    assert app.popups[0].title == "Open for business!"
    click(app, "popup:0")
    return app.screen


def test_run_a_bakery_for_a_season_by_clicking(app):
    from dobrowney.games.klondike import business as biz
    to_business(app, "bakery", food=600)
    g = app.game
    price = g.shop["price"]
    click(app, "price+")
    click(app, "price+")
    assert g.shop["price"] == pytest.approx(price + 2 * biz.price_step(g))
    click(app, "price-")
    stock = g.shop["stock"]
    click(app, "buy")
    assert g.shop["stock"] == stock + biz.STOCK_LOT
    click(app, "popup:0")
    click(app, "open")
    assert g.shop["week"] == 2 and app.popups[0].title.startswith("Week 1")
    for _ in range(200):
        if isinstance(app.screen, screens.EndScreen):
            break
        if app.popups:
            click(app, choice_for(app))
            continue
        s = app.screen
        if any(p.health < 50 for p in g.living):
            click(app, "rest")
        elif s.button("open").enabled:
            click(app, "open")
        else:
            click(app, "buy")
    assert isinstance(app.screen, screens.EndScreen) and g.over == "won"
    assert "profit" in g.ending.lower() or "lost" in g.ending


@pytest.mark.parametrize("kind", ["laundry", "store", "roadhouse", "newspaper"])
def test_serve_the_busy_hour_yourself(app, kind):
    from dobrowney.games.klondike.ui.business import BusinessScreen, ServeScreen
    to_business(app, kind, food=600 if kind != "laundry" else 0)
    g = app.game
    click(app, "serve")
    assert isinstance(app.screen, ServeScreen)
    scene = app.screen.scene
    for _ in range(30 * 62):                             # serve everyone, by the number keys
        scene.step(1 / 30)
        for c in list(scene.counter.customers):
            if c.waited > 1.0:
                n = [k for k, _ in scene.theme.goods].index(c.want)
                app.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_1 + n, unicode=str(n + 1)))
        if scene.counter.done:
            break
    app.screen.layout()
    app.draw()
    click(app, "serve:done")
    assert isinstance(app.screen, BusinessScreen) and g.shop["week"] == 2
    assert g.shop["book"][0]["sold"] > 0


def test_close_the_business_and_work_for_wages(app):
    to_business(app, "laundry")
    click(app, "give_up")
    assert app.popups[0].title == "Close the business?"
    click(app, "popup:1")                                # no: keep it open
    assert app.game.shop
    click(app, "give_up")
    click(app, "popup:0")
    assert isinstance(app.screen, WagesScreen) and app.game.work["week"] == 1
    assert app.popups[0].title == "Closed"


def test_the_shop_after_continuing_a_saved_game(app):
    from dobrowney.games.klondike.ui.business import BusinessScreen
    to_business(app, "newspaper")
    click(app, "open")
    app.save()
    app.to_title()
    click(app, "continue")
    assert isinstance(app.screen, BusinessScreen) and app.game.shop["week"] == 2
    app.draw()


def test_choosing_a_business_is_asked_again_after_loading(app):
    start(app)
    g = app.game
    g.place, g.pending = "dawson", "business"
    app.save()
    app.to_title()
    click(app, "continue")
    while app.popups and app.popups[0].title == "Welcome back":
        click(app, "popup:0")
    labels = [b.label for b in app.popups[0].buttons]
    assert labels[0].startswith("A bakery") and labels[-1] == "Choose something else"


# ---- hunting yourself ---------------------------------------------------------------------
def test_a_hunting_trip_by_clicking(app):
    from dobrowney.core.hunting import Animal, SPECIES
    from dobrowney.games.klondike.ui.hunt import HuntScreen
    start(app)
    click(app, "leave")
    g = app.game
    g.place = "calgary"
    g.visited.append("calgary")
    app.set_screen(screens.JourneyScreen(app))
    food, bullets, day = g.supplies["food"], g.supplies["ammo"], g.day
    click(app, "hunt")
    assert app.popups[0].buttons[0].label.startswith("Go hunting yourself")
    click(app, "popup:0")
    assert isinstance(app.screen, HuntScreen)
    scene = app.screen.scene
    deer = Animal(SPECIES["deer"], scene.view_x + 640, 2, 1, 1)
    scene.hunt.animals.append(deer)
    x, y, w, h = deer.box()
    app.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1,
                                  pos=(int(x + w / 2 - scene.view_x), int(y + h / 2))))
    assert 70 <= scene.hunt.shot_lb <= 130 and "shot" in app.audio.played
    app.frame([])
    app.draw()
    click(app, "hunt:stop")                              # back to camp early
    app.frame([])
    app.draw()                                           # the summary
    click(app, "hunt:done")
    assert isinstance(app.screen, screens.JourneyScreen)
    assert g.supplies["ammo"] == bullets - 1 and g.day > day
    assert g.supplies["food"] >= food + 70 - 20          # the deer, less a day's eating
    assert "deer" in g.diary[-1].text


def test_without_bullets_only_the_quick_hunt(app):
    start(app)
    click(app, "leave")
    app.game.supplies["ammo"] = 0
    app.game.place = "calgary"
    app.set_screen(screens.JourneyScreen(app))
    click(app, "hunt")
    labels = [b.label for b in app.popups[0].buttons]
    assert not any(l.startswith("Go hunting") for l in labels) and "no bullets" in app.popups[0].body
    assert labels[0] == "Go fishing yourself"            # fishing needs no bullets
    day = app.game.day
    click(app, f"popup:{labels.index('Let the others hunt and fish (quick)')}")
    assert app.game.day > day                            # a day of hunting went by


def test_the_esc_menu_pauses_the_hunt(app):
    from dobrowney.games.klondike.ui.hunt import HuntScreen
    start(app)
    click(app, "leave")
    app.game.place = "calgary"
    app.set_screen(HuntScreen(app))
    left = app.screen.scene.hunt.time_left
    app.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    app.screen.ticks -= 5000                             # 5 seconds pass with the menu open
    app.frame([])
    assert app.screen.scene.hunt.time_left == left


# ---- voices --------------------------------------------------------------------------------
def test_people_speak_and_stop_when_you_leave(app):
    from dobrowney.games.klondike import voices
    start(app)
    click(app, "leave")
    click(app, "talk")
    click(app, "talk:clerk")
    assert app.audio.spoken[-1] == voices.person_clip("clerk") and app.audio.speaking
    click(app, "done")
    assert not app.audio.speaking


def test_a_popup_speaks_its_line_while_shown(app):
    from dobrowney.games.klondike import voices
    from dobrowney.games.klondike.engine import Message
    start(app)
    click(app, "leave")
    app.show([Message("The Mounties", "...", voice=voices.line("mounties_ok"))])
    app.draw()
    assert app.audio.spoken[-1] == voices.line("mounties_ok") and app.audio.speaking
    click(app, "popup:0")
    assert not app.audio.speaking


def test_voices_volume_in_settings(app):
    start(app)
    click(app, "leave")
    app.menu()
    click(app, "popup:1")
    before = app.audio.voice_volume
    click(app, "voices-")
    assert app.audio.voice_volume < before


# ---- portraits ---------------------------------------------------------------------------
def test_choose_your_travellers_pictures(app):
    from dobrowney.games.klondike import portraits
    click(app, "new")
    s = app.screen
    before = list(s.pics)
    click(app, "pic>:1")
    click(app, "pic<:0")
    assert s.pics[1] == portraits.step_in_set(before[1], 1)
    assert s.pics[0] == portraits.step_in_set(before[0], -1)
    for f, name in zip(s.fields, ["Ada", "Ben", "Cora"]):
        f.value = name
    click(app, "start")
    assert [p.portrait for p in app.game.party] == s.pics


def test_click_a_face_to_see_the_faces_bigger(app):
    from dobrowney.games.klondike import portraits
    from dobrowney.games.klondike.ui import pictures
    click(app, "new")
    s = app.screen
    s.fields[1].value = "Ben"
    gender, age, n = portraits.parts(s.pics[1])
    click(app, "pic:1")                                  # the small picture
    picker = app.popups[0]
    assert picker.title == "Choose a face for Ben"
    faces = [b for b in picker.buttons if b.key.startswith("face:") and b.key != "face:keep"]
    assert [f.pic for f in faces] == [portraits.in_set(gender, age, k)
                                      for k in range(1, portraits.PER_SET + 1)]
    assert all(f.rect.size == (160, 200) for f in faces)      # full size: nothing scaled
    assert [f.selected for f in faces] == [k == n for k in range(1, portraits.PER_SET + 1)]
    for f in faces:                                      # the pictures are really there
        assert pictures.portrait(f.pic, f.rect.size) is not None
    other = n % portraits.PER_SET + 1
    click(app, f"face:{other}")
    assert not app.popups
    assert s.pics[1] == portraits.in_set(gender, age, other)
    assert s.button("pic:1").pic == s.pics[1]           # the small picture changed too
    click(app, "pic:0")                                  # "Keep this one" changes nothing
    before = list(s.pics)
    click(app, "face:keep")
    assert not app.popups and s.pics == before
    click(app, "pic:0")                                  # and Esc just closes it
    app.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, mod=0, unicode=""))
    assert not app.popups and s.pics == before


def test_the_names_screen_words_fit(app):
    from dobrowney.core import widgets as w
    click(app, "new")
    line = ("2 to 5 travellers. The first one is you, the diary keeper. Click a box to "
            "change it, or a face to see it bigger.")
    assert w.font(19).size(line)[0] < screens.W - 40


def test_create_travellers_with_professions(app):
    from dobrowney.games.klondike import professions, portraits
    click(app, "new")
    s = app.screen
    click(app, "job:0")                                  # Profession? -> Carpenter
    assert s.details[0]["profession"] == "carpenter"
    assert s.button("job:0").label == "Carpenter"
    click(app, "gender:1")
    click(app, "age:1")
    gender, age, _ = portraits.parts(s.pics[1])
    assert (gender, age) == (s.details[1]["gender"], s.details[1]["age"])
    click(app, "home:2")
    assert s.details[2]["hometown"] == professions.HOMETOWNS[1]
    click(app, "make:2")
    assert s.fields[2].value and s.details[2]["profession"] in professions.PROFESSIONS
    s.fields[0].value, s.fields[1].value = "Ada", "Ben"
    app.draw()
    click(app, "start")
    g = app.game
    assert g.party[0].profession == "carpenter" and g.party[2].name == s.fields[2].value
    assert g.money == professions.start_money(s.details)


def test_make_them_all_for_me(app):
    click(app, "new")
    click(app, "add")
    click(app, "make_all")
    s = app.screen
    assert all(f.value for f in s.fields) and len({f.value for f in s.fields}) == 4
    click(app, "start")
    assert all(p.profession for p in app.game.party)


def test_a_companion_joins_from_the_talk_screen_and_stays_behind_later(app):
    start(app)
    g = app.game
    g.place, g.visited = "vancouver", ["winnipeg", "vancouver"]
    app.set_screen(screens.JourneyScreen(app))
    click(app, "talk")
    click(app, "talk:mabel")
    assert voices.line("companion_mabel") in app.audio.spoken
    app.draw()
    click(app, "join:mabel")
    while app.popups:
        click(app, "popup:0")
    assert g.party[-1].name == "Mabel Quinn"
    assert "talk:mabel" not in {b.key for b in app.screen.buttons}
    click(app, "talk:Mabel Quinn")
    app.draw()
    click(app, "part:Mabel Quinn")
    while app.popups:
        click(app, "popup:0")
    assert len(g.party) == 3


def test_people_and_the_mounties_have_faces(app):
    from dobrowney.games.klondike import portraits, voices
    from dobrowney.games.klondike.engine import Message
    from dobrowney.games.klondike.ui import pictures
    start(app)
    click(app, "leave")
    click(app, "talk")
    click(app, "talk:clerk")
    assert pictures.portrait(portraits.person("clerk"), (128, 160)) is not None
    click(app, "done")
    app.show([Message("The Mounties", "...", voice=voices.line("mounties_ok"),
                      portrait=portraits.SPEAKERS["mountie"])])
    app.draw()
    assert app.popups[0].portrait == "people/mountie_wp"


def test_a_fishing_trip_by_clicking(app):
    from dobrowney.core import fishing as F
    from dobrowney.games.klondike.ui.hunt import FishScreen
    start(app)
    click(app, "leave")
    g = app.game
    g.place, food, day = "calgary", g.supplies["food"], g.day
    app.set_screen(screens.JourneyScreen(app))
    click(app, "hunt")
    click(app, f"popup:{[b.label for b in app.popups[0].buttons].index('Go fishing yourself')}")
    assert isinstance(app.screen, FishScreen)
    scene = app.screen.scene
    app.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(800, 450)))   # cast
    assert scene.game.state == "casting"
    f = F.Fish(F.SPECIES["pike"], 700, 450, 0, 6, 1)          # a pike takes the bait
    scene.game.fish, scene.game.hooked, scene.game.state = [f], f, "bite"
    app.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(800, 450)))   # strike
    assert scene.game.state == "fighting"
    reel = True
    for _ in range(30 * 20):                                  # reel in, carefully
        reel = scene.game.tension < (0.85 if reel else 0.6)
        scene.step(1 / 30, (800, 450), pressed=reel)
        if scene.game.state != "fighting":
            break
    assert scene.game.bag == {"pike": 1} and "splash" in app.audio.played
    app.draw()
    click(app, "fish:stop")
    app.frame([])
    click(app, "fish:done")
    assert isinstance(app.screen, screens.JourneyScreen) and g.day > day
    assert g.supplies["food"] >= food + 6 - 10 and "pike" in g.diary[-1].text


@pytest.mark.parametrize("trip", ["hunt", "fish"])
def test_trips_survive_every_kind_of_event(app, trip):
    """Real play sends mouse movements, button releases and keys too (it crashed once)."""
    from dobrowney.games.klondike.ui.hunt import FishScreen, HuntScreen
    start(app)
    click(app, "leave")
    app.game.place = "calgary"
    app.set_screen((HuntScreen if trip == "hunt" else FishScreen)(app))
    events = [pygame.event.Event(pygame.MOUSEMOTION, pos=(700, 400), rel=(5, 5), buttons=(0, 0, 0)),
              pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(800, 450)),
              pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=(800, 450)),
              pygame.event.Event(pygame.KEYDOWN, key=pygame.K_LEFT),
              pygame.event.Event(pygame.KEYUP, key=pygame.K_LEFT),
              pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=1),
              pygame.event.Event(pygame.TEXTINPUT, text="a")]
    for _ in range(30):
        app.frame(events)
    assert app.running


# ---- the train's stops (#9) ----------------------------------------------------------------
def ride_to(app, stop):
    click(app, f"go:{stop}")
    click(app, "keep")
    for _ in range(10):
        app.frame([])
    assert app.game.place == stop
    while app.popups:
        labels = [b.label for b in app.popups[0].buttons]
        click(app, f"popup:{labels.index('No, thank you') if 'No, thank you' in labels else 0}")


def test_talk_shop_and_a_quiz_at_the_train_stops(app):
    from dobrowney.games.klondike import train
    start(app)
    click(app, "food+10")
    click(app, "buy")
    ride_to(app, "brandon")
    click(app, "talk")
    assert {"talk:conductor", "talk:homesteader"} <= {b.key for b in app.screen.buttons}
    click(app, "talk:conductor")
    assert voices.person_clip("conductor") in app.audio.spoken
    assert "conductor" in app.game.stories                 # warned about swindlers
    click(app, "done")
    click(app, "shop")                                     # a few things for the trip
    click(app, "food+")
    click(app, "buy")
    ride_to(app, "regina")
    click(app, "guide")                                    # the guidebook quiz
    g = app.game
    for _ in range(3):
        assert app.popups[0].title.startswith("The guidebook says")
        tip = train.TIPS[g.guide["tips"][g.guide["at"]]]
        click(app, "popup:0" if tip.good else "popup:1")
        assert app.popups[0].title == "Right!"
        click(app, "popup:0")
    assert app.popups[0].title == "The end of the guidebook" and "3 out of 3" in app.popups[0].body
    click(app, "popup:0")
    assert "guide" not in {b.key for b in app.screen.buttons}
    click(app, "talk")
    click(app, "talk:clara")                               # a companion on the train
    assert voices.line("companion_clara") in app.audio.spoken
    click(app, "join:clara")
    click(app, "popup:0")
    assert g.party[-1].name == "Clara Holt" and g.party[-1].profession == "reporter"
    click(app, "done")
    ride_to(app, "medicine_hat")
    click(app, "talk")
    click(app, "talk:lunch")
    click(app, "done")
    ride_to(app, "calgary")
    assert g.flag("conman")


def test_a_question_on_the_train_is_asked_again_after_loading(app, tmp_path):
    g = state.new_game(["A", "B", "C"])
    g.place, g.pending, g.money = "calgary", "conman", 300.0
    state.save(g, tmp_path / "save.json")
    app.set_screen(screens.TitleScreen(app))
    click(app, "continue")
    assert any(p.title == "A bargain?" for p in app.popups)
    while app.popups:
        labels = [b.label for b in app.popups[0].buttons]
        click(app, f"popup:{labels.index('No, thank you') if 'No, thank you' in labels else 0}")
    assert not app.game.pending and app.game.money == 300.0
