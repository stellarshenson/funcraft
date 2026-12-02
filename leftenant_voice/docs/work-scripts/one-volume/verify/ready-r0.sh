#!/bin/bash
# Independent round 0 readiness check: image on data with HF offline and GPU 0.
set -u
P=/home/lab/workspace/private/funcraft/leftenant_voice
V=$P/wip/one-volume/verify
IMAGE="registry.nas.stellars-tech.eu:8443/konrad.jelen/leftenant-voice/s2pro-tts:$(cat "$P/service/VERSION")"
NAME=s2pro-verify-ready-r0
OUT=$V/ready-r0.log
: > "$OUT"
docker rm -f "$NAME" >/dev/null 2>&1

t0=$(date +%s)
echo "start=$(date -u +%FT%TZ)" >> "$OUT"
docker run -d --name "$NAME" --gpus device=0 -e HF_HUB_OFFLINE=1 -v data:/data "$IMAGE" >> "$OUT" 2>&1
run_rc=$?
state=""
body=""
if [ "$run_rc" -eq 0 ]; then
  for i in $(seq 1 900); do
    body=$(docker exec "$NAME" curl -fsS --max-time 5 http://localhost:8000/health 2>/dev/null) || body=""
    state=$(printf '%s' "$body" | python3 -c 'import json, sys
try:
    print(json.load(sys.stdin).get("state", ""))
except Exception:
    print("")' 2>/dev/null)
    case "$state" in ready|error) break;; esac
    if [ $((i % 30)) -eq 0 ]; then echo "elapsed=$(( $(date +%s) - t0 ))s state=${body:-none}" >> "$OUT"; fi
    sleep 1
  done
fi
seconds=$(( $(date +%s) - t0 ))
docker logs "$NAME" > "$V/ready-r0-container.log" 2>&1
downloading=$(grep -ci 'downloading' "$V/ready-r0-container.log" || true)
docker exec "$NAME" curl -fsS --max-time 30 http://localhost:8000/voices > "$V/ready-r0-voices.json" 2>/dev/null || echo '{}' > "$V/ready-r0-voices.json"
docker rm -f "$NAME" >> "$OUT" 2>&1
cleanup_rc=$?
python3 - "$V/ready-r0.json" "$state" "$seconds" "$downloading" "$run_rc" "$cleanup_rc" "$body" <<'PY'
import json
import sys
path, state, seconds, downloading, run_rc, cleanup_rc, body = sys.argv[1:8]
record = {
    "state": state,
    "seconds": int(seconds),
    "downloading_lines": int(downloading or 0),
    "run_exit": int(run_rc),
    "cleanup_exit": int(cleanup_rc),
    "health_body": body,
    "finished": "HF_HUB_OFFLINE=1, GPU 0, data:/data",
}
with open(path, "w") as handle:
    json.dump(record, handle, indent=1)
PY
echo "done=$(date -u +%FT%TZ) seconds=$seconds state=$state downloading=$downloading cleanup=$cleanup_rc" >> "$OUT"
