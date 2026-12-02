"""The service for the browser run: stub engine named s2pro, the test password, a stubbed Hugging Face whoami
(tokens starting hf_valid belong to "konrad", every other token is refused as the hub refuses it), and a
throwaway voices folder, token store and HF_HOME holding small fake caches, so Delete on a model touches nothing
real. No GPU, no model, no network.

Usage: serve_local.py PORT [CERTFILE KEYFILE]
"""
import os
import sys
import tempfile
from pathlib import Path

P = Path("/home/lab/workspace/private/funcraft/leftenant_voice")
root = Path(tempfile.mkdtemp(prefix="voice-platform-"))
os.environ.update(S2PRO_PASSWORD="test-password", TOKENS_FILE=str(root / "tokens.json"),
                  VOICES_DIR=str(root / "voices"), SEED_VOICES_DIR=str(P / "service/voices"),
                  HF_HOME=str(root / "hf"), ASR_PYTHON=str(root / "no-python"), ENGINE="s2pro")
os.environ.pop("HF_TOKEN", None)
os.environ["PATH"] = f"{P / 'wip/s2pro-service/verify/bin'}:{os.environ['PATH']}"
for name, size in (("fishaudio--s2-pro", 3_500_000), ("nvidia--NVIDIA-Nemotron-3.5-Transcribe-30B-A4B", 1_200_000)):
    snapshot = root / "hf/hub" / f"models--{name}" / "snapshots/main"
    snapshot.mkdir(parents=True)
    (snapshot / "model.safetensors").write_bytes(b"\0" * size)
sys.path[:0] = [str(P / "service"), str(P / "tests/unit"), str(P / "src/fish"), str(P / "src")]

import app  # noqa: E402
import httpx  # noqa: E402
import uvicorn  # noqa: E402
from huggingface_hub.errors import HfHubHTTPError  # noqa: E402
from stubs import StubEngine  # noqa: E402

engine = StubEngine("s2pro")
engine.delay = 2.0
app.ENGINES = {"s2pro": engine}
app.DEFAULT_ENGINE = "s2pro"


def whoami(token: str) -> dict:
    if token.startswith("hf_valid"):
        return {"name": "konrad", "type": "user"}
    response = httpx.Response(401, request=httpx.Request("GET", "https://huggingface.co/api/whoami-v2"))
    hub = HfHubHTTPError("401", response=response, server_message="Invalid credentials in Authorization header")
    raise HfHubHTTPError("Invalid user token.", response=response) from hub


app.whoami = whoami
tls = {"ssl_certfile": sys.argv[2], "ssl_keyfile": sys.argv[3]} if len(sys.argv) > 3 else {}
uvicorn.run(app.app, host="127.0.0.1", port=int(sys.argv[1]), log_level="warning", **tls)
