"""Docker half of step 5: run the image on GPU 0 and test it with the client inside the container.

Usage (inside one gpu0-queue.sh job): python container_test.py <image:tag>
The daemon publishes no port the lab session can reach, so the client runs inside the container beside
uvicorn; this script copies it in, waits, copies the results out. Writes container_test.json,
container.log and the three MP3s in wip/s2pro-service/.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

P = "/home/lab/workspace/private/funcraft/leftenant_voice"
OUT = f"{P}/wip/s2pro-service"
NAME = "s2pro-tts-test"
IMAGE = sys.argv[1]
CMD = "uvicorn app:app --app-dir /app/service --host 0.0.0.0 --port 8000 & S=$!; python /tmp/container_client.py $S /tmp"
result = {"image": IMAGE}


def sh(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


sh("docker", "rm", "-f", NAME)
created = sh("docker", "create", "--name", NAME, "--gpus", "device=0", "-e", "IDLE_UNLOAD_SECONDS=60",
             "-v", "/home/lab/.cache/huggingface:/root/.cache/huggingface:ro", IMAGE, "sh", "-c", CMD)
if created.returncode:
    result["docker_create_error"] = (created.stderr or created.stdout).strip()
    Path(f"{OUT}/container_test.json").write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))
    sys.exit(1)
for source, target in ((f"{OUT}/container_client.py", "/tmp/container_client.py"),
                       (f"{P}/tmp/workflows/ming-status/status-plain.txt", "/tmp/status-plain.txt")):
    sh("docker", "cp", source, f"{NAME}:{target}")
start = time.time()
sh("docker", "start", NAME)
wait = sh("docker", "wait", NAME)
result["container_exit"] = wait.stdout.strip()
result["container_seconds"] = round(time.time() - start, 1)
for f in ("container_test.json", "container-sentence.mp3", "container-paragraph.mp3", "container-third.mp3"):
    sh("docker", "cp", f"{NAME}:/tmp/{f}", f"{OUT}/{f}")
logs = sh("docker", "logs", NAME)
Path(f"{OUT}/container.log").write_text(logs.stdout + logs.stderr)
sh("docker", "rm", "-f", NAME)
inner = Path(f"{OUT}/container_test.json")
result.update(json.loads(inner.read_text()) if inner.exists() else {"error": "the client wrote no result"})
inner.write_text(json.dumps(result, indent=1))
print(json.dumps(result, indent=1))
