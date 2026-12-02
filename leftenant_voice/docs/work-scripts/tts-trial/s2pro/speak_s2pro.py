"""Speak the status text with Fish Audio S2 Pro, cloning grimaldus from wip/fish/refs; optional accent tag per paragraph.

Usage (run by gpu2-queue.sh from P, in .venv-fish): speak_s2pro.py <out.wav> [--accent "Scottish accent"]
"""
import argparse
import json
import re
import time
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from huggingface_hub import snapshot_download

from fish_speech.models.text2semantic.inference import (
    decode_to_audio, encode_audio, generate_long, init_model, load_codec_model, resolve_codec_path,
)

ROOT = Path("/home/lab/workspace/private/funcraft/leftenant_voice")
MODEL, REVISION = "fishaudio/s2-pro", "1de9996b6be38b745688de084d87a5633f714e4e"
PAUSE_SECONDS, PEAK_LIMIT, SEED = 0.4, 0.98, 42
TEXT = ROOT / "tmp/workflows/ming-status/status-plain.txt"


def main() -> None:
    """Render the paragraphs one request each and join them with pauses."""
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("--accent")
    parser.add_argument("--text-file", type=Path, default=TEXT)
    args = parser.parse_args()
    paragraphs = [" ".join(b.split()) for b in re.split(r"\n\s*\n", args.text_file.read_text()) if b.strip()]
    if args.accent:
        paragraphs = [f"[{args.accent}] {p}" for p in paragraphs]
    refs = ROOT / "wip/fish/refs"
    ref_text = (refs / "grimaldus.txt").read_text().strip()

    checkpoint = Path(snapshot_download(MODEL, revision=REVISION, local_files_only=True))
    start = time.time()
    model, decode_one_token = init_model(checkpoint, "cuda:0", torch.bfloat16)
    codec = load_codec_model(resolve_codec_path(checkpoint), "cuda:0", torch.bfloat16)
    prompt_tokens = encode_audio(refs / "grimaldus.wav", codec, "cuda:0").cpu()
    load_seconds = time.time() - start

    def speak(text: str) -> torch.Tensor:
        """Generate the codes of one paragraph with the default settings."""
        responses = generate_long(
            model=model, device="cuda:0", decode_one_token=decode_one_token, text=text, num_samples=1,
            compile=False, prompt_text=[ref_text], prompt_tokens=[prompt_tokens],
        )
        return torch.cat([r.codes for r in responses if r.action == "sample"], dim=1)

    torch.manual_seed(SEED)
    torch.cuda.manual_seed(SEED)
    torch.cuda.reset_peak_memory_stats()
    pieces, synth_seconds = [], 0.0
    pause = np.zeros(int(PAUSE_SECONDS * codec.sample_rate), dtype=np.float32)
    for number, text in enumerate(paragraphs, 1):
        start = time.time()
        codes = speak(text)
        synth_seconds += time.time() - start
        audio = decode_to_audio(codes.to("cuda:0"), codec).cpu().float().numpy()
        pieces += [audio, pause]
        print(f"paragraph {number}: {len(audio) / codec.sample_rate:.1f}s", flush=True)
    joined = np.concatenate(pieces[:-1])
    joined *= min(1.0, PEAK_LIMIT / np.abs(joined).max())
    args.out.parent.mkdir(parents=True, exist_ok=True)
    sf.write(args.out, joined, codec.sample_rate)
    stats = {"audio_seconds": len(joined) / codec.sample_rate, "synth_seconds": synth_seconds, "load_seconds": load_seconds,
             "peak_gpu_gib": torch.cuda.max_memory_allocated() / 2**30}
    stats["rtf"] = stats["synth_seconds"] / stats["audio_seconds"]
    args.out.with_suffix(".json").write_text(json.dumps(stats, indent=1))
    print(stats, flush=True)


if __name__ == "__main__":
    main()
