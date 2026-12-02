#!/bin/bash
# Check the rebuilt image: runtime paths, the seed, the page and the source hashes against the tree.
set -u
P=/home/lab/workspace/private/funcraft/leftenant_voice
W=$P/tmp/workflows/one-volume
IMAGE="registry.nas.stellars-tech.eu:8443/konrad.jelen/leftenant-voice/s2pro-tts:$(cat "$P/service/VERSION")"
OUT=$W/logs/image-check.log
: > "$OUT"
cd "$P" || exit 1

{
  echo "== image env and paths =="
  docker run --rm --entrypoint sh "$IMAGE" -c '
    echo "HF_HOME=$HF_HOME"
    echo "VOICES_DIR=$VOICES_DIR"
    echo "SEED_VOICES_DIR=$SEED_VOICES_DIR"
    if [ -d /data/voices ]; then echo "data_voices=yes"; else echo "data_voices=no"; fi
    if [ -f /app/seed-voices/grimaldus.wav ]; then echo "seed_grimaldus=yes"; else echo "seed_grimaldus=no"; fi
    if [ -f /app/service/static/index.html ]; then echo "page=yes"; else echo "page=no"; fi
  '
  echo "== in-image hashes =="
  docker run --rm --entrypoint sha256sum "$IMAGE" \
    /app/service/app.py /app/service/static/index.html /app/service/engine_s2pro.py \
    /app/service/registry.py /app/src/fish/speak_s2pro.py
} 2>&1 | tee -a "$OUT"

echo "== tree hashes ==" | tee -a "$OUT"
sha256sum service/app.py service/static/index.html service/engine_s2pro.py \
  service/registry.py src/fish/speak_s2pro.py 2>&1 | tee -a "$OUT"
