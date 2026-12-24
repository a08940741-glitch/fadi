#!/bin/bash
# One recording of the whole text -> one file per line + the time of every word.
# usage: voice.sh <recording> <out dir> <whisper model dir>       (PY = python with numpy, soundfile, sherpa_onnx)
set -e; D=$(cd "$(dirname "$0")"; pwd); IN=$1; O=$2; M=$3; PY=${PY:-python3}; mkdir -p "$O/a" "$O/b"
V=-v $PY $D/import_voice.py $D/guide_words.json "$O/a" "$IN" > "$O/a.log"; head -1 "$O/a.log"
hear() { $PY $D/asr.py "$M" "$1" 0 2 > "$2.0" & $PY $D/asr.py "$M" "$1" 1 2 > "$2.1"; wait; }
hear "$O/a" "$O/asr_a"; $PY $D/anchor.py "$O/a.log" "$O/asr_a.0" "$O/asr_a.1" > "$O/anchors.json"
ANCHORS="$O/anchors.json" V=-v $PY $D/import_voice.py $D/guide_words.json "$O/b" "$IN" > "$O/b.log"; head -1 "$O/b.log"
hear "$O/b" "$O/asr_b"; cat "$O/asr_b.0" "$O/asr_b.1" | grep -E '^[01]\.' | awk '{s+=$1; n++; if ($1<.6) print} END {print "heard like the text:", s/n, "average of", n, "lines"}'
