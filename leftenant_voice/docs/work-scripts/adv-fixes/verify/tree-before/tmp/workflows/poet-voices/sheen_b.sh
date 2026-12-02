#!/bin/bash
# sheen voice build stage b: verify (GPU 2 queue), prune, Ming trials for the reference clip, choice, Fish reference. Run from P; resumable.
cd /home/lab/workspace/private/funcraft/leftenant_voice; W=tmp/workflows/poet-voices; TPY=.venv-tools/bin/python; V=wip/voices/sheen
export CUDA_DEVICE_ORDER=PCI_BUS_ID PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
[ -f $V/selection.json ] || $TPY $W/build_sheen_voice.py || exit 1
[ -f $V/verify.csv ] || tmp/workflows/gpu2-queue.sh $TPY src/verify_segments.py 2 sheen || exit 1
[ -f $V/BUILD_DONE ] || { python3 src/prune_segments.py sheen && touch $V/BUILD_DONE; } || exit 1
[ -f wip/trials/sheen-trials.done ] || $W/sheen_trials.sh || exit 1
[ -f wip/trials/sheen-choice.json ] || $TPY $W/choose_ref_sheen.py || exit 1
$TPY src/fish/build_refs.py sheen && touch $V/STAGE_B_DONE
