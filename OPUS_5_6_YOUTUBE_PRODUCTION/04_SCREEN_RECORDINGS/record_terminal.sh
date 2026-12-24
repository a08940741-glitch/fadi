#!/bin/bash
# Real screen recording of a terminal: Xvfb (virtual 1080p screen) + xterm + ffmpeg x11grab.
# usage: record_terminal.sh <display> <out.mp4> <seconds after last command> <cwd> <command> [command...]
export LC_ALL=C.UTF-8 LANG=C.UTF-8
D=:$1; OUT=$2; TAIL=$3; CWD=$4; shift 4
Xvfb $D -screen 0 1920x1080x24 -nocursor >/dev/null 2>&1 & XV=$!
sleep 1; export DISPLAY=$D
RC=$(mktemp); echo "PS1='\[\e[38;5;215m\]\W \[\e[38;5;80m\]❯\[\e[0m\] '; cd $CWD; clear" > $RC
xterm -u8 -fa 'JetBrains Mono' -fs 19 -bg '#0b1721' -fg '#e9e4d8' -b 46 -bw 0 -geometry 200x60+0+0 +sb -xrm 'xterm*VT100.color2:#58d8a3' -xrm 'xterm*VT100.color10:#58d8a3' -xrm 'xterm*VT100.color1:#ff6b57' -xrm 'xterm*VT100.color4:#6fb7ff' -xrm 'xterm*VT100.color8:#7f95a3' -e bash --rcfile $RC & XT=$!
sleep 1.5; W=$(xdotool search --class xterm | tail -1); xdotool windowsize $W 1920 1080 windowmove $W 0 0 windowfocus $W; sleep .5
ffmpeg -v error -y -f x11grab -framerate 30 -video_size 1920x1080 -draw_mouse 0 -i $D -c:v libx264 -preset veryfast -crf 16 -pix_fmt yuv420p $OUT & FF=$!
sleep 1
for c in "$@"; do xdotool type --delay 38 -- "$c"; sleep .35; xdotool key Return; sleep .6
  while [ -n "$(pgrep -P $(pgrep -P $XT bash | head -1))" ]; do sleep .2; done; sleep 1; done
sleep $TAIL; kill -INT $FF; wait $FF; kill $XT $XV; rm -f $RC
