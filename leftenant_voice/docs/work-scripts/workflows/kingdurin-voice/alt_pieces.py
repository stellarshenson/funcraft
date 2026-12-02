"""Cut the mixed-audio variant of the pieces whose stem variant failed verification, into wip/kingdurin/alt (run from P, .venv-tools)."""
import csv
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path("src").resolve()))
from segment_runs import cut_bounds  # noqa: E402

ALT = Path("wip/kingdurin/alt")
(ALT / "segments").mkdir(parents=True, exist_ok=True)
pieces = json.loads(Path("wip/kingdurin/mixed/segments.json").read_text())
audio = sf.read("wip/kingdurin/mixed/full-44k.wav", dtype="float32")[0]
rows = []
for i in (int(a) for a in sys.argv[1:]):
    start, end = cut_bounds(pieces, [i])
    clip = audio[int(start * 44100): int(end * 44100)]
    file = f"kingdurin-{i:04d}.wav"
    sf.write(ALT / "segments" / file, clip, 44100, subtype="PCM_16")
    rows.append((file, pieces[i]["text"], round(len(clip) / 44100, 2)))
with open(ALT / "metadata.csv", "w", newline="") as handle:
    writer = csv.writer(handle, delimiter="|")
    writer.writerow(["file", "text", "seconds"])
    writer.writerows(rows)
