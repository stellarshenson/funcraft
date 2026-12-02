#!/usr/bin/env bash
# One compose start of leftenant-voice-tts-service for the rename run. The password lives only in PW and
# reaches the container on stdin; it is never printed and never on argv. Idempotent: it always downs first.
set -u
P=/home/lab/workspace/private/funcraft/leftenant_voice
L=$P/wip/compose-rename/logs
SERVICE=leftenant-voice-tts-service
IMAGE=registry.nas.stellars-tech.eu:8443/konrad.jelen/leftenant-voice-tts:latest
mkdir -p "$L"
cd "$P/service" || exit 1

PW=$(python3 -c 'import secrets; print(secrets.token_urlsafe(24))')

docker compose down >"$L/down-before.txt" 2>&1
echo "down-before exit=$?" >"$L/down-before-exit.txt"

printf '%s' "$PW" | docker run --rm -i -v /home/lab/.cache/voice-tts:/seed --entrypoint sh "$IMAGE" \
  -c 'mkdir -p /seed && cat > /seed/password.txt && chmod 600 /seed/password.txt' \
  >"$L/seed.txt" 2>&1
echo "seed exit=$?" >"$L/seed-exit.txt"

docker compose up -d >"$L/up.txt" 2>&1
echo "up exit=$?" >"$L/up-exit.txt"

state=unknown
for _ in $(seq 1 40); do
  state=$(docker inspect --format '{{.State.Health.Status}}' "$SERVICE" 2>/dev/null)
  [ "$state" = healthy ] && break
  sleep 3
done
echo "health status=$state" >"$L/health-state.txt"

docker compose ps >"$L/ps-up.txt" 2>&1
docker compose port "$SERVICE" 8000 >"$L/port.txt" 2>&1
echo "port exit=$?" >"$L/port-exit.txt"

docker compose exec -T "$SERVICE" curl -fsS http://localhost:8000/health \
  >"$L/health.json" 2>"$L/health.stderr.txt"
echo "health exit=$?" >"$L/health-exit.txt"

printf '{"password": "%s"}' "$PW" | docker compose exec -T "$SERVICE" curl -sS -o /dev/null \
  -c /tmp/s2pro-cookies -X POST http://localhost:8000/login -H 'Content-Type: application/json' \
  --data-binary @- -w '%{http_code}' >"$L/login-status.txt" 2>"$L/login.stderr.txt"
echo "login exit=$?" >"$L/login-exit.txt"

docker compose exec -T "$SERVICE" curl -sS -b /tmp/s2pro-cookies http://localhost:8000/session \
  >"$L/session.json" 2>"$L/session.stderr.txt"
echo "session exit=$?" >"$L/session-exit.txt"

docker compose exec -T "$SERVICE" rm -f /tmp/s2pro-cookies >/dev/null 2>&1

docker compose down >"$L/down.txt" 2>&1
echo "down exit=$?" >"$L/down-exit.txt"
docker compose ps -a >"$L/ps-after-down.txt" 2>&1

docker run --rm -v /home/lab/.cache/voice-tts:/seed --entrypoint sh "$IMAGE" \
  -c 'mkdir -p /seed/.trash && mv /seed/password.txt "/seed/.trash/password.txt.trashed-$(date +%F)" && ls -la /seed /seed/.trash' \
  >"$L/password-removed.txt" 2>&1
echo "move exit=$?" >>"$L/password-removed.txt"
