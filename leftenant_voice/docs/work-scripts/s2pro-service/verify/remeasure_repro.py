"""Re-measure the S2 Pro reproduction against the winner, independently of the builder's measure.json (CPU).

Run from P in .venv-tools: python -I wip/s2pro-service/verify/remeasure_repro.py
Reads wip/s2pro-service/asr.json (Nemotron word times) and the two MP3s; writes verify/repro_recheck.json.
"""
import hashlib
import json
import os
import re
import sys
from pathlib import Path

os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
os.environ["CUDA_VISIBLE_DEVICES"] = ""
sys.path.insert(0, "src")
sys.path.insert(0, "src/fish")

import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
from measure_fish import map_words, speaker_similarity  # noqa: E402
from speak_text import split_sentences  # noqa: E402
from speaker_group import SPEAKER_MODEL  # noqa: E402
from speechbrain.inference.speaker import EncoderClassifier  # noqa: E402
from wer import word_error_rate, words  # noqa: E402

VERIFY = "wip/s2pro-service/verify"
WINNER = "wip/s2pro-service/winner.mp3"
REPRO = "wip/s2pro-service/status-repro.mp3"
FLOOR_DB, FRAME_S = -50.0, 0.025


def voiced_db(audio: np.ndarray, rate: int) -> float:
    """Mean-power level in dBFS of the 25 ms frames above -50 dBFS."""
    size = int(FRAME_S * rate)
    power = np.mean(audio[: len(audio) // size * size].reshape(-1, size) ** 2, axis=1)
    return float(10 * np.log10(power[10 * np.log10(power + 1e-12) > FLOOR_DB].mean()))


def sha256(path: str) -> str:
    """Hex SHA-256 of a file."""
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def main() -> None:
    """Measure duration, levels, WER and ECAPA of both files."""
    asr = json.loads(open(sys.argv[1] if len(sys.argv) > 1 else "wip/s2pro-service/asr.json").read())
    text = open("tmp/workflows/ming-status/status-plain.txt").read()
    paragraphs = [" ".join(b.split()) for b in re.split(r"\n\s*\n", text) if b.strip()]
    sents = [(n, words(s)) for n, p in enumerate(paragraphs, 1) for s in split_sentences(p)]
    all_words = [w for _, s in sents for w in s]
    classifier = EncoderClassifier.from_hparams(source=SPEAKER_MODEL, savedir="wip/speaker-model", run_opts={"device": "cpu"})
    centroids = {p.parent.name: np.load(p) for p in sorted(Path("wip/voices").glob("*/centroid.npy"))}
    result = {}
    for wav in (WINNER, REPRO):
        audio, rate = sf.read(wav)
        heard = asr[wav]
        mapping = map_words(all_words, heard["words"])
        levels, index = [], 0
        for number, sentence in sents:
            hit = [mapping[j] for j in range(index, index + len(sentence)) if j in mapping]
            index += len(sentence)
            if not hit:
                continue
            start, end = heard["words"][min(hit)]["start"], heard["words"][max(hit)]["end"]
            levels.append((number, voiced_db(audio[int(start * rate):int(end * rate)], rate)))
        per = {n: [v for k, v in levels if k == n] for n in sorted({k for k, _ in levels})}
        every = [v for _, v in levels]
        result[wav] = {
            "duration_s": round(len(audio) / rate, 2),
            "peak": round(float(np.abs(audio).max()), 4),
            "n_sentences": len(levels),
            "paragraph_range_db": {str(n): round(max(v) - min(v), 1) for n, v in per.items()},
            "file_range_db": round(max(every) - min(every), 1),
            "wer": round(word_error_rate(" ".join(all_words), heard["text"]), 3),
            "similarity": speaker_similarity(classifier, centroids, wav),
        }
        result[wav]["own_highest"] = max(result[wav]["similarity"], key=result[wav]["similarity"].get) == "grimaldus"
    result["sha256"] = {
        WINNER: sha256(WINNER),
        "out/trial/status-grimaldus-s2pro-fixed.mp3": sha256("out/trial/status-grimaldus-s2pro-fixed.mp3"),
        REPRO: sha256(REPRO),
    }
    result["winner_copy_identical"] = result["sha256"][WINNER] == result["sha256"]["out/trial/status-grimaldus-s2pro-fixed.mp3"]
    json.dump(result, open(f"{VERIFY}/repro_recheck.json", "w"), indent=1)
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
