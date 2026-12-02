#!/bin/bash
# Restart the local stub service on port 18931 and run the browser check against it; log to ../browser-run.log
cd "$(dirname "$0")"
[ -f serve.pid ] && kill "$(cat serve.pid)" 2>/dev/null; sleep 1
setsid nohup ../../../.venv-fish/bin/python serve_local.py 18931 > serve-18931.log 2>&1 &
echo $! > serve.pid
for i in $(seq 1 30); do curl -sf http://127.0.0.1:18931/health > /dev/null && break; sleep 1; done
python3 browser_run.py http://127.0.0.1:18931/ 2>&1 | tee ../browser-run.log
