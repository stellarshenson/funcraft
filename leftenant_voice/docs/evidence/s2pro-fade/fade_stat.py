"""Fade of single renders: voiced level (dBFS) in the first and last 5 s and the linear slope per 10 s.

Usage (from P, in .venv-tools): fade_stat.py <wav> [<wav> ...]
A frame of 25 ms is voiced above -50 dBFS; the level is the RMS of the voiced frames in each 0.5 s block.
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

FLOOR_DB, FRAME_S, BLOCK_S = -50.0, 0.025, 0.5


def block_levels(audio: np.ndarray, rate: int) -> np.ndarray:
    """Voiced RMS in dB of every 0.5 s block; nan where a block has no voiced frame."""
    size = int(FRAME_S * rate)
    frames = audio[: len(audio) // size * size].reshape(-1, size)
    power = np.mean(frames**2, axis=1)
    per_block = int(BLOCK_S / FRAME_S)
    out = []
    for i in range(0, len(power) - per_block + 1, per_block):
        voiced = power[i: i + per_block]
        voiced = voiced[10 * np.log10(voiced + 1e-12) > FLOOR_DB]
        out.append(10 * np.log10(voiced.mean()) if len(voiced) else np.nan)
    return np.array(out)


def fade(wav: str) -> dict:
    """First 5 s level, last 5 s level and slope per 10 s of one render."""
    audio, rate = sf.read(wav)
    levels = block_levels(audio, rate)
    t = np.arange(len(levels)) * BLOCK_S
    ok = ~np.isnan(levels)
    slope = np.polyfit(t[ok], levels[ok], 1)[0] * 10
    return {"seconds": round(len(audio) / rate, 1), "first5": round(float(np.nanmean(levels[:10])), 1),
            "last5": round(float(np.nanmean(levels[-10:])), 1), "slope_per_10s": round(float(slope), 2)}


if __name__ == "__main__":
    for wav in sys.argv[1:]:
        print(f"{Path(wav).name:34s}", fade(wav))
