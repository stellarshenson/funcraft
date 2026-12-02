#!/bin/bash
# Step 3: speak the test sentence with each durin reference clip, then score similarity (GPU 0) and words (Nemotron).
cd /home/lab/workspace/private/funcraft/leftenant_voice; W=tmp/workflows/durin-voice
export CUDA_DEVICE_ORDER=PCI_BUS_ID
for n in 1 2 3; do
  [ -f wip/trials/durin-ref$n.wav ] || .venv-ming/bin/python src/speak.py --voice durin --text-file wip/trials/test-sentence.txt --out wip/trials/durin-ref$n.wav --ref $n || exit 1
done
.venv-tools/bin/python src/score_speaker.py wip/trials/durin-trials-speaker.json wip/trials/durin-ref1.wav wip/trials/durin-ref2.wav wip/trials/durin-ref3.wav || exit 1
GPU=$($W/pick_gpu.sh $(( $(date +%s) + 3000 ))) || exit 1
.venv-tools/bin/python src/score_words.py $GPU wip/trials/durin-trials-words.json wip/trials/durin-ref1.wav wip/trials/durin-ref2.wav wip/trials/durin-ref3.wav && touch wip/trials/durin-trials.done
