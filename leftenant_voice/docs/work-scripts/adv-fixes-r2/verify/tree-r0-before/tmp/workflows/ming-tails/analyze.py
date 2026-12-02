"""Step 1 and 1b measures of every slowref_tts piece. Run from P in .venv-tools: analyze.py <pieces.json> <asr.json> <out.json> <png dir>."""
import os, sys, json
os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"; os.environ["CUDA_VISIBLE_DEVICES"] = "0"
sys.path.insert(0, "src"); sys.path.insert(0, "src/fish")
from pathlib import Path
import numpy as np, soundfile as sf, librosa, torch
sys.path.insert(0, "tmp/workflows/ming-tails"); from png_plot import tail_picture
from speechbrain.inference.speaker import EncoderClassifier
from speaker_group import SPEAKER_MODEL

def db(x): return float(20*np.log10(np.sqrt((x**2).mean())+1e-9)) if len(x) else -180.0
meta = json.load(open(sys.argv[1])); asr = json.load(open(sys.argv[2])); png = Path(sys.argv[4]); png.mkdir(parents=True, exist_ok=True)
clf = EncoderClassifier.from_hparams(source=SPEAKER_MODEL, savedir="wip/speaker-model", run_opts={"device": "cuda:0"})
def emb(a, sr):
    t = torch.tensor(librosa.resample(a, orig_sr=sr, target_sr=16000) if sr != 16000 else a).float()[None]
    e = clf.encode_batch(t.cuda()).squeeze().cpu().numpy(); return e/np.linalg.norm(e)
cent = np.load("wip/voices/grimaldus/centroid.npy"); cent = cent/np.linalg.norm(cent)
refs = {}
for r in (1, 2, 3):
    a, sr = sf.read(f"resources/voices/grimaldus/ref-{r}.wav"); a = a.mean(1) if a.ndim > 1 else a; refs[r] = emb(a, sr)
rows, t0, prev = [], 0.0, None
for m in meta["pieces"]:
    a, sr = sf.read(m["wav"]); a = a.mean(1) if a.ndim > 1 else a
    w = asr[m["wav"]]["words"]; dur = len(a)/sr; last_end = w[-1]["end"]
    tail = a[int(last_end*sr):]; tail_after = a[int((last_end+0.15)*sr):]
    hop = int(0.025*sr); env = [db(a[i:i+hop]) for i in range(0, len(a)-hop, hop)]
    voiced = a[int(w[0]["start"]*sr):int(last_end*sr)]
    S = np.abs(librosa.stft(voiced, n_fft=1024, hop_length=256))**2
    hf = float(10*np.log10(S[int(4000/(sr/1024)):].sum()/S.sum()+1e-12))
    fl = float(np.median(librosa.feature.spectral_flatness(S=np.sqrt(S))[0][np.array([db(voiced[i*256:i*256+1024]) for i in range(S.shape[1])]) > db(voiced)-6]))
    gaps = [(b["start"]-x["end"]) for x, b in zip(w, w[1:])]
    nf = [db(a[int(x["end"]*sr):int(b["start"]*sr)]) for x, b, g in zip(w, w[1:], gaps) if g > 0.08]
    f0 = librosa.yin(voiced, fmin=60, fmax=300, sr=sr); e = emb(a, sr)
    row = {"piece": f"p{m['p']:02d}-s{m['s']:02d}", "start_in_file_s": round(t0, 2), "last": m["last"], "dur": round(dur, 2),
           "last_word_end": round(last_end, 2), "tail_s": round(dur-last_end, 2), "tail_rms_db": round(db(tail), 1),
           "tail_after_0.15_db": round(db(tail_after), 1), "tail_peak": round(float(np.abs(tail).max()) if len(tail) else 0, 4),
           "first_sample": round(float(a[0]), 5), "last_sample": round(float(a[-1]), 5),
           "last10ms_rms_db": round(db(a[-int(.01*sr):]), 1), "first10ms_rms_db": round(db(a[:int(.01*sr)]), 1),
           "words_per_s": round(len(w)/(w[-1]["end"]-w[0]["start"]), 2), "hf_above4k_db": round(hf, 1),
           "between_word_floor_db": round(float(np.median(nf)), 1) if nf else None, "flatness_voiced": round(fl, 4),
           "pitch_median_hz": round(float(np.median(f0)), 1), "sim_centroid": round(float(e@cent), 3),
           "sim_ref1": round(float(e@refs[1]), 3), "sim_ref2": round(float(e@refs[2]), 3), "sim_ref3": round(float(e@refs[3]), 3),
           "sim_prev": round(float(e@prev), 3) if prev is not None else None, "heard": asr[m["wav"]]["text"], "text": m["text"]}
    rows.append(row); prev = e; t0 += dur + 0.4
    seg = a[-2*sr:]; tail_picture(str(png/f"{row['piece']}.png"), seg, sr, len(seg)/sr-(dur-last_end))
json.dump(rows, open(sys.argv[3], "w"), indent=1)
for r in rows: print({k: v for k, v in r.items() if k not in ("heard", "text")})
