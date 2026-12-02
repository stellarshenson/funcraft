import json, sys, numpy as np, soundfile as sf, librosa, torch
from pathlib import Path
sys.path[:0]=["src","src/fish"]
from speechbrain.inference.speaker import EncoderClassifier
from speaker_group import SPEAKER_MODEL
from tag_events import parse_paragraph
from wer import word_error_rate
from measure_fish import paragraphs
h=json.load(open("wip/grimaldus-fish/verify/r1-words.json"))
model=EncoderClassifier.from_hparams(source=SPEAKER_MODEL,savedir="wip/speaker-model",run_opts={"device":"cpu"})
cent={p.parent.name:np.load(p) for p in sorted(Path("wip/voices").glob("*/centroid.npy"))}
def sim(w):
    x,_=librosa.load(w,sr=16000); v=model.encode_batch(torch.from_numpy(x)[None]).squeeze().cpu().numpy()
    return {k:round(float(v@c/(np.linalg.norm(v)*np.linalg.norm(c))),3) for k,c in cent.items()}
ref="wip/fish/refs/grimaldus.wav"
a,r=sf.read(ref); print("ref seconds",len(a)/r)
print("ref txt   :",Path(ref).with_suffix(".txt").read_text().strip()); print("ref nemo  :",h[ref]["text"])
print("ref wer",word_error_rate(Path(ref).with_suffix(".txt").read_text(),h[ref]["text"]))
print("ref sim",sim(ref))
F="out/fish/inspiring-speech-grimaldus-fish.wav"
a,r=sf.read(F); print("full seconds",len(a)/r,"peak",np.abs(a).max(),"sr",r)
sp=" ".join(w for t in paragraphs(Path("texts/fish/inspiring-speech-fish.txt")) for w in parse_paragraph(t)[0])
print("wer full",word_error_rate(sp,h[F]["text"]))
j=" ".join(h[f"wip/fish/paragraphs/grimaldus/p-0{n}.wav"]["text"] for n in range(1,8)); print("wer joined",word_error_rate(sp,j))
print("sim full",sim(F)); print("centroids",list(cent))
