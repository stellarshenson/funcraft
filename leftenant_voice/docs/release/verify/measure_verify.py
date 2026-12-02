"""Independent re-measurement of the release claims from a fresh Nemotron run.

Run from P in .venv-tools (CPU only):
    .venv-tools/bin/python -I wip/release/verify/measure_verify.py
Reads wip/release/verify/asr-fresh.json and measures the winner, the capped reproduction and the three
service MP3s: duration, peak, sentence levels per paragraph from the transcript word times, word error
rate, ECAPA similarity against every voice centroid, and the longest pause inside a paragraph. Also
measures the noise floor inside the reproduction's quietest sentence.
"""
import difflib
import json
import os
import re
import sys
from pathlib import Path

os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
os.environ["CUDA_VISIBLE_DEVICES"] = ""
P = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(P / "src"))
sys.path.insert(0, str(P / "src/fish"))

import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
from measure_fish import speaker_similarity  # noqa: E402
from speak_text import split_sentences  # noqa: E402
from speaker_group import SPEAKER_MODEL  # noqa: E402
from speechbrain.inference.speaker import EncoderClassifier  # noqa: E402
from wer import word_error_rate, words  # noqa: E402

FRAME_S, FLOOR_DB = 0.025, -50.0
VERIFY = P / "wip/release/verify"
ASR = VERIFY / "asr-fresh.json"
TEXT = P / "tmp/workflows/ming-status/status-plain.txt"
WINNER = "out/trial/status-grimaldus-s2pro-fixed.mp3"
REPRO = "tmp/workflows/release/hiss-repro.mp3"
SERVICE = [
    "tmp/workflows/release/pull-speak.mp3",
    "tmp/workflows/release/compose-speak.mp3",
    "tmp/workflows/release/keepalive-speak.mp3",
]
REFERENCES = {
    "tmp/workflows/release/pull-speak.mp3": "Brothers, we stand upon the wall and we do not yield.",
    "tmp/workflows/release/compose-speak.mp3":
        "The reactor hums beneath the deck and the servitors keep their vigil. Count the shells before the gate opens.",
    "tmp/workflows/release/keepalive-speak.mp3":
        "The reactor hums beneath the deck and the servitors keep their vigil.",
}


def voiced_db(audio: np.ndarray, rate: int) -> float:
    """Mean-power level in dBFS of the 25 ms frames above -50 dBFS."""
    size = int(FRAME_S * rate)
    power = np.mean(audio[: len(audio) // size * size].reshape(-1, size) ** 2, axis=1)
    above = 10 * np.log10(power + 1e-12) > FLOOR_DB
    return float(10 * np.log10(power[above].mean()))


def frame_db(audio: np.ndarray, rate: int) -> np.ndarray:
    """Level in dBFS of every 25 ms frame."""
    size = int(FRAME_S * rate)
    power = np.mean(audio[: len(audio) // size * size].reshape(-1, size) ** 2, axis=1)
    return 10 * np.log10(power + 1e-12)


def mapping_of(spoken: list[str], heard: list[dict]) -> dict[int, int]:
    """Map each spoken word index to its matching transcript word index."""
    heard_words = [(words(h["text"]) or [""])[0] for h in heard]
    mapping = {}
    for block in difflib.SequenceMatcher(None, spoken, heard_words, autojunk=False).get_matching_blocks():
        mapping.update({block.a + k: block.b + k for k in range(block.size)})
    return mapping


def measure(path: str, heard: dict, sentences: list[tuple[int, list[str]]]) -> dict:
    """The brief's measures of one file from its transcript word times."""
    audio, rate = sf.read(P / path)
    ws = heard["words"]
    all_words = [word for _, sentence in sentences for word in sentence]
    mapping = mapping_of(all_words, ws)
    levels, index = [], 0
    for number, sentence in sentences:
        matched = [mapping[j] for j in range(index, index + len(sentence)) if j in mapping]
        index += len(sentence)
        if matched:
            start, end = ws[min(matched)]["start"], ws[max(matched)]["end"]
            levels.append({"paragraph": number, "sentence": " ".join(sentence), "start_s": round(start, 2),
                           "end_s": round(end, 2), "voiced_db": round(voiced_db(audio[int(start * rate):int(end * rate)], rate), 2)})
    per = {}
    for row in levels:
        per.setdefault(row["paragraph"], []).append(row["voiced_db"])
    first_words = [sum(len(s) for _, s in sentences[:i]) for i in range(max(n for n, _ in sentences))]
    boundaries = {mapping[i] - 1 for i in first_words if i in mapping}
    gaps = [(i, b["start"] - a["end"]) for i, (a, b) in enumerate(zip(ws, ws[1:]))]
    inside = [gap for i, gap in gaps if i not in boundaries]
    quietest = min(levels, key=lambda row: row["voiced_db"])
    floor = frame_db(audio[int(quietest["start_s"] * rate):int(quietest["end_s"] * rate)], rate)
    return {
        "duration_s": round(len(audio) / rate, 2),
        "rate": rate,
        "peak": round(float(np.abs(audio).max()), 4),
        "n_sentences": len(levels),
        "paragraph_range_db": {str(number): round(max(v) - min(v), 2) for number, v in per.items()},
        "worst_paragraph_range_db": round(max(max(v) - min(v) for v in per.values()), 2),
        "file_range_db": round(max(row["voiced_db"] for row in levels) - min(row["voiced_db"] for row in levels), 2),
        "wer": round(word_error_rate(" ".join(all_words), heard["text"]), 4),
        "heard": heard["text"],
        "longest_gap_in_paragraph_s": round(max(inside), 2),
        "quietest_sentence": quietest,
        "quietest_floor_p10_db": round(float(np.percentile(floor, 10)), 2),
        "quietest_floor_p5_db": round(float(np.percentile(floor, 5)), 2),
        "levels": levels,
    }


def measure_service(path: str, heard: dict) -> dict:
    """Playability and word error rate of one service MP3 against its posted text."""
    audio, rate = sf.read(P / path)
    return {
        "duration_s": round(len(audio) / rate, 2),
        "rate": rate,
        "peak": round(float(np.abs(audio).max()), 4),
        "wer_vs_reference": round(word_error_rate(REFERENCES[path], heard["text"]), 4),
        "heard": heard["text"],
    }


def main() -> None:
    """Measure every file and write measure-verify.json."""
    text = TEXT.read_text()
    paragraphs = [" ".join(block.split()) for block in re.split(r"\n\s*\n", text) if block.strip()]
    sentences = [(number, words(sentence)) for number, paragraph in enumerate(paragraphs, 1)
                 for sentence in split_sentences(paragraph)]
    heard = json.loads(ASR.read_text())
    result = {
        "winner": measure(WINNER, heard[WINNER], sentences),
        "repro": measure(REPRO, heard[REPRO], sentences),
        "service": {path: measure_service(path, heard[path]) for path in SERVICE},
    }
    classifier = EncoderClassifier.from_hparams(source=SPEAKER_MODEL, savedir=str(P / "wip/speaker-model"),
                                                run_opts={"device": "cpu"})
    centroids = {path.parent.name: np.load(path) for path in sorted((P / "wip/voices").glob("*/centroid.npy"))}
    for key, path in (("winner", WINNER), ("repro", REPRO)):
        similarity = speaker_similarity(classifier, centroids, str(P / path))
        result[key]["similarity"] = similarity
        result[key]["own_highest"] = max(similarity, key=similarity.get) == "grimaldus"
        result[key]["next_voice"] = max((name for name in similarity if name != "grimaldus"),
                                        key=lambda name: similarity[name])
    (VERIFY / "measure-verify.json").write_text(json.dumps(result, indent=1))
    print(json.dumps({key: {k: v for k, v in value.items() if k != "levels"}
                      for key, value in result.items()}, indent=1), flush=True)


if __name__ == "__main__":
    main()
