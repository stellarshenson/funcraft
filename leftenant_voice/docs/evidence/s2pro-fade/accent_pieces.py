"""Accent score of every sentence piece, summarised per variant.

Usage (from P, in .venv-tools): accent_pieces.py <pieces dir> <out.json> <variant> [<variant> ...]
Per variant: mean Scotland score, mean margin over the best other class, and the number of sentences whose top class is scotland.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import accent_id  # noqa: E402
from accent_score import summary  # noqa: E402

if __name__ == "__main__":
    model = accent_id.load()
    result = {}
    for variant in sys.argv[3:]:
        rows = [summary(accent_id.classify_file(model, str(f))) for f in sorted(Path(sys.argv[1]).glob(f"{variant}-p*s*.wav"))]
        result[variant] = {"sentences": len(rows), "mean_scotland": round(float(np.mean([r["scotland"] for r in rows])), 3),
                           "mean_margin": round(float(np.mean([r["margin"] for r in rows])), 3),
                           "scotland_top": sum(r["top"] == "scotland" for r in rows), "top_classes": sorted({r["top"] for r in rows})}
        print(variant, result[variant], flush=True)
    Path(sys.argv[2]).write_text(json.dumps(result, indent=1))
