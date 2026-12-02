#!/bin/bash
# Waits for the Fish render (the speak job writes out/fish/inspiring-speech-durin-fish.wav), then measures it.
cd /home/lab/workspace/private/funcraft/leftenant_voice
until [ -s out/fish/inspiring-speech-durin-fish.wav ] && ! pgrep -f "speak_fish.py --voice durin" >/dev/null; do sleep 60; done
tmp/workflows/durin-voice/measure_fish2.sh
