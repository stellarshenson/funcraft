#!/bin/bash
cd /home/lab/workspace/private/funcraft/leftenant_voice; export CUDA_DEVICE_ORDER=PCI_BUS_ID
V=wip/doctor-voice/verify/r1; TPY=.venv-tools/bin/python
tmp/workflows/gpu2-queue.sh $TPY src/fish/asr_words.py 2 $V/words.json out/fish/inspiring-speech-doctor-fish.wav wip/fish/paragraphs/doctor/p-0{1,2,3,4,5,6,7}.wav || exit 1
CUDA_VISIBLE_DEVICES=0 PYTHONPATH=src:src/fish $TPY tmp/workflows/poet-voices/measure_sheen.py out/fish/inspiring-speech-doctor-fish.wav wip/fish/paragraphs/doctor $V/words.json $V/result.json > $V/measure.out 2>&1
touch $V/done
