#!/bin/bash
cd /home/lab/workspace/private/funcraft/leftenant_voice
export CUDA_DEVICE_ORDER=PCI_BUS_ID PYTHONPATH=/home/lab/workspace/private/funcraft/leftenant_voice/src
exec /home/lab/workspace/private/funcraft/leftenant_voice/.venv-tools/bin/python src/score_words.py 2 wip/verify/words-r1.json $(for v in dijkstra vesemir setrakian grimaldus; do echo out/inspiring-speech-$v.wav out/inspiring-speech-$v-controlled.wav; done)
