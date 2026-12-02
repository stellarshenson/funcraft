import sys, json, numpy as np, soundfile as sf, torch, librosa
sys.path.insert(0,"src")
from pathlib import Path
from speechbrain.inference.speaker import EncoderClassifier
m=EncoderClassifier.from_hparams(source="speechbrain/spkrec-ecapa-voxceleb",savedir="wip/speaker-model",run_opts={"device":"cpu"})
def emb(p):
    y,_=librosa.load(p,sr=16000)
    e=m.encode_batch(torch.tensor(y)[None]).squeeze().numpy(); return e/np.linalg.norm(e)
cent={p.parent.name:np.load(p) for p in sorted(Path("wip/voices").glob("*/centroid.npy"))}
cent={k:v/np.linalg.norm(v) for k,v in cent.items()}
out={"segments":{},"renders":{}}
for i in range(5):
    p=f"wip/voices/sheen/segments/sheen-000{i}.wav"; e=emb(p)
    out["segments"][p]={k:round(float(e@v),3) for k,v in cent.items()}
fw="out/fish/inspiring-speech-sheen-fish.wav"
for p in [fw]+[f"wip/fish/paragraphs/sheen/p-0{i}.wav" for i in range(1,8)]:
    e=emb(p); out["renders"][p]={k:round(float(e@v),3) for k,v in cent.items()}
Path(sys.argv[1]).write_text(json.dumps(out,indent=1)); print(json.dumps(out,indent=1))
