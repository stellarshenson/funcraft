#!/bin/bash
# Voice build of durin after Demucs, as `make voices` runs it. Run from P. Checkpoints on disk: each stage is skipped when its output exists.
P=/home/lab/workspace/private/funcraft/leftenant_voice
cd $P; W=tmp/workflows/durin-voice; TPY=.venv-tools/bin/python
export CUDA_DEVICE_ORDER=PCI_BUS_ID PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
DEADLINE=$(cat $W/gpu-deadline.txt)
if ! ls wip/voices/durin/asr/window-*.pt >/dev/null 2>&1 || [ ! -f wip/voices/durin/asr/DONE ]; then
  GPU=$($W/pick_gpu.sh $DEADLINE) || { echo "no GPU free until deadline" > $W/gpu-blocked.txt; exit 1; }
  echo "Nemotron on GPU $GPU" 
  $TPY src/transcribe.py $GPU durin && touch wip/voices/durin/asr/DONE || exit 1
fi
CUDA_VISIBLE_DEVICES= $TPY src/align.py durin && $TPY src/embed.py durin && $TPY $W/build_durin_voice.py || exit 1
if [ ! -f wip/voices/durin/verify.csv ]; then
  GPU=$($W/pick_gpu.sh $DEADLINE) || { echo "no GPU free until deadline" > $W/gpu-blocked.txt; exit 1; }
  echo "verify on GPU $GPU"
  $TPY src/verify_segments.py $GPU durin || exit 1
fi
python3 src/prune_segments.py durin && touch wip/voices/durin/BUILD_DONE
