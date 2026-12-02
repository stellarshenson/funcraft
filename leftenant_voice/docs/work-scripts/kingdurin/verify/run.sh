#!/bin/bash
cd /home/lab/workspace/private/funcraft/leftenant_voice
export CUDA_DEVICE_ORDER=PCI_BUS_ID
V=wip/kingdurin/verify
.venv-tools/bin/python src/score_speaker.py $V/speaker.json wip/voices/kingdurin/segments/kingdurin-0001.wav wip/voices/kingdurin/segments/kingdurin-0002.wav wip/voices/kingdurin/segments/kingdurin-0007.wav wip/voices/kingdurin/segments/kingdurin-0009.wav wip/voices/kingdurin/segments/kingdurin-0012.wav out/inspiring-speech-kingdurin.wav out/fish/inspiring-speech-kingdurin-fish.wav > $V/speaker.log 2>&1
tmp/workflows/gpu2-queue.sh .venv-tools/bin/python src/score_words.py 2 $V/words.json out/inspiring-speech-kingdurin.wav out/fish/inspiring-speech-kingdurin-fish.wav > $V/words.log 2>&1
touch $V/done
