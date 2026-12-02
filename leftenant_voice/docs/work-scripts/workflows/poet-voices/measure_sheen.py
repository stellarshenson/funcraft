"""Measure a sheen Fish render like tmp/workflows/kingdurin-voice/measure_kingdurin.py, plus longest silence and real-time factor.

Usage: PYTHONPATH=src:src/fish .venv-tools/bin/python tmp/workflows/poet-voices/measure_sheen.py <full.wav> <paragraph folder> <words.json> <out.json>
words.json is the output of src/fish/asr_words.py for the full WAV and the seven paragraph WAVs.
"""
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from measure_fish import FISH_TEXT, gaps, judge, paragraph_stats, paragraphs, rms_db, scoped_events, speaker_similarity
from speaker_group import SPEAKER_MODEL
from speechbrain.inference.speaker import EncoderClassifier
from tag_events import parse_paragraph
from measure_audio import longest_silence_seconds
from wer import word_error_rate



def level_changes(result: dict) -> dict:
    """Level of the loud close (paragraph 7) against the mean level of paragraphs 1-6, in dB."""
    paras = result["paragraphs"]
    return {"loud_close_db": round(paras[6]["db"] - float(np.mean([p["db"] for p in paras[:6]])), 1)}


def main() -> None:
    FULL, FOLDER = sys.argv[1], sys.argv[2]
    heard = json.loads(Path(sys.argv[3]).read_text())
    model = EncoderClassifier.from_hparams(source=SPEAKER_MODEL, savedir="wip/speaker-model", run_opts={"device": "cpu"})
    centroids = {p.parent.name: np.load(p) for p in sorted(Path("wip/voices").glob("*/centroid.npy"))}
    parsed = [parse_paragraph(t) for t in paragraphs(FISH_TEXT)]
    timing = json.loads(Path(FULL).with_suffix(".json").read_text())
    audio, rate = sf.read(FULL)
    joined = " ".join(heard[f"{FOLDER}/p-{n:02d}.wav"]["text"] for n in range(1, len(parsed) + 1))
    result = {
        "audio_seconds": round(len(audio) / rate, 1), "peak": round(float(np.abs(audio).max()), 4), "load_seconds": timing.get("load_seconds"),
        "synth_seconds": round(timing["synth_seconds"], 1), "rtf": round(timing["synth_seconds"] / (len(audio) / rate), 2), "longest_silence_s": round(longest_silence_seconds(audio, rate), 2), "peak_gpu_gib": round(timing["peak_gpu_gib"], 1),
        "wer": round(word_error_rate(" ".join(w for s, _ in parsed for w in s), joined), 3),
        "wer_full_wav": round(word_error_rate(" ".join(w for s, _ in parsed for w in s), heard[FULL]["text"]), 3),
        "similarity": speaker_similarity(model, centroids, FULL), "paragraphs": [],
    }
    baseline, points = [], []
    for n, (spoken, events) in enumerate(parsed, 1):
        wav = f"{FOLDER}/p-{n:02d}.wav"
        clip, clip_rate = sf.read(wav)
        words_heard = heard[wav]["words"]
        records, untagged = gaps(clip, clip_rate, spoken, events, words_heard)
        baseline += untagged
        points.append(records)
        result["paragraphs"].append({"n": n, **paragraph_stats(clip, clip_rate, spoken, words_heard), "points": records,
                                     "scoped": scoped_events(clip, clip_rate, spoken, events, words_heard),
                                     "similarity": speaker_similarity(model, centroids, wav)})
    for records in points:
        judge(records, baseline)
    result |= level_changes(result)
    Path(sys.argv[4]).write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
