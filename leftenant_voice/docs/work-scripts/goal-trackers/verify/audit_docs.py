"""Read-only audit: every tracker item carries its hint, test-tags and, when closed, evidence.

Parses the two markdown trackers directly (no pm-tools import) and reports missing or malformed lines.
"""
import re
import sys
from pathlib import Path

P = Path("/home/lab/workspace/private/funcraft/leftenant_voice")
DOCS = [P / "docs/acc-crit-leftenant-voice.md", P / "docs/defects-leftenant-voice.md"]

ITEM = re.compile(r"^- \[( |x|-)\] `(ACC|DEF)-[A-Z]{2,6}-\d+(-[A-Z0-9-]+)?` ")


def audit(path: Path) -> list[str]:
    lines = path.read_text().splitlines()
    problems = []
    kind = "ACC" if path.name.startswith("acc-crit") else "DEF"
    count = {"closed": 0, "open": 0, "rejected": 0}
    for index, line in enumerate(lines):
        match = ITEM.match(line)
        if not match:
            continue
        status = {" ": "open", "x": "closed", "-": "rejected"}[match.group(1)]
        count[status] += 1
        ident = re.match(r"^- \[.\]\s+`([^`]+)`", line).group(1)
        block = [line]
        for follow in lines[index + 1:]:
            if not follow.startswith("  "):
                break
            block.append(follow.strip())
        has = lambda prefix: any(b.startswith(prefix) for b in block)
        if not has("- test-tags:"):
            problems.append(f"{ident}: missing test-tags")
        hint = "- test:" if kind == "ACC" else "- repro:"
        if not has(hint):
            problems.append(f"{ident}: missing {hint}")
        other = "- repro:" if kind == "ACC" else "- test:"
        if has(other):
            problems.append(f"{ident}: wrong hint {other}")
        if status == "closed" and not has("- evidence:"):
            problems.append(f"{ident}: closed without evidence")
        if status != "closed" and has("- evidence:"):
            problems.append(f"{ident}: evidence on a non-closed item")
        if kind == "DEF":
            if not has("- root-cause:"):
                problems.append(f"{ident}: missing root-cause")
            body = line.split(" - ", 1)[1] if " - " in line else ""
            if not re.search(r"\b(CRITICAL|MAJOR|MEDIUM|MINOR)\b", body):
                problems.append(f"{ident}: missing severity")
        else:
            body = line.split(" - ", 1)[1] if " - " in line else ""
            if not re.search(r"\b(CRITICAL|HIGH|MEDIUM|LOW)\b", body):
                problems.append(f"{ident}: missing importance")
    print(f"{path.name}: closed={count['closed']} open={count['open']} rejected={count['rejected']}")
    return problems


def main() -> int:
    problems = []
    for path in DOCS:
        problems += audit(path)
    for problem in problems:
        print("PROBLEM:", problem)
    print(f"total problems: {len(problems)}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
