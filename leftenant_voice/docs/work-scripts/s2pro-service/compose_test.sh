#!/bin/bash
# Compose half of step 4a: launch service/compose.yml with .env.example, check it, stop it.
set -u
P=/home/lab/workspace/private/funcraft/leftenant_voice
TO="docker compose -f $P/service/compose.yml --env-file $P/service/.env.example"
$TO down
$TO up -d
for i in $(seq 1 120); do
  status=$($TO ps --format '{{.Status}}' 2>/dev/null | head -1)
  echo "$(date +%T) ${status:-no status}"
  case "$status" in *healthy*) break ;; esac
  sleep 5
done
echo "health: $($TO exec -T s2pro-tts curl -fsS http://localhost:8000/health)"
echo "voices: $($TO exec -T s2pro-tts curl -fsS http://localhost:8000/voices)"
echo "speak: $($TO exec -T s2pro-tts curl -sS -o /tmp/compose.mp3 -w '%{http_code}' -X POST http://localhost:8000/speak -H 'Content-Type: application/json' -d '{"text": "The machine spirits answer.", "voice": "grimaldus"}')"
$TO exec -T s2pro-tts ffprobe -v error -show_entries format=duration,format_name:stream=codec_name,sample_rate,channels -of default=noprint_wrappers=1 /tmp/compose.mp3
$TO ps
$TO down
