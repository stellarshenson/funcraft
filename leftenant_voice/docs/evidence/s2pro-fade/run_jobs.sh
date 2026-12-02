#!/bin/bash
# Usage: run_jobs.sh <jobs.json> <out dir> <log name>  - detached GPU 2 render of the jobs through the queue
cd /home/lab/workspace/private/funcraft/leftenant_voice
setsid nohup tmp/workflows/gpu2-queue.sh .venv-fish/bin/python tmp/workflows/s2pro-fade/render_jobs.py "$1" "$2" > wip/logs/s2pro-fade-$3.log 2>&1 &
