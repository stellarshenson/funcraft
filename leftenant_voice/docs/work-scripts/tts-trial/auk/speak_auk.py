"""Speak the status text in the grimaldus voice with AuK or AuK-Flash (zero-shot TTS, default settings).

Usage (GPU chosen by the caller, see auk.mk):
    python wip/tts-trial/auk/speak_auk.py --model auk|auk-flash --out out/trial/x.wav [--smoke]
AuK takes the length of the generated audio as input: it is estimated as the reference length times the byte ratio of
the target text to the reference transcript, which is the estimate of the official CLI (get_gen_duration). A paragraph
is split into runs of sentences so that reference plus target stay under LIMIT_SECONDS (training utterances run to
35 s); runs and paragraphs are joined with a pause of PAUSE_SECONDS. A JSON file next to this script records the timings.
"""

import argparse
import json
import re
import time
from pathlib import Path

import torch
from huggingface_hub import snapshot_download

from auk.infer.infer_auk import AukInfer, get_gen_duration, save_audio

ROOT = Path(__file__).resolve().parents[3]
REF = ROOT / "wip/fish/refs/grimaldus"
TEXT = ROOT / "tmp/workflows/ming-status/status-plain.txt"
SMOKE_TEXT = "The Emperor protects, and we are his hammer upon the field."
MODELS = {  # name: (repository, revision, checkpoint file)
    "auk": ("tencent/AuK", "790742b71a4430120daf2b2099192abae449eb9f", "auk_base.safetensors"),
    "auk-flash": ("tencent/AuK-Flash", "575b92f0895f75180bf2cbd35f2e176c5732b8ed", "auk_flash.safetensors"),
}
QWEN = ("Qwen/Qwen2.5-Omni-3B", "f75b40e3da2003cdd6e1829b1f420ca70797c34e")
TEMPLATE = "Say the following with the same voice: '{text}'"
LIMIT_SECONDS = 30.0
PAUSE_SECONDS = 0.4
PEAK_LIMIT = 0.98
SEED = 42


def runs_of_sentences(paragraph: str, ref_seconds: float, ref_bytes: int) -> list[str]:
    """Split a paragraph into runs of whole sentences whose estimated length fits the budget."""
    budget = LIMIT_SECONDS - ref_seconds
    runs: list[str] = []
    for sentence in re.split(r"(?<=[.!?])\s+", " ".join(paragraph.split())):
        if runs and ref_seconds * len((runs[-1] + " " + sentence).encode()) / ref_bytes <= budget:
            runs[-1] += " " + sentence
        else:
            runs.append(sentence)
    return runs


def main() -> None:
    """Load the model, speak every run, write the joined WAV and its timing file."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True, choices=MODELS)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--smoke", action="store_true", help="speak one sentence only")
    args = parser.parse_args()

    repo, revision, ckpt_name = MODELS[args.model]
    snap = Path(snapshot_download(repo, revision=revision, local_files_only=True))
    qwen = snapshot_download(QWEN[0], revision=QWEN[1], local_files_only=True)
    ref_text = REF.with_suffix(".txt").read_text().strip()
    ref_wav = str(REF.with_suffix(".wav"))
    ref_seconds = get_gen_duration(audio=ref_wav)
    ref_bytes = len(ref_text.encode())

    start = time.time()
    engine = AukInfer(str(snap / "config.yaml"), str(snap / ckpt_name), qwen_path=qwen, device="cuda")
    load_seconds = time.time() - start

    text = SMOKE_TEXT if args.smoke else TEXT.read_text()
    paragraphs = [p for p in re.split(r"\n\s*\n", text) if p.strip()]
    pause = torch.zeros(1, int(PAUSE_SECONDS * engine.target_sample_rate))
    pieces: list[torch.Tensor] = []
    torch.cuda.reset_peak_memory_stats()
    start = time.time()
    for number, paragraph in enumerate(paragraphs, 1):
        for run in runs_of_sentences(paragraph, ref_seconds, ref_bytes):
            seconds = get_gen_duration(ref_wav, ref_text, run)
            messages = [{"role": "user", "content": [
                {"type": "text", "text": TEMPLATE.format(text=run)}, {"type": "audio", "audio": ref_wav}]}]
            audio, rate = engine.generate(messages, gen_seconds=seconds, seed=SEED)
            pieces += [audio, pause]
            print(f"paragraph {number} run of {len(run.split())} words: asked {seconds:.1f}s", flush=True)
    synth_seconds = time.time() - start
    joined = torch.cat(pieces[:-1], dim=-1)
    joined *= min(1.0, PEAK_LIMIT / joined.abs().max().item())
    args.out.parent.mkdir(parents=True, exist_ok=True)
    save_audio(joined, rate, str(args.out))
    audio_seconds = joined.shape[-1] / rate
    stats = {"model": args.model, "load_seconds": round(load_seconds, 1), "synth_seconds": round(synth_seconds, 1),
             "audio_seconds": round(audio_seconds, 1), "rtf": round(synth_seconds / audio_seconds, 3),
             "peak_gpu_gib": round(torch.cuda.max_memory_allocated() / 2**30, 2), "sample_rate": rate}
    Path(__file__).with_name(f"{args.model}-{args.out.stem}-stats.json").write_text(json.dumps(stats, indent=1))
    print(stats, flush=True)


if __name__ == "__main__":
    main()
