import sys, json, glob
sys.path[:0]=["src","src/fish"]
import numpy as np
from pathlib import Path
from measure_fish import speaker_similarity
from speaker_group import SPEAKER_MODEL
from speechbrain.inference.speaker import EncoderClassifier
m=EncoderClassifier.from_hparams(source=SPEAKER_MODEL,savedir="wip/speaker-model",run_opts={"device":"cpu"})
c={p.parent.name:np.load(p) for p in sorted(Path("wip/voices").glob("*/centroid.npy"))}
out={}
for f in sorted(glob.glob("wip/voices/doctor/segments/*.wav"))+["wip/fish/refs/doctor.wav"]:
    s=speaker_similarity(m,c,f); out[f]=s; print(f,s["doctor"],max((v,k) for k,v in s.items() if k!="doctor"))
Path("wip/doctor-voice/verify/r1/segsim.json").write_text(json.dumps(out,indent=1))
