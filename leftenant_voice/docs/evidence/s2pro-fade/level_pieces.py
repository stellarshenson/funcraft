"""Gain per sentence piece to the file's median voiced level, for the spread the native fix leaves.

Usage (from P, in .venv-tools): level_pieces.py <pieces dir> <out dir> <variant> [<variant> ...]
Each variant is levelled to its own median voiced level (dBFS). The gain applies to the whole piece, so a pause inside a
sentence moves by the same few dB; pauses between sentences are digital silence added by join_pieces.py.
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).parent))
from piece_levels import voiced_db  # noqa: E402

if __name__ == "__main__":
    source, target = Path(sys.argv[1]), Path(sys.argv[2])
    target.mkdir(parents=True, exist_ok=True)
    for variant in sys.argv[3:]:
        files = sorted(source.glob(f"{variant}-p*s*.wav"))
        audio = {f: sf.read(f, dtype="float32") for f in files}
        levels = {f: voiced_db(a, r) for f, (a, r) in audio.items()}
        goal = float(np.median(list(levels.values())))
        gains = []
        for f, (a, r) in audio.items():
            gain = goal - levels[f]
            gains.append(gain)
            sf.write(target / f.name, a * 10 ** (gain / 20), r)
        print(variant, f"target {goal:.1f} dBFS, gain {min(gains):+.1f} .. {max(gains):+.1f} dB")
