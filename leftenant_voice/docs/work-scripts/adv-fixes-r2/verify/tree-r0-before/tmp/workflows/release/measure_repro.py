"""Measure the capped reproduction against the winner by the brief's bars, with one code path for both.

Run from P in .venv-tools (CPU only):
    .venv-tools/bin/python -I tmp/workflows/release/measure_repro.py
Reads the Nemotron words of the capped render (tmp/workflows/release/asr-capped.json) and of the winner
(wip/s2pro-service/verify/r1-asr.json, the verifier's earlier fresh run), measures both: duration, peak,
sentence levels per paragraph and over the file from word times, word error rate, ECAPA similarity against every
voice centroid, and the longest pause inside a paragraph. Writes tmp/workflows/release/repro-measure.json.
"""
import json
import os
import re
import sys
from pathlib import Path

os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
os.environ["CUDA_VISIBLE_DEVICES"] = ""
PROJECT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT / "src"))
sys.path.insert(0, str(PROJECT / "src/fish"))

import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
from measure_fish import map_words, speaker_similarity  # noqa: E402
from speak_text import split_sentences  # noqa: E402
from speaker_group import SPEAKER_MODEL  # noqa: E402
from speechbrain.inference.speaker import EncoderClassifier  # noqa: E402
from wer import word_error_rate, words  # noqa: E402

FRAME_S, FLOOR_DB = 0.025, -50.0
WINNER = PROJECT / "out/trial/status-grimaldus-s2pro-fixed.mp3"
REPRO = PROJECT / "tmp/workflows/release/hiss-repro.mp3"
TEXT = PROJECT / "tmp/workflows/ming-status/status-plain.txt"
WINNER_ASR = PROJECT / "wip/s2pro-service/verify/r1-asr.json"
REPRO_ASR = PROJECT / "tmp/workflows/release/asr-capped.json"


def voiced_db(audio: np.ndarray, rate: int) -> float:
    """Mean-power level in dBFS of the 25 ms frames above -50 dBFS."""
    size = int(FRAME_S * rate)
    power = np.mean(audio[: len(audio) // size * size].reshape(-1, size) ** 2, axis=1)
    return float(10 * np.log10(power[10 * np.log10(power + 1e-12) > FLOOR_DB].mean()))


def measure(wav: Path, heard: dict, classifier, centroids: dict, sentences: list) -> dict:
    """The brief's measures of one render from its Nemotron word times."""
    audio, rate = sf.read(wav)
    ws = heard["words"]
    all_words = [word for _, sentence in sentences for word in sentence]
    gaps = [b["start"] - a["end"] for a, b in zip(ws, ws[1:])]
    mapping = map_words(all_words, ws)
    first_words, seen, word_index = [], set(), 0
    for number, sentence in sentences:
        if number not in seen:
            seen.add(number)
            first_words.append(word_index)
        word_index += len(sentence)
    boundaries = {mapping[i] - 1 for i in first_words if i in mapping}
    inside = [gap for i, gap in enumerate(gaps) if i not in boundaries]
    levels, index = [], 0
    for number, sentence in sentences:
        matched = [mapping[j] for j in range(index, index + len(sentence)) if j in mapping]
        index += len(sentence)
        if matched:
            start, end = ws[min(matched)]["start"], ws[max(matched)]["end"]
            levels.append((number, voiced_db(audio[int(start * rate):int(end * rate)], rate)))
    per = {number: [level for key, level in levels if key == number] for number in sorted({key for key, _ in levels})}
    every = [level for _, level in levels]
    similarity = speaker_similarity(classifier, centroids, wav)
    other = max((name for name in similarity if name != "grimaldus"), key=lambda name: similarity[name])
    return {
        "duration_s": round(len(audio) / rate, 2),
        "peak": round(float(np.abs(audio).max()), 4),
        "n_sentences": len(levels),
        "paragraph_range_db": {str(number): round(max(v) - min(v), 1) for number, v in per.items()},
        "worst_paragraph_range_db": round(max(max(v) - min(v) for v in per.values()), 1),
        "file_range_db": round(max(every) - min(every), 1),
        "wer": round(word_error_rate(" ".join(all_words), heard["text"]), 3),
        "longest_gap_in_paragraph_s": round(max(inside), 2),
        "similarity": similarity,
        "own_highest": max(similarity, key=similarity.get) == "grimaldus",
        "next_voice": other,
    }


def main() -> None:
    """Measure the winner and the capped render and write the JSON."""
    text = TEXT.read_text()
    paragraphs = [" ".join(block.split()) for block in re.split(r"\n\s*\n", text) if block.strip()]
    sentences = [(number, words(sentence)) for number, paragraph in enumerate(paragraphs, 1)
                 for sentence in split_sentences(paragraph)]
    classifier = EncoderClassifier.from_hparams(source=SPEAKER_MODEL, savedir=str(PROJECT / "wip/speaker-model"),
                                                run_opts={"device": "cpu"})
    centroids = {path.parent.name: np.load(path) for path in sorted((PROJECT / "wip/voices").glob("*/centroid.npy"))}
    winner_asr = json.loads(WINNER_ASR.read_text())[str(WINNER.relative_to(PROJECT))]
    repro_asr = json.loads(REPRO_ASR.read_text())
    result = {
        "winner": measure(WINNER, winner_asr, classifier, centroids, sentences),
        "repro": measure(REPRO, repro_asr[str(REPRO.relative_to(PROJECT))], classifier, centroids, sentences),
    }
    (PROJECT / "tmp/workflows/release/repro-measure.json").write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1), flush=True)


if __name__ == "__main__":
    main()
