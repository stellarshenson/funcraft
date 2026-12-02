#!/bin/bash
# compose-adv-fix apply run: predecessor orphan, seeded secret, compose start, GPU env, login, down.
# The password is generated here, piped into the one-shot container on stdin and into curl on stdin;
# it is never printed and never appears on a command line.
set -u
cd /home/lab/workspace/private/funcraft/leftenant_voice || exit 1
L=wip/compose-adv-fix/logs
IMAGE=registry.nas.stellars-tech.eu:8443/konrad.jelen/leftenant-voice-tts:latest
SVC=leftenant-voice-tts-service
SEED=/home/lab/.cache/voice-tts
mkdir -p "$L"

docker ps -a > "$L/01-ps-before.txt" 2>&1

docker run -d --name voice-tts-service \
  --label com.docker.compose.project=service \
  --label com.docker.compose.service=voice-tts-service \
  --entrypoint sleep "$IMAGE" 300 > "$L/02-dummy-id.txt" 2>&1
echo "dummy_exit=$?" >> "$L/02-dummy-id.txt"
docker ps > "$L/02-ps-with-dummy.txt" 2>&1

PW=$(openssl rand -hex 24)
printf '%s' "$PW" | docker run --rm -i -v "$SEED":/seed --entrypoint sh "$IMAGE" \
  -c 'mkdir -p /seed && cat > /seed/password.txt && chmod 600 /seed/password.txt'
echo "seed_exit=$?" > "$L/03-seed.txt"

cd service || exit 1
docker compose up -d --remove-orphans > ../"$L"/04-up.txt 2>&1
echo "up_exit=$?" > ../"$L"/04-up-exit.txt
cd .. || exit 1

docker ps -a > "$L/05-ps-after-up.txt" 2>&1
docker ps > "$L/05-ps-running.txt" 2>&1
grep -i orphan "$L/04-up.txt" > "$L/13-orphan-grep.txt" 2>&1
echo "orphan_grep_exit=$?" >> "$L/13-orphan-grep.txt"

if docker ps -a --format '{{.Names}}' | grep -qx voice-tts-service; then
  docker rm -f voice-tts-service > "$L/05-dummy-fallback-remove.txt" 2>&1
  echo "fallback_remove_exit=$?" >> "$L/05-dummy-fallback-remove.txt"
fi

cd service || exit 1
docker compose exec -T "$SVC" printenv NVIDIA_VISIBLE_DEVICES > ../"$L"/06-nvidia.txt 2>&1
echo "nvidia_exit=$?" >> ../"$L"/06-nvidia.txt

docker compose port "$SVC" 8000 > ../"$L"/07-port.txt 2>&1
echo "port_exit=$?" >> ../"$L"/07-port.txt

health=000
for _ in $(seq 1 150); do
  health=$(docker compose exec -T "$SVC" curl -sS -o /tmp/advfix-health.json -w '%{http_code}' http://localhost:8000/health 2>/dev/null)
  [ "$health" = 200 ] && break
  sleep 2
done
echo "health_status=$health" > ../"$L"/08-health.txt
docker compose exec -T "$SVC" cat /tmp/advfix-health.json >> ../"$L"/08-health.txt 2>&1

printf '%s' "{\"password\":\"$PW\"}" | docker compose exec -T "$SVC" \
  curl -sS -c /tmp/advfix-cookies -o /dev/null -w '%{http_code}' \
  -X POST http://localhost:8000/login -H 'Content-Type: application/json' -d @- \
  > ../"$L"/09-login.txt 2>&1
echo "login_exit=$?" >> ../"$L"/09-login.txt

docker compose exec -T "$SVC" curl -sS -b /tmp/advfix-cookies http://localhost:8000/session \
  > ../"$L"/10-session.json 2>&1
echo "session_exit=$?" >> ../"$L"/10-session.json

docker compose down > ../"$L"/11-down.txt 2>&1
echo "down_exit=$?" >> ../"$L"/11-down.txt
cd .. || exit 1
docker ps -a > "$L/11-ps-after-down.txt" 2>&1

TS=$(date -u +%Y%m%dT%H%M%SZ)
docker run --rm -v "$SEED":/seed --entrypoint sh "$IMAGE" \
  -c 'mkdir -p /seed/.trash && mv /seed/password.txt "/seed/.trash/password.txt.trashed-advfix-'"$TS"'" && ls -la /seed && echo --- && ls -la /seed/.trash' \
  > "$L/12-password-moved.txt" 2>&1
echo "move_exit=$?" >> "$L/12-password-moved.txt"
unset PW
