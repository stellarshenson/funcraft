"""Run src/build_voice.py for `kingdurin` with the pause filter relaxed from -60 to -38 dBFS (run from P, in .venv-tools).

The Demucs vocals stem of a film keeps a floor of about -40 dBFS between words; the game audio of the first voices
has digital silence. The speaker grouping stays the stock one.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))
import build_voice  # noqa: E402

build_voice.PAUSE_DB_MAX = -38.0
build_voice.main("kingdurin")
