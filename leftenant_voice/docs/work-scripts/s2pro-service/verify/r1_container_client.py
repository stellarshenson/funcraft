"""Verifier round 1 inner half: runs inside the service container beside uvicorn.

Usage (inside the container): r1_container_client.py <uvicorn pid> <out dir> <texts.json>
The texts come from the host so both halves score the same words.
"""
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

SERVER_PID = int(sys.argv[1])
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "/tmp")
TEXTS = json.loads(Path(sys.argv[3] if len(sys.argv) > 3 else "/tmp/r1-texts.json").read_text())
URL = "http://127.0.0.1:8000"
result = {"texts": TEXTS}


def sh(*cmd):
    """Run a command and return the completed process."""
    return subprocess.run(cmd, capture_output=True, text=True)


def gpu() -> dict:
    """The service pid's compute-apps lines and the GPU 0 total."""
    apps = sh("nvidia-smi", "--query-compute-apps=pid,used_memory", "--format=csv,noheader,nounits").stdout
    total = sh("nvidia-smi", "-i", "0", "--query-gpu=memory.used", "--format=csv,noheader,nounits").stdout.strip()
    return {"pid": SERVER_PID,
            "app_lines": [line for line in apps.splitlines() if line.split(",")[0].strip() == str(SERVER_PID)],
            "gpu0_used_mib": total}


def call(path: str, body: dict | None = None) -> tuple[int, bytes]:
    """One HTTP request; returns status and body."""
    request = urllib.request.Request(URL + path, data=None if body is None else json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=900) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


start = time.time()
while True:
    try:
        if json.loads(call("/health")[1])["loaded"]:
            break
    except Exception:
        pass
    if time.time() - start > 900:
        result["start_error"] = "model not loaded within 900 s"
        break
    time.sleep(2)
result["start_to_loaded_s"] = round(time.time() - start, 1)
result["gpu_loaded"] = gpu()
result["voices"] = json.loads(call("/voices")[1])
for name in ("sentence", "paragraph", "repeat"):
    text = TEXTS["sentence"] if name != "paragraph" else TEXTS["paragraph"]
    began = time.time()
    code, data = call("/speak", {"text": text, "voice": "grimaldus"})
    (OUT / f"r1-container-{name}.mp3").write_bytes(data)
    result[name] = {"status": code, "seconds": round(time.time() - began, 1), "bytes": len(data)}
result["health_after_requests"] = json.loads(call("/health")[1])
time.sleep(75)
result["health_after_idle"] = json.loads(call("/health")[1])
result["gpu_unloaded"] = gpu()
began = time.time()
code, data = call("/speak", {"text": TEXTS["sentence"], "voice": "grimaldus"})
(OUT / "r1-container-reload.mp3").write_bytes(data)
result["reload"] = {"status": code, "seconds": round(time.time() - began, 1), "bytes": len(data)}
result["health_after_reload"] = json.loads(call("/health")[1])
result["gpu_reloaded"] = gpu()
cases = {
    "unknown_voice": {"text": "hello", "voice": "nobody"},
    "empty_text": {"text": "   ", "voice": "grimaldus"},
    "too_long": {"text": "a " * 2000, "voice": "grimaldus"},
    "missing_text": {"voice": "grimaldus"},
}
result["errors"] = {}
for name, body in cases.items():
    code, data = call("/speak", body)
    result["errors"][name] = {"status": code, "body": data.decode()[:300]}
(OUT / "r1_container.json").write_text(json.dumps(result, indent=1))
print(json.dumps(result, indent=1))
