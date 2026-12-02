"""Word error rate and ECAPA similarity of the service test MP3s against their known text (CPU).

Usage (from P, in .venv-tools): measure_service.py <asr.json> <out.json> <wav> [<wav> ...]
A file whose name contains "paragraph" is scored against the first paragraph of status-plain.txt,
every other file against the one-sentence request text.
"""
import os
import sys

os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
os.environ["CUDA_VISIBLE_DEVICES"] = ""
sys.path.insert(0, "src")
sys.path.insert(0, "src/fish")

import json  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
from measure_fish import speaker_similarity  # noqa: E402
from speaker_group import SPEAKER_MODEL  # noqa: E402
from speechbrain.inference.speaker import EncoderClassifier  # noqa: E402
from wer import word_error_rate  # noqa: E402

SENT = "Brothers, we stand upon the wall and we do not yield."
PARA = " ".join(Path("tmp/workflows/ming-status/status-plain.txt").read_text().split("\n\n")[0].split())

asr = json.loads(Path(sys.argv[1]).read_text())
centroids = {p.parent.name: np.load(p) for p in sorted(Path("wip/voices").glob("*/centroid.npy"))}
model = EncoderClassifier.from_hparams(source=SPEAKER_MODEL, savedir="wip/speaker-model", run_opts={"device": "cpu"})
result = {}
for wav in sys.argv[3:]:
    text = PARA if "paragraph" in wav else SENT
    heard = asr.get(wav, {}).get("text")
    sim = speaker_similarity(model, centroids, wav)
    result[wav] = {"wer": None if heard is None else round(word_error_rate(text, heard), 3), "similarity": sim,
                   "own_highest": max(sim, key=sim.get) == "grimaldus"}
Path(sys.argv[2]).write_text(json.dumps(result, indent=1))
print(json.dumps(result, indent=1))
