"""ACC-DOCKER-36: `docker run -e IDLE_UNLOAD_SECONDS=10` unloads the model after 10 s without a request,
/health reports it unloaded, and the next request reloads it and speaks.

Run from P in one 20000 MiB GPU job on the warm volume, after compose_check.py:
    tmp/workflows/gpu-queue.sh 20000 bash -c 'cd /home/lab/workspace/private/funcraft/leftenant_voice && \
        .venv-tools/bin/python -I tmp/workflows/release/keepalive_check.py'
Writes keepalive-check.json and keepalive-speak.mp3; skips when the JSON exists.
"""
import json
import os
import subprocess
import time
from pathlib import Path

P = Path("/home/lab/workspace/private/funcraft/leftenant_voice")
W = P / "tmp/workflows/release"
OUT = W / "keepalive-check.json"
VERSION = (P / "service/VERSION").read_text().strip()
IMAGE = f"registry.nas.stellars-tech.eu:8443/konrad.jelen/leftenant-voice/s2pro-tts:{VERSION}"
NAME = "s2pro-keepalive"
SENT = "The reactor hums beneath the deck and the servitors keep their vigil."
GPU = os.environ.get("CUDA_VISIBLE_DEVICES", "0").split(",")[0]
FFPROBE = P / "wip/s2pro-service/verify/bin/ffprobe"
IDLE_SECONDS = 10
READY_SECONDS = 900
UNLOAD_SECONDS = 120


def docker(*args: str, timeout: float = 300) -> subprocess.CompletedProcess:
    """One Docker CLI command."""
    return subprocess.run(["docker", *args], capture_output=True, text=True, timeout=timeout)


def health() -> dict | None:
    """The container's /health body, or None while it does not answer."""
    answer = docker("exec", NAME, "curl", "-fsS", "http://localhost:8000/health", timeout=30)
    return json.loads(answer.stdout) if answer.returncode == 0 and answer.stdout.strip() else None


def wait_state(wanted: str, timeout: float, states: list[str]) -> dict:
    """Poll /health until state is `wanted`; record every change; return the last body."""
    started = time.monotonic()
    while time.monotonic() - started < timeout:
        found = health()
        state = found["state"] if found else "down"
        if not states or states[-1] != state:
            states.append(state)
            print(f"{time.monotonic() - started:.0f} s {state}", flush=True)
        if state == wanted:
            return found
        time.sleep(2)
    raise AssertionError(f"states seen: {states}")


def main() -> None:
    """Run the container, see the idle unload, speak again, probe the MP3, record and remove."""
    if OUT.exists():
        print(f"{OUT} exists; nothing to do", flush=True)
        return
    docker("rm", "-f", NAME)
    started, states = time.monotonic(), []
    run = docker("run", "-d", "--name", NAME, "--gpus", f"device={GPU}",
                 "-e", f"IDLE_UNLOAD_SECONDS={IDLE_SECONDS}",
                 "-v", "s2pro-hf-cache:/root/.cache/huggingface", IMAGE)
    print("run rc", run.returncode, run.stdout.strip(), run.stderr.strip(), flush=True)
    assert run.returncode == 0, run.stderr
    try:
        wait_state("ready", READY_SECONDS, states)
        ready_seconds = round(time.monotonic() - started)
        idle_start = time.monotonic()
        unloaded = None
        while time.monotonic() - idle_start < UNLOAD_SECONDS:
            found = health()
            if found and found["loaded"] is False:
                unloaded = found
                break
            time.sleep(2)
        assert unloaded is not None, f"no idle unload in {UNLOAD_SECONDS} s: {health()}"
        unload_after_ready = round(time.monotonic() - idle_start)
        speak_start = time.monotonic()
        speak = docker("exec", NAME, "curl", "-sS", "-X", "POST", "http://localhost:8000/speak",
                       "-H", "Content-Type: application/json",
                       "-d", json.dumps({"text": SENT, "voice": "grimaldus"}),
                       "-o", "/tmp/speech.mp3", "-w", "%{http_code} %{content_type}", timeout=900)
        speak_seconds = round(time.monotonic() - speak_start)
        copy = docker("cp", f"{NAME}:/tmp/speech.mp3", str(W / "keepalive-speak.mp3"), timeout=120)
        reloaded = health()
        probe = subprocess.run(
            [str(FFPROBE), "-v", "error", "-show_entries", "format=format_name,duration",
             "-of", "json", str(W / "keepalive-speak.mp3")],
            capture_output=True, text=True, timeout=60)
        log = docker("logs", NAME).stdout + docker("logs", NAME).stderr
        (W / "keepalive-container.log").write_text(log)
        record = {
            "image": IMAGE, "gpu": GPU, "idle_unload_seconds_env": IDLE_SECONDS, "states": states,
            "ready_seconds": ready_seconds, "unload_after_ready_seconds": unload_after_ready,
            "health_unloaded": unloaded, "speak": speak.stdout.strip(), "speak_seconds": speak_seconds,
            "health_after_reload": reloaded, "copy_rc": copy.returncode,
            "bytes": (W / "keepalive-speak.mp3").stat().st_size if copy.returncode == 0 else 0,
            "ffprobe": json.loads(probe.stdout)["format"] if probe.returncode == 0 else probe.stderr,
            "log_has_unload": f"engine s2pro unloaded after idle time" in log,
            "log_has_reload": f"engine s2pro loaded in" in log,
            "seconds": round(time.monotonic() - started),
        }
        OUT.write_text(json.dumps(record, indent=1))
        print(json.dumps(record, indent=1), flush=True)
    finally:
        docker("rm", "-f", NAME, timeout=120)


if __name__ == "__main__":
    main()
