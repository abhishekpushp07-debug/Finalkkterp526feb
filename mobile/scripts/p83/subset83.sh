#!/bin/sh
# Phase 83 REQ-1321 (build-side): shrink the bundled Noto fonts — keep every letter the app and the website use
# (Latin + Latin-1 / Ext-A / Ext-B, combining marks, punctuation, ₹ and the symbols in the source; all of Devanagari with
# its shaping tables), drop Vietnamese / IPA / supplemental punctuation and the TrueType hinting phones ignore.
# usage: sh scripts/p83/subset83.sh <from-dir> <to-dir>   (originals: git history / /tmp/fonts83_orig)
set -e
LATIN="U+0020-007E,U+00A0-017F,U+0300-036F,U+2000-206F,U+20A0-20CF,U+2100-214F,U+2190-21FF,U+2212,U+2248,U+2264-2265,U+FB00-FB06,U+FEFF,U+FFFD"
DEVA="U+0020-007E,U+00A0,U+00D7,U+0900-097F,U+1CD0-1CFF,U+200B-200D,U+2010-2014,U+2018-201D,U+2026,U+20B9,U+25CC,U+A830-A83F,U+A8E0-A8FF,U+11B00-11B09"
for f in "$1"/*.ttf; do
  n=$(basename "$f"); case "$n" in NotoSansDevanagari*) U=$DEVA ;; *) U=$LATIN ;; esac
  pyftsubset "$f" --unicodes="$U" --layout-features='*' --no-hinting --name-IDs='*' --notdef-outline --output-file="$2/$n"
done
ls -l "$2"
