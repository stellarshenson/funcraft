#!/bin/bash
# Smoke test of the int4 model: one sentence, grimaldus reference, GPU 2 queue. Output in P/wip/poet-voices/.
P=/home/lab/workspace/private/funcraft/leftenant_voice; W=/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/poet-voices
cd $P
POET_ROOT=$W/smoke-root $P/tmp/workflows/gpu2-queue.sh $P/.venv-fish/bin/python $W/speak_fish_4bit.py --voice grimaldus --file smoke.txt --out $P/wip/poet-voices/smoke-int4.wav
