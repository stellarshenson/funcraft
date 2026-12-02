#!/bin/bash
cd /home/lab/workspace/private/funcraft/leftenant_voice
r() { echo "=== $1"; shift; "$@"; echo "rc=$?"; }
r check make speak VOICE=vesemir TEXT="Hold the line. The dawn is ours." OUT=wip/verify/check-r1.wav
r tag make speak VOICE=vesemir TEXT="[Breathing] Hold the line." OUT=wip/verify/tag-r1.wav
r emo make speak VOICE=vesemir TEXT="Hold the line." EMOTION=angry OUT=wip/verify/emo-r1.wav
r basic make speak VOICE=vesemir TEXT="Hold the line." SPEED=slow PITCH=low VOLUME=high OUT=wip/verify/basic-r1.wav
r mixed make speak VOICE=vesemir FILE=wip/verify/mixed.txt OUT=wip/verify/mixed-r1.wav
echo ALLDONE
