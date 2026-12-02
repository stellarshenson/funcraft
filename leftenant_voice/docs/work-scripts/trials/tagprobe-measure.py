import sys, json
sys.path.insert(0, "src")
import soundfile as sf
from measure_tags import lead_in
labels = ["plain","plain","Breathing","Breathing","Sigh","Sigh","Uhm","Uhm","Surprise-oh","Dissat-hnn","Breathing x2","Cough"]
for v in sys.argv[1:]:
    print(v)
    for n, l in enumerate(labels, 1):
        a, r = sf.read(f"wip/trials/tagprobe-{v}/p-{n:02d}.wav")
        print(f"  {l:14s} {len(a)/r:5.2f}s", lead_in(a, r))
