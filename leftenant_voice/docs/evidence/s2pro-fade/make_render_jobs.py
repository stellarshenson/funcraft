"""Write jobs.json for the sentence-by-sentence renders: the plain one and the accent variants.

Usage (from P): make_render_jobs.py <jobs.json> [round2]
Job names are <variant>-p<paragraph>s<sentence>; a variant is "plain" or an accent tag from ACCENT_TAGS.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path("/home/lab/workspace/private/funcraft/leftenant_voice")
sys.path.insert(0, str(ROOT / "src"))
from speak_text import split_sentences  # noqa: E402

SEED = 42
ACCENT_TAGS = {
    "a1": "Scottish accent",
    "a2": "with strong Scottish accent",
    "a3": "thick Scottish accent",
    "a4": "speaking with a thick Glaswegian Scottish brogue",
    "a5": "strong Scottish accent, rolling r sounds",
}
# Round 2: variant -> (tag text as written before the sentence, sampling settings)
ROUND2 = {
    "b1": ("[Scottish accent][with strong accent][Scottish English]", {}),
    "b2": ("[Scottish accent]", {"temperature": 1.0, "top_p": 0.9}),
    "b3": ("[speaking with a thick Glaswegian Scottish brogue]", {"temperature": 1.0, "top_p": 0.9}),
    "b4": ("[with strong accent][Scottish accent]", {}),
    "b5": ("[Scottish accent][strong Scottish accent][thick Scottish brogue]", {"temperature": 0.9, "top_p": 0.85}),
}


def main() -> None:
    """Every sentence of the status text as one job per variant."""
    text = (ROOT / "tmp/workflows/ming-status/status-plain.txt").read_text()
    paragraphs = [" ".join(b.split()) for b in re.split(r"\n\s*\n", text) if b.strip()]
    jobs = []
    for variant, tag in {"plain": None, **ACCENT_TAGS}.items():
        for n, paragraph in enumerate(paragraphs, 1):
            for i, sentence in enumerate(split_sentences(paragraph)):
                jobs.append({"name": f"{variant}-p{n}s{i}", "text": f"[{tag}] {sentence}" if tag else sentence, "seed": SEED})
    if len(sys.argv) > 2 and sys.argv[2] == "round2":
        jobs = [{"name": f"{variant}-p{n}s{i}", "text": f"{tag} {sentence}", "seed": SEED, **settings}
                for variant, (tag, settings) in ROUND2.items()
                for n, paragraph in enumerate(paragraphs, 1) for i, sentence in enumerate(split_sentences(paragraph))]
    Path(sys.argv[1]).write_text(json.dumps(jobs, indent=1))
    print(len(jobs), "jobs")


if __name__ == "__main__":
    main()
