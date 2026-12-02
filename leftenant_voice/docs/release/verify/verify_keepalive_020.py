"""ACC-DOCKER-36 on the released image: docker run -e IDLE_UNLOAD_SECONDS=10, watch the unload, reload.

Run from P through the GPU queue (20000 MiB):
    tmp/workflows/gpu-queue.sh 20000 .venv-tools/bin/python -I wip/release/verify/verify_keepalive_020.py
Uses the existing s2pro-hf-cache volume (warm); health and speak go through `docker exec curl`, because the
lab session cannot reach the daemon's published ports. Records wip/release/verify/keepalive-0.2.0.json and
keepalive-0.2.0.mp3 and removes the container in every outcome.
"""
import json
import os
import subprocess
import time
from pathlib import Path

P = Path("/home/lab/workspace/private/funcraft/leftenant_voice")
OUT = P / "wip/release/verify/keepalive-0.2.0.json"
MP3 = P / "wip/release/verify/keepalive-0.2.0.mp3"
VERSION = (P / "service/VERSION").read_text().strip()
IMAGE = f"registry.nas.stellars-tech.eu:8443/konrad.jelen/leftenant-voice/s2pro-tts:{VERSION}"
GPU = os.environ.get("CUDA_VISIBLE_DEVICES", "0").split(",")[0]
FFPROBE = P / "wip/s2pro-service/verify/bin/ffprobe"
NAME = "s2pro-verify-keepalive"
TEXT = "The reactor hums beneath the deck and the servitors keep their vigil."
READY_SECONDS = 1800
UNLOAD_SECONDS = 120


def docker(*args: str, timeout: float = 300) -> subprocess.CompletedProcess:
    """One Docker CLI command."""
    return subprocess.run(["docker", *args], capture_output=True, text=True, timeout=timeout)


def health() -> dict | None:
    """The container's /health body, or None while it does not answer."""
    answer = docker("exec", NAME, "curl", "-fsS", "http://localhost:8000/health", timeout=30)
    return json.loads(answer.stdout) if answer.returncode == 0 and answer.stdout.strip() else None


def main() -> None:
    """Run, wait for ready, wait for the unload, speak, record, remove."""
    record = {"image": IMAGE, "gpu": GPU, "volume": "s2pro-hf-cache (warm)",
              "idle_unload_seconds_env": 10, "states": [], "ready_seconds": None,
              "unload_after_ready_seconds": None, "health_unloaded": None, "speak": None,
              "speak_seconds": None, "bytes": 0, "ffprobe": None, "health_after_reload": None,
              "log_has_unload": False, "error": ""}
    started = time.monotonic()
    try:
        docker("rm", "-f", NAME)
        run = docker("run", "-d", "--name", NAME, "--gpus", f"device={GPU}",
                     "-e", "IDLE_UNLOAD_SECONDS=10", "-v", "s2pro-hf-cache:/root/.cache/huggingface", IMAGE)
        if run.returncode != 0:
            raise RuntimeError(f"docker run failed: {run.stderr.strip()}")
        while time.monotonic() - started < READY_SECONDS:
            found = health()
            state = found["state"] if found else "down"
            if not record["states"] or record["states"][-1] != state:
                record["states"].append(state)
            if state == "ready":
                break
            if state == "error":
                raise RuntimeError(f"load error: {found}")
            time.sleep(3)
        if not record["states"] or record["states"][-1] != "ready":
            raise RuntimeError(f"states seen: {record['states']}")
        record["ready_seconds"] = round(time.monotonic() - started)
        idle_start = time.monotonic()
        while time.monotonic() - idle_start < UNLOAD_SECONDS:
            found = health()
            if found and found.get("loaded") is False:
                record["health_unloaded"] = found
                record["unload_after_ready_seconds"] = round(time.monotonic() - idle_start)
                break
            time.sleep(2)
        if record["health_unloaded"] is None:
            raise RuntimeError(f"no idle unload in {UNLOAD_SECONDS} s")
        speak_start = time.monotonic()
        speak = docker("exec", NAME, "curl", "-sS", "-X", "POST", "http://localhost:8000/speak",
                       "-H", "Content-Type: application/json",
                       "-d", json.dumps({"text": TEXT, "voice": "grimaldus"}),
                       "-o", "/tmp/speech.mp3", "-w", "%{http_code} %{content_type}", timeout=900)
        record["speak"] = speak.stdout.strip()
        record["speak_seconds"] = round(time.monotonic() - speak_start)
        copy = docker("cp", f"{NAME}:/tmp/speech.mp3", str(MP3), timeout=120)
        record["copy_rc"] = copy.returncode
        record["bytes"] = MP3.stat().st_size if copy.returncode == 0 else 0
        probe = subprocess.run([str(FFPROBE), "-v", "error", "-show_entries", "format=format_name,duration",
                                "-of", "json", str(MP3)], capture_output=True, text=True, timeout=60)
        record["ffprobe"] = json.loads(probe.stdout)["format"] if probe.returncode == 0 else probe.stderr
        record["health_after_reload"] = health()
        log = docker("logs", NAME)
        record["log_has_unload"] = "unload" in (log.stdout + log.stderr).lower()
    except Exception as error:  # record the failure, then remove the container
        record["error"] = str(error)
    finally:
        rm = docker("rm", "-f", NAME)
        record["rm_rc"] = rm.returncode
        record["seconds"] = round(time.monotonic() - started)
        OUT.write_text(json.dumps(record, indent=1))
        print(json.dumps(record, indent=1), flush=True)


if __name__ == "__main__":
    main()
