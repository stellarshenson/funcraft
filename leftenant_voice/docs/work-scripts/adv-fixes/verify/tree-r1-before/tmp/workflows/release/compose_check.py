"""ACC-DOCKER-31: `docker compose --env-file .env up -d` starts the service on the fresh weight volume,
/health reaches ready after the Hugging Face download, and POST /speak returns an MP3.

Run from P in one 20000 MiB GPU job: tmp/workflows/gpu-queue.sh 20000 bash -c \
    'cd /home/lab/workspace/private/funcraft/leftenant_voice && .venv-tools/bin/python -I tmp/workflows/release/compose_check.py'
The GPU the queue chose is passed to compose as GPU. Writes compose-check.json and compose-speak.mp3;
skips when the JSON exists.
"""
import json
import os
import subprocess
import time
from pathlib import Path

P = Path("/home/lab/workspace/private/funcraft/leftenant_voice")
W = P / "tmp/workflows/release"
OUT = W / "compose-check.json"
PROJECT = P / "service"
VERSION = (PROJECT / "VERSION").read_text().strip()
IMAGE = f"registry.nas.stellars-tech.eu:8443/konrad.jelen/leftenant-voice/s2pro-tts:{VERSION}"
PARA = ("The reactor hums beneath the deck and the servitors keep their vigil. "
        "Count the shells before the gate opens.")
GPU = os.environ.get("CUDA_VISIBLE_DEVICES", "0").split(",")[0]
FFPROBE = P / "wip/s2pro-service/verify/bin/ffprobe"
READY_SECONDS = 1800


def compose(*args: str, timeout: float = 300) -> subprocess.CompletedProcess:
    """One docker compose command in service/ with the queue's GPU."""
    env = os.environ.copy()
    env["GPU"] = GPU
    return subprocess.run(["docker", "compose", "--env-file", ".env", *args],
                          capture_output=True, text=True, timeout=timeout, cwd=PROJECT, env=env)


def run(*args: str, timeout: float = 300) -> subprocess.CompletedProcess:
    """One command from the project folder."""
    return subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=P)


def health() -> dict | None:
    """The service's /health body from inside the compose container, or None while it does not answer."""
    answer = compose("exec", "-T", "s2pro-tts", "curl", "-fsS", "http://localhost:8000/health", timeout=60)
    return json.loads(answer.stdout) if answer.returncode == 0 and answer.stdout.strip() else None


def main() -> None:
    """Start the stack, wait for ready, speak, probe the MP3, record, stop."""
    if OUT.exists():
        print(f"{OUT} exists; nothing to do", flush=True)
        return
    started, states = time.monotonic(), []
    up = compose("up", "-d", timeout=600)
    print("up rc", up.returncode, up.stdout.strip(), up.stderr.strip(), flush=True)
    if up.returncode != 0:
        raise SystemExit(f"docker compose up -d failed: {up.stderr.strip()}")
    while time.monotonic() - started < READY_SECONDS:
        found = health()
        state = found["state"] if found else "down"
        if not states or states[-1] != state:
            states.append(state)
            print(f"{time.monotonic() - started:.0f} s {state}", flush=True)
        if state == "ready":
            break
        time.sleep(5)
    assert states and states[-1] == "ready", f"states seen: {states}"
    ready_seconds = round(time.monotonic() - started)
    ready_health = health()
    speak = compose("exec", "-T", "s2pro-tts", "curl", "-sS", "-X", "POST", "http://localhost:8000/speak",
                    "-H", "Content-Type: application/json",
                    "-d", json.dumps({"text": PARA, "voice": "grimaldus"}),
                    "-o", "/tmp/speech.mp3", "-w", "%{http_code} %{content_type}", timeout=900)
    copy = run("docker", "cp", "s2pro-tts:/tmp/speech.mp3", str(W / "compose-speak.mp3"), timeout=120)
    probe = run(str(FFPROBE), "-v", "error", "-show_entries", "format=format_name,duration",
                "-of", "json", str(W / "compose-speak.mp3"), timeout=60)
    record = {
        "image": IMAGE, "gpu": GPU, "states": states, "ready_seconds": ready_seconds,
        "health_ready": ready_health, "speak": speak.stdout.strip(), "copy_rc": copy.returncode,
        "bytes": (W / "compose-speak.mp3").stat().st_size if copy.returncode == 0 else 0,
        "ffprobe": json.loads(probe.stdout)["format"] if probe.returncode == 0 else probe.stderr,
        "seconds": round(time.monotonic() - started),
    }
    OUT.write_text(json.dumps(record, indent=1))
    print(json.dumps(record, indent=1), flush=True)
    down = compose("down", timeout=300)
    print("down rc", down.returncode, flush=True)


if __name__ == "__main__":
    main()
