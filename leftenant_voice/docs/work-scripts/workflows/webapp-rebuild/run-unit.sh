#!/bin/bash
# Run the unit suite and keep its log with the exit code.
set -o pipefail
P=/home/lab/workspace/private/funcraft/leftenant_voice
W=$P/tmp/workflows/webapp-rebuild
LOG=$W/logs/unit.log
mkdir -p "$W/logs"
cd "$P" || exit 1
make -f s2pro.mk test 2>&1 | tee "$LOG"
rc=${PIPESTATUS[0]}
echo "UNIT_EXIT=$rc" | tee -a "$LOG"
exit "$rc"
