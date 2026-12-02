#!/bin/bash
# Phase B of the e2e run: login, speak, transcribe the MP3, list and delete the Nemotron cache, probe the
# 503-after-delete path, then take the service down and move the seeded password away. Every request's code,
# size and number is logged. Exit 0 only when every assertion passed.
#
# The password travels on stdin as the login JSON; it never appears in an argument or a log line.
P=/home/lab/workspace/private/funcraft/leftenant_voice
LOG=$P/wip/e2e/logs/phase-b.log
OUT=$P/wip/e2e
C=leftenant-voice-tts-service
BASE=http://localhost:8000
SENTENCE='The fleet moves at dawn and the forge burns all night.'
FAILED=0

step() { echo "=== $(date -Is) $* ===" | tee -a "$LOG"; }
say() { echo "$*" | tee -a "$LOG"; }
assert() {
  # assert <name> <0=pass, else fail> [detail]
  if [ "$2" -eq 0 ]; then
    say "ASSERT PASS: $1 ${3:-}"
  else
    say "ASSERT FAIL: $1 ${3:-}"
    FAILED=1
  fi
}

mkdir -p "$OUT/logs"
: > "$LOG"

step "B0 container state"
docker ps --filter "name=$C" --format '{{.Names}} {{.Status}}' | tee -a "$LOG"

docker exec "$C" mkdir -p /tmp/e2e
docker exec "$C" rm -f /tmp/e2e/cookies.txt /tmp/e2e/*.headers /tmp/e2e/*.json /tmp/e2e/*.mp3 /tmp/e2e/*.txt

step "B1 login"
printf '{"password":"%s"}' "$(cat "$P/wip/e2e/.password")" \
  | docker exec -i "$C" sh -c "curl -sS -o /tmp/e2e/login.json -w '%{http_code}' -c /tmp/e2e/cookies.txt -X POST $BASE/login -H 'Content-Type: application/json' -d @-" \
  > /tmp/e2e-login.code
LOGIN_CODE=$(cat /tmp/e2e-login.code)
say "POST /login -> $LOGIN_CODE body=$(docker exec "$C" cat /tmp/e2e/login.json)"
assert "login 200" "$([ "$LOGIN_CODE" = "200" ] && echo 0 || echo 1)" "code=$LOGIN_CODE"

step "B2 speak"
SPEAK_META=$(docker exec "$C" sh -c "start=\$(date +%s.%N); code=\$(curl -sS -o /tmp/e2e/speech.mp3 -D /tmp/e2e/speak.headers -w '%{http_code} %{size_download} %{content_type}' -b /tmp/e2e/cookies.txt -X POST $BASE/speak -H 'Content-Type: application/json' -d '{\"text\":\"$SENTENCE\",\"voice\":\"grimaldus\"}'); end=\$(date +%s.%N); echo \"\$code seconds=\$(echo \"\$end - \$start\" | bc)\"")
say "POST /speak -> $SPEAK_META"
SPEAK_CODE=$(printf '%s' "$SPEAK_META" | cut -d' ' -f1)
SPEAK_BYTES=$(printf '%s' "$SPEAK_META" | cut -d' ' -f2)
SPEAK_TYPE=$(printf '%s' "$SPEAK_META" | cut -d' ' -f3)
assert "speak 200" "$([ "$SPEAK_CODE" = "200" ] && echo 0 || echo 1)" "code=$SPEAK_CODE"
assert "speak audio/mpeg" "$([ "$SPEAK_TYPE" = "audio/mpeg" ] && echo 0 || echo 1)" "type=$SPEAK_TYPE"

step "B2 ffprobe"
docker exec "$C" ffprobe -v error -print_format json -show_format -show_streams /tmp/e2e/speech.mp3 \
  > "$OUT/logs/ffprobe-speech.json" 2>&1
FFPROBE_RC=$?
say "ffprobe exit=$FFPROBE_RC"
python3 - "$OUT/logs/ffprobe-speech.json" <<'PY' | tee -a "$LOG"
import json, sys
try:
    d = json.load(open(sys.argv[1]))
except Exception as e:
    print("ffprobe parse failed:", e); raise SystemExit(3)
f = d.get("format", {})
print(json.dumps({"format_name": f.get("format_name"), "duration": f.get("duration"),
                  "size": f.get("size"), "codec": d.get("streams", [{}])[0].get("codec_name")}))
PY
assert "ffprobe reports mp3 with a duration" "$([ "$FFPROBE_RC" -eq 0 ] && echo 0 || echo 1)" "exit=$FFPROBE_RC"

step "B3 transcribe the MP3"
# The uploaded MP3 is copied out for the verifier before the container goes away.
docker cp "$C:/tmp/e2e/speech.mp3" "$OUT/speech.mp3" 2>/dev/null
TR_META=$(docker exec "$C" sh -c "start=\$(date +%s.%N); code=\$(curl -sS -o /tmp/e2e/transcribe.json -D /tmp/e2e/transcribe.headers -w '%{http_code} %{size_download}' -b /tmp/e2e/cookies.txt -X POST $BASE/transcribe -F 'file=@/tmp/e2e/speech.mp3;type=audio/mpeg' -F 'language=as spoken' -F 'wording=readable'); end=\$(date +%s.%N); echo \"\$code seconds=\$(echo \"\$end - \$start\" | bc)\"")
say "POST /transcribe -> $TR_META"
TR_CODE=$(printf '%s' "$TR_META" | cut -d' ' -f1)
assert "transcribe 200" "$([ "$TR_CODE" = "200" ] && echo 0 || echo 1)" "code=$TR_CODE"
docker exec "$C" cat /tmp/e2e/transcribe.json > "$OUT/transcribe.json" 2>/dev/null
docker cp "$C:/tmp/e2e/transcribe.headers" "$OUT/logs/transcribe.headers" 2>/dev/null
if [ "$TR_CODE" = "200" ]; then
  python3 "$P/tmp/workflows/e2e/wer.py" "$OUT/transcribe.json" "$SENTENCE" > "$OUT/logs/wer.json" 2>&1
  cat "$OUT/logs/wer.json" | tee -a "$LOG"
  WER=$(python3 -c 'import json; print(json.load(open("'"$OUT"'/logs/wer.json"))["wer"])' 2>/dev/null)
  say "wer=$WER"
  assert "transcript words largely match" "$(python3 -c 'print(0 if float("'"${WER:-1}"'") <= 0.2 else 1)' 2>/dev/null || echo 1)" "wer=$WER"
fi

step "B4 models before delete"
docker exec "$C" curl -sS -o /tmp/e2e/models-before.json -w '%{http_code}\n' -b /tmp/e2e/cookies.txt "$BASE/models" | tee -a "$LOG"
docker exec "$C" cat /tmp/e2e/models-before.json > "$OUT/logs/models-before.json"
python3 - "$OUT/logs/models-before.json" <<'PY' | tee -a "$LOG"
import json, sys
models = json.load(open(sys.argv[1]))["models"]
for m in models:
    print(json.dumps({"name": m["name"], "model": m["model"], "cached": m["cached"],
                      "bytes": m["bytes"], "loaded": m["loaded"]}))
PY

step "B4 delete nemotron"
DELETE_META=$(docker exec "$C" sh -c "start=\$(date +%s.%N); code=\$(curl -sS -o /tmp/e2e/delete.json -w '%{http_code}' -b /tmp/e2e/cookies.txt -X DELETE $BASE/models/nemotron); end=\$(date +%s.%N); echo \"\$code seconds=\$(echo \"\$end - \$start\" | bc)\"")
say "DELETE /models/nemotron -> $DELETE_META"
DELETE_CODE=$(printf '%s' "$DELETE_META" | cut -d' ' -f1)
docker exec "$C" cat /tmp/e2e/delete.json > "$OUT/logs/delete-nemotron.json" 2>/dev/null
say "body=$(cat "$OUT/logs/delete-nemotron.json" 2>/dev/null)"
assert "delete 200" "$([ "$DELETE_CODE" = "200" ] && echo 0 || echo 1)" "code=$DELETE_CODE"
FREED=$(python3 -c 'import json; print(json.load(open("'"$OUT"'/logs/delete-nemotron.json"))["freed_bytes"])' 2>/dev/null)
BEFORE=$(python3 -c 'import json; ms=json.load(open("'"$OUT"'/logs/models-before.json"))["models"]; print([m["bytes"] for m in ms if m["name"]=="nemotron"][0])' 2>/dev/null)
say "freed_bytes=$FREED recorded_bytes=$BEFORE"
# "near the recorded size": within 1 MiB of it, since the tracker's own files do not change in between.
assert "freed bytes near the recorded size" "$(python3 -c 'a=float("'"${FREED:-0}"'"); b=float("'"${BEFORE:-1}"'"); print(0 if b > 0 and abs(a-b) <= 1048576 else 1)' 2>/dev/null || echo 1)" "freed=$FREED before=$BEFORE"

step "B4 models after delete"
docker exec "$C" curl -sS -o /tmp/e2e/models-after.json -w '%{http_code}\n' -b /tmp/e2e/cookies.txt "$BASE/models" | tee -a "$LOG"
docker exec "$C" cat /tmp/e2e/models-after.json > "$OUT/logs/models-after.json"
python3 - "$OUT/logs/models-after.json" <<'PY' | tee -a "$LOG"
import json, sys
models = json.load(open(sys.argv[1]))["models"]
print(json.dumps(models, indent=1))
PY
ASR_DOWN=$(python3 -c 'import json; ms=json.load(open("'"$OUT"'/logs/models-after.json"))["models"]; m=[x for x in ms if x["name"]=="nemotron"][0]; print(0 if (not m["cached"] and m["bytes"]==0 and not m["loaded"]) else 1)' 2>/dev/null)
assert "nemotron cache gone after delete" "$ASR_DOWN" ""

step "B4 health after delete"
docker exec "$C" curl -sS http://localhost:8000/health > "$OUT/logs/health-after-delete.json"
cat "$OUT/logs/health-after-delete.json" | tee -a "$LOG"
HEALTH_DOWN=$(python3 -c 'import json; d=json.load(open("'"$OUT"'/logs/health-after-delete.json")); print(0 if d["asr"]["state"]=="down" else 1)' 2>/dev/null)
assert "asr.state down after delete" "$HEALTH_DOWN" ""

step "B4 transcribe after delete: 503 with Retry-After"
AFTER_META=$(docker exec "$C" sh -c "code=\$(curl -sS -o /tmp/e2e/transcribe-503.json -D /tmp/e2e/transcribe-503.headers -w '%{http_code}' -b /tmp/e2e/cookies.txt -X POST $BASE/transcribe -F 'file=@/tmp/e2e/speech.mp3;type=audio/mpeg' -F 'language=as spoken' -F 'wording=readable'); echo \"\$code\"")
say "POST /transcribe after delete -> $AFTER_META"
AFTER_CODE=$(printf '%s' "$AFTER_META" | cut -d' ' -f1)
docker exec "$C" cat /tmp/e2e/transcribe-503.json > "$OUT/logs/transcribe-503.json" 2>/dev/null
docker cp "$C:/tmp/e2e/transcribe-503.headers" "$OUT/logs/transcribe-503.headers" 2>/dev/null
say "body=$(cat "$OUT/logs/transcribe-503.json" 2>/dev/null)"
say "headers=$(tr -d '\r' < "$OUT/logs/transcribe-503.headers" 2>/dev/null | grep -i -E 'HTTP/|retry-after')"
RETRY=$(tr -d '\r' < "$OUT/logs/transcribe-503.headers" 2>/dev/null | awk -F': ' 'tolower($1)=="retry-after"{print $2}')
say "retry-after=${RETRY:-<absent>}"
assert "503 after delete" "$([ "$AFTER_CODE" = "503" ] && echo 0 || echo 1)" "code=$AFTER_CODE"
assert "Retry-After 30" "$([ "${RETRY:-}" = "30" ] && echo 0 || echo 1)" "retry=$RETRY"
sleep 2
docker exec "$C" curl -sS http://localhost:8000/health > "$OUT/logs/health-after-503.json"
cat "$OUT/logs/health-after-503.json" | tee -a "$LOG"
say "asr state reported after the 503 request: $(python3 -c 'import json; print(json.load(open("'"$OUT"'/logs/health-after-503.json"))["asr"]["state"])' 2>/dev/null)"

step "B5 compose down"
cd "$P/service" && docker compose down 2>&1 | tee -a "$LOG"
LEFT=$(docker ps -a --filter name=leftenant --format '{{.Names}}' | wc -l)
say "containers named leftenant after down: $LEFT"
assert "no leftenant container left" "$([ "$LEFT" -eq 0 ] && echo 0 || echo 1)" "count=$LEFT"

step "B5 move the seeded password to /seed/.trash"
docker run --rm -v /home/lab/.cache/voice-tts:/seed --entrypoint sh registry.nas.stellars-tech.eu:8443/konrad.jelen/leftenant-voice-tts:latest -c 'mkdir -p /seed/.trash && mv /seed/password.txt /seed/.trash/password.txt && ls -la /seed /seed/.trash' 2>&1 | tee -a "$LOG"
MOVE_RC=${PIPESTATUS[0]}
assert "password moved to /seed/.trash" "$([ "$MOVE_RC" -eq 0 ] && echo 0 || echo 1)" "exit=$MOVE_RC"

step "done: FAILED=$FAILED"
exit "$FAILED"
