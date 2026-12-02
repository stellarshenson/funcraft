#!/bin/bash
# Confirm the built image carries the reviewed sources: the new predicate and CSS rule, the seeded files,
# python-multipart, and the sha256 of five files equal to the project tree.
set -u
P=/home/lab/workspace/private/funcraft/leftenant_voice
W=$P/tmp/workflows/webapp-rebuild
IMAGE=registry.nas.stellars-tech.eu:8443/konrad.jelen/leftenant-voice/s2pro-tts:$(cat "$P/service/VERSION")
LOG=$W/logs/image-check.log
IMG_SHA=$(mktemp)
TREE_SHA=$(mktemp)
trap 'rm -f "$IMG_SHA" "$TREE_SHA"' EXIT
cd "$P" || exit 1
{
  echo "== image =="
  docker image inspect --format 'id={{.Id}} size={{.Size}} created={{.Created}}' "$IMAGE"
  echo "== in image =="
  docker run --rm --entrypoint bash "$IMAGE" -c '
    echo "predicate_count=$(grep -cF "is_bundled(name) or (wav_path.exists() and txt_path.exists())" /app/service/app.py || true)"
    echo "css_rule_count=$(grep -cF "#uploaded-list li span { flex: 1 1 auto; min-width: 0; overflow-wrap: anywhere; }" /app/service/static/index.html || true)"
    for f in /app/seed-voices/grimaldus.wav /app/voices /app/service/static/index.html; do
      if test -e "$f"; then echo "present $f"; else echo "MISSING $f"; fi
    done
    python -c "import importlib.metadata, python_multipart; print(\"python-multipart\", importlib.metadata.version(\"python-multipart\")); print(\"import python_multipart ok\")"
  '
  echo "== in-image sha256 =="
  docker run --rm --entrypoint bash "$IMAGE" -c '
    sha256sum /app/service/app.py /app/service/static/index.html /app/service/engine_s2pro.py \
      /app/service/registry.py /app/src/fish/speak_s2pro.py
  '
} 2>&1 | tee "$LOG"
docker run --rm --entrypoint bash "$IMAGE" -c '
  sha256sum /app/service/app.py /app/service/static/index.html /app/service/engine_s2pro.py \
    /app/service/registry.py /app/src/fish/speak_s2pro.py
' 2>/dev/null | sed 's#  /app/#  #' > "$IMG_SHA"
sha256sum service/app.py service/static/index.html service/engine_s2pro.py service/registry.py \
  src/fish/speak_s2pro.py > "$TREE_SHA"
if diff -u "$TREE_SHA" "$IMG_SHA" >> "$LOG" 2>&1; then
  echo "HASH_MATCH: all five in-image files equal the project tree" | tee -a "$LOG"
else
  echo "HASH_MISMATCH: see the diff above" | tee -a "$LOG"
  exit 1
fi
