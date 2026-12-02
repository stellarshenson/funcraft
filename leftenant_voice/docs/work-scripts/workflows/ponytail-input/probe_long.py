"""Probe: one long sentence without punctuation, and punctuation-only text, through the S2ProSpeaker path."""
import sys
import time
import traceback
from pathlib import Path

import numpy as np

PROJECT = Path("/home/lab/workspace/private/funcraft/leftenant_voice")
sys.path.insert(0, str(PROJECT / "src/fish"))
sys.path.insert(0, str(PROJECT / "src"))

from audio_out import write_render  # noqa: E402
from speak_s2pro import S2ProSpeaker, level_and_join, sentences_of, voiced_db  # noqa: E402

speaker = S2ProSpeaker(PROJECT / "service/voices")
print("loaded, rate", speaker.rate, flush=True)

for label, text in (("control", "Brothers, we stand upon the wall."),
                    ("dots", "..."),
                    ("long", "word " * 300)):
    sentences = sentences_of(text)
    print(f"\n== {label}: chars={len(text)} sentences={len(sentences)} "
          f"first_chars={len(sentences[0])} first_words={len(sentences[0].split())}", flush=True)
    started = time.time()
    pieces = [speaker._sentence(s, speaker._voice("grimaldus")) for s in sentences]
    print(f"{label}: synth {time.time() - started:.0f} s, {len(pieces)} piece(s)", flush=True)
    for i, piece in enumerate(pieces[:3]):
        level = voiced_db(piece, speaker.rate)
        print(f"  piece {i}: seconds {len(piece) / speaker.rate:.2f} voiced_db {level:.2f} "
              f"peak {float(np.abs(piece).max()):.6f}", flush=True)
    joint = level_and_join(pieces, speaker.rate)
    print(f"{label}: joined seconds {len(joint) / speaker.rate:.2f} nan={bool(np.isnan(joint).any())}", flush=True)
    try:
        out = write_render(Path("/tmp/probe-long.mp3"), joint, speaker.rate)
        print(f"{label}: mp3 written {out}", flush=True)
    except Exception:
        print(f"{label}: write_render FAILED", flush=True)
        traceback.print_exc()
