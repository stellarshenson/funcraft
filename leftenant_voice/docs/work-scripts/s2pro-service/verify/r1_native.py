"""Verifier round 1: native service on GPU 0 in one gpu0-queue job, verifier's own texts.

Run from P inside one gpu0-queue.sh job:
    tmp/workflows/gpu0-queue.sh .venv-fish/bin/python -I wip/s2pro-service/verify/r1_native.py
Starts the delivered make target `make -f s2pro.mk serve` (PORT 8767, IDLE_UNLOAD_SECONDS=60) with the
ffmpeg 6.1.1 fixture from verify/bin on PATH (the lab container has no ffmpeg; the target's check-ffmpeg
names it). Sends two of its own texts, repeats one inside the same model load, waits past the idle time,
checks the unload and the reload, then the error cases. Writes r1-native_test.json and the MP3s.
"""
import json
import os
import signal
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

P = "/home/lab/workspace/private/funcraft/leftenant_voice"
VERIFY = Path(f"{P}/wip/s2pro-service/verify")
PORT = 8767
URL = f"http://127.0.0.1:{PORT}"
SENT = "The reactor hums beneath the deck and the servitors keep their vigil."
PARA = ("The reactor hums beneath the deck and the servitors keep their vigil. "
        "Count the shells before the gate opens.")


def call(path: str, body: dict | None = None) -> tuple[int, bytes]:
    """One HTTP request; returns status and body."""
    request = urllib.request.Request(URL + path, data=None if body is None else json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=900) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


def nvidia(pid: int) -> dict:
    """The pid's compute-apps lines and the GPU 0 total in MiB."""
    apps = subprocess.run(["nvidia-smi", "--query-compute-apps=pid,used_memory", "--format=csv,noheader,nounits"],
                          capture_output=True, text=True).stdout
    total = subprocess.run(["nvidia-smi", "-i", "0", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True).stdout.strip()
    return {"pid": pid, "app_lines": [l for l in apps.splitlines() if l.split(",")[0].strip() == str(pid)],
            "gpu0_used_mib": total}


def server_pid(make_pid: int) -> int:
    """The uvicorn process below make (bash may exec it or keep it as a grandchild)."""
    for _ in range(600):
        lines = subprocess.run(["ps", "-eo", "pid=,ppid=,args="], capture_output=True, text=True).stdout.splitlines()
        tree = {}
        for line in lines:
            parts = line.split(None, 2)
            if len(parts) == 3:
                tree[int(parts[0])] = (int(parts[1]), parts[2])
        best, best_depth = 0, -1
        for pid, (_, args) in tree.items():
            if "uvicorn app:app" not in args:
                continue
            walk, guard, depth = pid, 0, 0
            while walk in tree and guard < 20:
                if walk == make_pid:
                    if depth > best_depth:
                        best, best_depth = pid, depth
                    break
                walk = tree[walk][0]
                guard += 1
                depth += 1
        if best:
            return best
        time.sleep(1)
    return 0


def main() -> None:
    """Run the sequence and write the JSON."""
    result = {"texts": {"sentence": SENT, "paragraph": PARA}}
    env = dict(os.environ, PORT=str(PORT), IDLE_UNLOAD_SECONDS="60", GPU="0",
               PATH=f"{VERIFY}/bin:" + os.environ["PATH"], LD_LIBRARY_PATH=str(VERIFY / "lib"))
    start = time.time()
    make = subprocess.Popen(["make", "-f", "s2pro.mk", "serve", f"PORT={PORT}", "IDLE_UNLOAD_SECONDS=60"],
                            cwd=P, env=env, stdout=open(VERIFY / "r1-native-serve.log", "w"),
                            stderr=subprocess.STDOUT, start_new_session=True)
    try:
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
        result["make_pid"] = make.pid
        result["server_pid"] = pid = server_pid(make.pid)
        result["gpu_loaded"] = nvidia(pid)
        result["voices"] = json.loads(call("/voices")[1])
        for name, text in (("sentence", SENT), ("paragraph", PARA), ("repeat", SENT)):
            began = time.time()
            code, data = call("/speak", {"text": text, "voice": "grimaldus"})
            (VERIFY / f"r1-native-{name}.mp3").write_bytes(data)
            result[name] = {"status": code, "seconds": round(time.time() - began, 1), "bytes": len(data)}
        result["health_after_requests"] = json.loads(call("/health")[1])
        time.sleep(75)
        result["health_after_idle"] = json.loads(call("/health")[1])
        result["gpu_unloaded"] = nvidia(pid)
        began = time.time()
        code, data = call("/speak", {"text": SENT, "voice": "grimaldus"})
        (VERIFY / "r1-native-reload.mp3").write_bytes(data)
        result["reload"] = {"status": code, "seconds": round(time.time() - began, 1), "bytes": len(data)}
        result["health_after_reload"] = json.loads(call("/health")[1])
        result["gpu_reloaded"] = nvidia(pid)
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
    finally:
        try:
            os.killpg(os.getpgid(make.pid), signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            make.wait(30)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(os.getpgid(make.pid), signal.SIGKILL)
            except ProcessLookupError:
                pass
    json.dump(result, open(VERIFY / "r1-native_test.json", "w"), indent=1)
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
