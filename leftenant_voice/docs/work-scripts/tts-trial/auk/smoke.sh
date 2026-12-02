#!/bin/bash
# One GPU 2 job (run through gpu2-queue.sh from P): Flash smoke render, then the transcripts of both smoke WAVs.
cd /home/lab/workspace/private/funcraft/leftenant_voice
make -f auk.mk speak MODEL=auk-flash OUT=wip/tts-trial/auk/smoke-auk-flash.wav LOG=wip/logs/tts-trial-auk-flash-smoke.log ARGS=--smoke
.venv-tools/bin/python src/fish/asr_words.py 2 wip/tts-trial/auk/smoke-words.json wip/tts-trial/auk/smoke-auk.wav wip/tts-trial/auk/smoke-auk-flash.wav
