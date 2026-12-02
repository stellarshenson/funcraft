cd /home/lab/workspace/private/funcraft/leftenant_voice
setsid nohup tmp/workflows/gpu2-queue.sh .venv-tools/bin/python src/fish/asr_words.py 2 wip/ming-tails/verify/asr-files.json wip/ming-tails/verify/ming-slow.wav wip/ming-tails/verify/ming-slowref_tts.wav wip/ming-tails/verify/ming-slowref_tts-fixed.wav > wip/logs/ming-tails-verify-asr1.log 2>&1 &
