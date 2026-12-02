#!/bin/bash
# Usage: gpu-queue.sh <MiB needed> <command...>
# Runs one GPU job on any card that fits: smallest card first, at least <MiB needed> free, no other job of this queue
# (or of gpu2-queue.sh) on it. Waits and retries every 60 s; never gives up. The card lock is held until the command exits.
# Ask S2 Pro for 21000 MiB (peak 19.3 GiB), Nemotron bf16 for 66000 MiB (peak 62.4 GiB).
need=$1; shift
L=/home/lab/workspace/private/funcraft/leftenant_voice/wip/locks
mkdir -p "$L"
T=$(mktemp)
free_mib() { timeout -s KILL 60 nvidia-smi --query-gpu=index,memory.total,memory.used --format=csv,noheader,nounits > "$T" 2>/dev/null; }
echo "$(date +%T) gpu-queue: need ${need} MiB for $*" >&2
while :; do
  free_mib
  for i in $(sort -t, -k2 -n "$T" | awk -F', ' -v n="$need" '$2-$3>=n{print $1}'); do
    exec 9>"$L/gpu$i.lock"
    if flock -n 9; then
      free_mib  # read again under the lock: a job may have started since the first reading
      if awk -F', ' -v i="$i" -v n="$need" '$1==i && $2-$3>=n{ok=1} END{exit !ok}' "$T"; then
        echo "$(date +%T) gpu-queue: GPU $i, start $*" >&2
        export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$i
        exec "$@"
      fi
    fi
    exec 9>&-
  done
  echo "$(date +%T) gpu-queue: no card with ${need} MiB free, waiting" >&2
  sleep 60
done
