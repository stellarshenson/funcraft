#!/bin/bash
cd /home/lab/workspace/private/funcraft/leftenant_voice
for v in grimaldus dijkstra vesemir setrakian; do
  .venv-ming/bin/python src/speak.py --voice $v --text-file texts/inspiring-speech-controlled.txt --out out/inspiring-speech-$v-controlled.wav --paragraphs-dir wip/trials/ctl-$v > wip/logs/render-final1-$v.log 2>&1
done
touch wip/trials/final1-render.done
