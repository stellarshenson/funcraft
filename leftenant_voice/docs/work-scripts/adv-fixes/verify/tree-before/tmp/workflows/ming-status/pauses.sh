#!/bin/bash
# pauses: the pieces of the best native option (basicslow) joined with 0.7 s between sentences and 1.0 s between paragraphs
cd /home/lab/workspace/private/funcraft/leftenant_voice
.venv-ming/bin/python tmp/workflows/ming-status/join.py basicslow 0.7 1.0 wip/ming-status/pauses.wav
