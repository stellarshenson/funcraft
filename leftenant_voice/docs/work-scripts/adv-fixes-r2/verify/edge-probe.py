"""Probe the speak error arm with an engine whose unload() raises.

Run with the app under test first on PYTHONPATH, e.g.
  PYTHONPATH=wip/adv-fixes-r2/verify/recon/patch-app/service:service:src/fish:src .venv-fish/bin/python edge-probe.py

Prints one PASS/FAIL line per expected behaviour and exits 1 on any failure.
Expected on the patched (live) app: the first request leaves loaded_engine None and the
next request loads a fresh engine. On the pristine app both expectations fail.
"""
import sys
from pathlib import Path

import numpy as np
from fastapi.testclient import TestClient

import app
from engine import EngineError


class RaisingUnloadEngine:
    """Records loads and unloads; speak raises the set failure and unload raises while armed."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.loads = 0
        self.unloads = 0
        self.fail: Exception | None = None
        self.unload_fails = True

    def load(self, report=None) -> None:
        self.loads += 1

    def unload(self) -> None:
        self.unloads += 1
        if self.unload_fails:
            raise RuntimeError("unload failed")

    def speak(self, text: str, voice: str):
        if self.fail is not None:
            raise self.fail
        return np.zeros(16000, dtype=np.float32), 16000

    def voices(self):
        return ["grimaldus"]


def fake_render(path: Path, audio, rate) -> Path:
    """Stand-in for audio_out.write_render: a placeholder file instead of an MP3."""
    path.write_bytes(b"ID3")
    return path


alpha = RaisingUnloadEngine("alpha")
beta = RaisingUnloadEngine("beta")
app.ENGINES = {"alpha": alpha, "beta": beta}
app.DEFAULT_ENGINE = "alpha"
app.write_render = fake_render
app.loaded_engine = None
app.state = "loading"
app.load_error = None

print(f"app module: {app.__file__}")

client = TestClient(app.app, raise_server_exceptions=False)
body = {"voice": "grimaldus", "text": "hello"}

alpha.fail = EngineError("the model could not speak")
first = client.post("/speak", json=body)
first_loaded = app.loaded_engine
first_loads, first_unloads = alpha.loads, alpha.unloads

alpha.fail = None
second = client.post("/speak", json=body)
second_loaded = app.loaded_engine

print(f"first status={first.status_code} loaded_engine={first_loaded!r} loads={first_loads} unloads={first_unloads}")
print(f"second status={second.status_code} loaded_engine={second_loaded!r} loads={alpha.loads} unloads={alpha.unloads}")

checks = [
    ("first request is 500", first.status_code == 500),
    ("unload was called once", first_unloads == 1),
    ("loaded_engine is None after the raising unload", first_loaded is None),
    ("next request succeeds", second.status_code == 200),
    ("next request loaded a fresh engine", alpha.loads == first_loads + 1),
    ("loaded_engine is alpha after the reload", second_loaded == "alpha"),
]
failed = 0
for label, ok in checks:
    print(f"{'PASS' if ok else 'FAIL'}: {label}")
    failed += not ok
print(f"{failed} failed check(s)")
sys.exit(1 if failed else 0)
