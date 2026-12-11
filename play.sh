#!/bin/sh
# Play Dr. Silica one key at a time: line buffering and echo are off while the game runs,
# and the terminal is restored when it ends (or on Ctrl-C).
here=$(cd "$(dirname "$0")" && pwd)
old=$(stty -g)
trap 'stty "$old"' EXIT INT TERM
stty -icanon -echo min 1 time 0
"$here/falling_capsule"
