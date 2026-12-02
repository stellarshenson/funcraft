"""ACC-IMAGE-38: run the pulled tag on a fresh named volume and serve one MP3.

After the logged-in pull wrote release-pull.log, run from P in one 20000 MiB GPU job:
    tmp/workflows/gpu-queue.sh 20000 bash -c 'cd /home/lab/workspace/private/funcraft/leftenant_voice \
        && .venv-tools/bin/python -I tmp/workflows/release/pull_check.py'
Writes pull-check.json and pull-speak.mp3; skips when the JSON exists.
"""
import json
import os
import subprocess
import time
from pathlib import Path

P = Path("/home/lab/workspace/private/funcraft/leftenant_voice")
W = P / "tmp/workflows/release"
OUT = W / "pull-check.json"
VERSION = (P / "service/VERSION").read_text().strip()
IMAGE = f"registry.nas.stellars-tech.eu:8443/konrad.jelen/leftenant-voice/s2pro-tts:{VERSION}"
NAME = "s2pro-pull"
VOLUME = "s2pro-hf-cache-pull"
TEXT = "Brothers, we stand upon the wall and we do not yield."
GPU = os.environ.get("CUDA_VISIBLE_DEVICES", "0").split(",")[0]
FFPROBE = P / "wip/s2pro-service/verify/bin/ffprobe"
FFMPEG = P / "wip/s2pro-service/verify/bin/ffmpeg"
READY_SECONDS = 900


def docker(*args: str, timeout: float = 300) -> subprocess.CompletedProcess:
    """One Docker CLI command."""
    return subprocess.run(["docker", *args], capture_output=True, text=True, timeout=timeout)


def health() -> dict | None:
    """The container's /health body, or None while it does not answer."""
    answer = docker("exec", NAME, "curl", "-fsS", "http://localhost:8000/health", timeout=30)
    return json.loads(answer.stdout) if answer.returncode == 0 and answer.stdout.strip() else None


def repo_digest() -> list[str]:
    """The image's registry digests as Docker recorded them."""
    found = docker("image", "inspect", IMAGE, "--format", "{{json .RepoDigests}}")
    return json.loads(found.stdout) if found.returncode == 0 else []


def pull_record() -> tuple[str | None, int]:
    """The manifest digest and pull seconds the logged-in pull wrote to release-pull.log."""
    log = (W / "release-pull.log").read_text()
    lines = log.splitlines()
    digest = next((line.split(": ", 1)[1].strip() for line in lines if line.startswith("Digest: ")), None)
    seconds = next(int(line.split("=", 1)[1]) for line in lines if line.startswith("pull_seconds="))
    return digest, seconds


def main() -> None:
    """Run the pulled image on a fresh volume until /health is ready, speak, probe, record, remove."""
    if OUT.exists():
        print(f"{OUT} exists; nothing to do", flush=True)
        return
    pull_digest, pull_seconds = pull_record()
    docker("rm", "-f", NAME)
    docker("volume", "rm", VOLUME)
    started = time.monotonic()
    digests = repo_digest()
    print(f"pull {pull_seconds} s, digest {pull_digest}, digests {digests}", flush=True)

    run = docker("run", "-d", "--name", NAME, "--gpus", f"device={GPU}",
                 "-v", f"{VOLUME}:/root/.cache/huggingface", IMAGE)
    print("run rc", run.returncode, run.stdout.strip(), run.stderr.strip(), flush=True)
    assert run.returncode == 0, run.stderr
    try:
        ready, states = None, []
        start = time.monotonic()
        while time.monotonic() - start < READY_SECONDS:
            found = health()
            state = found["state"] if found else "down"
            if not states or states[-1] != state:
                states.append(state)
                print(f"{time.monotonic() - started:.0f} s {state}", flush=True)
            if state == "ready":
                ready = round(time.monotonic() - start)
                break
            time.sleep(3)
        assert ready is not None, f"states seen: {states}"
        speak_start = time.monotonic()
        speak = docker("exec", NAME, "curl", "-sS", "-X", "POST", "http://localhost:8000/speak",
                       "-H", "Content-Type: application/json",
                       "-d", json.dumps({"text": TEXT, "voice": "grimaldus"}),
                       "-o", "/tmp/speech.mp3", "-w", "%{http_code} %{content_type}", timeout=900)
        speak_seconds = round(time.monotonic() - speak_start)
        copy = docker("cp", f"{NAME}:/tmp/speech.mp3", str(W / "pull-speak.mp3"), timeout=120)
        mp3 = W / "pull-speak.mp3"
        probe = subprocess.run(
            [str(FFPROBE), "-v", "error", "-show_entries", "format=format_name,duration",
             "-of", "json", str(mp3)], capture_output=True, text=True, timeout=60)
        decode = subprocess.run([str(FFMPEG), "-v", "error", "-nostdin", "-i", str(mp3), "-f", "null", "-"],
                                capture_output=True, text=True, timeout=300)
        record = {
            "image": IMAGE, "gpu": GPU, "pull_seconds": pull_seconds, "pull_digest": pull_digest,
            "repo_digests": digests, "states": states, "ready_seconds": ready,
            "request": {"method": "POST", "path": "/speak", "body": {"text": TEXT, "voice": "grimaldus"}},
            "speak": speak.stdout.strip(), "speak_seconds": speak_seconds,
            "copy_rc": copy.returncode, "bytes": mp3.stat().st_size if copy.returncode == 0 else 0,
            "ffprobe": json.loads(probe.stdout)["format"] if probe.returncode == 0 else probe.stderr,
            "decodes": decode.returncode == 0 and not decode.stderr.strip(),
            "decode_error": decode.stderr.strip(),
            "total_seconds": round(time.monotonic() - started),
        }
        OUT.write_text(json.dumps(record, indent=1))
        print(json.dumps(record, indent=1), flush=True)
    finally:
        docker("rm", "-f", NAME, timeout=120)
        removed = docker("volume", "rm", VOLUME, timeout=120)
        print("volume rm rc", removed.returncode, removed.stdout.strip(), removed.stderr.strip(), flush=True)


if __name__ == "__main__":
    main()
