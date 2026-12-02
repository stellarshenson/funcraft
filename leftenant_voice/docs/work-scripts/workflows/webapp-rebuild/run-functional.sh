#!/bin/bash
# Run the full functional suite on the GPU queue. The tree state is recorded before the run; the log ends EXIT=<code>.
set -o pipefail
P=/home/lab/workspace/private/funcraft/leftenant_voice
W=$P/tmp/workflows/webapp-rebuild
LOG=$W/logs/functional-full.log
mkdir -p "$W/logs"
cd "$P" || exit 1
"$W/tree-state.sh" "$W/logs/tree-state.txt" > "$W/logs/tree-state-recorded.log" 2>&1
start=$(date -u +%Y-%m-%dT%H:%M:%SZ)
t0=$(date +%s)
make -f s2pro.mk test-functional 2>&1 | tee "$LOG"
rc=${PIPESTATUS[0]}
t1=$(date +%s)
{
  echo "start=$start"
  echo "end=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "duration_seconds=$((t1 - t0))"
  echo "exit=$rc"
} > "$W/logs/functional-full-run.txt"
echo "EXIT=$rc" >> "$LOG"
exit "$rc"
