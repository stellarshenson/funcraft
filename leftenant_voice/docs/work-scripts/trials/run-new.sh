#!/bin/bash
# Speak the fixed test sentence with each reference clip of the new voices.
cd /home/lab/workspace/private/funcraft/leftenant_voice
for pair in setrakian:1 grimaldus:1 grimaldus:2 grimaldus:3; do v=${pair%:*}; n=${pair#*:}
  .venv-ming/bin/python src/speak.py --voice $v --ref $n --text-file wip/trials/test-sentence.txt --out wip/trials/$v-ref$n.wav > wip/logs/trial-$v-$n.log 2>&1
done
echo done > wip/trials/finished3
