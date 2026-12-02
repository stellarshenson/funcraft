#!/bin/bash
# Step 3 measures for the two sheen renders. Run from anywhere; each stage is skipped when its output exists.
cd /home/lab/workspace/private/funcraft/leftenant_voice; export CUDA_DEVICE_ORDER=PCI_BUS_ID
M=wip/poet-voices; TPY=.venv-tools/bin/python; Q=tmp/workflows/gpu2-queue.sh
until [ -f $M/render.done ]; do sleep 30; done
measure() { # tag wav paragraph-folder
  $Q $TPY src/fish/asr_words.py 2 $M/words-$1.json $2 $3/p-0{1,2,3,4,5,6,7}.wav || return 1
  CUDA_VISIBLE_DEVICES=0 PYTHONPATH=src:src/fish $TPY $W/measure_sheen.py $2 $3 $M/words-$1.json $M/result-$1.json > $M/measure-$1.out 2>&1
}
W=tmp/workflows/poet-voices
[ -f $M/result-std.json ] || measure std out/fish/inspiring-speech-sheen-fish.wav wip/fish/paragraphs/sheen || exit 1
[ -f $M/result-int4.json ] || measure int4 out/fish/inspiring-speech-sheen-fish-int4.wav $M/root4/wip/fish/paragraphs/sheen || exit 1
touch $M/measure.done
