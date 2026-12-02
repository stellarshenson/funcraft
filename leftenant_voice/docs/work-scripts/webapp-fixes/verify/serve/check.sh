#!/bin/bash
# Serve check: seeded writable folder, bundled voice protected, upload lands in the writable folder.
set -u
P=/home/lab/workspace/private/funcraft/leftenant_voice
V=$P/wip/webapp-fixes/verify
NAME=$(printf 'a%.0s' $(seq 1 40))
rm -rf "$V/serve/voices"
PORT=$(cd "$P" && .venv-fish/bin/python -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1]); s.close()')
echo "port=$PORT name_length=${#NAME}"
cd "$P" || exit 1
env CUDA_VISIBLE_DEVICES="" ENGINE=s2pro IDLE_UNLOAD_SECONDS=3600 \
    VOICES_DIR="$V/serve/voices" SEED_VOICES_DIR="$V/serve/seed" \
    HF_HOME="$V/serve/hf-empty" HF_HUB_OFFLINE=1 PYTHONPATH=src/fish:src \
    .venv-fish/bin/python -m uvicorn app:app --app-dir service --host 127.0.0.1 --port "$PORT" \
    > "$V/serve/uvicorn.log" 2>&1 &
SERVER=$!
trap 'kill "$SERVER" 2>/dev/null; wait "$SERVER" 2>/dev/null; echo "server stopped"' EXIT
for i in $(seq 1 60); do
  code=$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$PORT/voices" 2>/dev/null || true)
  [ "$code" = "200" ] && { echo "ready after ${i}s"; break; }
  sleep 1
done
echo "=== GET /voices before upload ==="
curl -s -w '\nSTATUS=%{http_code}\n' "http://127.0.0.1:$PORT/voices"
echo "=== DELETE bundled grimaldus ==="
curl -s -w '\nSTATUS=%{http_code}\n' -X DELETE "http://127.0.0.1:$PORT/voices/grimaldus"
echo "=== writable folder after delete attempt (seeded grimaldus pair) ==="
ls -la "$V/serve/voices"
echo "=== POST /voices with the copied reference WAV (15.67 s) ==="
curl -s -w '\nSTATUS=%{http_code}\n' -X POST "http://127.0.0.1:$PORT/voices" \
  -F "name=$NAME" -F "text=A copied reference voice for the layout check." \
  -F "file=@$V/serve/reference.wav;type=audio/wav"
echo "=== writable folder after upload ==="
ls -la "$V/serve/voices"
echo "=== seed folder unchanged ==="
ls -la "$V/serve/seed"
echo "=== GET /voices after upload ==="
curl -s -w '\nSTATUS=%{http_code}\n' "http://127.0.0.1:$PORT/voices"
kill "$SERVER" 2>/dev/null
wait "$SERVER" 2>/dev/null
trap - EXIT
echo "=== port after stop ==="
curl -s -o /dev/null -w 'STATUS=%{http_code}\n' --max-time 2 "http://127.0.0.1:$PORT/voices" || echo "connection refused"
