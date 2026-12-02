#!/bin/bash
cd /home/lab/workspace/private/funcraft/leftenant_voice
while [ ! -f wip/trials/final1-render.done ]; do sleep 5; done
export PYTHONPATH=src
V="dijkstra vesemir setrakian grimaldus"
W=$(for v in $V; do ls wip/trials/ctl-$v/p-*.wav; done)
O=$(for v in $V; do echo out/inspiring-speech-$v-controlled.wav; done)
.venv-tools/bin/python src/score_speaker.py wip/trials/final1-speaker.json $W $O > wip/logs/final1-speaker.log 2>&1
PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True .venv-tools/bin/python src/score_words.py 1 wip/trials/final1-words.json $W $O > wip/logs/final1-words.log 2>&1
for v in $V; do
  .venv-tools/bin/python src/measure_paragraphs.py $v wip/trials/final1-words.json wip/trials/final1-speaker.json wip/trials/ctl-$v-table.json > wip/logs/final1-paragraphs-$v.log 2>&1
  .venv-tools/bin/python src/measure_tags.py $v wip/trials/tags-$v.json > wip/logs/final1-tags-$v.log 2>&1
done
touch wip/trials/final1-measure.done
