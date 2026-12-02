#!/bin/bash
# Container check of the engine layer: /health before the load, s2pro serves an MP3, auk-flash is unknown.
set -euo pipefail
P=/home/lab/workspace/private/funcraft/leftenant_voice
IMAGE=registry.nas.stellars-tech.eu:8443/konrad.jelen/leftenant-voice/s2pro-tts:0.1.0
NAME=goal-engines
OUT=$P/tmp/workflows/goal-trackers/engine-run
trap 'docker rm -f $NAME >/dev/null 2>&1 || true' EXIT
docker rm -f $NAME >/dev/null 2>&1 || true
start=$(date +%s)
docker run -d --name $NAME --gpus device=0 -e IDLE_UNLOAD_SECONDS=600 \
  -v /home/lab/.cache/huggingface:/root/.cache/huggingface:ro $IMAGE >/dev/null

for _ in $(seq 1 60); do
  if body=$(docker exec $NAME curl -fsS http://localhost:8000/health 2>/dev/null); then
    echo "early /health after $(( $(date +%s) - start )) s: $body"
    break
  fi
  sleep 1
done

for _ in $(seq 1 200); do
  body=$(docker exec $NAME curl -fsS http://localhost:8000/health 2>/dev/null || true)
  if echo "$body" | grep -q '"loaded":true'; then
    echo "loaded after $(( $(date +%s) - start )) s: $body"
    break
  fi
  sleep 2
done

docker exec $NAME curl -s http://localhost:8000/voices > "$OUT/container-voices.json"
docker exec $NAME curl -s -X POST http://localhost:8000/speak -H 'Content-Type: application/json' \
  -d '{"text":"Brothers, we stand upon the wall and we do not yield.","voice":"grimaldus","engine":"s2pro"}' \
  -o /tmp/container-s2pro.mp3 -w 's2pro %{http_code} %{content_type} %{size_download} bytes in %{time_total} s\n'
docker exec $NAME curl -s -X POST http://localhost:8000/speak -H 'Content-Type: application/json' \
  -d '{"text":"hello","voice":"grimaldus","engine":"auk-flash"}' -w '\nauk-flash %{http_code}\n'
echo "container health: $(docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else}}no healthcheck{{end}}' $NAME)"
docker cp $NAME:/tmp/container-s2pro.mp3 "$OUT/container-s2pro.mp3"
