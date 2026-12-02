"""Independent probe of the blob accounting: own caches, own shared store, HTTP routes through the real app."""
import os
import sys
import tempfile
from pathlib import Path

PROJECT = Path("/home/lab/workspace/private/funcraft/leftenant_voice")
sys.path.insert(0, str(PROJECT / "service"))
sys.path.insert(0, str(PROJECT / "tests" / "unit"))

os.environ["S2PRO_PASSWORD"] = "verify-password"
os.environ.pop("S2PRO_PASSWORD_FILE", None)

import app  # noqa: E402
import models  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from stubs import StubEngine, fake_render  # noqa: E402

PASSWORD = "verify-password"


def write(blob: Path, size: int) -> Path:
    """Create `blob` holding `size` bytes and return it."""
    blob.parent.mkdir(parents=True, exist_ok=True)
    blob.write_bytes(b"x" * size)
    return blob


def link(hf_home: Path, model: str, blob: Path, relative: bool = False) -> Path:
    """Link `blob` from the model's `snapshots/rev/<name>`, absolutely or as the hub does relatively."""
    models.HF_HOME = str(hf_home)
    target = models.cache_dir(model) / "snapshots" / "rev" / blob.name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.symlink_to(os.path.relpath(blob, target.parent) if relative else blob)
    return target


def client_for(hf_home: Path) -> TestClient:
    """The real app on `hf_home`, a stub engine and a login session."""
    models.HF_HOME = str(hf_home)
    app.ENGINES = {"alpha": StubEngine("alpha")}
    app.DEFAULT_ENGINE = "alpha"
    app.write_render = fake_render
    app.loaded_engine = None
    app.sessions = {}
    app.tokens = []
    app.token_salt = None
    app.password = PASSWORD.encode()
    app.TOKENS_FILE = hf_home / "tokens.json"
    client = TestClient(app.app)
    client.__enter__()
    assert client.post("/login", json={"password": PASSWORD}).status_code == 200
    return client


root = Path(tempfile.mkdtemp(prefix="models-verify-"))
print(f"temp root: {root}")

# 1. In-directory blob reached by a snapshot link: counted once, freed by delete.
hf1 = root / "hf1"
blob1 = write(hf1 / "hub" / "models--fishaudio--s2-pro" / "blobs" / "abc123", 1000)
link(hf1, "s2pro", blob1, relative=True)
assert models.tree_bytes(models.cache_dir("s2pro")) == 1000, "tree_bytes must count the linked blob once"
c1 = client_for(hf1)
listed = {entry["name"]: entry for entry in c1.get("/models").json()["models"]}
assert listed["s2pro"]["bytes"] == 1000, listed
assert listed["s2pro"]["cached"] is True and listed["nemotron"]["cached"] is False, listed
freed = c1.delete("/models/s2pro").json()["freed_bytes"]
print(f"case 1: GET s2pro=1000 DELETE freed={freed}")
assert freed == 1000, freed
assert not (hf1 / "hub" / "models--fishaudio--s2-pro").exists() and not blob1.exists(), "cache and blob go"
c1.__exit__(None, None, None)

# 2. Shared store outside both model directories: 2000 B shared by both, 500 B used by one.
hf2 = root / "hf2"
shared = write(hf2 / "hub" / "blobs" / "shared", 2000)
solo = write(hf2 / "hub" / "blobs" / "solo", 500)
link(hf2, "s2pro", shared)
link(hf2, "s2pro", solo)
link(hf2, "nemotron", shared)
assert models.tree_bytes(models.cache_dir("s2pro")) == 2500
assert models.tree_bytes(models.cache_dir("nemotron")) == 2000
c2 = client_for(hf2)
assert [e["bytes"] for e in c2.get("/models").json()["models"]] == [2500, 2000]
freed = c2.delete("/models/s2pro").json()["freed_bytes"]
print(f"case 2a: GET [2500, 2000] DELETE s2pro freed={freed} shared={shared.exists()} solo={solo.exists()}")
assert freed == 500 and shared.exists() and not solo.exists(), (freed, shared.exists(), solo.exists())
assert c2.get("/models").json()["models"][1]["bytes"] == 2000, "shared blob still counts for nemotron"
freed = c2.delete("/models/nemotron").json()["freed_bytes"]
print(f"case 2b: DELETE nemotron freed={freed} shared={shared.exists()}")
assert freed == 2000 and not shared.exists(), (freed, shared.exists())
assert c2.delete("/models/nemotron").json()["freed_bytes"] == 0
c2.__exit__(None, None, None)

# 3. The original defect's scale: a sparse blob of the real Nemotron size, linked only by nemotron.
hf4 = root / "hf4"
big = hf4 / "hub" / "blobs" / "nemotron-weights"
big.parent.mkdir(parents=True)
big.touch()
os.truncate(big, 67_496_013_734)
link(hf4, "nemotron", big)
c4 = client_for(hf4)
assert c4.get("/models").json()["models"][1]["bytes"] == 67_496_013_734
freed = c4.delete("/models/nemotron").json()["freed_bytes"]
print(f"case 3: sparse 67,496,013,734 GET and DELETE freed={freed} blob={big.exists()}")
assert freed == 67_496_013_734 and not big.exists(), (freed, big.exists())
c4.__exit__(None, None, None)

# 4. No cache at all: nothing to free, nothing to remove.
hf3 = root / "hf3"
c3 = client_for(hf3)
assert [e["bytes"] for e in c3.get("/models").json()["models"]] == [0, 0]
assert c3.delete("/models/nemotron").json()["freed_bytes"] == 0
assert c3.delete("/models/s2pro").json()["freed_bytes"] == 0
print("case 4: empty cache GET [0, 0] DELETE 0 0")
c3.__exit__(None, None, None)

print("probe ok")
