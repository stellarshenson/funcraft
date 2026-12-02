"""Native service test: start the service (GPU 0 through the queue), requests, idle unload, reload, error cases."""
import json, os, subprocess, sys, time, urllib.request, urllib.error
P = "/home/lab/workspace/private/funcraft/leftenant_voice"
OUT = f"{P}/wip/s2pro-service"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
URL = f"http://127.0.0.1:{PORT}"
SENT = "Brothers, we stand upon the wall and we do not yield."
PARA = " ".join(open(f"{P}/tmp/workflows/ming-status/status-plain.txt").read().split("\n\n")[0].split())
result = {}

def gpu(pid):
    out = subprocess.run(["nvidia-smi", "--query-compute-apps=pid,used_memory", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout
    mem = subprocess.run(["nvidia-smi", "-i", "0", "--query-gpu=memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout.strip()
    own = [l for l in out.splitlines() if l.split(",")[0].strip() == str(pid)]
    return {"app_line": own, "gpu0_used_mib": mem}

def call(path, body=None):
    req = urllib.request.Request(URL + path, data=None if body is None else json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=900) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()

env = dict(os.environ, IDLE_UNLOAD_SECONDS="60", PYTHONPATH=f"{P}/src/fish:{P}/src")
t0 = time.time()
proc = subprocess.Popen([f"{P}/.venv-fish/bin/python", "-m", "uvicorn", "app:app", "--app-dir", f"{P}/service", "--port", str(PORT)], env=env)
while True:
    try:
        if json.loads(call("/health")[1])["loaded"]: break
    except Exception: pass
    time.sleep(2)
result["start_to_loaded_s"] = round(time.time() - t0)
result["gpu_loaded"] = gpu(proc.pid)
result["voices"] = json.loads(call("/voices")[1])
for name, text in (("sentence", SENT), ("paragraph", PARA)):
    t = time.time(); code, data = call("/speak", {"text": text, "voice": "grimaldus"})
    open(f"{OUT}/native-{name}.mp3", "wb").write(data)
    result[name] = {"status": code, "seconds": round(time.time() - t, 1), "bytes": len(data)}
result["health_after_requests"] = json.loads(call("/health")[1])
time.sleep(75)
result["health_after_idle"] = json.loads(call("/health")[1])
result["gpu_unloaded"] = gpu(proc.pid)
t = time.time(); code, data = call("/speak", {"text": SENT, "voice": "grimaldus"})
open(f"{OUT}/native-third.mp3", "wb").write(data)
result["third"] = {"status": code, "seconds": round(time.time() - t, 1), "bytes": len(data)}
result["gpu_reloaded"] = gpu(proc.pid)
result["errors"] = {k: call("/speak", b)[0] for k, b in {
    "unknown_voice": {"text": "hello", "voice": "nobody"}, "empty_text": {"text": "  ", "voice": "grimaldus"},
    "too_long": {"text": "a " * 2000, "voice": "grimaldus"}, "missing_text": {"voice": "grimaldus"}}.items()}
result["error_body_unknown_voice"] = call("/speak", {"text": "hello", "voice": "nobody"})[1].decode()
proc.terminate(); proc.wait()
json.dump(result, open(f"{OUT}/native_test.json", "w"), indent=1)
print(json.dumps(result, indent=1))
