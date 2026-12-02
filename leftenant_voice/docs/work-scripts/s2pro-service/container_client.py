"""Inner half of the Docker test: runs inside the service container while uvicorn runs beside it.

Usage (inside the container): container_client.py <uvicorn pid> <out dir>
Polls /health until loaded, sends the two requests, waits past the idle time, checks the unload and the
reload, saves the MP3s and writes <out dir>/container_test.json.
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
URL = "http://127.0.0.1:8000"
SENT = "Brothers, we stand upon the wall and we do not yield."
PARA = " ".join(Path("/tmp/status-plain.txt").read_text().split("\n\n")[0].split())
result = {}


def sh(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def gpu():
    apps = sh("nvidia-smi", "--query-compute-apps=pid,used_memory", "--format=csv,noheader,nounits").stdout
    mem = sh("nvidia-smi", "-i", "0", "--query-gpu=memory.used", "--format=csv,noheader,nounits").stdout.strip()
    own = [line for line in apps.splitlines() if line.split(",")[0].strip() == str(SERVER_PID)]
    return {"service_pid": SERVER_PID, "app_lines": own, "gpu0_used_mib": mem}


def call(path, body=None):
    req = urllib.request.Request(URL + path, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=900) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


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
result["start_to_loaded_s"] = round(time.time() - start)
result["gpu_loaded"] = gpu()
result["voices"] = json.loads(call("/voices")[1])
for name, text in (("sentence", SENT), ("paragraph", PARA)):
    t = time.time()
    code, data = call("/speak", {"text": text, "voice": "grimaldus"})
    (OUT / f"container-{name}.mp3").write_bytes(data)
    result[name] = {"status": code, "seconds": round(time.time() - t, 1), "bytes": len(data)}
result["health_after_requests"] = json.loads(call("/health")[1])
time.sleep(75)
result["health_after_idle"] = json.loads(call("/health")[1])
result["gpu_unloaded"] = gpu()
t = time.time()
code, data = call("/speak", {"text": SENT, "voice": "grimaldus"})
(OUT / "container-third.mp3").write_bytes(data)
result["third"] = {"status": code, "seconds": round(time.time() - t, 1), "bytes": len(data)}
result["gpu_reloaded"] = gpu()
result["errors"] = {k: call("/speak", b)[0] for k, b in {
    "unknown_voice": {"text": "hello", "voice": "nobody"}, "empty_text": {"text": "  ", "voice": "grimaldus"},
    "too_long": {"text": "a " * 2000, "voice": "grimaldus"}, "missing_text": {"voice": "grimaldus"}}.items()}
result["error_body_unknown_voice"] = call("/speak", {"text": "hello", "voice": "nobody"})[1].decode()
(OUT / "container_test.json").write_text(json.dumps(result, indent=1))
print(json.dumps(result, indent=1))
