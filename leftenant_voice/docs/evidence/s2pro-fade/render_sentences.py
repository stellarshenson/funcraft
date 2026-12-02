"""Speak the status text with Fish Audio S2 Pro, one request per sentence, cloning grimaldus.

Usage (run by gpu2-queue.sh from P, in .venv-fish): render_sentences.py <out.wav> [--accent "Scottish accent"]
Same model, reference, sampling defaults and seed as wip/tts-trial/s2pro/speak_s2pro.py; only the request size differs.
Writes <out>.spans.json: for every sentence its paragraph number, text and sample range in the output.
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
from huggingface_hub import snapshot_download

from fish_speech.models.text2semantic.inference import (
    decode_to_audio, encode_audio, generate_long, init_model, load_codec_model, resolve_codec_path,
)

ROOT = Path("/home/lab/workspace/private/funcraft/leftenant_voice")
sys.path.insert(0, str(ROOT / "src"))
from speak_text import split_sentences  # noqa: E402

MODEL, REVISION = "fishaudio/s2-pro", "1de9996b6be38b745688de084d87a5633f714e4e"
PAUSE_SECONDS, PEAK_LIMIT, SEED = 0.4, 0.98, 42
TEXT = ROOT / "tmp/workflows/ming-status/status-plain.txt"


def main() -> None:
    """Render every sentence as one request and join them with pauses."""
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("--accent")
    args = parser.parse_args()
    paragraphs = [" ".join(b.split()) for b in re.split(r"\n\s*\n", TEXT.read_text()) if b.strip()]
    refs = ROOT / "wip/fish/refs"
    ref_text = (refs / "grimaldus.txt").read_text().strip()

    checkpoint = Path(snapshot_download(MODEL, revision=REVISION, local_files_only=True))
    start = time.time()
    model, decode_one_token = init_model(checkpoint, "cuda:0", torch.bfloat16)
    codec = load_codec_model(resolve_codec_path(checkpoint), "cuda:0", torch.bfloat16)
    prompt_tokens = encode_audio(refs / "grimaldus.wav", codec, "cuda:0").cpu()
    load_seconds = time.time() - start

    def speak(text: str) -> torch.Tensor:
        """Generate the codes of one request with the default settings."""
        responses = generate_long(
            model=model, device="cuda:0", decode_one_token=decode_one_token, text=text, num_samples=1,
            compile=False, prompt_text=[ref_text], prompt_tokens=[prompt_tokens],
        )
        return torch.cat([r.codes for r in responses if r.action == "sample"], dim=1)

    torch.manual_seed(SEED)
    torch.cuda.manual_seed(SEED)
    torch.cuda.reset_peak_memory_stats()
    pause = np.zeros(int(PAUSE_SECONDS * codec.sample_rate), dtype=np.float32)
    pieces, spans, position, synth_seconds = [], [], 0, 0.0
    for number, paragraph in enumerate(paragraphs, 1):
        for sentence in split_sentences(paragraph):
            start = time.time()
            codes = speak(f"[{args.accent}] {sentence}" if args.accent else sentence)
            synth_seconds += time.time() - start
            audio = decode_to_audio(codes.to("cuda:0"), codec).cpu().float().numpy()
            spans.append({"paragraph": number, "text": sentence, "start": position, "end": position + len(audio)})
            pieces += [audio, pause]
            position += len(audio) + len(pause)
            print(f"paragraph {number}: {len(audio) / codec.sample_rate:.1f}s  {sentence[:40]}", flush=True)
    joined = np.concatenate(pieces[:-1])
    scale = min(1.0, PEAK_LIMIT / np.abs(joined).max())
    args.out.parent.mkdir(parents=True, exist_ok=True)
    sf.write(args.out, joined * scale, codec.sample_rate)
    args.out.with_suffix(".spans.json").write_text(json.dumps({"rate": codec.sample_rate, "spans": spans}, indent=1))
    stats = {"audio_seconds": len(joined) / codec.sample_rate, "synth_seconds": synth_seconds, "load_seconds": load_seconds,
             "peak_gpu_gib": torch.cuda.max_memory_allocated() / 2**30}
    stats["rtf"] = stats["synth_seconds"] / stats["audio_seconds"]
    args.out.with_suffix(".json").write_text(json.dumps(stats, indent=1))
    print(stats, flush=True)


if __name__ == "__main__":
    main()
