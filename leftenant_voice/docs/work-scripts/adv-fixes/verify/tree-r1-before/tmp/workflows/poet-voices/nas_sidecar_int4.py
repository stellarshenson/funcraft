"""Write the sidecar note and the INDEX.md row of the NAS copy of fishaudio/drama-3-int4 (same form as src/fish/nas_sidecar.py)."""
import json
from pathlib import Path

MODELS = Path("/mnt/nas-shared/models")
FOLDER = "fishaudio--drama-3-int4"
REVISION = "a6f588691a13b6607cb09f9800556487ab7aa0fe"
LICENCE = (
    "Fish Audio Community License v1.0; private non-commercial use permitted, commercial use below USD 500,000 annual revenue; "
    "no speech imitating an identifiable person without consent. https://huggingface.co/fishaudio/drama-3-int4/blob/main/LICENSE"
)
rows = [l.split("\t") for l in Path("tmp/workflows/poet-voices/nas-files.tsv").read_text().splitlines()]
assert all(r[2] == "match" for r in rows)
total = sum(int(r[1]) for r in rows)
listing = "\n".join(f"  - {r[0]} · {int(r[1]):,} B" for r in sorted(rows, key=lambda r: r[0]))
(MODELS / f"{FOLDER}.md").write_text(f"""# fishaudio/drama-3-int4

- source: https://huggingface.co/fishaudio/drama-3-int4
- revision: {REVISION}
- quantization: GPTQ W4A16 int4, group 128, symmetric (round-to-nearest, no calibration), by akhaliq; no official FP4 or NVFP4 Drama 3 exists
- copied: 2026-11-07 from the local Hugging Face cache
- licence: {LICENCE}
- size: {len(rows)} files · {total:,} bytes ({total / 1e9:.2f} GB)
- verification: each file copied back with cp into sha256sum; {len(rows)} of {len(rows)} match the cache file
- used for: the 4-bit comparison render of the leftenant_voice poet-voices run; the stock fish-speech loader rejects it, so `leftenant_voice/tmp/workflows/poet-voices/speak_fish_4bit.py` loads it with the routed experts packed in int4
- contents:
{listing}
""")
index = MODELS / "INDEX.md"
row = f"| {FOLDER} | {len(rows)} | {total / 1e9:.2f} GB | {LICENCE} | 2026-11-07 |"
lines = [l for l in index.read_text().splitlines() if not l.startswith(f"| {FOLDER} |")]
at = next(i for i, l in enumerate(lines) if l.startswith("| fishaudio--drama-3 |")) + 1
lines.insert(at, row)
index.write_text("\n".join(lines) + "\n")
