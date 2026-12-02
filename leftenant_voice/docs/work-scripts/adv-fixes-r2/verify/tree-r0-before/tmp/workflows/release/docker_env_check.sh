#!/bin/bash
# ACC-DOCKER-35: the image declares an ENV default for every runtime setting app.py reads, and -e overrides it.
# Usage: docker_env_check.sh <image>   Writes tmp/workflows/release/docker-env.txt.
set -u
P=/home/lab/workspace/private/funcraft/leftenant_voice
W=$P/tmp/workflows/release
IMAGE=$1
OUT=$W/docker-env.txt
{
  echo "# docker image inspect (id and the four runtime settings)"
  docker image inspect --format '{{.Id}}' "$IMAGE"
  docker image inspect --format '{{range .Config.Env}}{{println .}}{{end}}' "$IMAGE" \
    | grep -E '^(VOICES_DIR|ENGINE|MAX_TEXT_CHARS|IDLE_UNLOAD_SECONDS)='
  echo "# docker run without -e"
  docker run --rm --entrypoint env "$IMAGE" \
    | grep -E '^(VOICES_DIR|ENGINE|MAX_TEXT_CHARS|IDLE_UNLOAD_SECONDS)='
  echo "# docker run -e IDLE_UNLOAD_SECONDS=10 -e MAX_TEXT_CHARS=2000"
  docker run --rm -e IDLE_UNLOAD_SECONDS=10 -e MAX_TEXT_CHARS=2000 --entrypoint env "$IMAGE" \
    | grep -E '^(MAX_TEXT_CHARS|IDLE_UNLOAD_SECONDS)='
} > "$OUT" 2>&1
cat "$OUT"
