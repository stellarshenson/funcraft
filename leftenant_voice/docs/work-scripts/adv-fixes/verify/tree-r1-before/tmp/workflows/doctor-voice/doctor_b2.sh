#!/bin/bash
# doctor voice build, stage b2: verify (GPU 2 queue), prune, Ming trials for the reference clip, choice, Fish reference. Run from P; resumable.
cd /home/lab/workspace/private/funcraft/leftenant_voice; W=tmp/workflows/doctor-voice; TPY=.venv-tools/bin/python; V=wip/voices/doctor
export CUDA_DEVICE_ORDER=PCI_BUS_ID PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
[ -f $V/verify.csv ] || tmp/workflows/gpu2-queue.sh $TPY src/verify_segments.py 2 doctor || exit 1
[ -f $V/BUILD_DONE ] || { python3 src/prune_segments.py doctor && touch $V/BUILD_DONE; } || exit 1
[ -f wip/trials/doctor-trials.done ] || $W/doctor_trials.sh || exit 1
[ -f wip/trials/doctor-choice.json ] || $TPY $W/choose_ref_doctor.py || exit 1
$TPY src/fish/build_refs.py doctor && touch $V/STAGE_B2_DONE
