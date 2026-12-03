#!/bin/bash
# Pack the Linux build (dist/dobrowney-games/, from packaging/dobrowney-games.spec) into a
# .deb for Ubuntu 24.04 / Linux Mint 22 and newer (#40):
#
#     packaging/build-deb.sh 1.0      ->  dist/dobrowney-games_1.0_amd64.deb
#
# It installs to /usr/lib/dobrowney-games, with `dobrowney-games` on the PATH and a menu
# entry. (install.sh's copy, from the source, lives in /opt/dobrowney-games instead.)
set -euo pipefail
VERSION="${1:?usage: $0 VERSION (e.g. 1.0)}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BUILD="$ROOT/dist/dobrowney-games"
[ -x "$BUILD/dobrowney-games" ] || { echo "build it first: pyinstaller packaging/dobrowney-games.spec"; exit 1; }
PKG="$(mktemp -d)/dobrowney-games"
trap 'rm -rf "$(dirname "$PKG")"' EXIT

install -d "$PKG/DEBIAN" "$PKG/usr/lib" "$PKG/usr/bin" "$PKG/usr/share/applications" \
           "$PKG/usr/share/icons/hicolor/128x128/apps"
cp -r "$BUILD" "$PKG/usr/lib/dobrowney-games"
ln -s ../lib/dobrowney-games/dobrowney-games "$PKG/usr/bin/dobrowney-games"
install -m 644 "$ROOT/assets/launchpad/icon.png" \
  "$PKG/usr/share/icons/hicolor/128x128/apps/dobrowney-games.png"
cat > "$PKG/usr/share/applications/io.github.dobrowneyt.dobrowney-games.desktop" <<'DESK'
[Desktop Entry]
Type=Application
Name=Dobrowney Games
Comment=Our own games, all in one place
Exec=/usr/bin/dobrowney-games
Icon=dobrowney-games
Terminal=false
Categories=Game;Education;
DESK
cat > "$PKG/DEBIAN/control" <<CTRL
Package: dobrowney-games
Version: $VERSION
Section: games
Priority: optional
Architecture: amd64
Maintainer: Dobrowney Games <https://github.com/DobrowneyT/dobrowney-games>
Installed-Size: $(du -sk "$PKG/usr" | cut -f1)
Homepage: https://github.com/DobrowneyT/dobrowney-games
Description: Original educational games for kids, and a launch pad that starts them
 Klondike Bound (the gold rush of 1897) and more to come: games that run fully
 offline. Everything (Python and Pygame too) is inside the package.
CTRL
chmod -R u=rwX,go=rX "$PKG"
chmod 755 "$PKG/usr/lib/dobrowney-games/dobrowney-games"
dpkg-deb --build --root-owner-group "$PKG" "$ROOT/dist/dobrowney-games_${VERSION}_amd64.deb"
