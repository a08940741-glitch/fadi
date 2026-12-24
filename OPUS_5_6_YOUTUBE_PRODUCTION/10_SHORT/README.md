# Vertical short (1080x1920, about 42 s)

Built from the same voice-over lines and the same evidence as the long video. The game and the lantern are captured/rendered again in 9:16; nothing is cropped from the 16:9 edit.

1. `python timeline_short.py` writes `timeline.json` and `SHORT.darija.srt`
2. Game footage: `node ../01_CAR_GAME/tools/capture.mjs 90 <out> 21-26,62.5-68 1080 1920` (same recorded run as the long video, a program drives)
3. Lantern: `VERTICAL=1 python ../02_CINEMATIC_SCENE/src/scene.py ...`, then `VERTICAL=1 python ../02_CINEMATIC_SCENE/src/finish.py ...`
4. Picture: `PAGE=/short/short.html W=1080 H=1920 FR=<frames> NPM=<node_modules> node ../05_VIDEO_EDITING/render.mjs out.mp4 0 1258`
5. Sound: `python mix_short.py <voice_dir> <cues.json> <capture_dir> out.wav` (cues from `still.mjs <dir> cues`)
6. Check: `python qc_short.py ANOUAR_MANSOURI_SHORT.mp4`
