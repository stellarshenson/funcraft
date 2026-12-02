"""Checks of the status speech: duration, peak, silences, WER, ECAPA, point tags. Run: PYTHONPATH=src:src/fish .venv-tools/bin/python check.py"""
import json
import re
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf
import torch
from speechbrain.inference.speaker import EncoderClassifier

from measure_fish import gaps, judge, paragraphs, speaker_similarity
from speaker_group import SPEAKER_MODEL
from tag_events import parse_paragraph
from wer import word_error_rate, words

W = Path("wip/status-speech/verify")
FULL = "out/fish/status-grimaldus-fish.wav"
heard = json.loads((W / "asr.json").read_text())
texts = paragraphs(Path("tmp/workflows/status-speech/status.txt"))
parsed = [parse_paragraph(t) for t in texts]
audio, rate = sf.read(FULL)
out = {"duration_s": round(len(audio) / rate, 1), "peak": round(float(np.abs(audio).max()), 4)}

spoken_all = " ".join(w for s, _ in parsed for w in s)
heard_text = heard[FULL]["text"]
out["wer"] = round(word_error_rate(spoken_all, heard_text), 3)
import difflib
ref, hyp = words(spoken_all), words(heard_text)
out["misheard"] = [(op, " ".join(ref[a:b]), " ".join(hyp[c:d])) for op, a, b, c, d in difflib.SequenceMatcher(None, ref, hyp, autojunk=False).get_opcodes() if op != "equal"]
out["transcript"] = heard_text

# silences inside paragraphs: gaps between words in the paragraph transcripts, and low-energy runs in the audio
sil = []
for n in range(1, len(parsed) + 1):
    wav = f"wip/status-speech/paragraphs/p-{n:02d}.wav"
    clip, r = sf.read(wav)
    frame = int(0.025 * r)
    db = np.array([20 * np.log10(np.sqrt((clip[i:i + frame] ** 2).mean()) + 1e-9) for i in range(0, len(clip) - frame, frame)])
    quiet = db < -50
    run = longest = 0
    for q in quiet:
        run = run + 1 if q else 0
        longest = max(longest, run)
    ws = heard[wav]["words"]
    word_gap = max((b["start"] - a["end"] for a, b in zip(ws, ws[1:])), default=0)
    sil.append({"p": n, "longest_below_-50dB_s": round(longest * 0.025, 2), "max_word_gap_s": round(word_gap, 2)})
out["silences"] = sil

# speaker similarity
model = EncoderClassifier.from_hparams(source=SPEAKER_MODEL, savedir="wip/speaker-model", run_opts={"device": "cpu"})
cents = {p.parent.name: np.load(p) for p in sorted(Path("wip/voices").glob("*/centroid.npy"))}
out["similarity"] = speaker_similarity(model, cents, FULL)

# point tags with the pooled baseline
records, baseline = [], []
for n, (spoken, events) in enumerate(parsed, 1):
    wav = f"wip/status-speech/paragraphs/p-{n:02d}.wav"
    clip, r = sf.read(wav)
    pts, untagged = gaps(clip, r, spoken, events, heard[wav]["words"])
    baseline += untagged
    records += [{"p": n, **p} for p in pts]
judge(records, baseline)
out["tags"] = records
out["baseline_n"] = len(baseline)
(W / "check.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
