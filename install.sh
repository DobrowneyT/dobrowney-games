#!/bin/bash
# install.sh: install or update Klondike Bound on a Linux Mint / Ubuntu computer.
#
#   sudo ./install.sh                 install for everyone (menu entry)
#   sudo ./install.sh --desktop NAME  also put an icon on NAME's desktop
#
# Everything runs offline once installed. Re-run after "git pull" to update.
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST=/opt/klondike-bound
DESKTOP_USER=""
while [ $# -gt 0 ]; do
  case "$1" in
    --desktop) DESKTOP_USER="${2:?--desktop needs a user name}"; shift 2 ;;
    *) echo "usage: sudo $0 [--desktop USER]"; exit 1 ;;
  esac
done
[ "$(id -u)" -eq 0 ] || { echo "run with sudo"; exit 1; }

# 1. packages (Pygame from the distribution; fonts for the old-paper look)
missing=()
for p in python3 python3-pygame fonts-dejavu-core; do
  dpkg -s "$p" >/dev/null 2>&1 || missing+=("$p")
done
if [ "${#missing[@]}" -gt 0 ]; then
  echo "== installing ${missing[*]}"
  apt-get install -y "${missing[@]}"
fi

# 2. the game, replaced as a whole so removed files don't linger
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
cp -r "$SRC/klondike_bound" "$SRC/data" "$tmp/"
find "$tmp" -name __pycache__ -prune -exec rm -rf {} +
rm -rf "$DEST.new"
install -d -m 755 "$DEST.new"
cp -r "$tmp"/. "$DEST.new/"
chmod -R u=rwX,go=rX "$DEST.new"
rm -rf "$DEST.old"
[ -d "$DEST" ] && mv "$DEST" "$DEST.old"
mv "$DEST.new" "$DEST"
rm -rf "$DEST.old"

cat > /usr/local/bin/klondike-bound <<'SH'
#!/bin/sh
# Klondike Bound launcher (installed by klondike-bound/install.sh)
cd /opt/klondike-bound && exec python3 -m klondike_bound "$@"
SH
chmod 755 /usr/local/bin/klondike-bound

desktop_entry() {
  cat <<'DESK'
[Desktop Entry]
Type=Application
Name=Klondike Bound
Comment=Winnipeg to the gold fields, 1897
Exec=klondike-bound
Icon=/opt/klondike-bound/data/icon.png
Terminal=false
Categories=Game;Education;
DESK
}
desktop_entry > /usr/share/applications/klondike-bound.desktop
chmod 644 /usr/share/applications/klondike-bound.desktop

# 3. optional desktop icon for one user
if [ -n "$DESKTOP_USER" ]; then
  home="$(getent passwd "$DESKTOP_USER" | cut -d: -f6)"
  [ -n "$home" ] || { echo "no such user: $DESKTOP_USER"; exit 1; }
  desk="$(runuser -u "$DESKTOP_USER" -- xdg-user-dir DESKTOP 2>/dev/null || echo "$home/Desktop")"
  install -d -o "$DESKTOP_USER" -g "$DESKTOP_USER" "$desk"
  desktop_entry > "$desk/klondike-bound.desktop"
  chown "$DESKTOP_USER:$DESKTOP_USER" "$desk/klondike-bound.desktop"
  chmod 755 "$desk/klondike-bound.desktop"
  # Xfce only runs desktop launchers it trusts
  runuser -u "$DESKTOP_USER" -- gio set "$desk/klondike-bound.desktop" metadata::trusted true 2>/dev/null || true
  echo "desktop icon: $desk/klondike-bound.desktop"
fi

PYGAME_HIDE_SUPPORT_PROMPT=1 python3 -c "import pygame" 2>/dev/null || { echo "WARNING: python3 can't import pygame"; exit 1; }
echo "installed Klondike Bound in $DEST; start it from the Games menu or with: klondike-bound --window"
