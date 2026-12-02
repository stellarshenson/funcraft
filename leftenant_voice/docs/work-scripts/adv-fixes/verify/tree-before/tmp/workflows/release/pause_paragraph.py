"""Longest pause inside a paragraph of the winner and the capped render, from Nemotron word times.

Run from P with python3 (no torch):
    python3 -I tmp/workflows/release/pause_paragraph.py
A pause is the gap between consecutive transcript words; the gap before a paragraph's first word is between
paragraphs and is not counted. Writes tmp/workflows/release/pause-paragraph.json. The mapping of spoken to heard
words copies measure_fish.map_words, because importing measure_fish loads torch.
"""
import difflib
import json
import re
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT / "src"))
from wer import words  # noqa: E402

WINNER_ASR = PROJECT / "wip/s2pro-service/verify/r1-asr.json"
REPRO_ASR = PROJECT / "tmp/workflows/release/asr-capped.json"
WINNER = "out/trial/status-grimaldus-s2pro-fixed.mp3"
REPRO = "tmp/workflows/release/hiss-repro.mp3"


def mapping_of(spoken: list[str], heard: list[dict]) -> dict[int, int]:
    """Map the index of each spoken word to the index of the matching transcript word."""
    heard_words = [(words(h["text"]) or [""])[0] for h in heard]
    mapping = {}
    for block in difflib.SequenceMatcher(None, spoken, heard_words, autojunk=False).get_matching_blocks():
        mapping.update({block.a + k: block.b + k for k in range(block.size)})
    return mapping


def longest_inside(wav_key: str, heard: dict, paragraphs: list[list[str]]) -> dict:
    """Longest word gap inside a paragraph of one render."""
    transcript = heard["words"]
    gaps = [b["start"] - a["end"] for a, b in zip(transcript, transcript[1:])]
    first_words = [sum(len(p) for p in paragraphs[:i]) for i in range(len(paragraphs))]
    mapping = mapping_of([w for p in paragraphs for w in p], transcript)
    boundaries = {mapping[i] - 1 for i in first_words if i in mapping}
    inside = [(index, gap) for index, gap in enumerate(gaps) if index not in boundaries]
    index, longest = max(inside, key=lambda pair: pair[1])
    return {"wav": wav_key, "longest_gap_in_paragraph_s": round(longest, 2),
            "after": transcript[index]["text"], "before": transcript[index + 1]["text"],
            "start_s": round(transcript[index]["end"], 2), "end_s": round(transcript[index + 1]["start"], 2),
            "paragraph_boundaries": len(boundaries)}


def main() -> None:
    """Measure both renders and write the JSON."""
    text = (PROJECT / "tmp/workflows/ming-status/status-plain.txt").read_text()
    paragraphs = [words(block) for block in re.split(r"\n\s*\n", text) if block.strip()]
    result = {
        "winner": longest_inside(WINNER, json.loads(WINNER_ASR.read_text())[WINNER], paragraphs),
        "repro": longest_inside(REPRO, json.loads(REPRO_ASR.read_text())[REPRO], paragraphs),
    }
    out = PROJECT / "tmp/workflows/release/pause-paragraph.json"
    out.write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1), flush=True)


if __name__ == "__main__":
    main()
