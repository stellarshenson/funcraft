"""Render every sentence of the status speech again with Ming's plain TTS task (as M/render.py) under seeded takes.

Usage (from P, in .venv-ming): render_takes.py <name> <ref number> <seed> <fresh_prompt 0|1> [<piece> ...]
Writes wip/ming-tails/takes/<name>/pPP-sSS.pt (waveform tensor, float, unscaled). One call = one seeded take of each
listed piece (all pieces without a list). fresh_prompt=1 clears Ming's prompt cache before each sentence, so the
reference clip is encoded again with new VAE noise. Skips pieces that already have a file (idempotent).
"""
import sys
sys.path.insert(0, "/home/lab/workspace/private/funcraft/leftenant_voice/src")
from ming_loader import ROOT, load_model  # noqa: E402
import json, time  # noqa: E402
import torch  # noqa: E402

name, ref, seed, fresh = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4] == "1"
only = set(sys.argv[5:])
VOICE = ROOT / "resources/voices/grimaldus"
pieces = json.loads((ROOT / "wip/ming-tails/pieces.json").read_text())["pieces"]
out = ROOT / "wip/ming-tails/takes" / name; out.mkdir(parents=True, exist_ok=True)
model = load_model()
ref_text = (VOICE / f"ref-{ref}.txt").read_text().strip()
for m in pieces:
    key = f"p{m['p']:02d}-s{m['s']:02d}"
    if (only and key not in only) or (out / f"{key}.pt").exists():
        continue
    if fresh:
        model._prompt_cache.clear()
    torch.manual_seed(seed); torch.cuda.manual_seed_all(seed)
    t = time.time()
    w = model.synthesize(task="TTS", language_id="English", text=m["text"], prompt_wav_path=str(VOICE / f"ref-{ref}.wav"),
                         use_spk_emb=True, prompt_text=ref_text).float().cpu()
    torch.save(w, out / f"{key}.pt")
    print(name, key, round(w.shape[-1] / model.sample_rate, 2), "s audio in", round(time.time() - t, 1), "s", flush=True)
print("done", name, flush=True)
