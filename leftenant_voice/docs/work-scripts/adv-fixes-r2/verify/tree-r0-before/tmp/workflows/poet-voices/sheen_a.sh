#!/bin/bash
# sheen voice build stage a (Demucs first: 0 s kept without it, pause level -43 to -56 dB): transcribe (GPU 2 queue), align, embed, build. Idempotent: skips transcription when DONE exists. Run from P.
cd /home/lab/workspace/private/funcraft/leftenant_voice; TPY=.venv-tools/bin/python
export CUDA_DEVICE_ORDER=PCI_BUS_ID PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
[ -f wip/voices/sheen/mixed-44k.wav ] || $TPY src/separate_voice.py sheen || exit 1
[ -f wip/voices/sheen/asr/DONE ] || { tmp/workflows/gpu2-queue.sh $TPY src/transcribe.py 2 sheen && touch wip/voices/sheen/asr/DONE || exit 1; }
CUDA_VISIBLE_DEVICES= $TPY src/align.py sheen && $TPY src/embed.py sheen && $TPY src/build_voice.py sheen && touch wip/voices/sheen/BUILD_A_DONE
