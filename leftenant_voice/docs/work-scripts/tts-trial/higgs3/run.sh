#!/bin/bash
# Usage (through gpu2-queue.sh): run.sh <text file> <out.wav> <timing.json>
# Starts the Higgs server on the GPU the queue fixed, waits for it, renders, records load time and peak GPU memory, stops the server.
cd /home/lab/workspace/private/funcraft/leftenant_voice || exit 1
export SGLANG_OMNI_STARTUP_TIMEOUT=3600 CUDA_DEVICE_ORDER=PCI_BUS_ID
W=wip/tts-trial/higgs3
T0=$(date +%s.%N)
setsid make -f higgs3.mk serve > $W/server.log 2>&1 &
SERVER=$!
trap 'kill -TERM -$SERVER 2>/dev/null' EXIT
until curl -sf localhost:8013/health >/dev/null; do
  kill -0 $SERVER 2>/dev/null || { echo "server died"; exit 1; }
  sleep 2
done
LOAD=$(awk "BEGIN{print $(date +%s.%N) - $T0}")
echo "load_seconds $LOAD"
( while :; do timeout -s KILL 60 nvidia-smi --query-gpu=index,memory.used --format=csv,noheader,nounits | awk -F', ' '$1==2{print $2}' >> $W/mem.$$; sleep 2; done ) &
MON=$!
.venv-higgs3/bin/python $W/render.py 8013 wip/fish/refs/grimaldus.wav wip/fish/refs/grimaldus.txt "$1" "$2" "$3"
STATUS=$?
kill $MON
echo "{\"load_seconds\": $LOAD, \"peak_gpu_mib\": $(sort -n $W/mem.$$ | tail -1)}" > "$3.load"
rm -f $W/mem.$$
exit $STATUS
