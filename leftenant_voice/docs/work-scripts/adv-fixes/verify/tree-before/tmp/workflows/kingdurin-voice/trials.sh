#!/bin/bash
# Step 3: speak the test sentence with each kingdurin reference clip (GPU 0), score similarity and words. Run from P; resumable.
cd /home/lab/workspace/private/funcraft/leftenant_voice
export CUDA_DEVICE_ORDER=PCI_BUS_ID
while :; do
  timeout -s KILL 60 nvidia-smi --query-gpu=index,memory.used --format=csv,noheader,nounits > wip/kingdurin/smi.txt
  [ "$(awk -F', ' '$1==0{print $2}' wip/kingdurin/smi.txt)" -lt 12000 ] && break
  sleep 60
done
for n in 1 2 3; do
  [ -f wip/trials/kingdurin-ref$n.wav ] || CUDA_VISIBLE_DEVICES=0 .venv-ming/bin/python src/speak.py --voice kingdurin --text-file wip/trials/test-sentence.txt --out wip/trials/kingdurin-ref$n.wav --ref $n || exit 1
done
CUDA_VISIBLE_DEVICES=0 .venv-tools/bin/python src/score_speaker.py wip/trials/kingdurin-trials-speaker.json wip/trials/kingdurin-ref1.wav wip/trials/kingdurin-ref2.wav wip/trials/kingdurin-ref3.wav || exit 1
tmp/workflows/gpu2-queue.sh .venv-tools/bin/python src/score_words.py 2 wip/trials/kingdurin-trials-words.json wip/trials/kingdurin-ref1.wav wip/trials/kingdurin-ref2.wav wip/trials/kingdurin-ref3.wav && touch wip/trials/kingdurin-trials.done
