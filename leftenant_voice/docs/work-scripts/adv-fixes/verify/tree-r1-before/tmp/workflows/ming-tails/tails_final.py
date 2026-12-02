"""Tail measures of every paragraph end in a joined WAV. Run from P in .venv-tools: tails_final.py <asr.json> <wav> [<wav> ...]
Per paragraph end: time from the last word's end to the first run of 50 ms digital silence (sound after the last word),
level of that span, level 0.15-0.45 s after the last word end, the last non-zero sample and the level of the 10 ms before it."""
import json, sys
sys.path.insert(0, "src"); sys.path.insert(0, "src/fish")
from pathlib import Path
import numpy as np, soundfile as sf
from measure_fish import map_words
from wer import words
paras = [words(p) for p in Path("tmp/workflows/ming-status/status-plain.txt").read_text().split("\n\n") if p.strip()]
allw = [w for p in paras for w in p]; ends = np.cumsum([len(p) for p in paras]) - 1
asr = json.load(open(sys.argv[1]))
db = lambda x: round(float(20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)), 1) if len(x) else -180.0
for wav in sys.argv[2:]:
    a, sr = sf.read(wav); heard = asr[wav]["words"]; m = map_words(allw, heard); print(Path(wav).name)
    for k, e in enumerate(ends, 1):
        j = next(m[i] for i in range(e, -1, -1) if i in m); t = heard[j]["end"]; s = int(t * sr)
        z = np.abs(a[s:]) < 1e-9; run = int(0.05 * sr)
        idx = next((i for i in range(0, len(z) - run, 441) if z[i:i + run].all()), None)
        nz = s + np.nonzero(np.abs(a[s:s + 3 * sr]) > 0)[0]
        idx = len(a) - s if idx is None else idx; until = idx / sr
        print(f"  para {k}: last word ends {t:.2f}s, silence starts +{until:.2f}s, sound in between {db(a[s:s + idx])} dB, "
              f"at +0.15..0.45s {db(a[s + int(.15 * sr):s + int(.45 * sr)])} dB, last non-zero sample {abs(a[s + idx - 1]):.5f}, 10 ms before the silence {db(a[s + idx - 441:s + idx])} dB")
