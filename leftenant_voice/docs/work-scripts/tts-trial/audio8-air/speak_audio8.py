"""Speak the status text in the grimaldus voice with Audio8-TTS-Realistic-Air (documented zero-shot cloning, default settings).

Usage (GPU chosen by the caller, see audio8.mk; run from the leftenant_voice folder):
    speak_audio8.py --smoke   # the first sentence only -> wip/tts-trial/audio8-air/smoke.wav
    speak_audio8.py --status  # every paragraph in one request, joined with 0.4 s pauses -> out/trial/status-grimaldus-audio8-air.wav
A JSON file next to the WAV records load and synthesis seconds, real-time factor and peak GPU memory.
"""
import argparse
import json
import re
import time
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from transformers import AutoModel, AutoProcessor

ROOT = Path(__file__).resolve().parents[3]
MODEL = "Edge0/Audio8-TTS-Realistic-Air"
REVISION = "23c305cc013fde378edb459f538317043c993a74"
REF = ROOT / "wip/fish/refs/grimaldus"
TEXT = ROOT / "tmp/workflows/ming-status/status-plain.txt"
WORK = ROOT / "wip/tts-trial/audio8-air"
PAUSE_SECONDS = 0.4
PEAK_LIMIT = 0.98
SEED = 42


def main() -> None:
    """Load the model, speak the text and write the WAV and its timing file."""
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--smoke", action="store_true")
    mode.add_argument("--status", action="store_true")
    args = parser.parse_args()

    blocks = [" ".join(b.split()) for b in re.split(r"\n\s*\n", TEXT.read_text()) if b.strip()]
    if args.smoke:
        paragraphs, out = [re.split(r"(?<=[.!?])\s", blocks[0])[0]], WORK / "smoke.wav"
    else:
        paragraphs, out = blocks, ROOT / "out/trial/status-grimaldus-audio8-air.wav"
    out.parent.mkdir(parents=True, exist_ok=True)
    ref_text = REF.with_suffix(".txt").read_text().strip()

    start = time.time()
    processor = AutoProcessor.from_pretrained(MODEL, revision=REVISION, trust_remote_code=True)
    model = AutoModel.from_pretrained(MODEL, revision=REVISION, trust_remote_code=True, dtype=torch.bfloat16).eval().to("cuda:0")
    load_seconds = time.time() - start
    rate = model.config.codec_sample_rate

    def speak(text: str) -> np.ndarray:
        """One request: the model-card cloning call and sampling settings."""
        inputs = processor(text=[text], reference_audio=[str(REF.with_suffix(".wav"))], reference_text=[ref_text], return_tensors="pt")
        inputs = {k: v.to("cuda:0") for k, v in inputs.items()}
        with torch.inference_mode():
            output = model.generate(**inputs, max_new_tokens=1024, temperature=0.8, top_p=0.95, top_k=50,
                                    do_sample=True, return_dict_in_generate=True)
            waveforms, lengths = model.decode_audio(output.codes)
        return waveforms[0, : int(lengths[0])].float().cpu().numpy()

    torch.manual_seed(SEED)
    torch.cuda.manual_seed(SEED)
    torch.cuda.reset_peak_memory_stats()
    pieces, synth_seconds = [], 0.0
    pause = np.zeros(int(PAUSE_SECONDS * rate), dtype=np.float32)
    for number, text in enumerate(paragraphs, 1):
        start = time.time()
        audio = speak(text)
        synth_seconds += time.time() - start
        sf.write(WORK / f"p-{number:02d}.wav", audio, rate)
        pieces += [audio, pause]
        print(f"paragraph {number}: {len(audio) / rate:.1f}s", flush=True)

    joined = np.concatenate(pieces[:-1])
    joined *= min(1.0, PEAK_LIMIT / np.abs(joined).max())
    sf.write(out, joined, rate)
    stats = {"audio_seconds": len(joined) / rate, "synth_seconds": synth_seconds, "load_seconds": load_seconds,
             "peak_gpu_gib": torch.cuda.max_memory_allocated() / 2**30, "sample_rate": rate}
    stats["rtf"] = stats["synth_seconds"] / stats["audio_seconds"]
    out.with_suffix(".json").write_text(json.dumps(stats, indent=1))
    print(stats, flush=True)


if __name__ == "__main__":
    main()
