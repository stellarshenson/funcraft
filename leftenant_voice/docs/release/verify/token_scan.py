"""Search every text file under the project for the vault token, read from stdin; print only paths and counts.

Run from P: jupyterlab-passkey vault get gitlab/api | .venv-tools/bin/python -I wip/release/verify/token_scan.py
The token never enters argv or the output; a short token aborts the scan, and matches are reported as paths only.
"""
import os
import sys
from pathlib import Path

P = Path("/home/lab/workspace/private/funcraft/leftenant_voice")
SKIP_DIRS = {".git", ".venv-fish", ".venv-tools", ".venv-ming", ".venv-auk", ".venv-define", ".venv-higgs3",
             ".venv-audio8", "graphify-out", "models", "voices", "__pycache__", ".pytest_cache"}
SKIP_SUFFIXES = {".mp3", ".wav", ".npy", ".pt", ".safetensors", ".bin", ".jsonl", ".log.gz", ".sqlite", ".db",
                 ".png", ".jpg", ".jpeg", ".gif", ".avif", ".mp4", ".zip", ".gz", ".whl", ".tar"}
LIMIT_BYTES = 20 * 1024 * 1024


def main() -> None:
    """Scan the text files and report matches without printing the token."""
    token = sys.stdin.buffer.read().strip()
    if len(token) < 8:
        raise SystemExit("the token on stdin is shorter than 8 bytes; refusing to scan")
    hits, scanned = [], 0
    for folder, dirs, files in os.walk(P):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            path = Path(folder) / name
            if path.suffix.lower() in SKIP_SUFFIXES:
                continue
            try:
                if path.stat().st_size > LIMIT_BYTES:
                    continue
                data = path.read_bytes()
            except OSError:
                continue
            scanned += 1
            if token in data:
                hits.append(str(path.relative_to(P)))
    for extra in (Path(os.path.expanduser("~/.docker/config.json")), Path(os.path.expanduser("~/.bash_history"))):
        if extra.is_file():
            scanned += 1
            if token in extra.read_bytes():
                hits.append(str(extra))
    print(f"token bytes={len(token)} files scanned={scanned} matches={len(hits)}")
    for hit in hits:
        print(hit)


if __name__ == "__main__":
    main()
