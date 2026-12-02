#!/bin/bash
# Step 4: what `make speak VOICE=kingdurin FILE=texts/inspiring-speech.txt OUT=out/inspiring-speech-kingdurin.wav` runs, on GPU 0 once it shows under 12 GB.
cd /home/lab/workspace/private/funcraft/leftenant_voice
export CUDA_DEVICE_ORDER=PCI_BUS_ID
while :; do
  timeout -s KILL 60 nvidia-smi --query-gpu=index,memory.used --format=csv,noheader,nounits > wip/kingdurin/smi-ming.txt
  [ "$(awk -F', ' '$1==0{print $2}' wip/kingdurin/smi-ming.txt)" -lt 12000 ] && break
  sleep 60
done
CUDA_VISIBLE_DEVICES=0 .venv-ming/bin/python src/speak.py --voice kingdurin --text-file texts/inspiring-speech.txt --out out/inspiring-speech-kingdurin.wav && touch wip/kingdurin/ming.done
