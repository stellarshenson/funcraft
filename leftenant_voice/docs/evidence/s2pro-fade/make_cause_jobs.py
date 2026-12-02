"""Write jobs.json for the cause test: paragraphs 2 and 3, whole vs sentence by sentence, seeds, Scottish tag."""
import json
import re
import sys
from pathlib import Path

ROOT = Path("/home/lab/workspace/private/funcraft/leftenant_voice")
sys.path.insert(0, str(ROOT / "src"))
from speak_text import split_sentences  # noqa: E402

paras = [" ".join(b.split()) for b in re.split(r"\n\s*\n", (ROOT / "tmp/workflows/ming-status/status-plain.txt").read_text()) if b.strip()]
jobs = []
for n in (1, 2):  # paragraphs 2 and 3
    p = paras[n]
    jobs += [{"name": f"p{n+1}-whole-s42", "text": p, "seed": 42},
             {"name": f"p{n+1}-whole-s7", "text": p, "seed": 7},
             {"name": f"p{n+1}-scot-s42", "text": f"[Scottish accent] {p}", "seed": 42}]
    jobs += [{"name": f"p{n+1}-sent{i}-s42", "text": s, "seed": 42} for i, s in enumerate(split_sentences(p))]
Path(sys.argv[1]).write_text(json.dumps(jobs, indent=1))
print(len(jobs))
