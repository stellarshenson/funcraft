"""Write each sentence piece of slowref_tts as wip/ming-tails/pieces/pPP-sSS.wav and list the sentence texts. Run in .venv-ming from P."""
import json, sys
sys.path.insert(0, "src")
from pathlib import Path
import torch, torchaudio
from speak_text import parse_paragraphs, split_sentences
d = torch.load("wip/ming-status/slowref_tts.pieces.pt")
out = Path("wip/ming-tails/pieces"); out.mkdir(parents=True, exist_ok=True)
texts = [split_sentences(p.text) for p in parse_paragraphs(Path("tmp/workflows/ming-status/status-plain.txt").read_text(), {})]
meta = []
for i, par in enumerate(d["paragraphs"], 1):
    assert len(par) == len(texts[i-1])
    for j, w in enumerate(par, 1):
        f = out / f"p{i:02d}-s{j:02d}.wav"
        torchaudio.save(str(f), w, d["rate"])
        meta.append({"wav": str(f), "p": i, "s": j, "last": j == len(par), "text": texts[i-1][j-1], "n": w.shape[-1]})
json.dump({"rate": d["rate"], "pieces": meta}, open("wip/ming-tails/pieces.json", "w"), indent=1)
print(len(meta), d["rate"])
