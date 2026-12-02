#!/bin/bash
# Usage: run.sh <out.wav> [args]  - one S2 Pro render through the GPU 2 queue, from P
cd /home/lab/workspace/private/funcraft/leftenant_voice
exec tmp/workflows/gpu2-queue.sh .venv-fish/bin/python wip/tts-trial/s2pro/speak_s2pro.py "$@"
