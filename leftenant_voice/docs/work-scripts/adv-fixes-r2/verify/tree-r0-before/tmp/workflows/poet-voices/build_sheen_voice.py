"""Run src/build_voice.py for `sheen` with the pause filter relaxed from -60 to -38 dBFS (run from P, in .venv-tools).

A poem read with breaths leaves a floor of -44 to -55 dBFS between pieces even on the Demucs vocals stem; with
the stock -60 dBFS no piece is kept. The speaker grouping and every other filter stay the stock ones.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))
import build_voice  # noqa: E402

build_voice.PAUSE_DB_MAX = -38.0
build_voice.main("sheen")
