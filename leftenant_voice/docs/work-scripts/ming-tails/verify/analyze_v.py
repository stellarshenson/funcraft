"""Verifier measures per sentence for the slow speech (decoded MP3 segments) and the slowref_tts pieces. Run from P in .venv-tools (GPU 0)."""
import os, sys, json
os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"; os.environ["CUDA_VISIBLE_DEVICES"] = "0"
sys.path.insert(0, "src"); sys.path.insert(0, "src/fish")
import numpy as np, soundfile as sf, librosa, torch
from speechbrain.inference.speaker import EncoderClassifier
from speaker_group import SPEAKER_MODEL
from wer import word_error_rate, words
V = "wip/ming-tails/verify"; asr = json.load(open(f"{V}/asr-all.json")); sel = json.load(open("wip/ming-tails/selection.json"))
clf = EncoderClassifier.from_hparams(source=SPEAKER_MODEL, savedir="wip/speaker-model", run_opts={"device": "cuda:0"})
def db(x): return float(20*np.log10(np.sqrt((x**2).mean())+1e-9)) if len(x) else -180.0
def emb(a, sr):
    t = torch.tensor(librosa.resample(a, orig_sr=sr, target_sr=16000)).float()[None]
    e = clf.encode_batch(t.cuda()).squeeze().cpu().numpy(); return e/np.linalg.norm(e)
cent = np.load("wip/voices/grimaldus/centroid.npy"); cent /= np.linalg.norm(cent)
a3, s3 = sf.read("resources/voices/grimaldus/ref-3.wav"); ref3 = emb(a3.mean(1) if a3.ndim > 1 else a3, s3)
bounds = json.load(open(f"{V}/seg/slow-bounds.json"))
def run(kind):
    rows, prev, t0 = [], None, 0.0
    for i, s in enumerate(sel):
        path = f"{V}/seg/{kind}/{s['piece']}.wav"; a, sr = sf.read(path); w = asr[path]["words"]; end = w[-1]["end"]; dur = len(a)/sr
        voiced = a[int(w[0]["start"]*sr):int(end*sr)]
        S = np.abs(librosa.stft(voiced, n_fft=1024, hop_length=256))**2
        hf = 10*np.log10(S[int(4000/(sr/1024)):].sum()/S.sum()+1e-12)
        lv = np.array([db(voiced[j*256:j*256+1024]) for j in range(S.shape[1])]); fl = librosa.feature.spectral_flatness(S=np.sqrt(S))[0]
        gaps = [(x["end"], b["start"]) for x, b in zip(w, w[1:]) if b["start"]-x["end"] > 0.08]
        nf = [db(a[int(p*sr):int(q*sr)]) for p, q in gaps]
        f0 = librosa.yin(voiced, fmin=60, fmax=300, sr=sr); e = emb(a, sr)
        tail = a[int(end*sr):]; hop = int(.025*sr)
        # time to the first 25 ms frame below -70 dB after the last word (sound after the last word)
        fr = [db(tail[j:j+hop]) for j in range(0, max(len(tail)-hop, 1), hop)]
        quiet = next((j for j, x in enumerate(fr) if x < -70), len(fr))
        words_heard = words(asr[path]["text"]); wer = word_error_rate(s["text"], asr[path]["text"])
        row = {"piece": s["piece"], "t_in_file": round(t0 if kind == "orig" else bounds[i]["start"], 2), "dur": round(dur, 2), "last_word_end": round(end, 2),
               "tail_s": round(dur-end, 2), "tail_rms_db": round(db(tail), 1), "tail_after_0.15_db": round(db(a[int((end+.15)*sr):]), 1),
               "sound_after_last_word_s": round(quiet*.025, 2), "first_sample": round(float(a[0]), 5), "last_sample": round(float(a[-1]), 5),
               "last10ms_db": round(db(a[-441:]), 1), "first10ms_db": round(db(a[:441]), 1), "wer": round(wer, 3), "n_words_heard": len(words_heard), "n_words_text": len(words(s["text"])),
               "wps": round(len(w)/(end-w[0]["start"]), 2), "hf_db": round(float(hf), 1), "floor_db": round(float(np.median(nf)), 1) if nf else None,
               "flat_voiced": round(float(np.median(fl[lv > lv.max()-12])), 4), "pitch_hz": round(float(np.median(f0)), 1),
               "sim": round(float(e@cent), 3), "sim_ref3": round(float(e@ref3), 3), "sim_prev": round(float(e@prev), 3) if prev is not None else None,
               "heard": asr[path]["text"], "text": s["text"]}
        rows.append(row); prev = e; t0 += dur + 0.4
    return rows
out = {k: run(k) for k in ("orig", "slow")}
json.dump(out, open(f"{V}/analysis-v.json", "w"), indent=1)
for k, rows in out.items():
    print(k)
    for r in rows: print({x: y for x, y in r.items() if x not in ("heard", "text")})
