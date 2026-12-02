#!/bin/bash
# Step 5: wait for GPU 1 under 1000 MiB (polls every 120 s, at most 60 min), then render the Fish speech.
cd /home/lab/workspace/private/funcraft/leftenant_voice
export CUDA_DEVICE_ORDER=PCI_BUS_ID
TMP=$(mktemp); END=$(( $(date +%s) + 3600 ))
while [ "$(date +%s)" -lt $END ]; do
  timeout -s KILL 60 nvidia-smi --query-gpu=index,memory.used --format=csv,noheader,nounits > $TMP 2>/dev/null
  echo "$(date +%T) fish-wait $(tr '\n' ';' < $TMP)" >> wip/logs/durin-gpu.log
  g1=$(awk -F', ' '$1==1{print $2}' $TMP)
  if [ -n "$g1" ] && [ "$g1" -lt 1000 ]; then
    make -f fish.mk speak VOICE=durin FILE=texts/fish/inspiring-speech-fish.txt OUT=out/fish/inspiring-speech-durin-fish.wav FGPU=1 LOG=wip/logs/durin-speak-fish.log
    exit $?
  fi
  sleep 120
done
echo "GPU 1 not free for 60 minutes" ; exit 1
