"""Level per sentence (RMS of voiced frames, dBFS) of renders of status-plain.txt, and a picture of each curve.

Usage (from P, in .venv-fish): level.py <asr.json> <out.json> <preview dir> <wav> [<wav> ...]
Sentence times come from the word timestamps of asr.json (src/fish/asr_words.py). A frame is voiced above FLOOR_DB.
Writes per wav: per sentence level, per paragraph range, whole-file range. The picture shows the level per 0.5 s of voiced
frames (line) and the sentence levels (bars), paragraph starts as dashed lines.
"""
import difflib
import json
import sys
from pathlib import Path

import matplotlib
import numpy as np
import soundfile as sf

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, "src")
from speak_text import split_sentences  # noqa: E402
from wer import words  # noqa: E402

FLOOR_DB, FRAME_S = -50.0, 0.025
TEXT = Path("tmp/workflows/ming-status/status-plain.txt").read_text()
PARAGRAPHS = [p for p in TEXT.split("\n\n") if p.strip()]
SENTENCES = [(n, s) for n, p in enumerate(PARAGRAPHS, 1) for s in split_sentences(" ".join(p.split()))]


def frame_db(audio: np.ndarray, rate: int) -> np.ndarray:
    """Level in dBFS of every 25 ms frame."""
    size = int(FRAME_S * rate)
    frames = audio[: len(audio) // size * size].reshape(-1, size)
    return 10 * np.log10(np.mean(frames**2, axis=1) + 1e-12)


def voiced_db(levels: np.ndarray) -> float:
    """RMS in dB of the voiced frames among `levels` (frame levels in dB); nan if none."""
    voiced = levels[levels > FLOOR_DB]
    return float(10 * np.log10(np.mean(10 ** (voiced / 10)))) if len(voiced) else float("nan")


def sentence_times(heard: list[dict]) -> list[tuple[float, float]]:
    """Start and end second of each sentence, from the transcript words matched to the text."""
    spoken = [w for _, s in SENTENCES for w in words(s)]
    heard_words = [(words(h["text"]) or [""])[0] for h in heard]
    mapping = {}
    for block in difflib.SequenceMatcher(None, spoken, heard_words, autojunk=False).get_matching_blocks():
        mapping.update({block.a + k: block.b + k for k in range(block.size)})
    times, index = [], 0
    for _, sentence in SENTENCES:
        ids = [mapping[i] for i in range(index, index + len(words(sentence))) if i in mapping]
        index += len(words(sentence))
        times.append((heard[min(ids)]["start"], heard[max(ids)]["end"]))
    return times


def analyse(wav: str, heard: dict) -> dict:
    """Sentence, paragraph and file levels of one render."""
    audio, rate = sf.read(wav)
    levels = frame_db(audio, rate)
    times = sentence_times(heard["words"])
    per_sentence = [voiced_db(levels[int(a / FRAME_S): int(b / FRAME_S) + 1]) for a, b in times]
    paragraphs = sorted({n for n, _ in SENTENCES})
    ranges = {n: [lv for (m, _), lv in zip(SENTENCES, per_sentence) if m == n] for n in paragraphs}
    spread = {n: round(max(v) - min(v), 1) for n, v in ranges.items()}
    return {"sentence_db": [round(v, 1) for v in per_sentence], "paragraph_range_db": spread,
            "max_paragraph_range_db": max(spread.values()), "file_range_db": round(max(per_sentence) - min(per_sentence), 1),
            "levels": levels, "times": times}


def plot(wav: str, result: dict, target: Path) -> None:
    """Draw the 0.5 s voiced level curve and the sentence levels of one render."""
    per_half = result["levels"][: len(result["levels"]) // 20 * 20].reshape(-1, 20)
    curve = [voiced_db(row) for row in per_half]
    fig, ax = plt.subplots(figsize=(14, 3.5))
    ax.plot(np.arange(len(curve)) * 0.5 + 0.25, curve, color="0.5", lw=1, label="voiced level per 0.5 s")
    for (a, b), level in zip(result["times"], result["sentence_db"]):
        ax.hlines(level, a, b, color="C3", lw=3)
    first = {n: next(t[0] for (m, _), t in zip(SENTENCES, result["times"]) if m == n) for n in {n for n, _ in SENTENCES}}
    for n, t in first.items():
        ax.axvline(t - 0.2, color="k", ls="--", lw=0.6)
    ax.set(title=f"{Path(wav).name}: sentence range {result['file_range_db']} dB, worst paragraph {result['max_paragraph_range_db']} dB",
           xlabel="seconds", ylabel="dBFS", ylim=(-60, -5))
    ax.legend(loc="lower left")
    fig.tight_layout()
    fig.savefig(target / f"{Path(wav).stem}.png", dpi=90)
    plt.close(fig)


if __name__ == "__main__":
    asr = json.loads(Path(sys.argv[1]).read_text())
    target = Path(sys.argv[3])
    target.mkdir(parents=True, exist_ok=True)
    out = {}
    for wav in sys.argv[4:]:
        result = analyse(wav, asr[wav])
        plot(wav, result, target)
        out[wav] = {k: v for k, v in result.items() if k not in ("levels", "times")}
        print(Path(wav).name, out[wav], flush=True)
    Path(sys.argv[2]).write_text(json.dumps(out, indent=1))
