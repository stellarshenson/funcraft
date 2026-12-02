"""Independent probe for DEF-ASR-5-SYMLINK-BYTES: a hub-shaped cache must count its data once.

Builds its own caches, never reuses the applied probe, and checks tree_bytes, GET /models bytes and
DELETE freed_bytes through the real endpoints.
"""
import os
import pathlib
import sys
import tempfile

P = pathlib.Path("/home/lab/workspace/private/funcraft/leftenant_voice")
TMP = P / "wip/models-fix/verify/scratch"
TMP.mkdir(parents=True, exist_ok=True)

os.environ["S2PRO_PASSWORD"] = "test-password"
os.environ["VOICES_DIR"] = str(TMP / "voices")
os.environ["SEED_VOICES_DIR"] = str(P / "service/voices")
os.environ["HF_HOME"] = str(TMP / "huggingface")
sys.path[:0] = [str(P / "service"), str(P / "tests/unit"), str(P / "src/fish"), str(P / "src")]

import app
import models
from fastapi.testclient import TestClient
from stubs import StubEngine, fake_render

app.ENGINES = {"alpha": StubEngine("alpha")}
app.DEFAULT_ENGINE = "alpha"
app.write_render = fake_render
app.loaded_engine = None
app.state = "loading"


def make_symlinked_cache(name: str, size: int) -> pathlib.Path:
    """A cache shaped like the hub's: one blob under blobs/, linked from snapshots/<rev>/."""
    cache = models.cache_dir(name)
    blob = cache / "blobs" / "0123456789abcdef"
    blob.parent.mkdir(parents=True)
    blob.write_bytes(b"x" * size)
    link = cache / "snapshots" / "rev" / "model.bin"
    link.parent.mkdir(parents=True)
    link.symlink_to(blob)
    return cache


def make_flat_cache(name: str, sizes: tuple[int, ...]) -> pathlib.Path:
    """A cache where every file is real, as the hub leaves it when symlinks are unsupported."""
    cache = models.cache_dir(name)
    (cache / "snapshots" / "rev").mkdir(parents=True)
    for index, size in enumerate(sizes):
        (cache / "snapshots" / "rev" / f"file{index}").write_bytes(b"x" * size)
    return cache


def old_tree_bytes(path: pathlib.Path) -> int:
    """The superseded computation: follow links and sum each path's size, counting a blob twice."""
    total = 0
    for root, _, files in os.walk(path):
        for name in files:
            total += os.path.getsize(os.path.join(root, name))
    return total


with tempfile.TemporaryDirectory(dir=TMP) as scratch:
    """The hub also writes relative links, nests snapshot folders and links a whole folder."""
    cache = pathlib.Path(scratch)
    (cache / "blobs").mkdir()
    (cache / "blobs" / "hash").write_bytes(b"x" * 1000)
    (cache / "snapshots" / "rev" / "sub").mkdir(parents=True)
    (cache / "snapshots" / "rev" / "sub" / "model.bin").symlink_to(
        os.path.relpath(cache / "blobs" / "hash", cache / "snapshots" / "rev" / "sub"))
    (cache / "snapshots" / "rev" / "folder").symlink_to(cache / "blobs", target_is_directory=True)
    (cache / "snapshots" / "rev" / "gone").symlink_to(cache / "blobs" / "missing")
    print(f"relative link, nested folder, folder link, broken link: tree_bytes={models.tree_bytes(cache)}")
    assert models.tree_bytes(cache) == 1000
    assert models.tree_bytes(cache / "missing") == 0

with TestClient(app.app) as client:
    assert client.post("/login", json={"password": "test-password"}).status_code == 200

    symlinked = make_symlinked_cache("s2pro", 1000)
    flat = make_flat_cache("nemotron", (600, 400))

    print(f"symlinked cache: tree_bytes={models.tree_bytes(symlinked)} (old rule would give "
          f"{old_tree_bytes(symlinked)})")
    print(f"flat cache: tree_bytes={models.tree_bytes(flat)} (old rule gives {old_tree_bytes(flat)})")

    listed = {entry["name"]: entry for entry in client.get("/models").json()["models"]}
    print(f"GET /models: s2pro bytes={listed['s2pro']['bytes']}, "
          f"nemotron bytes={listed['nemotron']['bytes']}")
    print(f"DELETE /models/s2pro: {client.delete('/models/s2pro').json()}")
    print(f"DELETE /models/nemotron: {client.delete('/models/nemotron').json()}")
    print(f"caches gone: {not symlinked.exists()}, {not flat.exists()}")
