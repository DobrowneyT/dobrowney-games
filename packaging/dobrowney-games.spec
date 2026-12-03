# PyInstaller spec for the ready-to-run downloads (#40). Run from the repository:
#
#     pyinstaller --noconfirm packaging/dobrowney-games.spec
#
# Makes dist/"Dobrowney Games"/ (Windows), dist/"Dobrowney Games.app" (macOS) or
# dist/dobrowney-games/ (Linux, packed into a .deb by packaging/build-deb.sh): one folder
# with the launch pad, every game and every asset. The release workflow
# (.github/workflows/release.yml) runs it on each system when a version tag is pushed.
# PyInstaller is a build tool only: the games themselves still need nothing but Pygame.
import os
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

ROOT = Path(SPECPATH).parent
NAME = "Dobrowney Games" if sys.platform in ("win32", "darwin") else "dobrowney-games"
ICON = str(ROOT / "assets" / "launchpad" / "icon.png")       # converted with Pillow
VERSION = os.environ.get("DOBROWNEY_VERSION", "0.0")
sys.path.insert(0, str(ROOT))           # so collect_submodules finds the games

a = Analysis(
    [str(ROOT / "packaging" / "launch.py")],
    pathex=[str(ROOT)],
    datas=[(str(ROOT / "assets"), "assets")],
    hiddenimports=collect_submodules("dobrowney"),     # games are imported by name
    excludes=["tkinter", "numpy", "pytest", "tests", "tools"],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name=NAME, icon=ICON,
          console=False, upx=False)
coll = COLLECT(exe, a.binaries, a.datas, name=NAME, upx=False)
if sys.platform == "darwin":
    app = BUNDLE(coll, name=NAME + ".app", icon=ICON, version=VERSION,
                 bundle_identifier="io.github.dobrowneyt.dobrowney-games",
                 info_plist={"NSHighResolutionCapable": True,
                             "LSApplicationCategoryType": "public.app-category.educational-games"})
