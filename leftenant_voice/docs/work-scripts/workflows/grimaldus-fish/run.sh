#!/bin/bash
# grimaldus-fish chain through the GPU 2 queue: Fish render, Nemotron transcript, measurement. Idempotent: skips finished outputs.
# Launch: cd P && setsid nohup tmp/workflows/grimaldus-fish/run.sh > wip/logs/grimaldus-fish-run.log 2>&1 &
cd /home/lab/workspace/private/funcraft/leftenant_voice || exit 1
export CUDA_DEVICE_ORDER=PCI_BUS_ID
OUT=out/fish/inspiring-speech-grimaldus-fish.wav
M=wip/grimaldus-fish; mkdir -p $M
Q=tmp/workflows/gpu2-queue.sh
if [ ! -f $OUT ] || [ ! -f ${OUT%.wav}.json ]; then
  $Q make -f fish.mk speak VOICE=grimaldus FILE=texts/fish/inspiring-speech-fish.txt OUT=$OUT FGPU=2 LOG=wip/logs/grimaldus-fish-speak.log || { echo FAILED render; exit 1; }
fi
if [ ! -f $M/words.json ]; then
  $Q .venv-tools/bin/python src/fish/asr_words.py 2 $M/words.json $OUT wip/fish/paragraphs/grimaldus/p-0{1,2,3,4,5,6,7}.wav || { echo FAILED asr; exit 1; }
fi
PYTHONPATH=src:src/fish .venv-tools/bin/python tmp/workflows/grimaldus-fish/measure_grimaldus.py $M/words.json $M/result.json > $M/measure.out 2>&1 && touch $M/done || echo FAILED measure
