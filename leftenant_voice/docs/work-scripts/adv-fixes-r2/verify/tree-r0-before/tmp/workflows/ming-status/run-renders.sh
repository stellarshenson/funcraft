#!/bin/bash
# Renders the piece-saving options one after another on GPU 0. Usage: run-renders.sh <option>...
# Skips an option whose pieces file exists. Run from P.
cd /home/lab/workspace/private/funcraft/leftenant_voice
for o in "$@"; do
  [ -f wip/ming-status/$o.pieces.pt ] && continue
  CUDA_DEVICE_ORDER=PCI_BUS_ID .venv-ming/bin/python tmp/workflows/ming-status/render.py $o > wip/logs/ming-status-$o.log 2>&1
done
