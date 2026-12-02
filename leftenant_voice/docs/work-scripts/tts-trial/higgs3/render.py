"""Render a text paragraph by paragraph through a running sgl-omni Higgs TTS 3 server and join with pauses.

Usage: render.py <port> <ref.wav> <ref.txt> <text file> <out.wav> <timing.json>
Each blank-line separated paragraph is one request with the voice reference and its transcript, default
sampling of the model card (temperature 0.8, top_k 50, max_new_tokens 1024). Paragraphs are joined with 0.4 s of
silence and the WAV is scaled down if its peak exceeds 0.98, as src/speak.py does.
"""
import io
import json
import sys
import time
from pathlib import Path

import numpy as np
import requests
import soundfile as sf

PAUSE_SECONDS = 0.4
PEAK_LIMIT = 0.98

port, ref_wav, ref_txt, text_file, out, timing = sys.argv[1:7]
url = f"http://localhost:{port}/v1/audio/speech"
ref_text = Path(ref_txt).read_text().strip()
paragraphs = [" ".join(p.split()) for p in Path(text_file).read_text().split("\n\n") if p.strip()]
pieces, rate, start = [], None, time.time()
for number, paragraph in enumerate(paragraphs, 1):
    reply = requests.post(url, json={
        "model": "bosonai/higgs-tts-3-4b", "voice": "default", "input": paragraph,
        "references": [{"audio_path": ref_wav, "text": ref_text}],
        "temperature": 0.8, "top_k": 50, "max_new_tokens": 1024,
    }, timeout=1800)
    reply.raise_for_status()
    audio, rate = sf.read(io.BytesIO(reply.content), dtype="float32")
    sf.write(Path(timing).with_name(f"{Path(out).stem}-p{number:02d}.wav"), audio, rate)
    print(f"paragraph {number} {len(audio) / rate:.1f}s", flush=True)
    pieces += [audio, np.zeros(int(PAUSE_SECONDS * rate), dtype="float32")]
synth_seconds = time.time() - start
joined = np.concatenate(pieces[:-1])
joined *= min(1.0, PEAK_LIMIT / np.abs(joined).max())
sf.write(out, joined, rate)
Path(timing).write_text(json.dumps({"synth_seconds": round(synth_seconds, 1), "audio_seconds": round(len(joined) / rate, 1),
                                    "rtf": round(synth_seconds / (len(joined) / rate), 3), "sample_rate": rate}))
print("wrote", out, timing, flush=True)
