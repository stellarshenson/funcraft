"""Join saved sentence pieces into one WAV with chosen pauses.

Usage: join.py <option> <sentence_pause_s> <paragraph_pause_s> <out.wav>   (run in .venv-ming from anywhere)
Scales the WAV down when its peak exceeds 0.98, as src/speak.py does.
"""
import sys

import torch
import torchaudio

OUT = "/home/lab/workspace/private/funcraft/leftenant_voice/wip/ming-status"


def join(option: str, sentence_pause: float, paragraph_pause: float, out: str) -> None:
    """Write the joined WAV."""
    data = torch.load(f"{OUT}/{option}.pieces.pt")
    rate = data["rate"]
    gap = lambda seconds: torch.zeros(1, int(seconds * rate))  # noqa: E731
    parts = []
    for paragraph in data["paragraphs"]:
        for sentence in paragraph:
            parts += [sentence, gap(sentence_pause)]
        parts[-1] = gap(paragraph_pause)
    wave = torch.cat(parts[:-1], dim=-1)
    wave *= min(1.0, 0.98 / wave.abs().max().item())
    torchaudio.save(out, wave, sample_rate=rate)


if __name__ == "__main__":
    join(sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4])
