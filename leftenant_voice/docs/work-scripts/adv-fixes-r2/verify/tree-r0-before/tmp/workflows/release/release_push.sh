#!/bin/bash
# Section 3 registry steps: unlock the vault, create the GitLab project if absent, push 0.2.0 and
# latest, pull 0.2.0 back. The token goes from the vault to docker login / the API on stdin only.
# Writes release-unlock.log, gitlab-project.json, release-push.log and release-pull.log.
set -u -o pipefail
P=/home/lab/workspace/private/funcraft/leftenant_voice
W=$P/tmp/workflows/release
REG=registry.nas.stellars-tech.eu:8443
IMG=$REG/konrad.jelen/leftenant-voice/s2pro-tts
VERSION=$(cat "$P/service/VERSION")
cd "$P" || exit 1

jupyterlab-passkey vault unlock --json --timeout 1500 --caller "leftenant_voice release" > "$W/release-unlock.log" 2>&1
if [ $? -ne 0 ]; then
  echo "vault unlock failed:"; cat "$W/release-unlock.log"; exit 2
fi
echo "unlocked $(date -u +%FT%TZ)"

jupyterlab-passkey vault get gitlab/api | python3 -I "$W/gitlab_project.py" > "$W/gitlab-project.out" 2>&1
if [ $? -ne 0 ]; then
  echo "gitlab project check failed:"; cat "$W/gitlab-project.out"; exit 3
fi
cat "$W/gitlab-project.out"

{
  date -u +'push_start %Y-%m-%dT%H:%M:%SZ'
  start=$(date +%s)
  make -f s2pro.mk docker-push
  rc=$?
  end=$(date +%s)
  echo "push_seconds=$((end - start))"
  echo "push_rc=$rc"
  date -u +'push_end %Y-%m-%dT%H:%M:%SZ'
} 2>&1 | tee "$W/release-push.log"
if [ "${PIPESTATUS[0]}" != 0 ]; then echo "push failed"; exit 4; fi

date -u +'pull_start %Y-%m-%dT%H:%M:%SZ' > "$W/release-pull.log"
jupyterlab-passkey vault get gitlab/api | docker login "$REG" -u konrad.jelen --password-stdin >> "$W/release-pull.log" 2>&1
if [ "${PIPESTATUS[0]}" != 0 ]; then echo "login for pull failed"; cat "$W/release-pull.log"; exit 5; fi
start=$(date +%s)
docker pull "$IMG:$VERSION" 2>&1 | tee -a "$W/release-pull.log"
rc=${PIPESTATUS[0]}
end=$(date +%s)
{
  echo "pull_seconds=$((end - start))"
  echo "pull_rc=$rc"
} | tee -a "$W/release-pull.log"
[ "$rc" = 0 ] || { docker logout "$REG" >> "$W/release-pull.log" 2>&1; echo "pull failed"; exit 6; }
docker pull "$IMG:latest" 2>&1 | tee -a "$W/release-pull.log"
echo "latest_pull_rc=${PIPESTATUS[0]}" | tee -a "$W/release-pull.log"
docker logout "$REG" 2>&1 | tee -a "$W/release-pull.log"
date -u +'pull_end %Y-%m-%dT%H:%M:%SZ' | tee -a "$W/release-pull.log"
echo done
