cd /home/lab/workspace/private/funcraft/leftenant_voice; export CUDA_DEVICE_ORDER=PCI_BUS_ID
V=wip/poet-voices/verify/r1; TPY=.venv-tools/bin/python
SEG=$(ls wip/voices/sheen/segments/sheen-000?.wav)
tmp/workflows/gpu2-queue.sh $TPY src/fish/asr_words.py 2 $V/words-seg.json $SEG
tmp/workflows/gpu2-queue.sh $TPY src/fish/asr_words.py 2 $V/words.json out/fish/inspiring-speech-sheen-fish.wav wip/fish/paragraphs/sheen/p-0{1,2,3,4,5,6,7}.wav
CUDA_VISIBLE_DEVICES=0 PYTHONPATH=src:src/fish $TPY tmp/workflows/poet-voices/measure_sheen.py out/fish/inspiring-speech-sheen-fish.wav wip/fish/paragraphs/sheen $V/words.json $V/result.json > $V/measure.out 2>&1
CUDA_VISIBLE_DEVICES=0 .venv-tools/bin/python wip/poet-voices/verify/ecapa.py $V/ecapa.json > $V/ecapa.out 2>&1
touch $V/done
