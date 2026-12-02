"""Speak a text in the grimaldus voice with stock F5-TTS (plain) or DEFINE (scottish).

Usage: render.py --mode plain|scottish --text-file <txt> --out <wav> [--smoke]   (run in .venv-define, GPU set by the caller)
Sentences are spoken one by one and joined with 0.4 s pauses (as src/speak.py does); the WAV is scaled to peak 0.98.
Writes <out>.stats.json: load seconds, synthesis seconds, audio seconds, real-time factor, peak GPU memory.
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from huggingface_hub import hf_hub_download

CODE = Path(__file__).parent / "code"
sys.path.insert(0, str(CODE))
from accentbridge.audio import SR, load_audio  # noqa: E402
from accentbridge.config import Config  # noqa: E402
from accentbridge.model.build import build_feat_fn, load_accentbridge, load_vocoder  # noqa: E402
from accentbridge.synth import embed_exemplars, synthesize  # noqa: E402

P = Path("/home/lab/workspace/private/funcraft/leftenant_voice")
REF = P / "wip/fish/refs/grimaldus"
EXEMPLAR = P / "wip/fish/refs/doctor.wav"
CONFIG = Path(__file__).parent / "config.yaml"
W_ACCENT, PAUSE_S, PEAK_LIMIT = 9.0, 0.4, 0.98  # the README's guidance weight; src/speak.py's pause and peak limit
SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["plain", "scottish"], required=True)
    ap.add_argument("--text-file", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--smoke", action="store_true", help="speak the first sentence only")
    a = ap.parse_args()
    paragraphs = [p.split() for p in a.text_file.read_text().split("\n\n") if p.strip()]
    paragraphs = [SENTENCE_END.split(" ".join(p)) for p in paragraphs]
    if a.smoke:
        paragraphs = paragraphs[:1]
        paragraphs[0] = paragraphs[0][:1]

    t0 = time.time()
    C = Config(str(CONFIG))
    ckpt = hf_hub_download("amaai-lab/define", "accentbridge.pt", repo_type="space")
    cfm, enc, mel_fn, _, _ = load_accentbridge(ckpt, C.f5_ckpt(), "cuda", no_adapter=a.mode == "plain")
    voc = load_vocoder("cuda", None, C.hf_cache)
    accent, w = None, 0.0
    if a.mode == "scottish":
        feat_fn = build_feat_fn(C.ssl_model(), "cuda", cache_dir=C.hf_cache)
        accent, w = embed_exemplars([str(EXEMPLAR)], feat_fn, enc, "cuda", seed=0), W_ACCENT
    load_s = time.time() - t0

    ref_text = REF.with_suffix(".txt").read_text().strip()
    ref_wav = load_audio(str(REF.with_suffix(".wav")), SR)
    pause = np.zeros(int(PAUSE_S * SR), dtype=np.float32)
    pieces, t0 = [], time.time()
    for paragraph in paragraphs:
        for sentence in paragraph:
            pieces += [synthesize(cfm, mel_fn, voc, ref_wav, ref_text, sentence, accent, w, "cuda", seed=0), pause]
            print(f"{len(pieces) // 2} sentences, {pieces[-2].shape[0] / SR:.1f}s: {sentence[:40]}", flush=True)
        pieces[-1] = pause  # paragraph boundary uses the same pause
    synth_s = time.time() - t0
    wave = np.concatenate(pieces[:-1])
    wave *= min(1.0, PEAK_LIMIT / np.abs(wave).max())
    a.out.parent.mkdir(parents=True, exist_ok=True)
    sf.write(a.out, wave, SR)
    audio_s = len(wave) / SR
    stats = {"load_s": round(load_s, 1), "synth_s": round(synth_s, 1), "audio_s": round(audio_s, 1),
             "rtf": round(synth_s / audio_s, 3), "peak_gpu_gib": round(torch.cuda.max_memory_allocated() / 2**30, 2)}
    a.out.with_suffix(".stats.json").write_text(json.dumps(stats))
    print(stats, "wrote", a.out, flush=True)


if __name__ == "__main__":
    main()
