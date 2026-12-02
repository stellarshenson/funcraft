"""Verify: unchanged sentences identical in fixed.wav; slow segments equal stretched chosen takes. Run from P in .venv-tools."""
import json, subprocess, tempfile, numpy as np, soundfile as sf, torch
V = "wip/ming-tails/verify"; sel = json.load(open("wip/ming-tails/selection.json")); sr = 44100
orig = [s[0].numpy() for p in torch.load("wip/ming-status/slowref_tts.pieces.pt")["paragraphs"] for s in p]
fx, _ = sf.read("wip/ming-tails/final/fixed.wav")
z = np.abs(fx) == 0; e = np.diff(np.concatenate([[0], z.astype(int), [0]])); st = np.nonzero(e == 1)[0]; en = np.nonzero(e == -1)[0]
runs = [(a, b) for a, b in zip(st, en) if b - a >= 0.39 * sr]; b = []; prev = 0
for a, c in runs: b.append((prev, a)); prev = c
b.append((prev, len(fx))); print("fixed segments", len(b)); assert len(b) == 19
peak = np.abs(fx).max()
def piece(i):
    s = sel[i]; return orig[i] if s["pick"] == "orig" else torch.load(f"wip/ming-tails/takes/{s['pick']}/{s['piece']}.pt")[0].numpy()
def stretch(a, t=0.885):
    with tempfile.TemporaryDirectory() as d:
        sf.write(f"{d}/a.wav", a, sr, subtype="FLOAT")
        subprocess.run(["ffmpeg","-y","-v","error","-i",f"{d}/a.wav","-af",f"rubberband=tempo={t}","-c:a","pcm_f32le",f"{d}/b.wav"], check=True); return sf.read(f"{d}/b.wav")[0]
def lag(seg, p):
    mid = len(seg) // 2; w = seg[mid:mid + 20000]
    return max(range(0, 60), key=lambda L: float(np.dot(w, p[mid + L:mid + L + 20000])) / (np.linalg.norm(p[mid + L:mid + L + 20000]) + 1e-9))
FI, FO = int(.01*sr)+1, int(.03*sr)+1
sw, _ = sf.read(f"{V}/wipslow.wav"); sb = json.load(open(f"{V}/seg/slow-bounds.json"))
mp3, _ = sf.read(f"{V}/ming-slow.wav")
out = []
for i, (s, (x0, x1)) in enumerate(zip(sel, b)):
    seg = fx[x0:x1]; p = piece(i); o = orig[i]
    L = lag(seg, p); seg = seg; p0 = p; p = p[L:]; o = o[L:]
    n = min(len(seg), len(p)) - 10; k = slice(FI, n - FO)
    sc = float(np.dot(seg[k], p[k]) / np.dot(p[k], p[k])); resid = float(np.abs(seg[k] - sc * p[k]).max())  # PCM16 step ~ 3e-5
    same_as_orig = bool(len(seg) == len(o) and np.abs(seg[k] - sc * o[k]).max() < 1e-3)
    ss = stretch(p0); a0, a1 = int(sb[i]["start"]*sr), int(sb[i]["end"]*sr); sg = sw[a0:a1]; m = min(len(ss), len(sg)); kk = slice(FI, m - FO)
    L2 = lag(sg, ss); ss = ss[L2:]; m = min(len(ss), len(sg)) - 10; kk = slice(FI, m - FO)
    corr = float(np.corrcoef(ss[kk], sg[kk])[0, 1]); corr_mp3 = float(np.corrcoef(ss[kk], mp3[a0:a1][kk])[0, 1])
    out.append({"piece": s["piece"], "pick": s["pick"], "len_fixed": len(seg), "lag": L, "lag_slow": L2, "len_piece": len(p), "scale": round(sc, 5), "max_resid": resid,
                "fixed_equals_orig": same_as_orig, "slow_len_vs_stretched": [len(sg), len(ss)], "slow_corr_stretched_pick": round(corr, 5), "mp3_corr": round(corr_mp3, 5)})
    print(out[-1])
json.dump(out, open(f"{V}/identity.json", "w"), indent=1); print("peak fixed", peak)
