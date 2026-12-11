#!/usr/bin/env bash
# Install or update the Pip-Boy software on a Raspberry Pi - safe to run on a fresh Pi or an existing build.
#
#   curl -sSL https://raw.githubusercontent.com/SurvivorGrim/PipBoy-Pi5/main/install.sh | bash
#   (or, from a downloaded copy of the repository:  bash install.sh)
#
# Options:  --dir PATH   where the Pip-Boy lives (default: ~/PipBoy, as in the original README)
#           --no-apt     don't install system packages
#           --dry-run    show what would change, change nothing
set -euo pipefail

REPO="SurvivorGrim/PipBoy-Pi5"
BRANCH="main"
DIR="$HOME/PipBoy"
APT=1
DRY=""
while [ $# -gt 0 ]; do
    case "$1" in
        --dir) DIR="$2"; shift 2 ;;
        --no-apt) APT=0; shift ;;
        --dry-run) DRY="--dry-run"; shift ;;
        *) echo "Unknown option: $1"; exit 1 ;;
    esac
done

# 1. The new version: this copy of the repository if we're inside one, otherwise download it
# (Only when run as a file: piped in from curl there's no "here", and the current folder - often your home, with
# the installed PipBoy in it - must not be mistaken for the new version.)
here=""
if [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "${BASH_SOURCE[0]}" ]; then
    here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fi
if [ -n "$here" ] && [ -f "$here/PipBoy/main.py" ]; then
    SRC="$here/PipBoy"
elif [ -n "$here" ] && [ -f "$here/../main.py" ] && [ -f "$here/installer.py" ]; then
    SRC="$(cd "$here/.." && pwd)"
else
    tmp="$(mktemp -d)"
    trap 'rm -rf "$tmp"' EXIT
    url="${PIPBOY_ZIP_URL:-https://github.com/$REPO/archive/refs/heads/$BRANCH.zip}"
    echo "Downloading $url (includes the radio music, so this takes a while)..."
    if command -v curl >/dev/null; then curl -fL --progress-bar -o "$tmp/pipboy.zip" "$url"
    else wget -q --show-progress -O "$tmp/pipboy.zip" "$url"; fi
    python3 -m zipfile -e "$tmp/pipboy.zip" "$tmp"
    SRC="$(echo "$tmp"/*/PipBoy)"
fi
if [ "$(realpath "$SRC")" = "$(realpath -m "$DIR")" ]; then
    echo "The new version and the install folder are the same ($DIR) - run this from a separate download."
    exit 1
fi

# 2. System packages (only the missing ones). numpy and pygame usually come with Raspberry Pi OS already.
if [ "$APT" = 1 ] && command -v apt-get >/dev/null && [ -z "$DRY" ]; then
    missing=()
    for pkg in python3-pygame python3-numpy python3-cairosvg python3-mutagen python3-gpiozero python3-lgpio; do
        dpkg -s "$pkg" >/dev/null 2>&1 || missing+=("$pkg")
    done
    if [ ${#missing[@]} -gt 0 ]; then
        echo "Installing: ${missing[*]}"
        sudo apt-get update -qq
        sudo apt-get install -y "${missing[@]}"
    fi
fi

# 3. Copy / update the files (keeps your settings, saved station, radio stations and map cache)
python3 "$SRC/tools/installer.py" "$SRC" "$DIR" $DRY
