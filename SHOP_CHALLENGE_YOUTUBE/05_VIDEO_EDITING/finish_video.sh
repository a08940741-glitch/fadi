#!/bin/bash
# Joins the rendered parts, adds the sound and checks the result.   finish_video.sh <segment dir> <mix dir>
# -> 09_FINAL_VIDEO/ANOUAR_MANSOURI_BARBER.mp4 and 03_AD/HALLAQ_DERB_AD.mp4 (the advert alone, frames 5871-6333)
set -e; cd "$(dirname "$0")"; D=$(realpath $1); M=$(realpath $2); PY=${PY:-python3}; O=../09_FINAL_VIDEO/ANOUAR_MANSOURI_BARBER.mp4; T=$(mktemp -d)
N=$($PY -c "import json;print(round(json.load(open('timeline.json'))['total']*30))"); e=0
for f in $(ls $D/*.mp4 | sort); do b=$(basename $f .mp4); [ $((10#${b%_*})) -eq $e ] || { echo "gap at frame $e"; exit 1; }; e=$((10#${b#*_})); echo "file '$f'" >> $T/l; done; [ $e -eq $N ] || { echo "ends at $e, not $N"; exit 1; }
ffmpeg -v error -y -f concat -safe 0 -i $T/l -i $M/master.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 320k -ar 48000 -movflags +faststart $O
A=$(ls $D/*.mp4 | awk -F/ '{split($NF,q,"[_.]"); if (q[1]+0>=5871 && q[2]+0<=6333) print "file \x27"$0"\x27"}'); echo "$A" > $T/a
ffmpeg -v error -y -f concat -safe 0 -i $T/a -i $M/advert.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -ar 48000 -shortest -movflags +faststart ../03_AD/HALLAQ_DERB_AD.mp4
rm -r $T; ls -la $O ../03_AD/*.mp4; $PY qc.py $O ${3:+$3}
