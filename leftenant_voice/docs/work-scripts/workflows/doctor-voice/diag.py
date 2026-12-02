"""Print the speaker groups and every candidate run of `doctor` with the numbers build_voice filters on. Run from P in .venv-tools."""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path("src").resolve()))
import speaker_group  # noqa: E402
from segment_runs import merge_runs, segment_record  # noqa: E402

voice = sys.argv[1]
folder = Path("wip/voices") / voice
pieces, emb = speaker_group.load_pieces(folder)
labels = speaker_group.cluster_pieces(pieces, emb)
target = speaker_group.target_cluster(pieces, labels)
print("target", target, speaker_group.report(pieces, labels, target))
a16, _ = sf.read(folder / "full-16k.wav", dtype="float32")
a44, _ = sf.read(folder / "full-44k.wav", dtype="float32")
for c in sorted(set(labels)):
    idx = [i for i, l in enumerate(labels) if l == c]
    runs = merge_runs(pieces, idx)
    print(f"--- cluster {c}: {len(idx)} pieces")
    for run in runs:
        s = segment_record(pieces, emb, run, a16, a44)
        print(f"{s['start']:7.1f}-{s['end']:7.1f} {s['end']-s['start']:5.1f}s nll {s['nll']:.2f} pause {s['pause_db']:6.1f} peak {s['peak']:.2f} | {s['text'][:90]}")
