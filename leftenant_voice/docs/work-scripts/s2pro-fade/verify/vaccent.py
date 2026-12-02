import sys, json
sys.path.insert(0, "tmp/workflows/s2pro-fade")
import accent_id
from speechbrain.inference.classifiers import EncoderClassifier
m = EncoderClassifier.from_hparams(source=accent_id.SOURCE, savedir="wip/s2pro-fade/verify/accent-model", run_opts={"device": "cpu"})
out = {}
for w in sys.argv[2:]:
    p = accent_id.classify_file(m, w)
    rest = max(v for k, v in p.items() if k != "scotland")
    out[w] = {"top": max(p, key=p.get), "scotland": round(p["scotland"], 3), "margin": round(p["scotland"] - rest, 3)}
    print(w, out[w], flush=True)
json.dump(out, open(sys.argv[1], "w"), indent=1)
