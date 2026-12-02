"""Accent scores of joined renders: whole file and per paragraph, with the Scotland score and its margin over the best other class.

Usage (from P, in .venv-tools): accent_score.py <out.json> <joined.wav> [<joined.wav> ...]
Each joined WAV needs <name>.spans.json from join_pieces.py to find the paragraphs; the trial's own files have no spans, so
they are scored as a whole only.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import accent_id  # noqa: E402


def summary(probs: dict[str, float]) -> dict:
    """Top class, Scotland score and margin of one score table."""
    rest = max(v for k, v in probs.items() if k != "scotland")
    return {"top": max(probs, key=probs.get), "scotland": round(probs["scotland"], 3), "margin": round(probs["scotland"] - rest, 3)}


if __name__ == "__main__":
    model = accent_id.load()
    result = {}
    for wav in sys.argv[2:]:
        entry = {"whole": summary(accent_id.classify_file(model, wav)), "paragraphs": {}}
        spans_file = Path(wav).with_suffix(".spans.json")
        if spans_file.exists():
            data = json.loads(spans_file.read_text())
            for n in sorted({s["paragraph"] for s in data["spans"]}):
                mine = [s for s in data["spans"] if s["paragraph"] == n]
                start, end = mine[0]["start"] / data["rate"], mine[-1]["end"] / data["rate"]
                entry["paragraphs"][n] = summary(accent_id.classify_file(model, wav, start, end))
        result[wav] = entry
        print(Path(wav).name, entry["whole"], {n: (p["scotland"], p["margin"]) for n, p in entry["paragraphs"].items()}, flush=True)
    Path(sys.argv[1]).write_text(json.dumps(result, indent=1))
