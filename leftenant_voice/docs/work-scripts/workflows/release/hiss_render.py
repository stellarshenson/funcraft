"""Render the S2 Pro status reproduction with the +3 dB gain cap and measure it, the hiss included.

Run from P in .venv-fish inside one GPU job, with ffmpeg on PATH:
    tmp/workflows/gpu-queue.sh 20000 .venv-fish/bin/python -I tmp/workflows/release/hiss_render.py \
        tmp/workflows/ming-status/status-plain.txt tmp/workflows/release/hiss-repro.mp3 \
        tmp/workflows/release/hiss-measure.json
Same text, voice, seed and settings as the winner: one request per sentence with seed 42 and the code's sampling
defaults, then the production level_and_join and write_render. The unscaled pieces are kept so the background hiss
can be measured inside each sentence before and after the gain: the 10th and 5th percentile of the 25 ms frame
level, the measure the verifier used on the earlier renders. Skips when its MP3 and JSON exist.
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch

SRC = Path(__file__).resolve().parents[3] / "src"
sys.path.insert(0, str(SRC / "fish"))
sys.path.insert(0, str(SRC))

from audio_out import write_render  # noqa: E402
from speak_s2pro import MAX_BOOST_DB, S2ProSpeaker, level_and_join, sentences_of, sentence_gains, voiced_db  # noqa: E402
from speak_text import PARAGRAPH, split_sentences  # noqa: E402

FRAME_SECONDS = 0.025


def frame_db(audio: np.ndarray, rate: int) -> np.ndarray:
    """Level in dBFS of every 25 ms frame of the audio."""
    size = int(FRAME_SECONDS * rate)
    power = np.mean(audio[: len(audio) // size * size].reshape(-1, size) ** 2, axis=1)
    return 10 * np.log10(power + 1e-12)


def sentence_rows(text: str) -> list[tuple[int, str]]:
    """The sentences of the text with the number of the paragraph each belongs to."""
    return [(number, sentence) for number, paragraph in enumerate(PARAGRAPH.findall(text), 1)
            for sentence in split_sentences(" ".join(paragraph.split()))]


def main() -> None:
    """Render, measure and write the MP3 and the JSON."""
    text_path, out_path, json_path = (Path(argument) for argument in sys.argv[1:4])
    voice = sys.argv[4] if len(sys.argv) > 4 else "grimaldus"
    if out_path.exists() and json_path.exists():
        print(f"{out_path} and {json_path} exist; nothing to do", flush=True)
        return
    rows = sentence_rows(text_path.read_text())
    assert [sentence for _, sentence in rows] == sentences_of(text_path.read_text()), "sentence split differs"
    start = time.time()
    speaker = S2ProSpeaker()
    load_seconds = time.time() - start
    prompt = speaker._voice(voice)  # the measurement needs the unscaled pieces, which speak() does not expose
    torch.cuda.reset_peak_memory_stats()
    start = time.time()
    pieces = [speaker._sentence(sentence, prompt) for _, sentence in rows]
    synthesis_seconds = time.time() - start
    rate = speaker.rate
    levels = [voiced_db(piece, rate) for piece in pieces]
    goal = float(np.median(levels))
    applied_gains = sentence_gains(levels, [paragraph for paragraph, _ in rows])
    sentences = []
    for index, ((paragraph, sentence), piece, level) in enumerate(zip(rows, pieces, levels)):
        uncapped = goal - level
        applied = applied_gains[index]
        before = frame_db(piece, rate)
        after = frame_db(piece * 10 ** (applied / 20), rate)
        sentences.append({
            "paragraph": paragraph, "sentence": sentence, "voiced_db": round(level, 2),
            "gain_uncapped_db": round(uncapped, 2), "gain_applied_db": round(applied, 2),
            "floor_p10_before_db": round(float(np.percentile(before, 10)), 2),
            "floor_p10_after_db": round(float(np.percentile(after, 10)), 2),
            "floor_p10_rise_db": round(float(np.percentile(after, 10) - np.percentile(before, 10)), 2),
            "floor_p5_before_db": round(float(np.percentile(before, 5)), 2),
            "floor_p5_after_db": round(float(np.percentile(after, 5)), 2),
            "floor_p5_rise_db": round(float(np.percentile(after, 5) - np.percentile(before, 5)), 2),
        })
    joined = level_and_join(pieces, rate, [paragraph for paragraph, _ in rows])
    write_render(out_path, joined, rate)
    quietest = max(sentences, key=lambda row: row["gain_uncapped_db"])
    result = {
        "text": str(text_path), "voice": voice, "rate": rate, "max_boost_db": MAX_BOOST_DB,
        "duration_s": round(len(joined) / rate, 2), "peak_joined": round(float(np.abs(joined).max()), 4),
        "load_seconds": round(load_seconds, 1), "synthesis_seconds": round(synthesis_seconds, 1),
        "rtf": round(synthesis_seconds / (len(joined) / rate), 2),
        "peak_gpu_gib": round(torch.cuda.max_memory_allocated() / 2 ** 30, 1),
        "median_voiced_db": round(goal, 2), "n_sentences": len(sentences),
        "n_capped": sum(row["gain_uncapped_db"] > MAX_BOOST_DB for row in sentences),
        "n_trimmed": sum(row["gain_applied_db"] < min(row["gain_uncapped_db"], MAX_BOOST_DB) - 1e-9
                         for row in sentences),
        "sentence_range_db": round(max(row["voiced_db"] for row in sentences) - min(row["voiced_db"] for row in sentences), 2),
        "sentences": sentences, "quietest": quietest,
    }
    json_path.write_text(json.dumps(result, indent=1))
    print(json.dumps({key: value for key, value in result.items() if key != "sentences"}, indent=1), flush=True)


if __name__ == "__main__":
    main()
