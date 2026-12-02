"""Probe the shared-blob accounting on a layout the unit fixtures do not: two blobs outside both model dirs."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, "/home/lab/workspace/private/funcraft/leftenant_voice/service")
import models  # noqa: E402

root = Path(tempfile.mkdtemp(prefix="models-blobs-probe-"))
models.HF_HOME = str(root / "huggingface")
shared = root / "huggingface" / "hub" / "blobs" / "shared"
solo = root / "huggingface" / "hub" / "blobs" / "solo"
for blob, size in ((shared, 2000), (solo, 500)):
    blob.parent.mkdir(parents=True, exist_ok=True)
    blob.write_bytes(b"x" * size)
for name, blobs in (("s2pro", (shared, solo)), ("nemotron", (shared,))):
    for blob in blobs:
        link = models.cache_dir(name) / "snapshots" / "rev" / blob.name
        link.parent.mkdir(parents=True, exist_ok=True)
        link.symlink_to(blob)

print(f"tree_bytes s2pro={models.tree_bytes(models.cache_dir('s2pro'))} "
      f"nemotron={models.tree_bytes(models.cache_dir('nemotron'))}")
assert models.describe("s2pro", False)["bytes"] == 2500
assert models.describe("nemotron", False)["bytes"] == 2000
freed = models.delete("s2pro")
print(f"delete s2pro freed={freed} shared_exists={shared.exists()} solo_exists={solo.exists()}")
assert freed == 500 and shared.exists() and not solo.exists()
freed = models.delete("nemotron")
print(f"delete nemotron freed={freed} shared_exists={shared.exists()}")
assert freed == 2000 and not shared.exists()
assert models.delete("s2pro") == 0
print("probe ok")
