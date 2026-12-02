"""Probe the /speak error arms of the live app.py with stub engines (no model, no GPU)."""
import time

from fastapi.testclient import TestClient

import app
from engine import EngineError
from stubs import StubEngine, fake_render

alpha, beta = StubEngine("alpha"), StubEngine("beta")
app.ENGINES = {"alpha": alpha, "beta": beta}
app.DEFAULT_ENGINE = "alpha"
app.write_render = fake_render
app.loaded_engine = None
app.state = "loading"
app.load_error = None
app.last_request = time.monotonic()
client = TestClient(app.app, raise_server_exceptions=False)


def post():
    return client.post("/speak", json={"text": "hello", "voice": "grimaldus"})


print("EngineError is ValueError:", issubclass(EngineError, ValueError))

alpha.fail = ValueError("the text has no words to speak")
r = post()
print("ValueError       ->", r.status_code, "| unloads", alpha.unloads, "| loads", alpha.loads,
      "| loaded_engine", app.loaded_engine, "| msg", r.text)

alpha.fail = EngineError("the model could not speak")
r = post()
print("EngineError      ->", r.status_code, "| unloads", alpha.unloads, "| loads", alpha.loads,
      "| loaded_engine", app.loaded_engine, "| msg", r.text)

alpha.fail = None
r = post()
print("fault cleared    ->", r.status_code, "| unloads", alpha.unloads, "| loads", alpha.loads,
      "| loaded_engine", app.loaded_engine)

alpha.fail = RuntimeError("boom")
r = post()
print("RuntimeError     ->", r.status_code, "| unloads", alpha.unloads, "| loads", alpha.loads,
      "| loaded_engine", app.loaded_engine, "| body", r.text[:60])

alpha.fail = None
r = post()
print("fault cleared    ->", r.status_code, "| unloads", alpha.unloads, "| loads", alpha.loads,
      "| loaded_engine", app.loaded_engine)
