"""Probe: a hub-shaped cache of one 1000-byte blob linked from snapshots/ must report 1000 bytes."""
import sys
import tempfile
from pathlib import Path

SERVICE = Path(__file__).resolve().parents[3] / "service"
sys.path.insert(0, str(SERVICE))
import models

with tempfile.TemporaryDirectory() as tmp:
    cache = Path(tmp) / "models--org--model"
    blob = cache / "blobs" / "abcdef"
    blob.parent.mkdir(parents=True)
    blob.write_bytes(b"x" * 1000)
    link = cache / "snapshots" / "rev" / "model.bin"
    link.parent.mkdir(parents=True)
    link.symlink_to(blob)
    measured = models.tree_bytes(cache)
    print(f"blob bytes: 1000, snapshot link to it, tree_bytes: {measured}")
    assert measured == 1000, measured

with tempfile.TemporaryDirectory() as tmp:
    cache = Path(tmp) / "models--org--model"
    (cache / "blobs").mkdir(parents=True)
    (cache / "blobs" / "a").write_bytes(b"x" * 600)
    (cache / "snapshots" / "rev").mkdir(parents=True)
    (cache / "snapshots" / "rev" / "b").write_bytes(b"x" * 400)
    measured = models.tree_bytes(cache)
    print(f"two real files of 600 and 400, tree_bytes: {measured}")
    assert measured == 1000, measured

print("probe ok")
