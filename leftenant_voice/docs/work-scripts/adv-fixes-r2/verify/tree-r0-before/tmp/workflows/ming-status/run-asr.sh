#!/bin/bash
# Usage: run-asr.sh <out.json> <wav>...   Nemotron word times through the shared GPU 2 queue. Run from P.
cd /home/lab/workspace/private/funcraft/leftenant_voice
tmp/workflows/gpu2-queue.sh .venv-tools/bin/python src/fish/asr_words.py 2 "$@"
