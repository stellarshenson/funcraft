cd /home/lab/workspace/private/funcraft/leftenant_voice
V=wip/ming-tails/verify
setsid nohup tmp/workflows/gpu2-queue.sh .venv-tools/bin/python src/fish/asr_words.py 2 $V/asr-all.json $V/ming-slow.wav $V/ming-slowref_tts.wav $V/ming-slowref_tts-fixed.wav $V/seg/slow/*.wav $V/seg/orig/*.wav > wip/logs/ming-tails-verify-asr.log 2>&1 &
