#!/bin/bash
# Renders frame ranges in parallel: render_parts.sh <segment dir> <first-last> ...   (env FR, NPM; J = parallel jobs). Finished segments are kept.
D=$1; shift; cd "$(dirname "$0")"; mkdir -p "$D"
for r in "$@"; do a=${r%-*}; z=${r#*-}; while [ $a -lt $z ]; do b=$((a + 360)); [ $((z - b)) -lt 120 ] && b=$z; echo $a $b; a=$b; done; done |
  xargs -P ${J:-4} -L1 bash -c 'o=$(printf "%s/%05d_%05d.mp4" "$0" $1 $2); [ -s "$o" ] || node render.mjs "$o" $1 $2 > "${o%.mp4}.log" 2>&1; tail -1 "${o%.mp4}.log"' "$D"
