#!/bin/bash
# ACC-IMAGE-38: transcribe the pulled image's MP3 with Nemotron so its WER is measured.
# gpu-queue.sh takes the 63000 MiB Nemotron needs, so it lands on the A5000 (GPU 2).
set -u
P=/home/lab/workspace/private/funcraft/leftenant_voice
W=$P/tmp/workflows/release
OUT=$W/pull-asr.json
[ -f "$OUT" ] && { echo "$OUT exists; nothing to do"; exit 0; }
[ -f "$W/pull-speak.mp3" ] || { echo "no $W/pull-speak.mp3"; exit 1; }
cd "$P" || exit 1
tmp/workflows/gpu-queue.sh 63000 bash -c "cd $P && .venv-tools/bin/python -I src/fish/asr_words.py \"\$CUDA_VISIBLE_DEVICES\" $OUT $W/pull-speak.mp3"
