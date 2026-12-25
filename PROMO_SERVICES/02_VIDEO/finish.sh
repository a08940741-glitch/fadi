#!/bin/bash
# joins the rendered parts and the mix, then checks the result.  usage: finish.sh <segment dir> <mix dir> <sheet dir>   (env PY = python with numpy)
set -e; cd "$(dirname "$0")"; S=$1 M=$2 Q=$3 O=../03_FINAL/ANOUAR_MANSOURI_SERVICES.mp4; mkdir -p "$Q"; ls "$S"/[0-9]*_[0-9]*.mp4 | grep -v part | sort | sed "s/.*/file '&'/" > "$S/list.txt"
ffmpeg -y -v error -f concat -safe 0 -i "$S/list.txt" -i "$M/master.wav" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -ar 48000 -movflags +faststart -metadata title="أنور المنصوري: مواقع، تطبيقات، ألعاب" -shortest "$O"
${PY:-python3} qc.py "$O" & ffmpeg -y -v error -i "$O" -vf "fps=1.5,scale=200:-1,tile=15x6:padding=4" -frames:v 1 -q:v 3 "$Q/sheet.jpg" & wait
