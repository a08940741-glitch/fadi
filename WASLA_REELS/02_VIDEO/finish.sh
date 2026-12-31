#!/bin/bash
# joins one film and checks it.  usage: finish.sh <film 1..5> <work dir>   (work dir holds seg<n>/, mix<n>/; env PY = python)
set -e; cd "$(dirname "$0")"; n=$1 D=$2; N=(x 1_ZERO_DIRHAM 2_LMOKALAMA 3_MSE7_EXCEL 4_LKARTONA 5_CHHAL_RBE7TI); O=../03_FINAL/${N[$n]}.mp4; ls "$D/seg$n"/[0-9]*_[0-9]*.mp4 | grep -v part | sort | sed "s/.*/file '&'/" > "$D/seg$n/list.txt"
ffmpeg -y -v error -f concat -safe 0 -i "$D/seg$n/list.txt" -i "$D/mix$n/master.wav" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -ar 48000 -movflags +faststart -metadata title="وصلة" "$O"
${PY:-python3} -B qc.py "$O" f$n/timeline.json & ffmpeg -y -v error -i "$O" -vf "fps=2,scale=180:-1,tile=16x3:padding=4" -frames:v 1 -q:v 3 "$D/sheet$n.jpg" & wait
