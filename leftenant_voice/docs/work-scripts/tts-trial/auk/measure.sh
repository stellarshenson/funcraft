#!/bin/bash
# One GPU 2 job (run through gpu2-queue.sh from P): transcripts of both renders, then the measures.
# The WAVs are read from render/, a copy kept out of reach of the project's `make mp3`, which moves WAVs under out/ to the trash.
cd /home/lab/workspace/private/funcraft/leftenant_voice
A=wip/tts-trial/auk
W="$A/render/status-grimaldus-auk.wav $A/render/status-grimaldus-auk-flash.wav"
.venv-tools/bin/python src/fish/asr_words.py 2 $A/words.json $W
.venv-tools/bin/python $A/measure_auk.py $A/words.json $A/result.json $W
