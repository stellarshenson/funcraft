#!/bin/bash
cd /home/lab/workspace/private/funcraft/leftenant_voice
for v in setrakian grimaldus dijkstra vesemir; do
  .venv-ming/bin/python src/speak.py --voice $v --text-file wip/trials/tagprobe.txt --out wip/trials/tagprobe-$v.wav --paragraphs-dir wip/trials/tagprobe-$v > wip/logs/tagprobe-$v.log 2>&1
done
touch wip/trials/tagprobe.done
