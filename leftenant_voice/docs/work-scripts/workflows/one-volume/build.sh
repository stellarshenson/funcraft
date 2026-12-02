#!/bin/bash
# Rebuild the service image with the classic builder and record the id, size and duration.
set -u
P=/home/lab/workspace/private/funcraft/leftenant_voice
W=$P/tmp/workflows/one-volume
cd "$P" || exit 1
image="registry.nas.stellars-tech.eu:8443/konrad.jelen/leftenant-voice/s2pro-tts:$(cat service/VERSION)"
before=$(docker image inspect --format '{{.Id}}' "$image" 2>/dev/null || echo none)
start=$(date +%s)
date -u +%FT%TZ > "$W/artifacts/build-start.txt"
make -f s2pro.mk docker-build
rc=$?
end=$(date +%s)
printf 'before_id=%s\n' "$before" > "$W/artifacts/build.json"
printf 'after_id=%s\n' "$(docker image inspect --format '{{.Id}}' "$image" 2>/dev/null || echo none)" >> "$W/artifacts/build.json"
printf 'size_bytes=%s\n' "$(docker image inspect --format '{{.Size}}' "$image" 2>/dev/null || echo none)" >> "$W/artifacts/build.json"
printf 'start_epoch=%s\nend_epoch=%s\nduration_seconds=%s\nexit=%s\n' "$start" "$end" "$((end - start))" "$rc" >> "$W/artifacts/build.json"
echo "EXIT=$rc DURATION_SECONDS=$((end - start))"
exit "$rc"
