"""Create the private GitLab project konrad.jelen/leftenant-voice if the API answers 404.

The token is read from stdin, never from argv or the environment, and is never written to a file.
Usage: jupyterlab-passkey vault get gitlab/api | python3 -I gitlab_project.py
Writes W/gitlab-project.json.
"""
import json
import ssl
import sys
import urllib.error
import urllib.request
from pathlib import Path

W = Path("/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/release")
GL = "https://gitlab.nas.stellars-tech.eu:8443/api/v4"
PROJECT = "konrad.jelen/leftenant-voice"


def call(token: str, method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
    """One GitLab API call; returns the HTTP status and the parsed JSON body."""
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(
        GL + path, data=data, method=method,
        headers={"PRIVATE-TOKEN": token, "Content-Type": "application/json"})
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    try:
        with urllib.request.urlopen(request, context=context, timeout=60) as answer:
            return answer.status, json.loads(answer.read() or b"{}")
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read() or b"{}")


def main() -> None:
    """Look the project up; create it privately when the lookup is 404; record the result."""
    token = sys.stdin.readline().strip()
    if not token:
        raise SystemExit("no token on stdin")
    encoded = PROJECT.replace("/", "%2F")
    status, found = call(token, "GET", f"/projects/{encoded}")
    record = {"lookup_status": status, "project": PROJECT}
    if status == 200:
        record.update(created=False, path_with_namespace=found["path_with_namespace"],
                      visibility=found["visibility"], web_url=found["web_url"])
    elif status == 404:
        created_status, created = call(token, "POST", "/projects", {
            "name": "leftenant-voice", "path": "leftenant-voice", "visibility": "private",
            "description": "S2 Pro text-to-MP3 service image registry project"})
        record["create_status"] = created_status
        if created_status in (200, 201):
            record.update(created=True, path_with_namespace=created["path_with_namespace"],
                          visibility=created["visibility"], web_url=created["web_url"])
        else:
            record["error"] = created
    else:
        record["error"] = found
    (W / "gitlab-project.json").write_text(json.dumps(record, indent=1))
    print(json.dumps(record, indent=1))
    if "error" in record or status not in (200, 404):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
