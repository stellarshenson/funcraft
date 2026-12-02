"""Measure renders against the bars of the brief.

Usage (from P, in .venv-tools): measure.py <asr.json> <out.json> <wav> [<wav> ...]
asr.json comes from src/fish/asr_words.py. Per WAV: duration, overall and articulation rate, WER against
status-plain.txt, ECAPA similarity to every centroid, peak, longest word gap inside a paragraph.
"""
import os
import sys

os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
os.environ["CUDA_VISIBLE_DEVICES"] = "2"
sys.path.insert(0, "src")
sys.path.insert(0, "src/fish")

import difflib  # noqa: E402
import json  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
from measure_fish import map_words, speaker_similarity  # noqa: E402
from speaker_group import SPEAKER_MODEL  # noqa: E402
from speechbrain.inference.speaker import EncoderClassifier  # noqa: E402
from wer import word_error_rate, words  # noqa: E402

GAP_LIMIT = 0.3
TEXT = Path("tmp/workflows/ming-status/status-plain.txt").read_text()
PARAGRAPHS = [p for p in TEXT.split("\n\n") if p.strip()]
SPOKEN = [words(p) for p in PARAGRAPHS]
ALL = [w for p in SPOKEN for w in p]
FIRST_WORDS = np.cumsum([0] + [len(p) for p in SPOKEN])[:-1]


def measure(wav: str, heard: dict, model, centroids: dict) -> dict:
    """All measures of one WAV."""
    audio, rate = sf.read(wav)
    duration = len(audio) / rate
    ws = heard["words"]
    gaps = [b["start"] - a["end"] for a, b in zip(ws, ws[1:])]
    speech = (ws[-1]["end"] - ws[0]["start"]) - sum(g for g in gaps if g > GAP_LIMIT)
    mapping = map_words(ALL, ws)
    boundaries = {mapping[i] - 1 for i in FIRST_WORDS if i in mapping}  # gap index before a paragraph's first word
    inside = [g for i, g in enumerate(gaps) if i not in boundaries]
    sim = speaker_similarity(model, centroids, wav)
    return {
        "duration_s": round(duration, 1), "overall_wps": round(len(ALL) / duration, 2),
        "articulation_wps": round(len(ws) / speech, 2), "wer": round(word_error_rate(" ".join(ALL), heard["text"]), 3),
        "peak": round(float(np.abs(audio).max()), 4), "longest_gap_in_paragraph_s": round(max(inside), 2),
        "paragraph_boundaries_found": len(boundaries), "similarity": sim, "own_highest": max(sim, key=sim.get) == "grimaldus",
        "misheard": [(op, " ".join(ALL[a:b]), " ".join(words(heard["text"])[c:d])) for op, a, b, c, d in
                     difflib.SequenceMatcher(None, ALL, words(heard["text"]), autojunk=False).get_opcodes() if op != "equal"],
    }


if __name__ == "__main__":
    asr = json.loads(Path(sys.argv[1]).read_text())
    classifier = EncoderClassifier.from_hparams(source=SPEAKER_MODEL, savedir="wip/speaker-model", run_opts={"device": "cuda:0"})
    cents = {p.parent.name: np.load(p) for p in sorted(Path("wip/voices").glob("*/centroid.npy"))}
    result = {wav: measure(wav, asr[wav], classifier, cents) for wav in sys.argv[3:]}
    Path(sys.argv[2]).write_text(json.dumps(result, indent=1))
    for wav, m in result.items():
        print(Path(wav).name, {k: v for k, v in m.items() if k not in ("similarity", "misheard")}, flush=True)
