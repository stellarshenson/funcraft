"""Join the per-sentence pieces of one variant with 0.4 s pauses, as src/speak.py joins paragraphs.

Usage (from P, in .venv-tools): join_pieces.py <pieces dir> <variant> <out.wav>
Reads <pieces dir>/<variant>-p<paragraph>s<sentence>.wav in text order. Scales down only if the peak exceeds 0.98 (as the
trial did). Writes <out>.spans.json: per sentence its paragraph, name and sample range in the output.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

PAUSE_SECONDS, PEAK_LIMIT = 0.4, 0.98


def main() -> None:
    """Concatenate the pieces and write the WAV and the spans."""
    pieces_dir, variant, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
    files = sorted(pieces_dir.glob(f"{variant}-p*s*.wav"),
                   key=lambda f: tuple(int(n) for n in re.search(r"-p(\d+)s(\d+)", f.name).groups()))
    chunks, spans, position = [], [], 0
    for f in files:
        audio, rate = sf.read(f, dtype="float32")
        pause = np.zeros(int(PAUSE_SECONDS * rate), dtype=np.float32)
        spans.append({"paragraph": int(re.search(r"-p(\d+)s", f.name).group(1)), "name": f.stem, "start": position, "end": position + len(audio)})
        chunks += [audio, pause]
        position += len(audio) + len(pause)
    joined = np.concatenate(chunks[:-1])
    joined *= min(1.0, PEAK_LIMIT / np.abs(joined).max())
    sf.write(out, joined, rate)
    out.with_suffix(".spans.json").write_text(json.dumps({"rate": rate, "spans": spans}, indent=1))
    print(out.name, f"{len(joined) / rate:.1f}s", len(files), "sentences")


if __name__ == "__main__":
    main()
