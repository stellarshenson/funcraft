#!/bin/bash
# Usage: gpu2-queue.sh <command...>
# Runs one GPU 2 job (Fish or Nemotron) at a time across all workflows: takes the lock, waits until GPU 2 shows under
# 2000 MiB used, then runs the command with CUDA_VISIBLE_DEVICES=2. It never gives up; the lock is freed when the command exits.
L=/home/lab/workspace/private/funcraft/leftenant_voice/wip/locks
mkdir -p "$L"
exec 9>"$L/gpu2.lock"
echo "$(date +%T) gpu2-queue: waiting for the lock" >&2
flock 9
T=$(mktemp)
while :; do
  timeout -s KILL 60 nvidia-smi --query-gpu=index,memory.used --format=csv,noheader,nounits > "$T" 2>/dev/null
  g=$(awk -F', ' '$1==2{print $2}' "$T")
  [ -n "$g" ] && [ "$g" -lt 2000 ] && break
  echo "$(date +%T) gpu2-queue: GPU 2 shows ${g:-no reading} MiB, waiting" >&2
  sleep 60
done
echo "$(date +%T) gpu2-queue: start $*" >&2
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=2
"$@"
