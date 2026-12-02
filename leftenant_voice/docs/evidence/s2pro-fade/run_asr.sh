#!/bin/bash
# Usage: run_asr.sh <out.json> <log name> <wav>...  - detached Nemotron word times through the GPU 2 queue, from P
cd /home/lab/workspace/private/funcraft/leftenant_voice
setsid nohup tmp/workflows/gpu2-queue.sh .venv-tools/bin/python src/fish/asr_words.py 2 "$1" "${@:3}" > wip/logs/s2pro-fade-$2.log 2>&1 &
