#!/bin/bash
cd /home/lab/workspace/private/funcraft/leftenant_voice
V=wip/tts-trial/verify
T=out/trial/status-grimaldus
F="$T-higgs3.wav $T-auk.mp3 $T-auk-flash.mp3 $T-audio8-air.mp3 $T-f5.mp3 $T-define-scottish.mp3 $T-s2pro.mp3 $T-s2pro-scottish.mp3"
.venv-tools/bin/python src/fish/asr_words.py 2 $V/asr.json $F && .venv-tools/bin/python $V/measure_v.py $V/asr.json $V/measure.json $F
