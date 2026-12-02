"""Real service run of the engine layer on one GPU: both engines speak, the default falls back, unknown is 404.

Started through tmp/workflows/gpu-queue.sh 20000, which picks and locks the GPU; this script never sets
CUDA_VISIBLE_DEVICES itself. Writes result.json, uvicorn.log and the MP3s beside itself.
"""
import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

P = Path("/home/lab/workspace/private/funcraft/leftenant_voice")
HERE = Path(__file__).resolve().parent
PORT = 8773
URL = f"http://127.0.0.1:{PORT}"
FFMPEG_BIN = P / "wip/s2pro-service/verify/bin"
SENTENCE = "Brothers, we stand upon the wall and we do not yield."
SENTENCE2 = "The Emperor protects, and we are his hammer upon the field."
result = {}


def call(path: str, body: dict | None = None) -> tuple[int, str, bytes]:
    """One HTTP request; returns status, content type and body."""
    request = urllib.request.Request(URL + path, data=None if body is None else json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=900) as response:
            return response.status, response.headers.get("content-type", ""), response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.headers.get("content-type", ""), error.read()


def health() -> dict | None:
    """GET /health, or None while the server is not up yet."""
    try:
        return json.loads(call("/health")[2])
    except Exception:
        return None


def wait_loaded(name: str, seconds: float = 400) -> float:
    """Wait until the named engine is resident; returns the seconds waited."""
    start = time.time()
    while time.time() - start < seconds:
        state = health()
        if state and state.get("loaded") and state.get("engine") == name:
            return time.time() - start
        time.sleep(2)
    raise RuntimeError(f"engine {name} not loaded within {seconds} s: {health()}")


def children() -> str:
    """The auk worker processes now alive, as `pgrep` lines."""
    return subprocess.run(["pgrep", "-af", "auk_worker.py"], capture_output=True, text=True).stdout.strip()


env = dict(os.environ, PYTHONPATH=f"{P}/src/fish:{P}/src", ENGINE="s2pro", IDLE_UNLOAD_SECONDS="600",
           PATH=f"{FFMPEG_BIN}:{os.environ['PATH']}")
log = (HERE / "uvicorn.log").open("w")
process = subprocess.Popen(
    [f"{P}/.venv-fish/bin/python", "-m", "uvicorn", "app:app", "--app-dir", f"{P}/service",
     "--host", "127.0.0.1", "--port", str(PORT)], env=env, stdout=log, stderr=subprocess.STDOUT)
result["gpu"] = os.environ.get("CUDA_VISIBLE_DEVICES")

try:
    result["start_to_loaded_s"] = round(wait_loaded("s2pro"), 1)
    result["health_loaded"] = health()
    result["voices"] = json.loads(call("/voices")[2])
    requests = [
        ("s2pro_explicit", {"text": SENTENCE, "voice": "grimaldus", "engine": "s2pro"}, "s2pro-explicit.mp3"),
        ("auk_flash", {"text": SENTENCE2, "voice": "grimaldus", "engine": "auk-flash"}, "auk-flash.mp3"),
        ("default_back_to_s2pro", {"text": SENTENCE, "voice": "grimaldus"}, "default.mp3"),
    ]
    for label, body, name in requests:
        start = time.time()
        code, kind, data = call("/speak", body)
        (HERE / name).write_bytes(data)
        result[label] = {"status": code, "content_type": kind, "bytes": len(data),
                         "seconds": round(time.time() - start, 1), "health_after": health()}
        if label == "auk_flash":
            result["auk_workers_while_resident"] = children()
        if label == "default_back_to_s2pro":
            result["auk_workers_after_switch"] = children()
    code, _, data = call("/speak", {"text": "hello", "voice": "grimaldus", "engine": "nope"})
    result["unknown_engine"] = {"status": code, "body": data.decode()}
    code, _, data = call("/speak", {"text": "hello", "voice": "nobody", "engine": "auk-flash"})
    result["unknown_voice_on_auk"] = {"status": code, "body": data.decode()}
    result["health_final"] = health()
finally:
    process.terminate()
    process.wait()
    log.close()
result["workers_after_service_stop"] = children()
(HERE / "result.json").write_text(json.dumps(result, indent=1))
print(json.dumps(result, indent=1))
