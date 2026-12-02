"""Cut the slow speech (decoded MP3) and the slowref_tts pieces into sentence WAVs under verify/seg/. Run from P in .venv-tools."""
import json, numpy as np, soundfile as sf, torch
V = "wip/ming-tails/verify"; import os; os.makedirs(f"{V}/seg/slow", exist_ok=True); os.makedirs(f"{V}/seg/orig", exist_ok=True)
sel = json.load(open("wip/ming-tails/selection.json"))
names = [s["piece"] for s in sel]
# slow: sentence boundaries = runs >= 0.7 s of exact zeros in the 16-bit WAV of the run; offset to the MP3 decode by cross-correlation
w, sr = sf.read(f"{V}/wipslow.wav"); m, _ = sf.read(f"{V}/ming-slow.wav")
seg = w[sr*5:sr*8]; from scipy.signal import fftconvolve; xc = fftconvolve(m[:sr*12], seg[::-1], "valid")  # coarse search window
off = int(np.argmax(xc)) - sr*5
print("mp3-vs-wav offset samples", off, "len wav", len(w), "len mp3", len(m))
z = np.abs(w) == 0; edges = np.diff(np.concatenate([[0], z.astype(int), [0]])); st = np.nonzero(edges == 1)[0]; en = np.nonzero(edges == -1)[0]
runs = [(a, b) for a, b in zip(st, en) if b - a >= 0.7 * sr]
bounds = []; prev = 0
for a, b in runs: bounds.append((prev, a)); prev = b
bounds.append((prev, len(w)))
print("sentences found", len(bounds), "zero-gap runs", [(round((b-a)/sr,2)) for a, b in runs])
assert len(bounds) == 19
info = []
for n, (a, b) in zip(names, bounds):
    sf.write(f"{V}/seg/slow/{n}.wav", m[a + off:b + off], sr, subtype="FLOAT"); info.append({"piece": n, "start": a / sr, "end": b / sr})
json.dump(info, open(f"{V}/seg/slow-bounds.json", "w"), indent=1)
# orig pieces
orig = [s[0].numpy() for p in torch.load("wip/ming-status/slowref_tts.pieces.pt")["paragraphs"] for s in p]
for n, a in zip(names, orig): sf.write(f"{V}/seg/orig/{n}.wav", a, 44100, subtype="FLOAT")
print("done")
