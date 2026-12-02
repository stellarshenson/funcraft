"""Join the selected takes into a WAV. Run from P in .venv-tools:
build.py <selection.json> <sentence_gap_s> <paragraph_gap_s> <tempo> <out.wav>
Each piece gets a FADE_IN_S fade-in and a FADE_OUT_S fade-out (edge clicks); tempo < 1 slows each piece with ffmpeg
rubberband (pitch kept). Gaps are digital silence as in M/render.py. The result is scaled to peak 0.98 when above it."""
import json, subprocess, sys, tempfile
import numpy as np, soundfile as sf, torch
FADE_IN_S, FADE_OUT_S, PEAK = 0.01, 0.03, 0.98
sel = json.load(open(sys.argv[1])); gap_s, gap_p, tempo, out = float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
orig = [s[0].numpy() for p in torch.load("wip/ming-status/slowref_tts.pieces.pt")["paragraphs"] for s in p]
rate = 44100
def stretch(a: np.ndarray) -> np.ndarray:
    """Time-stretch one piece by `tempo` without changing pitch."""
    with tempfile.TemporaryDirectory() as d:
        sf.write(f"{d}/a.wav", a, rate, subtype="FLOAT")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", f"{d}/a.wav", "-af", f"rubberband=tempo={tempo}", "-c:a", "pcm_f32le", f"{d}/b.wav"], check=True)
        return sf.read(f"{d}/b.wav")[0]
parts, last_p = [], None
for i, s in enumerate(sel):
    a = orig[i] if s["pick"] == "orig" else torch.load(f"wip/ming-tails/takes/{s['pick']}/{s['piece']}.pt")[0].numpy()
    a = stretch(a) if tempo != 1.0 else a.copy()
    fi, fo = int(FADE_IN_S * rate), int(FADE_OUT_S * rate)
    a[:fi] *= np.linspace(0, 1, fi); a[-fo:] *= np.linspace(1, 0, fo)
    p = int(s["piece"][1:3])
    if last_p is not None:
        parts.append(np.zeros(int((gap_p if p != last_p else gap_s) * rate)))
    parts.append(a); last_p = p
wave = np.concatenate(parts); wave *= min(1.0, PEAK / np.abs(wave).max())
sf.write(out, wave, rate, subtype="PCM_16"); print(out, round(len(wave) / rate, 2), "s peak", round(float(np.abs(wave).max()), 3))
