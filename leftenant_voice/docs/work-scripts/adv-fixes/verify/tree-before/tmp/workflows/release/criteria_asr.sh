#!/bin/bash
# ACC-SERVE-25 / ACC-OUTPUT-28: transcribe the service MP3s with Nemotron.
# gpu-queue.sh takes the MiB this job needs (63000), so it waits for a card with 63000 MiB free - the A5000 -
# instead of gpu2-queue.sh's fixed "under 2000 MiB used" threshold, which MLflow's ~2.7 GiB blocked for 49 min.
set -u
P=/home/lab/workspace/private/funcraft/leftenant_voice
W=$P/tmp/workflows/release
OUT=$W/criteria-asr.json
[ -f "$OUT" ] && { echo "$OUT exists; nothing to do"; exit 0; }
cd "$P" || exit 1
tmp/workflows/gpu-queue.sh 63000 bash -c "cd $P && .venv-tools/bin/python -I src/fish/asr_words.py \"\$CUDA_VISIBLE_DEVICES\" $OUT $W/compose-speak.mp3 $W/keepalive-speak.mp3"
