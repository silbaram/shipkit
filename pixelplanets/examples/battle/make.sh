#!/bin/sh
# examples/battle/make.sh SHIPS_DIR [GAME_DIR] [top|oblique|isometric|dimetric|stack|compare]
set -e
exec python3 "$(dirname "$0")/make.py" "$@"
