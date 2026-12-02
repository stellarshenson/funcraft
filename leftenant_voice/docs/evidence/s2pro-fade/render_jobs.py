"""Render S2 Pro jobs (one request per job) with the grimaldus reference; skip jobs whose WAV exists.

Usage (run by gpu2-queue.sh from P, in .venv-fish): render_jobs.py <jobs.json> <out dir>
jobs.json: list of {"name", "text", "seed", optional "temperature", "top_p", "top_k"}. Writes <out dir>/<name>.wav
(codec sample rate, no gain) and prints seconds of audio per job. The model loads once.
"""
import json
import sys
import time
from pathlib import Path

import soundfile as sf
import torch
from huggingface_hub import snapshot_download

from fish_speech.models.text2semantic.inference import (
    decode_to_audio, encode_audio, generate_long, init_model, load_codec_model, resolve_codec_path,
)

ROOT = Path("/home/lab/workspace/private/funcraft/leftenant_voice")
MODEL, REVISION = "fishaudio/s2-pro", "1de9996b6be38b745688de084d87a5633f714e4e"


def main() -> None:
    """Load the model once and render every job whose WAV is missing."""
    jobs = json.loads(Path(sys.argv[1]).read_text())
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    todo = [j for j in jobs if not (out / f"{j['name']}.wav").exists()]
    if not todo:
        return
    refs = ROOT / "wip/fish/refs"
    ref_text = (refs / "grimaldus.txt").read_text().strip()
    checkpoint = Path(snapshot_download(MODEL, revision=REVISION, local_files_only=True))
    model, decode_one_token = init_model(checkpoint, "cuda:0", torch.bfloat16)
    codec = load_codec_model(resolve_codec_path(checkpoint), "cuda:0", torch.bfloat16)
    prompt_tokens = encode_audio(refs / "grimaldus.wav", codec, "cuda:0").cpu()
    for job in todo:
        torch.manual_seed(job["seed"])
        torch.cuda.manual_seed(job["seed"])
        settings = {k: job[k] for k in ("temperature", "top_p", "top_k") if k in job}
        start = time.time()
        responses = generate_long(
            model=model, device="cuda:0", decode_one_token=decode_one_token, text=job["text"], num_samples=1,
            compile=False, prompt_text=[ref_text], prompt_tokens=[prompt_tokens], **settings,
        )
        codes = torch.cat([r.codes for r in responses if r.action == "sample"], dim=1)
        audio = decode_to_audio(codes.to("cuda:0"), codec).cpu().float().numpy()
        sf.write(out / f"{job['name']}.wav", audio, codec.sample_rate)
        print(f"JOB {job['name']}: {len(audio) / codec.sample_rate:.1f}s in {time.time() - start:.0f}s", flush=True)


if __name__ == "__main__":
    main()
