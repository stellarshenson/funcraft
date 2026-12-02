#!/bin/bash
# Step 6 for the Ming render: speaker scores (GPU 0), then the Nemotron transcript.
cd /home/lab/workspace/private/funcraft/leftenant_voice; W=tmp/workflows/durin-voice
export CUDA_DEVICE_ORDER=PCI_BUS_ID
.venv-tools/bin/python src/score_speaker.py wip/durin/ming-speaker.json out/inspiring-speech-durin.wav || exit 1
GPU=$($W/pick_gpu.sh $(( $(date +%s) + 3000 ))) || exit 1
.venv-tools/bin/python src/score_words.py $GPU wip/durin/ming-words.json out/inspiring-speech-durin.wav && touch wip/durin/ming.done
