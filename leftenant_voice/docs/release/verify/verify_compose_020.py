"""ACC-DOCKER-31 on the released image: start service/ with compose, wait for ready, serve one MP3.

Run from P through the GPU queue (20000 MiB):
    tmp/workflows/gpu-queue.sh 20000 .venv-tools/bin/python -I wip/release/verify/verify_compose_020.py
Uses the existing s2pro-hf-cache volume (warm); records wip/release/verify/compose-0.2.0.json and
compose-0.2.0.mp3 and stops the stack in every outcome.
"""
import json
import os
import subprocess
import time
from pathlib import Path

P = Path("/home/lab/workspace/private/funcraft/leftenant_voice")
OUT = P / "wip/release/verify/compose-0.2.0.json"
MP3 = P / "wip/release/verify/compose-0.2.0.mp3"
PROJECT = P / "service"
VERSION = (PROJECT / "VERSION").read_text().strip()
IMAGE = f"registry.nas.stellars-tech.eu:8443/konrad.jelen/leftenant-voice/s2pro-tts:{VERSION}"
GPU = os.environ.get("CUDA_VISIBLE_DEVICES", "0").split(",")[0]
FFPROBE = P / "wip/s2pro-service/verify/bin/ffprobe"
TEXT = ("The reactor hums beneath the deck and the servitors keep their vigil. "
        "Count the shells before the gate opens.")
READY_SECONDS = 1800


def compose(*args: str, timeout: float = 900) -> subprocess.CompletedProcess:
    """One docker compose command in service/ with the queue's GPU."""
    env = os.environ.copy()
    env["GPU"] = GPU
    return subprocess.run(["docker", "compose", "--env-file", ".env", *args],
                          capture_output=True, text=True, timeout=timeout, cwd=PROJECT, env=env)


def health() -> dict | None:
    """The compose container's /health body, or None while it does not answer."""
    answer = compose("exec", "-T", "s2pro-tts", "curl", "-fsS", "http://localhost:8000/health", timeout=60)
    return json.loads(answer.stdout) if answer.returncode == 0 and answer.stdout.strip() else None


def main() -> None:
    """Start, wait, speak, record, stop."""
    record = {"image": IMAGE, "gpu": GPU, "volume": "s2pro-hf-cache (warm)", "states": [],
              "ready_seconds": None, "speak": None, "bytes": 0, "ffprobe": None, "error": ""}
    started = time.monotonic()
    try:
        up = compose("up", "-d", timeout=900)
        record["up_rc"] = up.returncode
        record["up_stderr"] = up.stderr.strip()
        if up.returncode != 0:
            raise RuntimeError(f"compose up failed: {up.stderr.strip()}")
        while time.monotonic() - started < READY_SECONDS:
            found = health()
            state = found["state"] if found else "down"
            if not record["states"] or record["states"][-1] != state:
                record["states"].append(state)
            if state == "ready":
                break
            time.sleep(5)
        if not record["states"] or record["states"][-1] != "ready":
            raise RuntimeError(f"states seen: {record['states']}")
        record["ready_seconds"] = round(time.monotonic() - started)
        speak = compose("exec", "-T", "s2pro-tts", "curl", "-sS", "-X", "POST",
                        "http://localhost:8000/speak", "-H", "Content-Type: application/json",
                        "-d", json.dumps({"text": TEXT, "voice": "grimaldus"}),
                        "-o", "/tmp/speech.mp3", "-w", "%{http_code} %{content_type}", timeout=900)
        record["speak"] = speak.stdout.strip()
        copy = subprocess.run(["docker", "cp", "s2pro-tts:/tmp/speech.mp3", str(MP3)],
                              capture_output=True, text=True, timeout=120)
        record["copy_rc"] = copy.returncode
        record["bytes"] = MP3.stat().st_size if copy.returncode == 0 else 0
        probe = subprocess.run([str(FFPROBE), "-v", "error", "-show_entries", "format=format_name,duration",
                                "-of", "json", str(MP3)], capture_output=True, text=True, timeout=60)
        record["ffprobe"] = json.loads(probe.stdout)["format"] if probe.returncode == 0 else probe.stderr
    except Exception as error:  # record the failure, then stop the stack
        record["error"] = str(error)
    finally:
        down = compose("down", timeout=300)
        record["down_rc"] = down.returncode
        record["seconds"] = round(time.monotonic() - started)
        OUT.write_text(json.dumps(record, indent=1))
        print(json.dumps(record, indent=1), flush=True)


if __name__ == "__main__":
    main()
