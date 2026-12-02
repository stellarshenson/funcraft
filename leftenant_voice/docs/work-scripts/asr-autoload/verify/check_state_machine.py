"""Independent check of the ASR startup load and the /transcribe state machine; fakes only.

Run from the project root:
  PYTHONPATH=service:src/fish:src:tests/unit .venv-fish/bin/python \
      wip/asr-autoload/verify/check_state_machine.py
"""
import io
import os
import sys
import threading
import time
import wave
from pathlib import Path

ROOT = Path("/home/lab/workspace/private/funcraft/leftenant_voice")
SCRATCH = ROOT / "wip/asr-autoload/verify/scratch"
SCRATCH.mkdir(parents=True, exist_ok=True)
PASSWORD = "verify-password"
os.environ["S2PRO_PASSWORD"] = PASSWORD
os.environ["TOKENS_FILE"] = str(SCRATCH / "tokens.json")
os.environ.pop("S2PRO_PASSWORD_FILE", None)
sys.path[:0] = [str(ROOT / "service"), str(ROOT / "src/fish"), str(ROOT / "src"),
                str(ROOT / "tests/unit")]

import numpy as np  # noqa: E402

import app  # noqa: E402
import asr  # noqa: E402
import models  # noqa: E402
from engine import EngineError  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from stubs import StubEngine  # noqa: E402

app.password = PASSWORD.encode()
app.sessions = {}
app.tokens = []
app.token_salt = None
app.TOKENS_FILE = SCRATCH / "tokens.json"
app.VOICES_DIR = SCRATCH / "voices"
app.VOICES_DIR.mkdir()
app.SEED_VOICES_DIR = None
app.ENGINES = {"alpha": StubEngine("alpha")}
app.DEFAULT_ENGINE = "alpha"
app.hf_token = None

asr.decode_audio = lambda data: (np.zeros(16000, dtype=np.float32), 16000)

failures: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    """Record a named check; print the line either way."""
    print(("PASS " if condition else "FAIL ") + name + (f" [{detail}]" if detail else ""))
    if not condition:
        failures.append(name + (f": {detail}" if detail else ""))


class FakeTranscriber:
    """Stand-in that blocks inside load() on a gate, so the state during a load can be observed."""

    def __init__(self, available: bool = True, gate: threading.Event | None = None,
                 error: Exception | None = None) -> None:
        self._available = available
        self.gate = gate
        self.error = error
        self.load_calls = 0
        self.loads = 0
        self.windows: list = []
        self.load_started = threading.Event()

    def available(self) -> bool:
        return self._available

    def is_loaded(self) -> bool:
        return self.loads > 0

    def load(self) -> None:
        self.load_calls += 1
        self.load_started.set()
        if self.gate is not None:
            assert self.gate.wait(10), "the load gate never opened"
        if self.error is not None:
            raise self.error
        self.loads += 1

    def transcribe_window(self, samples, prompt: str) -> str:
        self.windows.append((samples, prompt))
        return "hello world"


def wav_bytes() -> bytes:
    """A one-second PCM_16 WAV."""
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(16000)
        file.writeframes(np.zeros(16000, dtype="<i2").tobytes())
    return buffer.getvalue()


def login(client: TestClient) -> None:
    response = client.post("/login", json={"password": PASSWORD})
    assert response.status_code == 200, response.text


def transcribe(client: TestClient):
    """POST /transcribe with the one-second WAV and return (response, seconds taken)."""
    started = time.monotonic()
    response = client.post("/transcribe", files={"file": ("recording.wav", wav_bytes(), "audio/wav")})
    return response, time.monotonic() - started


def wait_for_asr(client: TestClient, wanted: str, timeout: float = 10.0) -> dict:
    deadline = time.monotonic() + timeout
    body: dict = {}
    while time.monotonic() < deadline:
        body = client.get("/health").json()
        if body["asr"]["state"] == wanted:
            return body
        time.sleep(0.02)
    raise AssertionError(f"state never reached {wanted!r}; last {body}")


# --- A: startup with the cache absent -> downloading, request answers at once without the lock ---
absent = SCRATCH / "absent"
models.cache_dir = lambda name: absent / name
gate = threading.Event()
fake = FakeTranscriber(gate=gate)
app.transcriber = fake
app.asr_state = "down"
app.asr_error = None

with TestClient(app.app) as client:
    login(client)
    assert fake.load_started.wait(10), "the startup load thread never ran"
    during = client.get("/health").json()["asr"]
    check("A1 /health during the startup download reads downloading",
          during == {"available": True, "loaded": False, "state": "downloading", "error": None},
          str(during))
    response, seconds = transcribe(client)
    check("A2 /transcribe during the download is 503 with Retry-After: 30",
          response.status_code == 503 and response.headers.get("Retry-After") == "30"
          and response.json()["detail"] == "the transcription model is downloading",
          f"{response.status_code} {response.headers.get('Retry-After')} {response.text}")
    check("A3 the request did not wait for the load", seconds < 1.0, f"{seconds:.3f} s")
    check("A4 the request started no second load", fake.load_calls == 1, str(fake.load_calls))
    check("A5 the request transcribed nothing", fake.windows == [], str(fake.windows))

    gate.set()
    ready = wait_for_asr(client, "ready")
    check("A6 the startup load ends at ready with the model loaded",
          ready["asr"]["loaded"] is True and fake.loads == 1, str(ready["asr"]))
    response, _ = transcribe(client)
    check("A7 /transcribe at ready returns the text",
          response.status_code == 200 and response.json()["text"] == "hello world", response.text)
    check("A8 a request at ready starts no load", fake.load_calls == 1, str(fake.load_calls))

    # --- B: a deleted model (state down, cache absent) starts the load and answers 503 ---
    fake_down = FakeTranscriber()
    app.transcriber = fake_down
    app.asr_state = "down"
    app.asr_error = None
    response, _ = transcribe(client)
    check("B1 /transcribe at down starts the load and answers 503 with Retry-After: 30",
          response.status_code == 503 and response.headers.get("Retry-After") == "30"
          and response.json()["detail"] == "the transcription model is downloading",
          f"{response.status_code} {response.text}")
    check("B2 the down request started exactly one load", fake_down.load_calls == 1,
          str(fake_down.load_calls))
    wait_for_asr(client, "ready")
    check("B3 the background load finishes at ready", fake_down.loads == 1, str(fake_down.loads))
    response, _ = transcribe(client)
    check("B4 the next request transcribes without another load",
          response.status_code == 200 and fake_down.load_calls == 1, response.text)

    # --- C: an unavailable interpreter keeps the state down and starts nothing ---
    unavailable = FakeTranscriber(available=False)
    app.transcriber = unavailable
    app.asr_state = "down"
    app.asr_error = None

with TestClient(app.app) as client:
    login(client)
    body = client.get("/health").json()["asr"]
    check("C1 no interpreter: /health is available false, state down, nothing loaded",
          body == {"available": False, "loaded": False, "state": "down", "error": None}, str(body))
    check("C2 no interpreter: the lifespan started no load", unavailable.load_calls == 0,
          str(unavailable.load_calls))

# --- D: startup with the cache present reads loading, and the request answers at once ---
present = SCRATCH / "present"
(present / "nemotron").mkdir(parents=True)
models.cache_dir = lambda name: present / name
gate = threading.Event()
loading_fake = FakeTranscriber(gate=gate)
app.transcriber = loading_fake
app.asr_state = "down"
app.asr_error = None

with TestClient(app.app) as client:
    login(client)
    assert loading_fake.load_started.wait(10), "the startup load thread never ran"
    during = client.get("/health").json()["asr"]
    check("D1 /health during the startup load reads loading",
          during == {"available": True, "loaded": False, "state": "loading", "error": None},
          str(during))
    response, seconds = transcribe(client)
    check("D2 /transcribe during the load is 503 with Retry-After: 30",
          response.status_code == 503 and response.headers.get("Retry-After") == "30"
          and response.json()["detail"] == "the transcription model is loading",
          f"{response.status_code} {response.text}")
    check("D3 the request did not wait for the load", seconds < 1.0, f"{seconds:.3f} s")
    check("D4 the request started no second load", loading_fake.load_calls == 1,
          str(loading_fake.load_calls))
    gate.set()
    wait_for_asr(client, "ready")

# --- E: a failed startup load reports error, and the next request retries and fails 500 ---
models.cache_dir = lambda name: absent / name
failing = FakeTranscriber(error=EngineError("the weights could not be downloaded"))
app.transcriber = failing
app.asr_state = "down"
app.asr_error = None

with TestClient(app.app) as client:
    login(client)
    body = wait_for_asr(client, "error")
    check("E1 a failed startup load reads error with its message",
          "could not be downloaded" in (body["asr"]["error"] or ""), str(body["asr"]))
    response, _ = transcribe(client)
    check("E2 a request at error retries the load and answers 500 with the message",
          response.status_code == 500 and "could not be downloaded" in response.text,
          f"{response.status_code} {response.text}")
    check("E3 the retry ran the load again", failing.load_calls == 2, str(failing.load_calls))
    check("E4 the state is error again", app.asr_state == "error", app.asr_state)

# --- F: the page's initialisation view and the ready gate ---
page = (ROOT / "service/static/index.html").read_text()
check("F1 the status view carries the ASR state", 'id="asr-state"' in page
      and "setText(ui.statusAsr, \"transcription: \" + asrState)" in page)
check("F2 the page reads the ASR state from /health", 'asrState = asr.state || "unknown"' in page)
check("F3 the Transcribe button is disabled until ready",
      'ui.transcribeButton.disabled = transcribing || asrState !== "ready"' in page)
check("F4 the Transcribe panel shows the state text", 'id="transcribe-state"' in page
      and 'setText(ui.transcribeState, "transcription: " + asrState)' in page)
check("F5 the error joins the status error", "const errors = [data.error, asr.error].filter(Boolean)" in page)
check("F6 the busy note points at the startup download",
      "The model downloads when the container starts" in page
      and "67.5 GB" not in page.split("transcribe-busy", 1)[1].split(">", 1)[1].split("</p>", 1)[0])

print()
if failures:
    print(f"{len(failures)} FAILED")
    raise SystemExit(1)
print("all checks passed")
