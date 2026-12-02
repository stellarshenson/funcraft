#!/bin/bash
# Step 2 measures for the doctor renders (same method as poet-voices/measure.sh). Each stage is skipped when its output exists.
cd /home/lab/workspace/private/funcraft/leftenant_voice; export CUDA_DEVICE_ORDER=PCI_BUS_ID
M=wip/doctor-voice; TPY=.venv-tools/bin/python; Q=tmp/workflows/gpu2-queue.sh; W=tmp/workflows/poet-voices
until [ -f $M/render.done ]; do sleep 30; done
measure() { # tag wav paragraph-folder
  $Q $TPY src/fish/asr_words.py 2 $M/words-$1.json $2 $3/p-0{1,2,3,4,5,6,7}.wav || return 1
  CUDA_VISIBLE_DEVICES=0 PYTHONPATH=src:src/fish $TPY $W/measure_sheen.py $2 $3 $M/words-$1.json $M/result-$1.json > $M/measure-$1.out 2>&1
}
[ -f $M/result-std.json ] || measure std out/fish/inspiring-speech-doctor-fish.wav wip/fish/paragraphs/doctor || exit 1
[ -f out/fish/inspiring-speech-doctor-fish-int4.wav ] && { [ -f $M/result-int4.json ] || measure int4 out/fish/inspiring-speech-doctor-fish-int4.wav $M/root4/wip/fish/paragraphs/doctor || exit 1; }
touch $M/measure.done
