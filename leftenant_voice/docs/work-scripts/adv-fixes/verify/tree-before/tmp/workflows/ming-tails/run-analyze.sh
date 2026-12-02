#!/bin/bash
cd /home/lab/workspace/private/funcraft/leftenant_voice
export CUDA_DEVICE_ORDER=PCI_BUS_ID
PY=.venv-tools/bin/python; A=tmp/workflows/ming-tails/analyze.py
$PY $A wip/ming-tails/pieces.json wip/ming-tails/asr-pieces.json wip/ming-tails/analysis.json wip/preview/ming-tails
for n in ref3-s1-fresh ref3-s2-fresh ref3-s3-fresh ref3-s4-fresh ref1-s1-fresh; do
  $PY $A wip/ming-tails/takes/$n/pieces.json wip/ming-tails/asr-takes.json wip/ming-tails/takes/$n/analysis.json wip/ming-tails/takes/$n/png
done
echo finished
