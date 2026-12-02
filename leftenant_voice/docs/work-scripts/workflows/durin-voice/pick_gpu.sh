#!/bin/bash
# Usage: pick_gpu.sh <deadline-epoch>  Prints the GPU index for Nemotron (2 under 2000 MiB, else 1 under 1000 MiB), polling every 120 s; exits 1 at the deadline.
# nvidia-smi can hang on exit, so its output goes to a file and the call is killed after 60 s.
export CUDA_DEVICE_ORDER=PCI_BUS_ID
LOG=/home/lab/workspace/private/funcraft/leftenant_voice/wip/logs/durin-gpu.log
TMP=$(mktemp)
while [ "$(date +%s)" -lt "$1" ]; do
  timeout -s KILL 60 nvidia-smi --query-gpu=index,memory.used --format=csv,noheader,nounits > "$TMP" 2>/dev/null
  echo "$(date +%T) $(tr '\n' ';' < "$TMP")" >> "$LOG"
  g1=$(awk -F', ' '$1==1{print $2}' "$TMP"); g2=$(awk -F', ' '$1==2{print $2}' "$TMP")
  if [ -n "$g2" ] && [ "$g2" -lt 2000 ]; then echo 2; exit 0; fi
  if [ -n "$g1" ] && [ "$g1" -lt 1000 ]; then echo 1; exit 0; fi
  sleep 120
done
exit 1
