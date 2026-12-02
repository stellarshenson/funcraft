#!/bin/bash
# doctor voice build, stage a without Demucs: decode, transcribe (GPU 2 queue), align, embed, stock build_voice. Run from P; resumable.
P=/home/lab/workspace/private/funcraft/leftenant_voice
cd $P; TPY=.venv-tools/bin/python; V=wip/voices/doctor
export CUDA_DEVICE_ORDER=PCI_BUS_ID PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
$TPY src/decode_audio.py "resources/assets/The Doctor's Speech The Zygon Inversion Doctor Who.mp3" $V || exit 1
[ -f $V/asr/DONE ] || { tmp/workflows/gpu2-queue.sh $TPY src/transcribe.py 2 doctor && touch $V/asr/DONE || exit 1; }
CUDA_VISIBLE_DEVICES= $TPY src/align.py doctor && $TPY src/embed.py doctor || exit 1
touch $V/STAGE_A_DONE
