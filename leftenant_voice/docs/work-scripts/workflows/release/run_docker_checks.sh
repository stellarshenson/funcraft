#!/bin/bash
# The two Docker criteria that need the GPU, in order: compose starts the cold stack, then the keep-alive
# container on the warm volume. Each runs inside the 20000 MiB GPU queue, which holds its card lock until done.
set -u
P=/home/lab/workspace/private/funcraft/leftenant_voice
W=$P/tmp/workflows/release
cd "$P" || exit 1
tmp/workflows/gpu-queue.sh 20000 bash -c "cd $P && .venv-tools/bin/python -I $W/compose_check.py" || exit 1
tmp/workflows/gpu-queue.sh 20000 bash -c "cd $P && .venv-tools/bin/python -I $W/keepalive_check.py"
