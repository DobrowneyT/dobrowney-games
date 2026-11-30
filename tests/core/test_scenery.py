"""The moving scenery: layers that tile without seams, weather, day and night."""
import os

os.environ["SDL_VIDEODRIVER"] = "dummy"

import pygame  # noqa: E402

from dobrowney.core.scenery import Layer, Sky, Weather  # noqa: E402


def picture(w=50, h=10):
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    s.fill((200, 0, 0, 255), (0, 0, 10, h))       # a red stripe on the left only
    return s


def shot(layer, travelled, w=120):
    surf = pygame.Surface((w, 10), pygame.SRCALPHA)
    layer.draw(surf, surf.get_rect(), 0, travelled)
    return pygame.image.tobytes(surf, "RGBA")


def test_a_layer_repeats_after_two_pictures():
    layer = Layer(picture(), speed=1.0)
    assert layer.tile.get_width() == 100           # the picture and its mirror
    assert shot(layer, 0) == shot(layer, 100) == shot(layer, 200)
    assert shot(layer, 0) != shot(layer, 30)


def test_slow_layers_move_less():
    far = Layer(picture(), speed=0.5)
    assert shot(far, 200) == shot(far, 0)          # 200 travelled = 100 for this layer
    assert shot(far, 60) == shot(Layer(picture(), 1.0), 30)


def test_a_layer_stays_inside_its_rectangle():
    surf = pygame.Surface((300, 10), pygame.SRCALPHA)
    Layer(picture(), 1.0).draw(surf, pygame.Rect(100, 0, 100, 10), 0, 0)
    assert surf.get_at((50, 5)).a == 0 and surf.get_at((250, 5)).a == 0
    assert surf.get_at((105, 5)) == (200, 0, 0, 255)


def test_day_and_night():
    sky = Sky(pygame.Rect(0, 0, 200, 100))
    seen = []
    for _ in range(int(Sky.CYCLE)):
        sky.update(1.0)
        seen.append(sky.night)
        sky.draw(pygame.Surface((200, 100)))
    assert min(seen) == 0 and max(seen) >= 0.95    # bright days, dark nights
    assert sum(n == 0 for n in seen) > len(seen) / 3   # mostly day


def test_rain_and_snow_fall_and_stay_in_the_picture():
    rect = pygame.Rect(10, 10, 200, 150)
    for kind in ("rain", "snow"):
        wx = Weather(rect, kind)
        start = [d[1] for d in wx.drops]
        wx.update(0.05, wind=-100)
        assert any(d[1] != y for d, y in zip(wx.drops, start))
        for _ in range(200):
            wx.update(0.05, wind=-100)
        assert all(0 <= d[0] < rect.w and 0 <= d[1] <= rect.h for d in wx.drops)
        wx.draw(pygame.Surface((300, 300)))
    clear = Weather(rect, "clear")
    assert clear.drops == []
    clear.set("snow")
    assert len(clear.drops) > 0
