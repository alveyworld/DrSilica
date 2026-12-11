#!/bin/sh
# Compile the rules modules (game_model, grid, randomizer, rules, render) with tests/logic_tests.silica_src and run them.
# Each check prints PASS or FAIL. The script exits non-zero when any check fails.
#
# Usage: SILICA_COMPILER=/path/to/silica-compiler tests/run_logic_tests.sh
set -e
here=$(cd "$(dirname "$0")" && pwd)
root=$(dirname "$here")
compiler=${SILICA_COMPILER:?set SILICA_COMPILER to the silica-compiler binary}
work=$(mktemp -d)
for m in game_model grid randomizer rules render; do cp "$root/$m.silica" "$work/"; done
cp "$here/logic_tests.silica_src" "$work/main.silica"
cd "$work"
printf 'game_model.silica\ngrid.silica\nrandomizer.silica\nrules.silica\nrender.silica\nmain.silica\n' > silica.config
# The compiler exits 75 or 76 between units to hand memory back; run it again until it exits 0.
while true; do
    ec=0
    "$compiler" || ec=$?
    [ "$ec" -eq 0 ] && break
    if [ "$ec" -eq 75 ] || [ "$ec" -eq 76 ]; then continue; fi
    echo "compile failed ($ec)" >&2
    exit 1
done
for s in *.sams; do
    clang -mmacosx-version-min=26.0 -c -x assembler "$s" -o "${s%.sams}.o"
done
clang -Wl,-e,main -Wl,-macos_version_min,26.0 *.o -o logic_tests
./logic_tests

rm -rf "$work"
