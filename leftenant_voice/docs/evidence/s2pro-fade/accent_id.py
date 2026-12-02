"""Accent scores of WAV files with the SpeechBrain model Jzuluaga/accent-id-commonaccent_ecapa.

Usage (from P, in .venv-tools): accent_id.py <out.json> <wav> [<wav> ...]
Writes per WAV the top label, the score of "scotland" and the full score table. Runs on the CPU.
"""
import json
import sys
from pathlib import Path

import soundfile as sf
import torch
import torchaudio
from speechbrain.inference.classifiers import EncoderClassifier

SOURCE = "Jzuluaga/accent-id-commonaccent_ecapa"
RATE = 16000


def load() -> object:
    """Load the classifier into wip/s2pro-fade/accent/model."""
    return EncoderClassifier.from_hparams(source=SOURCE, savedir="wip/s2pro-fade/accent/model", run_opts={"device": "cpu"})


def classify(model: object, signal: torch.Tensor) -> dict[str, float]:
    """Raw classifier score (a cosine-like logit, not a probability) of every accent class for a mono 16 kHz signal."""
    scores, _, _, _ = model.classify_batch(signal.unsqueeze(0))
    return {model.hparams.label_encoder.ind2lab[i]: float(v) for i, v in enumerate(scores.squeeze(0))}


def classify_file(model: object, wav: str, start: float = 0.0, end: float | None = None) -> dict[str, float]:
    """Accent scores of a WAV, optionally only the seconds start..end."""
    audio, rate = sf.read(wav, dtype="float32")
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    audio = audio[int(start * rate): None if end is None else int(end * rate)]
    return classify(model, torchaudio.functional.resample(torch.from_numpy(audio), rate, RATE))


if __name__ == "__main__":
    model = load()
    result = {}
    for wav in sys.argv[2:]:
        probs = classify_file(model, wav)
        top = max(probs, key=probs.get)
        rest = max(v for k, v in probs.items() if k != "scotland")
        result[wav] = {"top": top, "scotland": round(probs["scotland"], 3), "scotland_margin": round(probs["scotland"] - rest, 3),
                       "scores": {k: round(v, 3) for k, v in probs.items()}}
        print(Path(wav).name, top, result[wav]["scotland"], result[wav]["scotland_margin"], flush=True)
    Path(sys.argv[1]).write_text(json.dumps(result, indent=1))
