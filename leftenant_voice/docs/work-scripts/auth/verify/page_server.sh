#!/bin/bash
# Boot the real service for the Playwright pass: temp password file, temp token store, temp voices, no GPU.
set -euo pipefail
P=/home/lab/workspace/private/funcraft/leftenant_voice
V=$P/wip/auth/verify
RUN=$V/page-run
rm -rf "$RUN"
mkdir -p "$RUN/hf" "$V/logs"
printf '%s\r\n' "$(openssl rand -hex 16)" > "$RUN/password.txt"

.venv-fish/bin/python "$V/pw_helper.py" 18766 "$RUN/password.txt" > "$V/logs/pw-helper.log" 2>&1 &
echo $! > "$RUN/pw-helper.pid"

exec env \
  PYTHONPATH="$P/service:$P/src/fish:$P/src" \
  PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
  CUDA_VISIBLE_DEVICES="" ENGINE=s2pro IDLE_UNLOAD_SECONDS=3600 MAX_TEXT_CHARS=3000 \
  HF_HOME="$RUN/hf" HF_HUB_OFFLINE=1 \
  VOICES_DIR="$RUN/voices" SEED_VOICES_DIR="$P/service/voices" \
  TOKENS_FILE="$RUN/tokens.json" S2PRO_PASSWORD_FILE="$RUN/password.txt" \
  "$P/.venv-fish/bin/python" -m uvicorn app:app --app-dir service --host 127.0.0.1 --port 18765
