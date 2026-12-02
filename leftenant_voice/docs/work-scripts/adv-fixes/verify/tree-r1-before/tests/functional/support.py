"""Helpers for the functional suite: boot the real service and talk to it over HTTP and Docker."""
import json
import shutil
import socket
import subprocess
import time
from pathlib import Path

import httpx

PROJECT = Path(__file__).resolve().parents[2]
PYTHON = PROJECT / ".venv-fish/bin/python"
W = PROJECT / "tmp/workflows/goal-trackers"
LOG_DIR = W / "logs"
VERSION = (PROJECT / "service/VERSION").read_text().strip()
IMAGE = f"registry.nas.stellars-tech.eu:8443/konrad.jelen/leftenant-voice/s2pro-tts:{VERSION}"
CONTAINER = "s2pro-functional-test"
NO_NETWORK_CONTAINER = "s2pro-functional-test-empty"
COLD_VOLUME = "s2pro-hf-functional"
EMPTY_VOLUME = "s2pro-hf-functional-empty"


def _ffmpeg_dir() -> str | None:
    """A folder holding ffmpeg and ffprobe the tests can name directly; None when PATH has both.

    This workstation has no system ffmpeg; the earlier service check built a copy in wip/. A host with
    ffmpeg on PATH needs nothing.
    """
    if shutil.which("ffmpeg") and shutil.which("ffprobe"):
        return None
    local = PROJECT / "wip/s2pro-service/verify/bin"
    if (local / "ffmpeg").is_file() and (local / "ffprobe").is_file():
        return str(local)
    raise RuntimeError("ffmpeg and ffprobe are not on PATH and wip/s2pro-service/verify/bin has no copy")


FFMPEG_DIR = _ffmpeg_dir()


def tool(name: str) -> str:
    """The ffmpeg or ffprobe command to run: its bare name on PATH, else the local copy."""
    return name if FFMPEG_DIR is None else str(Path(FFMPEG_DIR) / name)


def free_port() -> int:
    """A TCP port that is free on the loopback interface right now."""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def wait_for(check, timeout: float, description: str, interval: float = 1.0):
    """Call `check` until it returns something true, or fail naming what never happened."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            result = check()
        except (httpx.HTTPError, OSError):
            result = None
        if result:
            return result
        time.sleep(interval)
    raise AssertionError(f"timed out after {timeout:.0f} s waiting for {description}")


def get_json(url: str, timeout: float = 30) -> dict:
    """GET `url` and decode its JSON body."""
    return httpx.get(url, timeout=timeout).json()


def post_speak(base: str, body: dict, timeout: float = 240) -> httpx.Response:
    """POST /speak and return the response; the model may load or speak for a minute."""
    return httpx.post(f"{base}/speak", json=body, timeout=timeout)


def docker(*args: str, timeout: float = 120) -> subprocess.CompletedProcess:
    """Run one Docker CLI command and return its result."""
    return subprocess.run(["docker", *args], capture_output=True, text=True, timeout=timeout)


def container_health(name: str = CONTAINER) -> dict | None:
    """The service's /health body from inside the test container, or None while it does not answer."""
    result = docker("exec", name, "curl", "-fsS", "http://localhost:8000/health", timeout=30)
    if result.returncode != 0:
        return None
    return json.loads(result.stdout)


def container_speak(body: str, out: str | None = None,
                    name: str = CONTAINER) -> subprocess.CompletedProcess:
    """POST /speak from inside the test container, with the response file and status on stdout."""
    args = ["exec", name, "curl", "-sS", "-X", "POST", "http://localhost:8000/speak",
            "-H", "Content-Type: application/json", "-d", body]
    if out:
        args += ["-o", out]
    args += ["-w", "%{http_code} %{content_type}"]
    return docker(*args, timeout=900)


def container_logs(name: str = CONTAINER) -> str:
    """Everything the container wrote to stdout and stderr."""
    result = docker("logs", name)
    return result.stdout + result.stderr
