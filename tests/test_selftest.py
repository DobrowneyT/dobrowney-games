"""The build check (#40) works from the source too, starting a copy of itself."""
import subprocess
import sys


def test_the_self_test_passes_and_starts_a_copy(tmp_path):
    out = tmp_path / "result.txt"
    r = subprocess.run([sys.executable, "-m", "dobrowney", "--self-test", str(out)],
                       timeout=120)
    text = out.read_text()
    assert r.returncode == 0, text
    assert text.startswith("ok: klondike") and "starts games" in text


def test_a_failing_self_test_says_why(tmp_path, monkeypatch):
    from dobrowney import selftest
    from dobrowney.core import assets
    monkeypatch.setattr(assets, "ASSETS", tmp_path / "nowhere")
    out = tmp_path / "result.txt"
    assert selftest.main(str(out), child=False) == 1
    assert out.read_text().startswith("FAILED") and "icon.png" in out.read_text()


def test_the_release_build_files_agree():
    """The spec, the .deb script and the workflow name the same files."""
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    spec = (root / "packaging" / "dobrowney-games.spec").read_text()
    deb = (root / "packaging" / "build-deb.sh").read_text()
    flow = (root / ".github" / "workflows" / "release.yml").read_text()
    notes = (root / "packaging" / "release-notes.md").read_text()
    assert '"Dobrowney Games"' in spec and '"dobrowney-games"' in spec
    assert "dist/dobrowney-games/dobrowney-games" in flow and "dist/dobrowney-games" in deb
    for name in ("Windows", "macOS-Apple", "macOS-Intel"):
        assert f"name: {name}" in flow and f"Dobrowney-Games-VERSION-{name}.zip" in notes
    assert "dobrowney-games_VERSION_amd64.deb" in notes and "_amd64.deb" in deb
    assert "dobrowney/_release.py" in (root / ".gitignore").read_text()
