#!/bin/bash
# stretch: plain.wav slowed to the Fish overall rate (2.03 words/s over 113.29 s) with the rubberband filter (keeps pitch).
# Tempo = plain duration 92.5 s / Fish duration 113.29 s. Not native Ming; the fallback.
P=/home/lab/workspace/private/funcraft/leftenant_voice
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 $P/wip/ming-status/plain.wav)
T=$(python3 -c "print($D/113.28798)")
ffmpeg -y -v error -i $P/wip/ming-status/plain.wav -af "rubberband=tempo=$T" $P/wip/ming-status/stretch.wav
