"""Level per sentence (voiced-frame RMS, dBFS) of rendered pieces, and the range per paragraph and over the file.

Usage (from P, in .venv-tools): piece_levels.py <pieces dir> <variant> [<variant> ...]
Pieces are the unscaled per-sentence WAVs <variant>-p<paragraph>s<sentence>.wav.
"""
import re
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

FLOOR_DB, FRAME_S = -50.0, 0.025


def voiced_db(audio: np.ndarray, rate: int) -> float:
    """RMS in dB of the frames above the floor."""
    size = int(FRAME_S * rate)
    power = np.mean(audio[: len(audio) // size * size].reshape(-1, size) ** 2, axis=1)
    voiced = power[10 * np.log10(power + 1e-12) > FLOOR_DB]
    return float(10 * np.log10(voiced.mean()))


def levels(pieces_dir: Path, variant: str) -> dict[int, list[float]]:
    """Sentence levels per paragraph of one variant."""
    out: dict[int, list[float]] = {}
    files = sorted(pieces_dir.glob(f"{variant}-p*s*.wav"), key=lambda f: tuple(int(n) for n in re.search(r"-p(\d+)s(\d+)", f.name).groups()))
    for f in files:
        audio, rate = sf.read(f)
        out.setdefault(int(re.search(r"-p(\d+)s", f.name).group(1)), []).append(voiced_db(audio, rate))
    return out


if __name__ == "__main__":
    for variant in sys.argv[2:]:
        per = levels(Path(sys.argv[1]), variant)
        every = [v for vs in per.values() for v in vs]
        print(variant, "paragraph ranges", {n: round(max(v) - min(v), 1) for n, v in per.items()}, "file range", round(max(every) - min(every), 1),
              "min/max", round(min(every), 1), round(max(every), 1))
