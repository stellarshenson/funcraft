#!/bin/bash
# Step 6 for both kingdurin renders. Run from P; each stage is skipped when its output exists.
cd /home/lab/workspace/private/funcraft/leftenant_voice
export CUDA_DEVICE_ORDER=PCI_BUS_ID
M=wip/kingdurin; TPY=.venv-tools/bin/python; Q=tmp/workflows/gpu2-queue.sh
MING=out/inspiring-speech-kingdurin.wav; FISH=out/fish/inspiring-speech-kingdurin-fish.wav
[ -f $M/ming-speaker.json ] || CUDA_VISIBLE_DEVICES=0 $TPY src/score_speaker.py $M/ming-speaker.json $MING || exit 1
[ -f $M/ming-words.json ] || $Q $TPY src/score_words.py 2 $M/ming-words.json $MING || exit 1
PYTHONPATH=src $TPY src/measure_audio.py $M/ming-words.json $M/ming-speaker.json texts/inspiring-speech.txt $MING > $M/ming-measure.json || exit 1
[ -f $M/words.json ] || $Q $TPY src/fish/asr_words.py 2 $M/words.json $FISH wip/fish/paragraphs/kingdurin/p-0{1,2,3,4,5,6,7}.wav || exit 1
[ -f $M/fish-speaker.json ] || CUDA_VISIBLE_DEVICES=0 $TPY src/score_speaker.py $M/fish-speaker.json $FISH || exit 1
PYTHONPATH=src:src/fish $TPY tmp/workflows/kingdurin-voice/measure_kingdurin.py $M/words.json $M/fish-result.json > $M/fish-measure.out 2>&1 && touch $M/measure.done
