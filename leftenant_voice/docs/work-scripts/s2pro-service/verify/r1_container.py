"""Verifier round 1: Docker half, image on GPU 0 in one gpu0-queue job, verifier's own texts.

Usage (inside one gpu0-queue.sh job): .venv-fish/bin/python -I wip/s2pro-service/verify/r1_container.py
The daemon publishes no port the lab session can reach, so the client runs inside the container beside
uvicorn; this script copies it in and the results out. Writes r1-container_test.json, r1-container.log
and the container MP3s.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

P = "/home/lab/workspace/private/funcraft/leftenant_voice"
VERIFY = Path(f"{P}/wip/s2pro-service/verify")
NAME = "s2pro-tts-r1"
IMAGE = "registry.nas.stellars-tech.eu:8443/konrad.jelen/leftenant-voice/s2pro-tts:0.1.0"
TEXTS = {"sentence": "The reactor hums beneath the deck and the servitors keep their vigil.",
         "paragraph": ("The reactor hums beneath the deck and the servitors keep their vigil. "
                       "Count the shells before the gate opens.")}
COMMAND = ("uvicorn app:app --app-dir /app/service --host 0.0.0.0 --port 8000 & S=$!; "
           "python /tmp/r1_container_client.py $S /tmp /tmp/r1-texts.json")


def sh(*cmd) -> subprocess.CompletedProcess:
    """Run a command and return the completed process."""
    return subprocess.run(cmd, capture_output=True, text=True)


def main() -> None:
    """Create, run, copy out and remove the container."""
    image_id = sh("docker", "image", "inspect", "--format", "{{.Id}} {{.Size}}", IMAGE).stdout.strip()
    result = {"image": IMAGE, "image_id_size": image_id}
    (VERIFY / "r1-texts.json").write_text(json.dumps(TEXTS, indent=1))
    sh("docker", "rm", "-f", NAME)
    created = sh("docker", "create", "--name", NAME, "--gpus", "device=0", "-e", "IDLE_UNLOAD_SECONDS=60",
                 "-v", "/home/lab/.cache/huggingface:/root/.cache/huggingface:ro", IMAGE, "sh", "-c", COMMAND)
    if created.returncode:
        result["docker_create_error"] = (created.stderr or created.stdout).strip()
        (VERIFY / "r1-container_test.json").write_text(json.dumps(result, indent=1))
        print(json.dumps(result, indent=1))
        sys.exit(1)
    for source, target in ((VERIFY / "r1_container_client.py", "/tmp/r1_container_client.py"),
                           (VERIFY / "r1-texts.json", "/tmp/r1-texts.json")):
        sh("docker", "cp", str(source), f"{NAME}:{target}")
    start = time.time()
    sh("docker", "start", NAME)
    wait = sh("docker", "wait", NAME)
    result["container_exit"] = wait.stdout.strip()
    result["container_seconds"] = round(time.time() - start, 1)
    for name in ("r1_container.json", "r1-container-sentence.mp3", "r1-container-paragraph.mp3",
                 "r1-container-repeat.mp3", "r1-container-reload.mp3"):
        sh("docker", "cp", f"{NAME}:/tmp/{name}", str(VERIFY / name))
    logs = sh("docker", "logs", NAME)
    (VERIFY / "r1-container.log").write_text(logs.stdout + logs.stderr)
    sh("docker", "rm", "-f", NAME)
    inner = json.loads((VERIFY / "r1_container.json").read_text()) if (VERIFY / "r1_container.json").exists() else None
    result["inner"] = inner
    (VERIFY / "r1-container_test.json").write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
