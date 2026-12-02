#!/bin/bash
# Independent verify run for compose-adv-fix. Password stays in PW, never printed.
set -u
P=/home/lab/workspace/private/funcraft/leftenant_voice
V=$P/wip/compose-adv-fix/verify
IMG=registry.nas.stellars-tech.eu:8443/konrad.jelen/leftenant-voice-tts:latest
cd "$P" || exit 1

echo "== A: predecessor dummy =="
docker run -d --name voice-tts-service \
  --label com.docker.compose.project=service \
  --label com.docker.compose.service=voice-tts-service \
  --entrypoint sleep "$IMG" 300
docker ps --format '{{.Names}}\t{{.Status}}\t{{.Image}}' | tee "$V/01-ps-with-dummy.txt"

echo "== B: seed password =="
PW=$(openssl rand -base64 24 | tr -d '/+=\n')
printf '%s' "$PW" | docker run --rm -i -v /home/lab/.cache/voice-tts:/seed --entrypoint sh "$IMG" \
  -c 'mkdir -p /seed && cat > /seed/password.txt && chmod 600 /seed/password.txt'
echo "seed_exit=$?"
docker run --rm -v /home/lab/.cache/voice-tts:/seed --entrypoint sh "$IMG" \
  -c 'ls -l /seed/password.txt | sed "s/^/daemon: /"' | tee "$V/02-seed.txt"

echo "== C: up --remove-orphans =="
cd "$P/service" || exit 1
docker compose up -d --remove-orphans 2>&1 | tee "$V/03-up.txt"
echo "up_exit=${PIPESTATUS[0]}" | tee "$V/03-up-exit.txt"
echo "orphan-warning-grep:" | tee -a "$V/03-up.txt"
grep -i orphan "$V/03-up.txt" | tee "$V/03-orphan-grep.txt" || echo "no orphan warning in up output" | tee "$V/03-orphan-grep.txt"

echo "== D: containers after up =="
docker ps -a --format '{{.Names}}\t{{.Status}}\t{{.Image}}' | tee "$V/04-ps-after-up.txt"
echo "dummy-present:" | tee "$V/04-dummy-check.txt"
docker ps -a --filter name=^voice-tts-service$ --format '{{.Names}}\t{{.Status}}' | tee -a "$V/04-dummy-check.txt"
echo "---" | tee -a "$V/04-dummy-check.txt"

echo "== E: NVIDIA variable =="
docker compose exec -T leftenant-voice-tts-service printenv NVIDIA_VISIBLE_DEVICES | tee "$V/05-nvidia-exec.txt"
docker compose exec -T leftenant-voice-tts-service sh -c 'tr "\0" "\n" < /proc/1/environ | grep ^NVIDIA_VISIBLE_DEVICES=' | tee "$V/05-nvidia-pid1.txt"
docker compose exec -T leftenant-voice-tts-service nvidia-smi -L 2>&1 | tee "$V/05-nvidia-smi.txt"

echo "== F: port, health, login, session =="
docker compose port leftenant-voice-tts-service 8000 | tee "$V/06-port.txt"
for i in $(seq 1 30); do
  code=$(docker compose exec -T leftenant-voice-tts-service curl -s -o /dev/null -w '%{http_code}' http://localhost:8000/health)
  [ "$code" = "200" ] && break
  sleep 2
done
echo "health=$code" | tee "$V/07-health.txt"
printf '%s' "{\"password\":\"$PW\"}" | docker compose exec -T leftenant-voice-tts-service sh -c '
  curl -s -c /tmp/jar -o /dev/null -w "login=%{http_code}\n" -H "Content-Type: application/json" --data-binary @- http://localhost:8000/login
  curl -s -b /tmp/jar http://localhost:8000/session; echo' | tee "$V/08-login-session.txt"
unset PW

echo "== G: down =="
docker compose down 2>&1 | tee "$V/09-down.txt"
docker ps -a --format '{{.Names}}\t{{.Status}}\t{{.Image}}' | tee "$V/10-ps-after-down.txt"

echo "== H: move seeded password to /seed/.trash =="
TS=$(date -u +%Y%m%dT%H%M%SZ)
docker run --rm -v /home/lab/.cache/voice-tts:/seed --entrypoint sh "$IMG" -c \
  'mkdir -p /seed/.trash && mv /seed/password.txt "/seed/.trash/password.txt.trashed-verify-'"$TS"'" && ls -la /seed /seed/.trash' | tee "$V/11-password-moved.txt"

echo "== I: unit tests =="
cd "$P" || exit 1
make -f s2pro.mk test 2>&1 | tail -5 | tee "$V/12-unit.log"
echo "unit_exit=${PIPESTATUS[0]}" | tee "$V/12-unit-exit.txt"
