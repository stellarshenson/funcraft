"""Audit the two trackers: one item line, its hint line, test-tags, and evidence only when closed."""
import re
import sys
from pathlib import Path

DOCS = Path("/home/lab/workspace/private/funcraft/leftenant_voice/docs")
ITEM = re.compile(r"^- \[([ x-])\] `((?:ACC|DEF)-[A-Z]+-\d+-[A-Z0-9-]+)`")


def audit(path: Path, hint: str) -> list[str]:
    problems = []
    current = None
    seen = {"hint": 0, "tags": 0, "evidence": 0}
    counts = {"open": 0, "closed": 0, "rejected": 0}

    def check_item():
        if current is None:
            return
        ident, state = current
        if seen["hint"] != 1:
            problems.append(f"{ident}: {seen['hint']} {hint} line(s), expected 1")
        if seen["tags"] != 1:
            problems.append(f"{ident}: {seen['tags']} test-tags line(s), expected 1")
        wanted = 1 if state == "x" else 0
        if seen["evidence"] != wanted:
            problems.append(f"{ident}: {seen['evidence']} evidence line(s) in state {state}, expected {wanted}")

    for line in path.read_text().splitlines():
        match = ITEM.match(line)
        if match:
            check_item()
            state, ident = match.group(1), match.group(2)
            counts[{" ": "open", "x": "closed", "-": "rejected"}[state]] += 1
            current = (ident, state)
            seen = {"hint": 0, "tags": 0, "evidence": 0}
        elif current is not None and line.startswith("  - "):
            if line.startswith(f"  - {hint}:"):
                seen["hint"] += 1
            elif line.startswith("  - test-tags:"):
                seen["tags"] += 1
            elif line.startswith("  - evidence:"):
                seen["evidence"] += 1
    check_item()
    total = sum(counts.values())
    print(f"{path.name}: {total} items, {counts['open']} open, {counts['closed']} closed, "
          f"{counts['rejected']} rejected; {len(problems)} problem(s)")
    return problems


problems = audit(DOCS / "acc-crit-leftenant-voice.md", "test")
problems += audit(DOCS / "defects-leftenant-voice.md", "repro")
for problem in problems:
    print("PROBLEM:", problem)
sys.exit(1 if problems else 0)
