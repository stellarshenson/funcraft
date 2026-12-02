#!/bin/bash
# Section 3 registry steps: read the GitLab token once, create the private project if the API
# answers 404, log in, push 0.2.0 and latest, pull both back, compare digests, log out.
# The token travels on stdin only and is never written to a file, a log or an argv.
# Writes gitlab-project.json, release-login.log, release-push.log, release-pull.log,
# release-pull-latest.log and release-digests.json.
set -u -o pipefail
P=/home/lab/workspace/private/funcraft/leftenant_voice
W=$P/tmp/workflows/release
REG=registry.nas.stellars-tech.eu:8443
IMG=$REG/konrad.jelen/leftenant-voice/s2pro-tts
VERSION=$(cat "$P/service/VERSION")
PUSH_LOG=$W/release-push.log
PULL_LOG=$W/release-pull.log
PULL_LATEST_LOG=$W/release-pull-latest.log
DIGEST_OUT=$W/release-digests.json
cd "$P" || exit 1

fail() { echo "FAILED: $*" >&2; exit 1; }

docker logout "$REG" >/dev/null 2>&1 || true
TOKEN=$(jupyterlab-passkey vault get gitlab/api) || fail "vault get gitlab/api failed"
[ -n "$TOKEN" ] || fail "vault returned an empty token"

cleanup() { docker logout "$REG" >/dev/null 2>&1 || true; unset TOKEN; }
trap cleanup EXIT

printf '%s\n' "$TOKEN" | python3 -I "$W/gitlab_project.py" > "$W/gitlab-project.out" 2>&1 \
  || { cat "$W/gitlab-project.out"; fail "gitlab project lookup/create"; }
cat "$W/gitlab-project.out"

printf '%s' "$TOKEN" | docker login "$REG" -u konrad.jelen --password-stdin > "$W/release-login.log" 2>&1 \
  || { cat "$W/release-login.log"; fail "docker login"; }
cat "$W/release-login.log"

docker tag "$IMG:$VERSION" "$IMG:latest" || fail "docker tag latest"
ID_BEFORE=$(docker image inspect "$IMG:$VERSION" --format '{{.Id}}') || fail "inspect the local image"
docker tag "$IMG:$VERSION" s2pro-tts:0.2.0-local-backup || fail "local backup tag"

: > "$PUSH_LOG"
start=$(date +%s)
docker push "$IMG:$VERSION" >> "$PUSH_LOG" 2>&1
rc1=$?
end=$(date +%s)
echo "push_${VERSION}_seconds=$((end - start))" >> "$PUSH_LOG"
echo "push_${VERSION}_rc=$rc1" >> "$PUSH_LOG"

start=$(date +%s)
docker push "$IMG:latest" >> "$PUSH_LOG" 2>&1
rc2=$?
end=$(date +%s)
echo "push_latest_seconds=$((end - start))" >> "$PUSH_LOG"
echo "push_latest_rc=$rc2" >> "$PUSH_LOG"
date -u +'push_end %Y-%m-%dT%H:%M:%SZ' >> "$PUSH_LOG"
cat "$PUSH_LOG"
[ "$rc1" = 0 ] && [ "$rc2" = 0 ] || fail "docker push returned $rc1/$rc2"

PUSH_DIGEST=$(grep -oE 'digest: sha256:[0-9a-f]{64}' "$PUSH_LOG" | head -1 | awk '{print $2}')
LATEST_PUSH_DIGEST=$(grep -oE '^latest: digest: sha256:[0-9a-f]{64}' "$PUSH_LOG" | tail -1 | awk '{print $3}')

# Drop the registry tags so the pull comes back from the registry; the backup tag keeps the local
# image if the pull fails.
docker rmi "$IMG:$VERSION" "$IMG:latest" > /dev/null 2>&1 || fail "could not drop the local registry tags"

start=$(date +%s)
docker pull "$IMG:$VERSION" > "$PULL_LOG" 2>&1
pull_rc=$?
end=$(date +%s)
echo "pull_seconds=$((end - start))" >> "$PULL_LOG"
echo "pull_rc=$pull_rc" >> "$PULL_LOG"
cat "$PULL_LOG"
[ "$pull_rc" = 0 ] || fail "docker pull $VERSION returned $pull_rc"

start=$(date +%s)
docker pull "$IMG:latest" > "$PULL_LATEST_LOG" 2>&1
latest_pull_rc=$?
end=$(date +%s)
echo "pull_seconds=$((end - start))" >> "$PULL_LATEST_LOG"
echo "pull_rc=$latest_pull_rc" >> "$PULL_LATEST_LOG"
cat "$PULL_LATEST_LOG"
[ "$latest_pull_rc" = 0 ] || fail "docker pull latest returned $latest_pull_rc"

ID_AFTER=$(docker image inspect "$IMG:$VERSION" --format '{{.Id}}') || fail "inspect the pulled image"
PULL_DIGEST=$(docker image inspect "$IMG:$VERSION" --format '{{index .RepoDigests 0}}' | sed 's/^.*@//')
LATEST_PULL_DIGEST=$(docker image inspect "$IMG:latest" --format '{{index .RepoDigests 0}}' | sed 's/^.*@//')
PULL_SECONDS=$(grep '^pull_seconds=' "$PULL_LOG" | cut -d= -f2)

MATCH=false
[ "$PULL_DIGEST" = "$PUSH_DIGEST" ] && [ "$ID_AFTER" = "$ID_BEFORE" ] && MATCH=true
LATEST_MATCH=false
[ "$LATEST_PULL_DIGEST" = "$LATEST_PUSH_DIGEST" ] && [ "$LATEST_PULL_DIGEST" = "$PULL_DIGEST" ] && LATEST_MATCH=true

python3 -I - "$DIGEST_OUT" "$IMG" "$VERSION" "$ID_BEFORE" "$ID_AFTER" \
  "$PUSH_DIGEST" "$PULL_DIGEST" "$LATEST_PUSH_DIGEST" "$LATEST_PULL_DIGEST" "$PULL_SECONDS" \
  "$MATCH" "$LATEST_MATCH" <<'EOF'
import json
import sys

out, image, version, id_before, id_after, pushed, pulled, latest_pushed, latest_pulled, seconds, match, latest_match = sys.argv[1:]
record = {
    "image": image,
    "version": version,
    "id_before": id_before,
    "id_after": id_after,
    "pushed_digest": pushed,
    "pulled_digest": pulled,
    "latest_pushed_digest": latest_pushed,
    "latest_pulled_digest": latest_pulled,
    "pull_seconds": int(seconds),
    "match": match == "true",
    "latest_match": latest_match == "true",
}
with open(out, "w") as handle:
    json.dump(record, handle, indent=1)
print(json.dumps(record, indent=1))
EOF
[ "$MATCH" = true ] && [ "$LATEST_MATCH" = true ] || fail "pulled digest differs from the pushed digest"

docker rmi s2pro-tts:0.2.0-local-backup > /dev/null 2>&1 || true
docker logout "$REG" > "$W/release-logout.log" 2>&1 || fail "docker logout"
cat "$W/release-logout.log"
python3 -I -c 'import json, os; d = json.load(open(os.path.expanduser("~/.docker/config.json"))); print("auths after logout:", sorted(d.get("auths", {})))'
echo "done"
