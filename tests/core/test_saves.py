from dobrowney.core import saves


def test_game_dir_is_per_game(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    assert saves.game_dir("klondike") == tmp_path / "dobrowney-games" / "klondike"


def test_old_folder_moves_once(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    (tmp_path / "old").mkdir()
    (tmp_path / "old" / "save.json").write_text("x")
    d = saves.game_dir("g", moved_from="old")
    assert (d / "save.json").read_text() == "x" and not (tmp_path / "old").exists()
    (tmp_path / "old").mkdir()                     # a stray old folder later is left alone
    saves.game_dir("g", moved_from="old")
    assert (tmp_path / "old").exists()


def test_no_old_folder_is_fine(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    assert not saves.game_dir("g", moved_from="nothing").exists()


def test_each_system_keeps_saves_in_its_usual_place(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.delenv("XDG_DATA_HOME", raising=False)
    monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
    assert saves.data_root("linux") == tmp_path / ".local" / "share" / "dobrowney-games"
    assert saves.data_root("win32") == tmp_path / "Roaming" / "dobrowney-games"
    assert saves.data_root("darwin") == (tmp_path / "Library" / "Application Support"
                                         / "dobrowney-games")
    monkeypatch.delenv("APPDATA")
    assert saves.data_home("win32") == tmp_path / "AppData" / "Roaming"


def test_settings_and_the_launch_pad_use_the_same_folder(monkeypatch, tmp_path):
    from dobrowney.core import settings
    from dobrowney.launchpad import app
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    root = tmp_path / "dobrowney-games"
    assert settings.default_path() == root / "settings.json"
    assert app.state_path() == root / "launchpad" / "state.json"
