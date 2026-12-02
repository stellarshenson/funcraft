#!/bin/bash
# Voice build of kingdurin up to build_voice.py (no Demucs unless wip/voices/kingdurin/mixed-44k.wav exists). Run from P; resumable.
P=/home/lab/workspace/private/funcraft/leftenant_voice
cd $P; TPY=.venv-tools/bin/python
export CUDA_DEVICE_ORDER=PCI_BUS_ID PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
V=wip/voices/kingdurin
$TPY src/decode_audio.py "resources/assets/Rings of Power - Prince Durin asks his father for forgiveness.mp3" $V || exit 1
if [ ! -f $V/asr/DONE ]; then
  tmp/workflows/gpu2-queue.sh $TPY src/transcribe.py 2 kingdurin && touch $V/asr/DONE || exit 1
fi
CUDA_VISIBLE_DEVICES= $TPY src/align.py kingdurin && $TPY src/embed.py kingdurin && $TPY src/build_voice.py kingdurin || exit 1
touch $V/STAGE_A_DONE
