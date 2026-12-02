#!/bin/bash
# Phase A of the recorded e2e run: record the image, seed the password on the daemon host, start the
# composed service, record its state, and launch the detached readiness poll (120 minutes).
# The password is generated in a shell variable and reaches only the two 0600 files; no log line has it.
# Idempotent: an existing seed and local copy are reused, compose up converges, the poll only resumes.
set -u
P=/home/lab/workspace/private/funcraft/leftenant_voice
LOG=$P/wip/e2e/logs/phase-a.log
IMAGE=registry.nas.stellars-tech.eu:8443/konrad.jelen/leftenant-voice-tts:latest
PW_FILE=$P/wip/e2e/.password
SEED=/home/lab/.cache/voice-tts

step() { echo "=== $(date -Is) $* ===" | tee -a "$LOG"; }

mkdir -p "$P/wip/e2e/logs"
: > "$LOG"

step "A0 image"
docker image inspect "$IMAGE" --format 'id={{.Id}} digest={{index .RepoDigests 0}} size={{.Size}} created={{.Created}}' | tee -a "$LOG"

step "A0 compose config"
cd "$P/service"
docker compose config 2>&1 | grep -E 'image:|device_ids|^ *- "[02]"|name: leftenant-voice-tts-service-data|host_ip: 127.0.0.1|target: 8000' | tee -a "$LOG"

step "A1 seed the password"
if [ ! -s "$PW_FILE" ]; then
  umask 077
  openssl rand -base64 24 > "$PW_FILE"
  chmod 600 "$PW_FILE"
  echo "generated a new password into the 0600 local copy" | tee -a "$LOG"
fi
if [ ! -s "$SEED/password.txt" ]; then
  cat "$PW_FILE" | docker run --rm -i -v "$SEED:/seed" --entrypoint sh "$IMAGE" \
    -c 'mkdir -p /seed && cat > /seed/password.txt && chmod 600 /seed/password.txt'
  echo "seed exit=$? seed_bytes=$(sudo -n stat -c %s "$SEED/password.txt") local_bytes=$(wc -c < "$PW_FILE")" | tee -a "$LOG"
else
  echo "seed already present; reusing it, local_bytes=$(wc -c < "$PW_FILE")" | tee -a "$LOG"
fi

step "A1 compose up"
docker compose up -d --remove-orphans 2>&1 | tee -a "$LOG"
echo "compose up exit=${PIPESTATUS[0]}" | tee -a "$LOG"

step "A1 compose ps and port"
docker compose ps 2>&1 | tee -a "$LOG"
echo "published port: $(docker compose port leftenant-voice-tts-service 8000 2>&1)" | tee -a "$LOG"

step "A2 launch readiness poll"
rm -f "$P/wip/e2e/logs/ready.exit"
setsid nohup bash -c "bash $P/tmp/workflows/e2e/poll-ready.sh; echo \$? > $P/wip/e2e/logs/ready.exit" \
  > "$P/wip/e2e/logs/ready.log" 2>&1 &
echo "poll pid=$!" | tee -a "$LOG"

step "phase A bring-up done; the poll writes its exit code to ready.exit"
