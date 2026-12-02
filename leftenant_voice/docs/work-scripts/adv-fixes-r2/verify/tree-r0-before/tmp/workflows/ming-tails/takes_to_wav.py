"""Write each take .pt of wip/ming-tails/takes/<name>/ as a float32 WAV (no clipping) and a pieces.json for analyze.py.
Usage (from P, in .venv-tools): takes_to_wav.py <name> [<name> ...]"""
import json, sys
from pathlib import Path
import soundfile as sf, torch
base = json.load(open("wip/ming-tails/pieces.json")); rate = base["rate"]
for name in sys.argv[1:]:
    d = Path("wip/ming-tails/takes") / name; pieces = []
    for m in base["pieces"]:
        key = f"p{m['p']:02d}-s{m['s']:02d}"; f = d / f"{key}.pt"
        if not f.exists(): continue
        wav = d / f"{key}.wav"
        if not wav.exists(): sf.write(wav, torch.load(f)[0].numpy(), rate, subtype="FLOAT")
        pieces.append({**m, "wav": str(wav)})
    json.dump({"rate": rate, "pieces": pieces}, open(d / "pieces.json", "w"), indent=1); print(name, len(pieces))
