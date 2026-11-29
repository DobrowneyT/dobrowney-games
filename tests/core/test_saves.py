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
