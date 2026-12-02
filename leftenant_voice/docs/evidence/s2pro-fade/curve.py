"""Level curve per 0.5 s of a WAV; paragraphs split at silences of >= 0.35 s that are the 0.4 s joins.
Usage: curve.py <wav>"""
import sys
import numpy as np
import soundfile as sf
a, r = sf.read(sys.argv[1])
w = int(0.5 * r)
db = [20*np.log10(np.sqrt(np.mean(a[i:i+w]**2))+1e-9) for i in range(0, len(a)-w, w)]
print(len(a)/r, " ".join(f"{d:.0f}" for d in db))
