"""Verifier's native service test on GPU 0: start, speak own texts, idle unload, reload, error cases.

Run inside one gpu0-queue.sh job from P:
    tmp/workflows/gpu0-queue.sh .venv-fish/bin/python -I wip/s2pro-service/verify/verify_native.py
Writes verify/native_test.json and verify/native-*.mp3. The texts are the verifier's own, not the builder's.
"""
import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

P = "/home/lab/workspace/private/funcraft/leftenant_voice"
VERIFY = Path(f"{P}/wip/s2pro-service/verify")
PORT = 8766
URL = f"http://127.0.0.1:{PORT}"
SENT = "The gate is sealed and the watch does not sleep."
PARA = "The gate is sealed and the watch does not sleep. Report to the armoury that the lamps are lit and the oil is counted."


def app_lines(pid: int) -> dict:
    """The nvidia-smi compute-apps lines of the service pid and the GPU 0 total in MiB."""
    apps = subprocess.run(["nvidia-smi", "--query-compute-apps=pid,used_memory", "--format=csv,noheader,nounits"],
                          capture_output=True, text=True).stdout
    total = subprocess.run(["nvidia-smi", "-i", "0", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True).stdout.strip()
    return {"pid": pid, "app_lines": [line for line in apps.splitlines() if line.split(",")[0].strip() == str(pid)],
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


def main() -> None:
    """Run the sequence and write the JSON."""
    result = {"texts": {"sentence": SENT, "paragraph": PARA}}
    env = dict(os.environ, IDLE_UNLOAD_SECONDS="60", PORT=str(PORT), PYTHONPATH=f"{P}/src/fish:{P}/src")
    start = time.time()
    process = subprocess.Popen([f"{P}/.venv-fish/bin/python", "-m", "uvicorn", "app:app", "--app-dir",
                                f"{P}/service", "--host", "127.0.0.1", "--port", str(PORT)],
                               env=env, stdout=open(VERIFY / "native-uvicorn.log", "w"), stderr=subprocess.STDOUT)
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
        result["gpu_loaded"] = app_lines(process.pid)
        result["voices"] = json.loads(call("/voices")[1])
        for name, text in (("sentence", SENT), ("paragraph", PARA), ("repeat", SENT)):
            began = time.time()
            code, data = call("/speak", {"text": text, "voice": "grimaldus"})
            (VERIFY / f"native-{name}.mp3").write_bytes(data)
            result[name] = {"status": code, "seconds": round(time.time() - began, 1), "bytes": len(data)}
        result["health_after_requests"] = json.loads(call("/health")[1])
        time.sleep(75)
        result["health_after_idle"] = json.loads(call("/health")[1])
        result["gpu_unloaded"] = app_lines(process.pid)
        began = time.time()
        code, data = call("/speak", {"text": SENT, "voice": "grimaldus"})
        (VERIFY / "native-reload.mp3").write_bytes(data)
        result["reload"] = {"status": code, "seconds": round(time.time() - began, 1), "bytes": len(data)}
        result["health_after_reload"] = json.loads(call("/health")[1])
        result["gpu_reloaded"] = app_lines(process.pid)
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
        process.terminate()
        try:
            process.wait(30)
        except subprocess.TimeoutExpired:
            process.kill()
    json.dump(result, open(VERIFY / "native_test.json", "w"), indent=1)
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
