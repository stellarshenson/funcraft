#!/bin/bash
# Independent compose verification for the leftenant-voice-tts rename.
# The password is generated here, written through the README one-shot container on stdin,
# used for the login, and moved to /seed/.trash afterwards. It is never printed or put on argv.
set -u
cd /home/lab/workspace/private/funcraft/leftenant_voice || exit 1
V=wip/compose-rename/verify
IMAGE=registry.nas.stellars-tech.eu:8443/konrad.jelen/leftenant-voice-tts:latest
SVC=leftenant-voice-tts-service
SEED=/home/lab/.cache/voice-tts

PW=$(openssl rand -hex 24)

printf '%s' "$PW" | docker run --rm -i -v "$SEED":/seed --entrypoint sh "$IMAGE" \
  -c 'mkdir -p /seed && cat > /seed/password.txt && chmod 600 /seed/password.txt'
echo "seed_exit=$?"
docker run --rm -v "$SEED":/seed --entrypoint sh "$IMAGE" -c 'ls -l /seed/password.txt' > "$V/06-seed-listed.txt" 2>&1
echo "seed_list_exit=$?"

cd service || exit 1
docker compose up -d > ../"$V"/07-up.txt 2>&1
echo "up_exit=$?"
docker compose ps > ../"$V"/07-ps-up.txt 2>&1

health=000
for _ in $(seq 1 150); do
  health=$(docker compose exec -T "$SVC" curl -sS -o /tmp/verify-health.json -w '%{http_code}' http://localhost:8000/health 2>/dev/null)
  [ "$health" = 200 ] && break
  sleep 2
done
echo "health_status=$health" > ../"$V"/08-health.txt
docker compose exec -T "$SVC" cat /tmp/verify-health.json >> ../"$V"/08-health.txt 2>&1

docker compose port "$SVC" 8000 > ../"$V"/09-port.txt 2>&1
echo "port_exit=$?" >> ../"$V"/09-port.txt

printf '%s' "{\"password\":\"$PW\"}" | docker compose exec -T "$SVC" \
  curl -sS -c /tmp/verify-cookies -o /dev/null -w '%{http_code}' \
  -X POST http://localhost:8000/login -H 'Content-Type: application/json' -d @- \
  > ../"$V"/10-login-status.txt 2>../"$V"/10-login.stderr.txt
echo "login_exit=$?" >> ../"$V"/10-login-status.txt

docker compose exec -T "$SVC" curl -sS -b /tmp/verify-cookies http://localhost:8000/session \
  > ../"$V"/11-session.json 2>../"$V"/11-session.stderr.txt
echo "session_exit=$?" >> ../"$V"/11-session.json

docker compose down > ../"$V"/12-down.txt 2>&1
echo "down_exit=$?"
docker compose ps -a > ../"$V"/12-ps-after-down.txt 2>&1

cd ..
TS=$(date -u +%Y%m%dT%H%M%SZ)
docker run --rm -v "$SEED":/seed --entrypoint sh "$IMAGE" \
  -c 'mkdir -p /seed/.trash && mv /seed/password.txt "/seed/.trash/password.txt.trashed-verify-'"$TS"'"' \
  > "$V/13-password-moved.txt" 2>&1
echo "move_exit=$?"
docker run --rm -v "$SEED":/seed --entrypoint sh "$IMAGE" \
  -c 'ls -la /seed; echo ---; ls -la /seed/.trash' >> "$V/13-password-moved.txt" 2>&1
unset PW
