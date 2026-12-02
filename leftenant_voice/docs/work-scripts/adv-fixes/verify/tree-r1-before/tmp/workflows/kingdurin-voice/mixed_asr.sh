#!/bin/bash
# Transcript, alignment and embeddings of the MIXED audio of kingdurin, in wip/kingdurin/mixed (voice argument is a path under wip/voices). Run from P; resumable.
cd /home/lab/workspace/private/funcraft/leftenant_voice; TPY=.venv-tools/bin/python; V=../kingdurin/mixed
export CUDA_DEVICE_ORDER=PCI_BUS_ID PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
if [ ! -f wip/kingdurin/mixed/asr/DONE ]; then
  tmp/workflows/gpu2-queue.sh $TPY src/transcribe.py 2 $V && touch wip/kingdurin/mixed/asr/DONE || exit 1
fi
CUDA_VISIBLE_DEVICES= $TPY src/align.py $V && $TPY src/embed.py $V && touch wip/kingdurin/mixed/EMBED_DONE
