#!/bin/bash
# Start the image on the migrated data volume with Hugging Face offline and wait for /health ready.
# The lab session cannot reach the daemon's published ports, so /health is read inside the container.
# Stops and removes the container afterwards; writes W/logs/ready-check.json.
set -u
P=/home/lab/workspace/private/funcraft/leftenant_voice
W=$P/tmp/workflows/one-volume
IMAGE="registry.nas.stellars-tech.eu:8443/konrad.jelen/leftenant-voice/s2pro-tts:$(cat "$P/service/VERSION")"
NAME=s2pro-one-volume-ready
OUT=$W/logs/ready-check.log
: > "$OUT"
docker rm -f "$NAME" >/dev/null 2>&1

t0=$(date +%s)
docker run -d --name "$NAME" --gpus device=0 -e HF_HUB_OFFLINE=1 -v data:/data "$IMAGE" >> "$OUT" 2>&1
run_rc=$?
state=""
body=""
if [ "$run_rc" -eq 0 ]; then
  for _ in $(seq 1 900); do
    body=$(docker exec "$NAME" curl -fsS --max-time 5 http://localhost:8000/health 2>/dev/null) || body=""
    state=$(printf '%s' "$body" | python3 -c 'import json, sys
try:
    print(json.load(sys.stdin).get("state", ""))
except Exception:
    print("")' 2>/dev/null)
    [ "$state" = "ready" ] && break
    [ "$state" = "error" ] && break
    sleep 1
  done
fi
seconds=$(( $(date +%s) - t0 ))
docker logs "$NAME" > "$W/logs/ready-container.log" 2>&1
downloading=$(grep -c "downloading" "$W/logs/ready-container.log" 2>/dev/null || true)
docker exec "$NAME" curl -fsS --max-time 30 http://localhost:8000/voices > "$W/logs/ready-voices.json" 2>/dev/null || true
docker rm -f "$NAME" >> "$OUT" 2>&1
cleanup_rc=$?

python3 - "$W/logs/ready-check.json" "$state" "$seconds" "$downloading" "$run_rc" "$cleanup_rc" <<'PY'
import json
import sys
path, state, seconds, downloading, run_rc, cleanup_rc = sys.argv[1:7]
record = {
    "state": state,
    "seconds": int(seconds),
    "downloading_lines": int(downloading or 0),
    "run_exit": int(run_rc),
    "cleanup_exit": int(cleanup_rc),
    "started": "HF_HUB_OFFLINE=1, GPU 0, data:/data",
}
with open(path, "w") as handle:
    json.dump(record, handle, indent=1)
PY
cat "$W/logs/ready-check.json"
[ "$state" = "ready" ] && [ "$downloading" = "0" ]
