import pytest


@pytest.fixture(autouse=True)
def private_settings(tmp_path, monkeypatch):
    """No test may read or change the real ~/.local/share/dobrowney-games/settings.json."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg"))
    yield
    from dobrowney.core import widgets
    widgets.set_text_size("normal")
