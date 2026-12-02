"""Verifier's Docker half: run the image on GPU 0 and test it with a client inside the container.

Usage (inside one gpu0-queue.sh job): python -I wip/s2pro-service/verify/verify_container.py
The daemon publishes no port the lab session can reach, so the client runs beside uvicorn in the container.
Writes verify/container_test_verifier.json, verify/container.log and the container MP3s.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

P = "/home/lab/workspace/private/funcraft/leftenant_voice"
VERIFY = Path(f"{P}/wip/s2pro-service/verify")
NAME = "s2pro-tts-verify"
IMAGE = "registry.nas.stellars-tech.eu:8443/konrad.jelen/leftenant-voice/s2pro-tts:0.1.0"
TEXTS = {"sentence": "The gate is sealed and the watch does not sleep.",
         "paragraph": ("The gate is sealed and the watch does not sleep. "
                       "Report to the armoury that the lamps are lit and the oil is counted.")}
COMMAND = ("uvicorn app:app --app-dir /app/service --host 0.0.0.0 --port 8000 & S=$!; "
           "python /tmp/verify_container_client.py $S /tmp /tmp/verify-texts.json")
result = {"image": IMAGE}


def sh(*cmd) -> subprocess.CompletedProcess:
    """Run a command and return the completed process."""
    return subprocess.run(cmd, capture_output=True, text=True)


def main() -> None:
    """Create, run and copy out."""
    image_id = sh("docker", "image", "inspect", "--format", "{{.Id}} {{.Size}}", IMAGE).stdout.strip()
    result["image_id_size"] = image_id
    (VERIFY / "verify-texts.json").write_text(json.dumps(TEXTS, indent=1))
    sh("docker", "rm", "-f", NAME)
    created = sh("docker", "create", "--name", NAME, "--gpus", "device=0", "-e", "IDLE_UNLOAD_SECONDS=60",
                 "-v", "/home/lab/.cache/huggingface:/root/.cache/huggingface:ro", IMAGE, "sh", "-c", COMMAND)
    if created.returncode:
        result["docker_create_error"] = (created.stderr or created.stdout).strip()
        (VERIFY / "container_test_verifier.json").write_text(json.dumps(result, indent=1))
        print(json.dumps(result, indent=1))
        sys.exit(1)
    for source, target in ((VERIFY / "verify_container_client.py", "/tmp/verify_container_client.py"),
                           (VERIFY / "verify-texts.json", "/tmp/verify-texts.json")):
        sh("docker", "cp", str(source), f"{NAME}:{target}")
    start = time.time()
    sh("docker", "start", NAME)
    wait = sh("docker", "wait", NAME)
    result["container_exit"] = wait.stdout.strip()
    result["container_seconds"] = round(time.time() - start, 1)
    for name in ("verify_container.json", "container-sentence.mp3", "container-paragraph.mp3", "container-reload.mp3"):
        sh("docker", "cp", f"{NAME}:/tmp/{name}", str(VERIFY / name))
    logs = sh("docker", "logs", NAME)
    (VERIFY / "container.log").write_text(logs.stdout + logs.stderr)
    sh("docker", "rm", "-f", NAME)
    inner = json.loads((VERIFY / "verify_container.json").read_text()) if (VERIFY / "verify_container.json").exists() else None
    result["inner"] = inner
    (VERIFY / "container_test_verifier.json").write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
