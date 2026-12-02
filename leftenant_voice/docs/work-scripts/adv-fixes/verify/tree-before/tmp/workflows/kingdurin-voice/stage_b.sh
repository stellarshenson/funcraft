#!/bin/bash
# kingdurin voice build after Demucs. Run from P; each stage is skipped when its output exists.
P=/home/lab/workspace/private/funcraft/leftenant_voice
cd $P; W=tmp/workflows/kingdurin-voice; TPY=.venv-tools/bin/python; V=wip/voices/kingdurin
export CUDA_DEVICE_ORDER=PCI_BUS_ID PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
if [ ! -f $V/mixed-44k.wav ]; then
  CUDA_VISIBLE_DEVICES=0 $TPY src/separate_voice.py kingdurin || exit 1
  [ -d $V/asr ] && trash-put $V/asr   # the first transcript was of the mixed audio
  for f in segments.json embeddings.npy metadata.csv centroid.npy segments STAGE_A_DONE; do [ -e $V/$f ] && trash-put $V/$f; done
fi
if [ ! -f $V/asr/DONE ]; then
  tmp/workflows/gpu2-queue.sh $TPY src/transcribe.py 2 kingdurin && touch $V/asr/DONE || exit 1
fi
if [ ! -f $V/selection.json ]; then
  CUDA_VISIBLE_DEVICES= $TPY src/align.py kingdurin && $TPY src/embed.py kingdurin && $TPY $W/build_kingdurin_voice.py || exit 1
fi
if [ ! -f $V/verify.csv ]; then
  tmp/workflows/gpu2-queue.sh $TPY src/verify_segments.py 2 kingdurin || exit 1
fi
python3 src/prune_segments.py kingdurin && touch $V/BUILD_DONE
