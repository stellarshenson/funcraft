#!/bin/bash
# Copy the two old volumes into the single data volume with a throwaway container from the new image.
# Copy only: the sources are mounted read-only and nothing is deleted.
set -u
P=/home/lab/workspace/private/funcraft/leftenant_voice
W=$P/tmp/workflows/one-volume
IMAGE="registry.nas.stellars-tech.eu:8443/konrad.jelen/leftenant-voice/s2pro-tts:$(cat "$P/service/VERSION")"
OUT=$W/logs/migration.log
: > "$OUT"
log() { echo "$@" | tee -a "$OUT"; }
volume_exists() { docker volume inspect "$1" >/dev/null 2>&1; }

measure_cmd='
f() { find "$1" -type f 2>/dev/null | wc -l; }
b() { du -sb "$1" 2>/dev/null | cut -f1; }
echo "src_hf_bytes=$(b /from-hf)"
echo "src_hf_files=$(f /from-hf)"
echo "src_voices_bytes=$(b /from-voices)"
echo "src_voices_files=$(f /from-voices)"
echo "dst_hf_bytes=$(b /to/huggingface)"
echo "dst_hf_files=$(f /to/huggingface)"
echo "dst_voices_bytes=$(b /to/voices)"
echo "dst_voices_files=$(f /to/voices)"
if [ -f /to/voices/grimaldus.wav ]; then echo "grimaldus_wav=yes"; else echo "grimaldus_wav=no"; fi
if [ -f /to/voices/grimaldus.txt ]; then echo "grimaldus_txt=yes"; else echo "grimaldus_txt=no"; fi
'

src_args=()
copy_parts=()
if volume_exists s2pro-hf-cache; then
  src_args+=(-v s2pro-hf-cache:/from-hf:ro)
  copy_parts+=("mkdir -p /to/huggingface && cp -a /from-hf/. /to/huggingface/")
fi
if volume_exists s2pro-voices; then
  src_args+=(-v s2pro-voices:/from-voices:ro)
  copy_parts+=("mkdir -p /to/voices && cp -a /from-voices/. /to/voices/")
fi
copy_cmd=""
for part in "${copy_parts[@]}"; do
  if [ -z "$copy_cmd" ]; then copy_cmd=$part; else copy_cmd="$copy_cmd && $part"; fi
done

log "== volumes before =="
docker volume ls --format '{{.Name}}' | sort | tee -a "$OUT"
if volume_exists data; then
  log "data volume: already present"
else
  log "command: docker volume create data"
  docker volume create data 2>&1 | tee -a "$OUT"
fi

log "== measurements before copy =="
log "command: docker run --rm -v s2pro-hf-cache:/from-hf:ro -v s2pro-voices:/from-voices:ro -v data:/to --entrypoint sh $IMAGE -c '<measure>'"
docker run --rm -v s2pro-hf-cache:/from-hf:ro -v s2pro-voices:/from-voices:ro -v data:/to \
  --entrypoint sh "$IMAGE" -c "$measure_cmd" 2>&1 | tee -a "$OUT"

log "== copy =="
log "command: docker run --rm -v s2pro-hf-cache:/from-hf:ro -v s2pro-voices:/from-voices:ro -v data:/to --entrypoint sh $IMAGE -c '$copy_cmd'"
docker run --rm -v s2pro-hf-cache:/from-hf:ro -v s2pro-voices:/from-voices:ro -v data:/to \
  --entrypoint sh "$IMAGE" -c "$copy_cmd" 2>&1 | tee -a "$OUT"
copy_rc=${PIPESTATUS[0]}
log "copy_exit=$copy_rc"

log "== measurements after copy =="
docker run --rm -v s2pro-hf-cache:/from-hf:ro -v s2pro-voices:/from-voices:ro -v data:/to \
  --entrypoint sh "$IMAGE" -c "$measure_cmd" 2>&1 | tee -a "$OUT"

log "== old volumes after =="
for name in s2pro-hf-cache s2pro-voices; do
  if volume_exists "$name"; then
    log "old_volume $name exists"
  else
    log "old_volume $name missing"
  fi
done
log "command: docker volume inspect --format '{{.Name}} {{.Mountpoint}}' data"
docker volume inspect --format '{{.Name}} {{.Mountpoint}}' data 2>&1 | tee -a "$OUT"
exit "$copy_rc"
