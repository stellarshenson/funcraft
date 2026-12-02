import sys
sys.path.insert(0,'.')
import numpy as np, soundfile as sf
from pathlib import Path
import speaker_group
from segment_runs import *
v=sys.argv[1]
folder=Path('../wip/voices')/v
pieces,emb=speaker_group.load_pieces(folder)
labels=speaker_group.cluster_pieces(pieces,emb)
t=speaker_group.target_cluster(pieces,labels)
for r in speaker_group.report(pieces,labels,t)[:5]: print(r['cluster'],r['pieces'],r['minutes'],r['target'],r['examples'][:3])
a16,_=sf.read(folder/'full-16k.wav',dtype='float32');a44,_=sf.read(folder/'full-44k.wav',dtype='float32')
g=[i for i,l in enumerate(labels) if l==t]
runs=merge_runs(pieces,g)
for run in runs:
    s=segment_record(pieces,emb,run,a16,a44)
    print(f"{s['start']:.1f}-{s['end']:.1f} nll {s['nll']:.2f} pause {s['pause_db']:.0f} peak {s['peak']:.2f} {s['text'][:60]}")
