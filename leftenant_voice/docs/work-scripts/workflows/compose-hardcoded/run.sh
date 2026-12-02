#!/bin/bash
# The plain compose start: seed the password on the Docker host, up with no .env and no override,
# read the assigned port back, then health, login and session, and down.
set -u

P=/home/lab/workspace/private/funcraft/leftenant_voice
L="$P/wip/compose-hardcoded/logs"
IMAGE=registry.nas.stellars-tech.eu:8443/konrad.jelen/leftenant-voice/voice-tts:latest
cd "$P/service" || exit 1

# start from no container so the run below is the one recorded
docker compose down > "$L/down-before.txt" 2>&1

PW=$(head -c 18 /dev/urandom | base64 | tr -d '/+=')
printf '%s' "$PW" | docker run --rm -i -v /home/lab/.cache/voice-tts:/seed --entrypoint sh "$IMAGE" -c 'mkdir -p /seed && cat > /seed/password.txt && chmod 600 /seed/password.txt' > "$L/seed-step.txt" 2>&1
echo "seed exit=$?" > "$L/seed-exit.txt"

docker compose up -d > "$L/up.txt" 2>&1
echo "up exit=$?" > "$L/up-exit.txt"

docker compose port voice-tts-service 8000 > "$L/port.txt" 2>&1

health=1
for _ in $(seq 1 60); do
  if docker compose exec -T voice-tts-service curl -fsS http://localhost:8000/health > "$L/health.json" 2> "$L/health.stderr.txt"; then
    health=0
    break
  fi
  sleep 5
done
echo "health exit=$health" > "$L/health-exit.txt"

docker compose ps -a > "$L/ps-up.txt" 2>&1
docker inspect --format '{{.State.Status}} healthy={{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}} ports={{json .NetworkSettings.Ports}}' voice-tts-service > "$L/container-state.txt" 2>&1
docker compose logs --no-log-prefix voice-tts-service > "$L/container.log" 2>&1

printf '{"password":"%s"}' "$PW" | docker compose exec -T voice-tts-service curl -sS -o /dev/null -c /tmp/s2pro-cookies -X POST -H 'Content-Type: application/json' -d @- -w '%{http_code}' http://localhost:8000/login > "$L/login-status.txt" 2> "$L/login.stderr.txt"
echo "login exit=$?" > "$L/login-exit.txt"

docker compose exec -T voice-tts-service curl -sS -b /tmp/s2pro-cookies http://localhost:8000/session > "$L/session.json" 2> "$L/session.stderr.txt"
echo "session exit=$?" > "$L/session-exit.txt"

docker compose down > "$L/down.txt" 2>&1
docker compose ps -a > "$L/ps-after-down.txt" 2>&1

unset PW
