"""Reproduce tree_bytes on a Hugging Face cache layout where snapshots symlink to blobs.

Run: PYTHONPATH=service .venv-fish/bin/python wip/models-api/verify/tree_bytes_check.py
"""
import os
import tempfile
from pathlib import Path

import models

base = Path(tempfile.mkdtemp())
root = base / "hub" / ("models--" + models.MODELS["s2pro"].replace("/", "--"))
blob = root / "blobs" / "weights"
blob.parent.mkdir(parents=True)
blob.write_bytes(b"x" * 1000)
snapshot = root / "snapshots" / "rev"
snapshot.mkdir(parents=True)
os.symlink("../../blobs/weights", snapshot / "weights")
models.HF_HOME = str(base)

reported = models.tree_bytes(root)
on_disk = sum(p.stat().st_size for p in root.rglob("*") if p.is_file() and not p.is_symlink())
print(f"tree_bytes reported: {reported}")
print(f"bytes held once on disk: {on_disk}")
assert reported == on_disk, "tree_bytes counts the blob and its snapshot symlink, so it reports twice the data"
