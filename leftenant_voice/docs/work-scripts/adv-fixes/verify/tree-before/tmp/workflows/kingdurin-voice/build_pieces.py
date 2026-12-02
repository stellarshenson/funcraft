"""Build the kingdurin voice from every speech piece (second run: no 2 s minimum, no 10 s stop). Run from P with .venv-tools.

Per piece the source is the Demucs vocals stem, unless the mixed audio has an NLL at least MIXED_GAIN lower.
Writes wip/voices/kingdurin/{segments/*.wav, metadata.csv, pieces.json, centroid.npy, speaker-model.txt}
and resources/voices/kingdurin/ref-1..3 (the three longest pieces, at least 2.5 s).
Usage: build_pieces.py [<piece index> ...]  - the pieces named are left out (their isolated re-transcript disagrees with the text).
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path("src").resolve()))
from segment_runs import cut_bounds  # noqa: E402
from speaker_group import SPEAKER_MODEL  # noqa: E402

MIXED_GAIN = 0.5
REF_MIN_SECONDS = 2.5
RATE = 44100
STEM, MIXED = Path("wip/voices/kingdurin"), Path("wip/kingdurin/mixed")
REFS = Path("resources/voices/kingdurin")

sources = {}
for name, folder in (("stem", STEM), ("mixed", MIXED)):
    sources[name] = (json.loads((folder / "segments.json").read_text()), np.load(folder / "embeddings.npy"),
                     sf.read(folder / "full-44k.wav", dtype="float32")[0])
stem_pieces, mixed_pieces = sources["stem"][0], sources["mixed"][0]
assert len(stem_pieces) == len(mixed_pieces)

(STEM / "segments").mkdir(exist_ok=True)
REFS.mkdir(parents=True, exist_ok=True)
rows, pieces_out, embeddings = [], [], []
LEFT_OUT = {int(a) for a in sys.argv[1:]}
for i, (s, m) in enumerate(zip(stem_pieces, mixed_pieces)):
    if i in LEFT_OUT:
        continue
    name = "mixed" if m["nll"] <= s["nll"] - MIXED_GAIN else "stem"
    pieces, emb, audio = sources[name]
    start, end = cut_bounds(pieces, [i])
    clip = audio[int(start * RATE): int(end * RATE)]
    file = f"kingdurin-{i:04d}.wav"
    sf.write(STEM / "segments" / file, clip, RATE, subtype="PCM_16")
    seconds = round(len(clip) / RATE, 2)
    rows.append((file, pieces[i]["text"], seconds))
    embeddings.append(emb[i])
    pieces_out.append({"index": i, "file": file, "source": name, "seconds": seconds, "nll": round(pieces[i]["nll"], 3),
                       "nll_other_source": round((m if name == "stem" else s)["nll"], 3), "text": pieces[i]["text"]})
with open(STEM / "metadata.csv", "w", newline="") as handle:
    writer = csv.writer(handle, delimiter="|")
    writer.writerow(["file", "text", "seconds"])
    writer.writerows(rows)

emb = np.array(embeddings)
ok = ~np.isnan(emb).any(1)
centroid = emb[ok].mean(0)
centroid /= np.linalg.norm(centroid)
unit = emb[ok] / np.linalg.norm(emb[ok], axis=1, keepdims=True)  # the stock scripts mean raw embeddings; similarities use unit rows
sims = unit @ centroid
for p, sim in zip([p for p, k in zip(pieces_out, ok) if k], sims):
    p["centroid_similarity"] = round(float(sim), 3)
np.save(STEM / "centroid.npy", centroid)
(STEM / "speaker-model.txt").write_text(SPEAKER_MODEL + "\n")
(STEM / "pieces.json").write_text(json.dumps(pieces_out, indent=1))

longest = sorted((p for p in pieces_out if p["seconds"] >= REF_MIN_SECONDS), key=lambda p: -p["seconds"])[:3]
for n, p in enumerate(longest, 1):
    (REFS / f"ref-{n}.wav").write_bytes((STEM / "segments" / p["file"]).read_bytes())
    (REFS / f"ref-{n}.txt").write_text(p["text"] + "\n")
print(json.dumps(pieces_out, indent=1))
print("embedded", int(ok.sum()), "of", len(ok), "pairwise min similarity", float((unit @ unit.T).min()))
