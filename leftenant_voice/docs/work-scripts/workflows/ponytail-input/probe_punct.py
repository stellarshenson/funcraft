"""Probe: does any punctuation-only sentence come back below the -50 dBFS voiced floor?"""
import sys
from pathlib import Path

import numpy as np

PROJECT = Path("/home/lab/workspace/private/funcraft/leftenant_voice")
sys.path.insert(0, str(PROJECT / "src/fish"))
sys.path.insert(0, str(PROJECT / "src"))

from speak_s2pro import S2ProSpeaker, level_and_join, sentences_of, voiced_db  # noqa: E402

speaker = S2ProSpeaker(PROJECT / "service/voices")
print("loaded, rate", speaker.rate, flush=True)
voice = speaker._voice("grimaldus")
for text in (".", ",", "?", "a"):
    sentences = sentences_of(text)
    pieces = [speaker._sentence(s, voice) for s in sentences]
    levels = [voiced_db(p, speaker.rate) for p in pieces]
    joint = level_and_join(pieces, speaker.rate)
    print(f"text={text!r} seconds={len(joint) / speaker.rate:.2f} levels={levels} "
          f"nan={bool(np.isnan(joint).any())} peak={float(np.abs(pieces[0]).max()):.6f}", flush=True)
