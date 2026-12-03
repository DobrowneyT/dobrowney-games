"""A downloaded copy (#40) says when a newer version is on the downloads page."""
import os
import sys
import time

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame  # noqa: E402
import pytest  # noqa: E402

from dobrowney import version  # noqa: E402
from dobrowney.core import assets  # noqa: E402
from dobrowney.launchpad import app as lp, releases  # noqa: E402

from .test_launchpad import Runner, click  # noqa: E402


def test_version_tags_compare_as_numbers():
    assert version.parse("v1.2") == (1, 2) and version.parse("2") == (2,)
    assert version.parse("v1.2-beta") is None and version.parse(None) is None
    assert version.newer("v1.10", "v1.9") and version.newer("v2", "v1.9.9")
    assert not version.newer("v1.0", "v1") and not version.newer("v1.1", "v1.2")
    assert not version.newer("nonsense", "v1.0") and not version.newer("v1.1", "dev")


def answer(tag="v1.1", url="https://github.com/DobrowneyT/dobrowney-games/releases/tag/v1.1"):
    return lambda: {"tag_name": tag, "html_url": url}


def test_a_newer_release_is_found():
    c = releases.Checker("v1.0", answer())
    c.check()
    assert c.found == ("v1.1", "https://github.com/DobrowneyT/dobrowney-games/releases/tag/v1.1")
    assert c.banner() == "A new version (v1.1) is on the downloads page."
    c.hide()
    assert c.banner() == ""


@pytest.mark.parametrize("fetch", [
    answer("v1.0"),                                     # the same version
    answer("v0.9"),                                     # older
    lambda: {},                                         # a strange answer
    lambda: [],
    lambda: (_ for _ in ()).throw(OSError("offline")),  # no internet
])
def test_nothing_new_or_any_problem_says_nothing(fetch):
    c = releases.Checker("v1.0", fetch)
    c.check()
    assert c.found is None and c.banner() == ""


def test_only_github_pages_are_opened():
    c = releases.Checker("v1.0", answer(url="https://example.com/evil"))
    c.check()
    assert c.link == releases.PAGE


def test_the_check_runs_in_the_background_and_never_waits():
    gate = []

    def slow():
        while not gate:
            time.sleep(0.01)
        return {"tag_name": "v2"}
    c = releases.Checker("v1", slow)
    t0 = time.monotonic()
    c.start()
    assert time.monotonic() - t0 < 0.5 and c.found is None and c.thread.daemon
    gate.append(1)
    c.thread.join(2)
    assert c.found[0] == "v2"


def test_only_a_downloaded_copy_checks(monkeypatch):
    monkeypatch.setattr(version, "TAG", None)
    assert releases.for_this_copy() is None                  # from git: never
    monkeypatch.setattr(version, "TAG", "v1.0")
    assert releases.for_this_copy() is None                  # not frozen: never
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    assert releases.for_this_copy().current == "v1.0"


def test_the_downloaded_copy_starts_games_with_its_own_executable(monkeypatch):
    monkeypatch.delenv("DOBROWNEY_PLAY_DIR", raising=False)
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    assert lp.game_command("klondike", True) == [sys.executable, "klondike", "--window"]


def test_assets_are_found_inside_the_bundle(monkeypatch, tmp_path):
    assert assets.find_root() == assets.ROOT
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    assert assets.find_root() == tmp_path


class Pages:
    def __init__(self):
        self.opened = []

    def __call__(self, url):
        self.opened.append(url)
        return True


@pytest.fixture
def news(monkeypatch):
    monkeypatch.delenv("DOBROWNEY_PLAY_DIR", raising=False)
    checker = releases.Checker("v1.0", answer())
    pages = Pages()
    p = lp.Launchpad(window=True, runner=Runner(), release=checker, open_page=pages)
    checker.thread.join(2)
    p.pages = pages
    yield p
    pygame.quit()


def test_the_launch_pad_shows_the_news_and_opens_the_page(news):
    news.draw()
    keys = [b.key for b in news.banner_buttons()]
    assert keys == ["release:open", "release:no"]
    click(news, news.banner_buttons()[0].rect.center)
    assert news.pages.opened == [news.release.link] and not news.banner_buttons()


def test_not_now_hides_the_news(news):
    click(news, news.banner_buttons()[1].rect.center)
    assert not news.banner_buttons() and not news.pages.opened
    rect, _ = news.cards[0]
    click(news, rect.center)                                  # games still play
    assert news.runner.calls


def test_a_copy_from_git_never_checks(monkeypatch):
    monkeypatch.delenv("DOBROWNEY_PLAY_DIR", raising=False)
    p = lp.Launchpad(window=True, runner=Runner())
    assert p.release is None
    pygame.quit()
