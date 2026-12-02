#!/bin/bash
# Step 2 renders for doctor: standard model, then int4 (format from poet-voices/model.json). Each stage is skipped when its WAV exists.
P=/home/lab/workspace/private/funcraft/leftenant_voice; V=$P/tmp/workflows/poet-voices; Q=$P/tmp/workflows/gpu2-queue.sh
cd $P; export CUDA_DEVICE_ORDER=PCI_BUS_ID; mkdir -p wip/doctor-voice
S=out/fish/inspiring-speech-doctor-fish.wav; F=out/fish/inspiring-speech-doctor-fish-int4.wav
[ -f $S ] || $Q make -f fish.mk speak VOICE=doctor FILE=texts/fish/inspiring-speech-fish.txt OUT=$S FGPU=2 LOG=wip/logs/doctor-speak.log || exit 1
until [ -f $V/model.json ]; do sleep 30; done
if grep -q '"status": "ok"' $V/model.json; then
  [ -f $F ] || POET_ROOT=$P/wip/doctor-voice/root4 $Q $P/.venv-fish/bin/python $V/speak_fish_4bit.py --voice doctor --file texts/fish/inspiring-speech-fish.txt --out $P/$F > wip/logs/doctor-speak-int4.log 2>&1 || exit 1
fi
touch wip/doctor-voice/render.done
