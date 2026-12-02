#!/bin/bash
# Speak the fixed test sentence with each reference clip of each voice.
cd /home/lab/workspace/private/funcraft/leftenant_voice
for v in dijkstra vesemir; do for n in 1 2 3; do
  .venv-ming/bin/python src/speak.py --voice $v --ref $n --text-file wip/trials/test-sentence.txt --out wip/trials/$v-ref$n.wav > wip/logs/trial-$v-$n.log 2>&1
done; done
echo done > wip/trials/finished
