#!/bin/bash
# Record the sha256 of the sources the functional suite covers, the commit, the branch and the tagged image.
# Usage: tree-state.sh <output file>
set -u
P=/home/lab/workspace/private/funcraft/leftenant_voice
IMAGE=registry.nas.stellars-tech.eu:8443/konrad.jelen/leftenant-voice/s2pro-tts:$(cat "$P/service/VERSION")
FILES=(service/app.py service/auk_worker.py service/engine.py service/engine_auk.py service/engine_s2pro.py
  service/registry.py service/static/index.html service/voices/grimaldus.txt service/voices/grimaldus.wav
  service/Dockerfile service/README.md s2pro.mk src/audio_out.py src/speak_text.py src/fish/speak_s2pro.py
  tests/functional/support.py tests/functional/test_native.py tests/functional/test_webapp.py
  tests/functional/test_container.py tests/functional/test_leftover.py tests/unit/test_webapp.py)
cd "$P" || exit 1
newest=0
for f in "${FILES[@]}"; do
  m=$(stat -c %Y "$f")
  [ "$m" -gt "$newest" ] && newest=$m
done
{
  echo "recorded: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "commit: $(git -C "$P" rev-parse HEAD)"
  echo "branch: $(git -C "$P" rev-parse --abbrev-ref HEAD)"
  echo "image: $(docker image inspect --format '{{.Id}}' "$IMAGE" 2>/dev/null)"
  echo "newest_source_mtime: $(date -u -d "@$newest" +%Y-%m-%dT%H:%M:%SZ)"
  echo "== checksums =="
  sha256sum "${FILES[@]}"
} > "$1"
cat "$1"
