#!/bin/bash
# After the ASR run on the Confirmation tag ends, transcribe the final controlled paragraphs and files of setrakian and grimaldus.
cd /home/lab/workspace/private/funcraft/leftenant_voice
while kill -0 1580596 2>/dev/null; do sleep 5; done
.venv-tools/bin/python src/score_words.py 1 wip/trials/ctl7-words.json $(ls wip/trials/ctl-{setrakian,grimaldus}/p-*.wav) out/inspiring-speech-{setrakian,grimaldus}-controlled.wav > wip/logs/ctl7-words.log 2>&1
