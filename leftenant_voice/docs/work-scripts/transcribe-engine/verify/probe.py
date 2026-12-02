"""Independent checks of the transcribe-engine application: prompt, languages, windows, endpoint, engine.

No model, no GPU. Run with
PYTHONPATH=service:src/fish:src:tests/unit .venv-fish/bin/python wip/transcribe-engine/verify/probe.py
"""
import ast
import os
import re
import tempfile
import time
from pathlib import Path

import numpy as np

P = Path(__file__).resolve().parents[3]
os.environ["S2PRO_PASSWORD"] = "test-password"
os.environ.pop("S2PRO_PASSWORD_FILE", None)

import app  # noqa: E402
import asr  # noqa: E402
import engine_nemotron  # noqa: E402
import stubs  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

passed = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if not condition:
        raise AssertionError(f"{name}: {detail}")
    passed.append(f"{name}{': ' + detail if detail else ''}")


# 1. Prompt strings against the model card's literal text.
card = (P / "wip/nem-card.md").read_text()
verbatim = ("Audio transcription. Language: as spoken. Wording: verbatim, including fillers and "
            "repetitions. Formatting: punctuation and capitalization. Output: transcript only.")
readable = ("Audio transcription. Language: as spoken. Wording: omit fillers and accidental repetitions; "
            "keep the remaining spoken wording unchanged. Formatting: punctuation and capitalization. "
            "Output: transcript only.")
check("card carries both wording templates", verbatim in card and readable in card)
check("verbatim prompt equals the card", asr.build_prompt("as spoken", "verbatim") == verbatim)
check("readable prompt equals the card", asr.build_prompt("as spoken", "readable") == readable)
named = asr.build_prompt("German", "readable")
check("named language replaces as spoken", named == readable.replace("as spoken", "German"))
with_context = asr.build_prompt("English", "verbatim", "Grimaldus, Helsreach")
check("context terms appended", with_context == verbatim.replace("as spoken", "English")
      + " Context terms: Grimaldus, Helsreach.")
for bad in (("Norwegian", "readable"), ("English", "poetic")):
    try:
        asr.build_prompt(*bad)
    except ValueError:
        continue
    raise AssertionError(f"build_prompt accepted {bad}")

# 2. Languages against the card's matrix, parsed here.
lines = card.splitlines()
start = next(i for i, line in enumerate(lines) if line.startswith("## Language Support Matrix"))
rows = []
for line in lines[start:]:
    if line.startswith("## Inputs"):
        break
    cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
    if len(cells) == 6 and cells[1] in ("✓", "—") and cells[0] != "Language":
        rows.append(cells)
matrix_asr = [re.sub(r"\s*\(.*\)$", "", cells[0]) for cells in rows if cells[1] == "✓"]
matrix_no_asr = [cells[0] for cells in rows if cells[1] == "—"]
check("matrix rows parsed", len(rows) == 41, f"{len(rows)} rows, {len(matrix_asr)} with ASR")
check("LANGUAGES equals the matrix ASR rows in order", list(asr.LANGUAGES) == matrix_asr,
      f"{len(matrix_asr)} languages")
check("the ASR-less matrix row is excluded", matrix_no_asr == ["Norwegian"]
      and "Norwegian" not in asr.LANGUAGES)
check("as spoken is not a listed language", "as spoken" not in asr.LANGUAGES)
check("MODEL_ID, REVISION and limits", (asr.MODEL_ID, asr.REVISION, asr.SAMPLE_RATE,
      asr.MAX_SECONDS, asr.WINDOW_SECONDS, asr.SEARCH_SECONDS) == (
      "nvidia/NVIDIA-Nemotron-3.5-Transcribe-30B-A4B",
      "c17667641642c4265ff2b7037dd101b7d4567634", 16000, 3600, 120, 15))
check("MAX_UPLOAD_BYTES is 250 MiB", asr.MAX_UPLOAD_BYTES == 250 * 1024 * 1024)

# 3. Window bounds cover a 5-minute recording with no gap or overlap.
audio = np.sin(2 * np.pi * 220 * np.arange(300 * asr.SAMPLE_RATE) / asr.SAMPLE_RATE).astype(np.float32)
bounds = asr.window_bounds(audio)
covered = np.zeros(len(audio), dtype=np.int8)
for lo, hi in bounds:
    covered[lo:hi] += 1
check("windows cover every sample once", bool((covered == 1).all()), f"{len(bounds)} windows")
check("windows join end to start", all(a[1] == b[0] for a, b in zip(bounds, bounds[1:])))
check("short audio is one window", asr.window_bounds(audio[: 10 * asr.SAMPLE_RATE]) == [(0, 160000)])

# 4. Engine path resolution and the load failure path.
transcriber = engine_nemotron.NemotronTranscriber()
saved = os.environ.pop("ASR_PYTHON", None)
check("default interpreter is the project venv when the image one is absent",
      transcriber.python_path() == engine_nemotron.LOCAL_PYTHON, str(transcriber.python_path()))
check("available is false without the interpreter", transcriber.available() is False)
with tempfile.NamedTemporaryFile() as fake_python:
    os.environ["ASR_PYTHON"] = fake_python.name
    check("ASR_PYTHON overrides the default", transcriber.python_path() == Path(fake_python.name))
    check("available follows ASR_PYTHON", transcriber.available() is True)
    os.environ["ASR_PYTHON"] = "/bin/false"  # exits without a ready line
    try:
        transcriber.load()
    except engine_nemotron.EngineError as error:
        check("a refusing worker raises EngineError", "did not start" in str(error), str(error)[:80])
    else:
        raise AssertionError("load() accepted a worker that never reported ready")
    check("a failed load leaves nothing loaded", transcriber.is_loaded() is False)
    transcriber.unload()  # repeat-safe

# 5. decode_audio guards that need no ffmpeg.
os.environ.pop("ASR_PYTHON", None)
original_limit = asr.MAX_UPLOAD_BYTES
asr.MAX_UPLOAD_BYTES = 10
try:
    asr.decode_audio(b"x" * 11)
except ValueError as error:
    check("an oversized upload is refused", "over 10 bytes" in str(error), str(error))
finally:
    asr.MAX_UPLOAD_BYTES = original_limit
try:
    asr.decode_audio(b"RIFF")
except ValueError as error:
    check("a missing ffprobe is a readable ValueError", "ffprobe is not installed" in str(error), str(error))

# 6. The worker never writes anything but protocol JSON to stdout.
worker = ast.parse((P / "service/nemotron_worker.py").read_text())
body = worker.body
redirect = next(i for i, node in enumerate(body)
                if isinstance(node, ast.Assign)
                and any(isinstance(t, ast.Attribute) and t.attr == "stdout"
                        and isinstance(t.value, ast.Name) and t.value.id == "sys" for t in node.targets))
heavy = [i for i, node in enumerate(body) if isinstance(node, (ast.Import, ast.ImportFrom)) and (
    (isinstance(node, ast.Import) and any(a.name.split(".")[0] in ("torch", "numpy", "transformers", "asr")
                                          for a in node.names))
    or (isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] in
        ("torch", "numpy", "transformers", "asr")))]
check("stdout is redirected before torch, numpy, transformers and asr import",
      redirect < min(heavy), f"redirect line {redirect}, first heavy import {min(heavy)}")
for node in ast.walk(worker):
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "print":
        files = [k.value for k in node.keywords if k.arg == "file"]
        check("every print writes to PROTOCOL", bool(files)
              and isinstance(files[0], ast.Name) and files[0].id == "PROTOCOL")

# 7. The endpoint with a stubbed transcriber and decoder.
class FakeTranscriber:
    def __init__(self) -> None:
        self.available_flag = True
        self.loads = 0
        self.windows = []

    def available(self) -> bool:
        return self.available_flag

    def python_path(self) -> Path:
        return Path("/opt/venv-asr/bin/python")

    def is_loaded(self) -> bool:
        return self.loads > 0

    def load(self, report=None) -> None:
        self.loads += 1

    def transcribe_window(self, samples, prompt):
        self.windows.append((len(samples), prompt))
        return f"w{len(self.windows)}"


app.password = b"test-password"
app.sessions = {}
app.tokens = []
app.token_salt = None
app.TOKENS_FILE = Path(tempfile.mkdtemp()) / "tokens.json"
app.ENGINES = {"alpha": stubs.StubEngine("alpha")}
app.DEFAULT_ENGINE = "alpha"
app.write_render = stubs.fake_render
app.loaded_engine = None
app.state = "loading"
app.load_error = None
app.last_request = time.monotonic()
app.transcriber = FakeTranscriber()
app.asr_state, app.asr_error = "down", None
original_decode = asr.decode_audio
asr.decode_audio = lambda data: (np.zeros(300 * asr.SAMPLE_RATE, dtype=np.float32), asr.SAMPLE_RATE)

try:
    with TestClient(app.app) as client:
        assert client.post("/login", json={"password": "test-password"}).status_code == 200
        fields = {"language": "English", "wording": "verbatim", "context": "Grimaldus"}
        response = client.post("/transcribe", data=fields,
                               files={"file": ("a.wav", b"RIFF", "audio/wav")})
        body_json = response.json()
        check("a recording returns 200 with three windows joined by single spaces",
              response.status_code == 200 and body_json == {
                  "text": "w1 w2 w3", "language": "English", "wording": "verbatim"},
              str(body_json))
        check("the model loads once", app.transcriber.loads == 1)
        check("each window got the built prompt",
              all("Language: English." in prompt and "Context terms: Grimaldus." in prompt
                  for _, prompt in app.transcriber.windows))
        health = client.get("/health").json()
        check("/health carries the asr object",
              health["asr"] == {"available": True, "loaded": True, "state": "ready", "error": None},
              str(health["asr"]))
        defaulted = client.post("/transcribe", files={"file": ("a.wav", b"RIFF", "audio/wav")})
        check("the defaults are as spoken and readable",
              defaulted.json()["language"] == "as spoken" and defaulted.json()["wording"] == "readable")
        long_context = client.post("/transcribe", data={"context": "x" * 501},
                                   files={"file": ("a.wav", b"RIFF", "audio/wav")})
        check("a 501-character context is 422", long_context.status_code == 422,
              long_context.text[:80])
        app.transcriber.available_flag = False
        missing = client.post("/transcribe", files={"file": ("a.wav", b"RIFF", "audio/wav")})
        check("a missing interpreter is 503", missing.status_code == 503, missing.text[:80])
        app.transcriber.available_flag = True
        asr.MAX_UPLOAD_BYTES = 10
        try:
            big = client.post("/transcribe", files={"file": ("a.wav", b"x" * 11, "audio/wav")})
        finally:
            asr.MAX_UPLOAD_BYTES = original_limit
        check("an upload over the limit is 413", big.status_code == 413, big.text[:80])
    with TestClient(app.app) as anonymous:
        unauthenticated = anonymous.post("/transcribe", files={"file": ("a.wav", b"RIFF", "audio/wav")})
        check("no cookie and no token is 401", unauthenticated.status_code == 401)
finally:
    asr.decode_audio = original_decode

# 8. The API has no model-cache deletion and no page change.
paths = [getattr(route, "path", "") for route in app.app.routes]
check("/transcribe is the only transcription route",
      [path for path in paths if "transcribe" in path.lower()] == ["/transcribe"], str(paths))
check("no model or cache route exists",
      not [path for path in paths if "model" in path.lower() or "cache" in path.lower()])

print(f"{len(passed)} checks passed")
for line in passed:
    print("PASS", line)
