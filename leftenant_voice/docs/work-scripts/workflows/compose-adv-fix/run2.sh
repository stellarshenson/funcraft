#!/bin/bash
# compose-adv-fix definitive run: a predecessor container the renamed compose project must remove,
# the seeded secret, compose start, GPU env, port, health, login, session, down, secret cleanup.
# The password is generated here, piped into the one-shot container on stdin and into curl on stdin;
# it is never printed and never appears on a command line.
set -u
cd /home/lab/workspace/private/funcraft/leftenant_voice || exit 1
L=wip/compose-adv-fix/logs
IMAGE=registry.nas.stellars-tech.eu:8443/konrad.jelen/leftenant-voice-tts:latest
SVC=leftenant-voice-tts-service
SEED=/home/lab/.cache/voice-tts
mkdir -p "$L"

# stray probes from the diagnosis, and any project container left behind
docker rm -f testA testB testC testD testE testF nvapi1 nvapi2 nvapi3 nvapi4 nvapi5 nvapi6 nvprobe nvprobe2 > "$L/00-cleanup.txt" 2>&1
(cd service && docker compose down) > "$L/00-down-before.txt" 2>&1
echo "down_before_exit=$?" >> "$L/00-down-before.txt"

PW=$(openssl rand -hex 24)
printf '%s' "$PW" | docker run --rm -i -v "$SEED":/seed --entrypoint sh "$IMAGE" \
  -c 'mkdir -p /seed && cat > /seed/password.txt && chmod 600 /seed/password.txt'
echo "seed_exit=$?" > "$L/03-seed.txt"

# The predecessor from the pre-rename compose file: same project, a service the new file no longer
# names. com.docker.compose.config-hash is the label compose writes on every container it creates and
# the one its orphan filter needs; the brief's two-label command alone is invisible to compose 5.1.3.
docker run -d --name voice-tts-service \
  --label com.docker.compose.project=service \
  --label com.docker.compose.service=voice-tts-service \
  --label com.docker.compose.config-hash=predecessor \
  --entrypoint sleep "$IMAGE" 300 > "$L/02-dummy-id.txt" 2>&1
echo "dummy_exit=$?" >> "$L/02-dummy-id.txt"
docker ps > "$L/02-ps-with-dummy.txt" 2>&1
docker inspect voice-tts-service --format '{{json .Config.Labels}}' > "$L/02-dummy-labels.json" 2>&1

(cd service && docker compose up -d --remove-orphans) > "$L/04-up.txt" 2>&1
echo "up_exit=$?" > "$L/04-up-exit.txt"

docker ps -a > "$L/05-ps-after-up.txt" 2>&1
docker ps > "$L/05-ps-running.txt" 2>&1
grep -i orphan "$L/04-up.txt" > "$L/13-orphan-grep.txt" 2>&1
echo "orphan_grep_exit=$?" >> "$L/13-orphan-grep.txt"

if docker ps -a --format '{{.Names}}' | grep -qx voice-tts-service; then
  docker rm -f voice-tts-service > "$L/05-dummy-fallback-remove.txt" 2>&1
  echo "fallback_remove_exit=$?" >> "$L/05-dummy-fallback-remove.txt"
fi

(cd service && docker compose exec -T "$SVC" printenv NVIDIA_VISIBLE_DEVICES) > "$L/06-nvidia-exec.txt" 2>&1
echo "nvidia_exec_exit=$?" >> "$L/06-nvidia-exec.txt"
(cd service && docker compose exec -T "$SVC" sh -c 'tr "\0" "\n" < /proc/1/environ | grep "^NVIDIA_VISIBLE_DEVICES="') > "$L/06-nvidia-pid1.txt" 2>&1
echo "nvidia_pid1_exit=$?" >> "$L/06-nvidia-pid1.txt"

(cd service && docker compose port "$SVC" 8000) > "$L/07-port.txt" 2>&1
echo "port_exit=$?" >> "$L/07-port.txt"

health=000
for _ in $(seq 1 150); do
  health=$( (cd service && docker compose exec -T "$SVC" curl -sS -o /tmp/advfix-health.json -w '%{http_code}' http://localhost:8000/health) 2>/dev/null )
  [ "$health" = 200 ] && break
  sleep 2
done
echo "health_status=$health" > "$L/08-health.txt"
(cd service && docker compose exec -T "$SVC" cat /tmp/advfix-health.json) >> "$L/08-health.txt" 2>&1

printf '%s' "{\"password\":\"$PW\"}" | (cd service && docker compose exec -T "$SVC" \
  curl -sS -c /tmp/advfix-cookies -o /dev/null -w '%{http_code}' \
  -X POST http://localhost:8000/login -H 'Content-Type: application/json' -d @-) \
  > "$L/09-login.txt" 2>&1
echo "login_exit=$?" >> "$L/09-login.txt"

(cd service && docker compose exec -T "$SVC" curl -sS -b /tmp/advfix-cookies http://localhost:8000/session) \
  > "$L/10-session.json" 2>&1
echo "session_exit=$?" >> "$L/10-session.json"

(cd service && docker compose down) > "$L/11-down.txt" 2>&1
echo "down_exit=$?" >> "$L/11-down.txt"
docker ps -a > "$L/11-ps-after-down.txt" 2>&1

TS=$(date -u +%Y%m%dT%H%M%SZ)
docker run --rm -v "$SEED":/seed --entrypoint sh "$IMAGE" \
  -c 'mkdir -p /seed/.trash && mv /seed/password.txt "/seed/.trash/password.txt.trashed-advfix-'"$TS"'" && ls -la /seed && echo --- && ls -la /seed/.trash' \
  > "$L/12-password-moved.txt" 2>&1
echo "move_exit=$?" >> "$L/12-password-moved.txt"
unset PW
