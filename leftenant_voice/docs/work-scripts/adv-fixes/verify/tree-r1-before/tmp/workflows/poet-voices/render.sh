#!/bin/bash
# Step 3 renders for sheen: standard model, then int4. Each stage is skipped when its WAV exists. Run from anywhere.
P=/home/lab/workspace/private/funcraft/leftenant_voice; W=$P/tmp/workflows/poet-voices; Q=$P/tmp/workflows/gpu2-queue.sh
cd $P; export CUDA_DEVICE_ORDER=PCI_BUS_ID
S=out/fish/inspiring-speech-sheen-fish.wav; F=out/fish/inspiring-speech-sheen-fish-int4.wav
[ -f $S ] || $Q make -f fish.mk speak VOICE=sheen FILE=texts/fish/inspiring-speech-fish.txt OUT=$S FGPU=2 LOG=wip/logs/poet-sheen-speak.log || exit 1
[ -f $F ] || POET_ROOT=$P/wip/poet-voices/root4 $Q $P/.venv-fish/bin/python $W/speak_fish_4bit.py --voice sheen --file texts/fish/inspiring-speech-fish.txt --out $P/$F > wip/logs/poet-sheen-speak-int4.log 2>&1 || exit 1
touch wip/poet-voices/render.done
