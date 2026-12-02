#!/bin/bash
# doctor: stock build kept 0 s without Demucs (pause level -33 to -47 dB). Demucs vocals stem (GPU 0), new transcript (GPU 2 queue), align, embed. Run from P; resumable.
P=/home/lab/workspace/private/funcraft/leftenant_voice
cd $P; TPY=.venv-tools/bin/python; V=wip/voices/doctor
export CUDA_DEVICE_ORDER=PCI_BUS_ID PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
if [ ! -f $V/mixed-44k.wav ]; then
  while :; do
    timeout -s KILL 60 nvidia-smi --query-gpu=index,memory.used --format=csv,noheader,nounits > wip/doctor-voice/smi.txt
    [ "$(awk -F', ' '$1==0{print $2}' wip/doctor-voice/smi.txt)" -lt 12000 ] && break
    sleep 60
  done
  CUDA_VISIBLE_DEVICES=0 $TPY src/separate_voice.py doctor || exit 1
  [ -d $V/asr ] && trash-put $V/asr
  for f in segments.json embeddings.npy metadata.csv centroid.npy selection.json segments STAGE_A_DONE; do [ -e $V/$f ] && trash-put $V/$f; done
fi
[ -f $V/asr/DONE ] || { tmp/workflows/gpu2-queue.sh $TPY src/transcribe.py 2 doctor && touch $V/asr/DONE || exit 1; }
[ -f $V/embeddings.npy ] || { CUDA_VISIBLE_DEVICES= $TPY src/align.py doctor && $TPY src/embed.py doctor || exit 1; }
touch $V/STAGE_B_DONE
