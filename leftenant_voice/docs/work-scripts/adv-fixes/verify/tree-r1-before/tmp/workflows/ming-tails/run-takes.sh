#!/bin/bash
# Renders the take sets of the deterioration test, one after the other on GPU 0. Run from P. Idempotent (skips finished pieces).
cd /home/lab/workspace/private/funcraft/leftenant_voice
export CUDA_DEVICE_ORDER=PCI_BUS_ID
PY=.venv-ming/bin/python; S=tmp/workflows/ming-tails/render_takes.py
$PY $S ref3-s1-fresh 3 1 1
$PY $S ref3-s2-fresh 3 2 1
$PY $S ref1-s1-fresh 1 1 1
$PY $S ref3-s3-fresh 3 3 1
$PY $S ref3-s4-fresh 3 4 1
