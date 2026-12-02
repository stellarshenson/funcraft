#!/bin/bash
# Rebuild the service image with the classic builder, keeping the full log, exit code and duration.
set -o pipefail
P=/home/lab/workspace/private/funcraft/leftenant_voice
W=$P/tmp/workflows/webapp-rebuild
LOG=$W/logs/docker-build.log
mkdir -p "$W/logs"
cd "$P" || exit 1
start=$(date -u +%Y-%m-%dT%H:%M:%SZ)
t0=$(date +%s)
make -f s2pro.mk docker-build 2>&1 | tee "$LOG"
rc=${PIPESTATUS[0]}
t1=$(date +%s)
{
  echo "BUILD_EXIT=$rc"
  echo "start=$start"
  echo "end=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "duration_seconds=$((t1 - t0))"
} | tee -a "$LOG"
exit "$rc"
