#!/bin/bash
# After the first ASR run ends, transcribe the final controlled paragraphs and files of dijkstra, vesemir and grimaldus.
cd /home/lab/workspace/private/funcraft/leftenant_voice
while kill -0 1342049 2>/dev/null; do sleep 5; done
.venv-tools/bin/python src/score_words.py 2 wip/trials/ctl4-words.json $(ls wip/trials/ctl-{dijkstra,vesemir,grimaldus}/p-*.wav) out/inspiring-speech-{dijkstra,vesemir,grimaldus}-controlled.wav > wip/logs/ctl4-words.log 2>&1
