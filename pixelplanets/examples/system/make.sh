#!/bin/sh
# Builds the example solar system one body at a time: sh make.sh [OUT_DIR] (default: ./sol)
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
T="$HERE/../../../shipkit.py"
D="${1:-sol}"
python3 "$T" pixel system new "$D" "$HERE/sun.json" sun
python3 "$T" pixel system add "$D" "$HERE/lava.json" lava --orbit 135 --period 6
python3 "$T" pixel system add "$D" "$HERE/earth.json" earth --orbit 200 --period 10
python3 "$T" pixel system add "$D" "$HERE/moon.json" moon --orbit 45 --around earth --period 2.5
python3 "$T" pixel system add "$D" "$HERE/ringed.json" ringed --orbit 320 --period 18
python3 "$T" pixel system show "$D"
