#!/usr/bin/env bash
# Turn the films generated with Gemini (Veo) into web-ready media, then rebuild the site.
#
#   scripts/add_media.sh hero    path/to/hero-16x9.mp4 [path/to/hero-9x16.mp4]
#   scripts/add_media.sh tv      path/to/tv-reel.mp4
#   scripts/add_media.sh ambient path/to/ambient.mp4
#
# hero:    split into frames for the scroll-driven billboard (desktop 1280px at 24 fps, phones 960px at 12 fps).
# tv:      H.264, no sound, 1920px, + poster image.
# ambient: small, quiet loop behind the "About ALTĀR" text.
# Needs ffmpeg and cwebp (brew install ffmpeg webp).
set -euo pipefail
cd "$(dirname "$0")/.."
kind=${1:?hero, tv or ambient}; src=${2:?video file}; src2=${3:-}
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT

frames() { # $1 input  $2 ffmpeg filter  $3 output dir
  rm -rf "$3"; mkdir -p "$3" "$tmp/png"; rm -f "$tmp"/png/*
  ffmpeg -loglevel error -i "$1" -vf "fps=24,$2" -start_number 0 "$tmp/png/%04d.png"
  ls "$tmp"/png/*.png | xargs -P 8 -I{} sh -c 'cwebp -quiet -q 72 "{}" -o "'"$3"'/$(basename "{}" .png).webp"'
  echo "$(ls "$3" | wc -l | tr -d ' ') frames in $3 ($(du -sh "$3" | cut -f1))"
}

case "$kind" in
  hero)
    # landscape billboard film: full frame rate for desktop, lighter set for phones (same framing)
    frames "$src" "scale=1280:-2" media/hero/desktop
    if [ -n "$src2" ]; then frames "$src2" "scale=960:-2" media/hero/mobile
    else frames "$src" "fps=12,scale=960:-2" media/hero/mobile; fi
    cp media/hero/desktop/0000.webp media/hero/poster.webp ;;
  tv)
    ffmpeg -loglevel error -y -i "$src" -an -vf "scale=1920:-2" -c:v libx264 -crf 24 -preset slow -pix_fmt yuv420p -movflags +faststart media/tv.mp4
    ffmpeg -loglevel error -y -ss 1 -i "$src" -frames:v 1 "$tmp/p.png" && cwebp -quiet -q 78 -resize 1920 0 "$tmp/p.png" -o media/tv.webp
    echo "media/tv.mp4 ($(du -h media/tv.mp4 | cut -f1))" ;;
  ambient)
    ffmpeg -loglevel error -y -i "$src" -an -vf "scale=1280:-2" -c:v libx264 -crf 30 -preset slow -pix_fmt yuv420p -movflags +faststart media/ambient.mp4
    echo "media/ambient.mp4 ($(du -h media/ambient.mp4 | cut -f1))" ;;
  *) echo "unknown kind: $kind" >&2; exit 1 ;;
esac
python3 build.py
