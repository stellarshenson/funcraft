"""Run src/build_voice.py for `durin` with two changes for a film recording (run from P, in .venv-tools).

1. One speaker group: Nemotron tagged every piece of the speech as speaker 0 in both windows, and the prince
   speaks all of it (the crowd's shouts at the end are too short to embed or fail the transcript filter), so
   every embedded piece is the target group. Clustering by embedding splits one dramatic voice into 8 groups.
2. Pause filter relaxed from -60 to -38 dBFS: the Demucs vocals stem of a film keeps a floor of about -40 dBFS
   between words (the game audio of the other voices has digital silence), 25 dB or more below the speech.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path("src").resolve()))
import build_voice  # noqa: E402
import speaker_group  # noqa: E402

build_voice.PAUSE_DB_MAX = -38.0


def single_group(pieces: list[dict], embeddings: np.ndarray) -> np.ndarray:
    """Label 0 for every embedded piece, -1 for the others."""
    return np.where(np.isnan(embeddings[:, 0]), -1, 0)


speaker_group.cluster_pieces = single_group
build_voice.main("durin")
