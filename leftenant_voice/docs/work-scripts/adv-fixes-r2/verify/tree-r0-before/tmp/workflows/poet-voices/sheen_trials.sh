#!/bin/bash
# Step 3: speak the test sentence with each sheen reference clip (GPU 0), score similarity and words. Run from P; resumable.
mkdir -p /home/lab/workspace/private/funcraft/leftenant_voice/wip/poet-voices
cd /home/lab/workspace/private/funcraft/leftenant_voice
export CUDA_DEVICE_ORDER=PCI_BUS_ID
while :; do
  timeout -s KILL 60 nvidia-smi --query-gpu=index,memory.used --format=csv,noheader,nounits > wip/poet-voices/smi.txt
  [ "$(awk -F', ' '$1==0{print $2}' wip/poet-voices/smi.txt)" -lt 12000 ] && break
  sleep 60
done
for n in 1 2 3; do
  [ -f wip/trials/sheen-ref$n.wav ] || CUDA_VISIBLE_DEVICES=0 .venv-ming/bin/python src/speak.py --voice sheen --text-file wip/trials/test-sentence.txt --out wip/trials/sheen-ref$n.wav --ref $n || exit 1
done
CUDA_VISIBLE_DEVICES=0 .venv-tools/bin/python src/score_speaker.py wip/trials/sheen-trials-speaker.json wip/trials/sheen-ref1.wav wip/trials/sheen-ref2.wav wip/trials/sheen-ref3.wav || exit 1
tmp/workflows/gpu2-queue.sh .venv-tools/bin/python src/score_words.py 2 wip/trials/sheen-trials-words.json wip/trials/sheen-ref1.wav wip/trials/sheen-ref2.wav wip/trials/sheen-ref3.wav && touch wip/trials/sheen-trials.done
