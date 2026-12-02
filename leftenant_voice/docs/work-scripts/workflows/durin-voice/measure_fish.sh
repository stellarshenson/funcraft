#!/bin/bash
# Step 6 for the Fish render: speaker scores (GPU 0), Nemotron transcript, then the reference text without tags.
cd /home/lab/workspace/private/funcraft/leftenant_voice; W=tmp/workflows/durin-voice
export CUDA_DEVICE_ORDER=PCI_BUS_ID
F=out/fish/inspiring-speech-durin-fish.wav
.venv-tools/bin/python src/score_speaker.py wip/durin/fish-speaker.json $F || exit 1
GPU=$($W/pick_gpu.sh $(( $(date +%s) + 3000 ))) || exit 1
.venv-tools/bin/python src/score_words.py $GPU wip/durin/fish-words.json $F || exit 1
PYTHONPATH=src:src/fish .venv-tools/bin/python -c "
from pathlib import Path
from tag_events import parse_paragraph
paras = [p for p in Path('texts/fish/inspiring-speech-fish.txt').read_text().split('\n\n')]
text = ' '.join(' '.join(parse_paragraph('\n'.join(l for l in p.splitlines() if not l.startswith('#')))[0]) for p in paras)
Path('wip/durin/fish-reference.txt').write_text(text)
" || exit 1
PYTHONPATH=src .venv-tools/bin/python src/measure_audio.py wip/durin/fish-words.json wip/durin/fish-speaker.json wip/durin/fish-reference.txt $F | tee wip/durin/fish-measure.json
