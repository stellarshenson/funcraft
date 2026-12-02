#!/bin/bash
# Readiness poll for the e2e run: samples /health inside the container every 30 s until both models are
# ready, either reports an error, or 120 minutes pass. Every sample goes to stdout (the log is the record).
# Exit: 0 ready, 1 error state, 2 timeout. Idempotent: re-running only resumes the sampling.
CONTAINER=leftenant-voice-tts-service
DEADLINE=$(( $(date +%s) + 7200 ))
echo "[$(date -Is)] poll start; deadline $(date -d "@$DEADLINE" -Is)"

while :; do
  body=$(docker exec "$CONTAINER" curl -fsS --max-time 10 http://localhost:8000/health 2>&1)
  code=$?
  echo "[$(date -Is)] exit=$code $body"
  if [ "$code" -eq 0 ]; then
    phases=$(printf '%s' "$body" | python3 -c 'import json,sys; d=json.load(sys.stdin); print(d["state"], d["asr"]["state"])' 2>/dev/null)
    case "$phases" in
      "ready ready")
        echo "[$(date -Is)] READY"
        exit 0
        ;;
      *error*)
        echo "[$(date -Is)] ERROR state: $phases"
        exit 1
        ;;
    esac
  fi
  if [ "$(date +%s)" -ge "$DEADLINE" ]; then
    echo "[$(date -Is)] TIMEOUT"
    exit 2
  fi
  sleep 30
done
