"""Independent verification of the auth behaviour over HTTP: boots, sessions, tokens, access table.

Writes only wip/auth/verify/report-http.json. Never writes a password or a token into a report or a log.
"""
import base64
import json
import os
import shutil
import signal
import socket
import stat
import struct
import subprocess
import sys
import time
import uuid
import wave
from pathlib import Path

import httpx

PROJECT = Path("/home/lab/workspace/private/funcraft/leftenant_voice")
HERE = PROJECT / "wip/auth/verify"
RUN = HERE / "run-http"
LOGS = HERE / "logs"
PYTHON = PROJECT / ".venv-fish/bin/python"
SERVICE_VOICES = PROJECT / "service/voices"

PASSWORD = "verify-" + uuid.uuid4().hex[:16]
OTHER_PASSWORD = "verify-other-" + uuid.uuid4().hex[:16]
M = {}


def record(key, value):
    M[key] = value
    print(f"{key}={value}", flush=True)


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def base_env() -> dict:
    env = os.environ.copy()
    env.update({
        "PYTHONPATH": f"{PROJECT}/service:{PROJECT}/src/fish:{PROJECT}/src",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUNBUFFERED": "1",
        "CUDA_VISIBLE_DEVICES": "",
        "ENGINE": "s2pro",
        "IDLE_UNLOAD_SECONDS": "3600",
        "MAX_TEXT_CHARS": "3000",
        "HF_HOME": str(RUN / "hf"),
        "HF_HUB_OFFLINE": "1",
        "VOICES_DIR": str(RUN / "voices"),
        "SEED_VOICES_DIR": str(SERVICE_VOICES),
        "TOKENS_FILE": str(RUN / "tokens.json"),
        "S2PRO_PASSWORD_FILE": str(RUN / "password.txt"),
    })
    env.pop("S2PRO_PASSWORD", None)
    return env


def start(extra: dict, log_name: str):
    port = free_port()
    env = base_env()
    for key, value in extra.items():
        if value is None:
            env.pop(key, None)
        else:
            env[key] = value
    log = (LOGS / log_name).open("w")
    proc = subprocess.Popen(
        [str(PYTHON), "-m", "uvicorn", "app:app", "--app-dir", "service",
         "--host", "127.0.0.1", "--port", str(port)],
        cwd=PROJECT, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    base = f"http://127.0.0.1:{port}"
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            log.close()
            return proc, base, False
        try:
            if httpx.get(f"{base}/health", timeout=2).status_code == 200:
                return proc, base, True
        except httpx.HTTPError:
            pass
        time.sleep(0.5)
    stop(proc)
    log.close()
    return proc, base, False


def stop(proc):
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    try:
        proc.wait(timeout=30)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.wait()


def wait_exit(extra: dict, log_name: str):
    """Start a boot that must refuse to start; return (returncode, log text)."""
    proc, _, up = start(extra, log_name)
    if up:
        stop(proc)
        return None, ""
    try:
        code = proc.wait(timeout=120)
    except subprocess.TimeoutExpired:
        stop(proc)
        code = -1
    return code, (LOGS / log_name).read_text(errors="replace")


def write_wav(path: Path, seconds: float = 4.0, rate: int = 16000):
    frames = int(seconds * rate)
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes(struct.pack("<" + "h" * frames, *([0] * frames)))


def cookie_value(client: httpx.Client) -> str:
    return client.cookies.get("sid") or ""


def main():
    for folder in (RUN, LOGS):
        folder.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(RUN, ignore_errors=True)
    RUN.mkdir(parents=True)
    (RUN / "hf").mkdir()

    (RUN / "password.txt").write_bytes(PASSWORD.encode() + b"\r\nsecond line ignored\n")
    write_wav(RUN / "reference.wav")

    # ---- Boot A: full auth behaviour -------------------------------------------------
    proc, base, up = start({}, "boot-a.log")
    record("boot_a_up", up)
    if not up:
        stop(proc)
        (HERE / "report-http.json").write_text(json.dumps({"error": "boot A failed", "M": M}, indent=2))
        sys.exit(1)
    try:
        anon = httpx.Client(timeout=30)
        # public row
        record("public_root_status", anon.get(f"{base}/").status_code)
        health = anon.get(f"{base}/health")
        record("public_health_status", health.status_code)
        record("public_health_status_body", health.json().get("status"))
        record("public_session_status", anon.get(f"{base}/session").status_code)
        record("public_session_false", anon.get(f"{base}/session").json() == {"authenticated": False})
        record("login_wrong_status", anon.post(f"{base}/login", json={"password": "wrong"}).status_code)
        record("login_empty_status", anon.post(f"{base}/login", json={"password": ""}).status_code)

        # password file: first line with CR removed, second line ignored
        login = anon.post(f"{base}/login", json={"password": PASSWORD + "\nsecond line ignored"})
        record("login_with_second_line_status", login.status_code)
        session = httpx.Client(timeout=30)
        login_ok = session.post(f"{base}/login", json={"password": PASSWORD})
        record("login_right_status", login_ok.status_code)
        set_cookie = login_ok.headers.get("set-cookie", "")
        lowered = set_cookie.lower()
        record("cookie_sid_present", "sid=" in lowered)
        record("cookie_httponly", "httponly" in lowered)
        record("cookie_samesite_strict", "samesite=strict" in lowered)
        record("cookie_path_root", "path=/" in lowered)
        record("cookie_max_age_43200", "max-age=43200" in lowered)
        record("session_true_after_login", session.get(f"{base}/session").json() == {"authenticated": True})
        sid = cookie_value(session)
        record("sid_length", len(sid))
        keeper = httpx.Client(timeout=30)
        record("keeper_login_status", keeper.post(f"{base}/login", json={"password": PASSWORD}).status_code)
        keeper_sid = cookie_value(keeper)

        # session-only row: 401 without credentials
        protected_anon = {
            "GET /settings": anon.get(f"{base}/settings"),
            "POST /settings/hf-token": anon.post(f"{base}/settings/hf-token", json={"token": "x"}),
            "GET /tokens": anon.get(f"{base}/tokens"),
            "POST /tokens": anon.post(f"{base}/tokens", json={"name": "anon"}),
            "DELETE /tokens/x": anon.delete(f"{base}/tokens/x"),
            "POST /logout": anon.post(f"{base}/logout"),
        }
        record("session_only_401_without_credentials",
               {name: response.status_code for name, response in protected_anon.items()})

        # session-or-Bearer row: 401 without credentials
        protected_anon_bearer = {
            "GET /voices": anon.get(f"{base}/voices"),
            "POST /speak": anon.post(f"{base}/speak", json={"text": "hello", "voice": "grimaldus"}),
            "POST /voices": anon.post(f"{base}/voices",
                                      data={"name": "anonvoice", "text": "x"},
                                      files={"file": ("a.wav", b"", "audio/wav")}),
            "DELETE /voices/x": anon.delete(f"{base}/voices/x"),
        }
        record("session_or_bearer_401_without_credentials",
               {name: response.status_code for name, response in protected_anon_bearer.items()})

        # session works on every session-only endpoint
        record("session_settings_status", session.get(f"{base}/settings").status_code)
        settings_body = session.get(f"{base}/settings").json()
        record("session_settings_keys",
               sorted(settings_body.keys()))
        record("session_set_hf_token_status",
               session.post(f"{base}/settings/hf-token", json={"token": "verify-hf"}).status_code)
        record("session_clear_hf_token_status",
               session.post(f"{base}/settings/hf-token", json={"token": ""}).status_code)

        # session works on the session-or-Bearer row
        record("session_voices_status", session.get(f"{base}/voices").status_code)
        voices_body = session.get(f"{base}/voices").json()
        record("session_voices_has_grimaldus", "grimaldus" in voices_body.get("voices", {}).get("s2pro", []))
        upload = session.post(f"{base}/voices", data={"name": "verifyvoice", "text": "verification reference"},
                              files={"file": ("reference.wav", (RUN / "reference.wav").read_bytes(), "audio/wav")})
        record("session_upload_status", upload.status_code)
        record("session_delete_uploaded_status", session.delete(f"{base}/voices/verifyvoice").status_code)
        speak = session.post(f"{base}/speak", json={"text": "The wall holds.", "voice": "grimaldus"}, timeout=120)
        record("session_speak_status", speak.status_code)
        record("session_speak_not_401", speak.status_code != 401)
        record("speak_auth_passed_engine_failed",
               speak.status_code == 500 and "could not be loaded" in speak.text)
        state = None
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            state = anon.get(f"{base}/health").json().get("state")
            if state == "error":
                break
            time.sleep(0.5)
        record("health_engine_state", state)

        # token create, shown once
        created = session.post(f"{base}/tokens", json={"name": "verifytoken"})
        record("token_create_status", created.status_code)
        created_body = created.json()
        token = created_body.get("token", "")
        prefix = created_body.get("prefix", "")
        record("token_body_keys", sorted(created_body.keys()))
        record("token_plaintext_prefix", token.startswith("vtts_"))
        record("token_length_48", len(token) == 48)
        record("token_prefix_is_8_random_chars", len(prefix) == 8 and token[5:13] == prefix)
        record("token_created_value_present", bool(created_body.get("created")))
        record("token_duplicate_status", session.post(f"{base}/tokens", json={"name": "verifytoken"}).status_code)
        record("token_bad_name_status", session.post(f"{base}/tokens", json={"name": "Bad Name"}).status_code)
        listed = session.get(f"{base}/tokens")
        listed_text = listed.text
        listed_body = listed.json()
        record("token_list_status", listed.status_code)
        token_items = listed_body.get("tokens", [])
        record("token_list_has_name_prefix_created",
               bool(token_items) and sorted(token_items[0].keys()) == ["created", "name", "prefix"])
        record("token_list_omits_token", token not in listed_text and "hash" not in listed_text
               and "salt" not in listed_text)

        store = RUN / "tokens.json"
        data = store.read_bytes()
        store_body = json.loads(data)
        record("store_keys", sorted(store_body.keys()))
        record("store_version_1", store_body.get("version") == 1)
        record("store_mode_600", stat.S_IMODE(store.stat().st_mode) == 0o600)
        record("store_has_no_token", token.encode() not in data)
        record("store_has_no_prefix", prefix.encode() not in data)
        record("store_has_no_password", PASSWORD.encode() not in data)
        record("store_ciphertext_not_plaintext", b'"tokens"' not in data)
        record("store_ciphertext_length", len(base64.b64decode(store_body["ciphertext"])))

        # Bearer row
        bearer = {"Authorization": f"Bearer {token}"}
        record("bearer_voices_status", anon.get(f"{base}/voices", headers=bearer).status_code)
        bearer_speak = anon.post(f"{base}/speak", json={"text": "The wall holds.", "voice": "grimaldus"},
                                 headers=bearer, timeout=120)
        record("bearer_speak_status", bearer_speak.status_code)
        record("bearer_speak_not_401", bearer_speak.status_code != 401)
        bearer_upload = anon.post(f"{base}/voices", data={"name": "bearervoice", "text": "bearer reference"},
                                  files={"file": ("reference.wav", (RUN / "reference.wav").read_bytes(), "audio/wav")},
                                  headers=bearer)
        record("bearer_upload_status", bearer_upload.status_code)
        record("bearer_delete_uploaded_status", anon.delete(f"{base}/voices/bearervoice", headers=bearer).status_code)
        record("bearer_settings_status", anon.get(f"{base}/settings", headers=bearer).status_code)
        record("bearer_set_hf_token_status",
               anon.post(f"{base}/settings/hf-token", json={"token": "x"}, headers=bearer).status_code)
        record("bearer_list_tokens_status", anon.get(f"{base}/tokens", headers=bearer).status_code)
        record("bearer_create_token_status",
               anon.post(f"{base}/tokens", json={"name": "bearerx"}, headers=bearer).status_code)
        record("bearer_delete_token_status", anon.delete(f"{base}/tokens/x", headers=bearer).status_code)
        record("bearer_unknown_status",
               anon.get(f"{base}/voices", headers={"Authorization": "Bearer vtts_unknown"}).status_code)
        record("forged_session_status", anon.get(f"{base}/voices", cookies={"sid": "forged"}).status_code)

        # logout
        logout = session.post(f"{base}/logout")
        record("logout_status", logout.status_code)
        record("logout_clears_cookie", "max-age=0" in logout.headers.get("set-cookie", "").lower())
        record("session_false_after_logout", session.get(f"{base}/session").json() == {"authenticated": False})
        record("old_sid_refused_after_logout",
               anon.get(f"{base}/voices", cookies={"sid": sid}).status_code)
    finally:
        stop(proc)

    # ---- Boot B: same password, token persists ---------------------------------------
    proc, base, up = start({}, "boot-b.log")
    record("boot_b_up", up)
    if not up:
        stop(proc)
        (HERE / "report-http.json").write_text(json.dumps({"error": "boot B failed", "M": M}, indent=2))
        sys.exit(1)
    try:
        previous = httpx.Client(timeout=30, cookies={"sid": keeper_sid})
        record("session_ends_on_restart", previous.get(f"{base}/session").json() == {"authenticated": False})
        login = httpx.Client(timeout=30)
        record("boot_b_login_status", login.post(f"{base}/login", json={"password": PASSWORD}).status_code)
        listed = login.get(f"{base}/tokens").json()["tokens"]
        record("token_survives_restart", [item["name"] for item in listed] == ["verifytoken"])
        record("token_prefix_survives_restart", listed and listed[0]["prefix"] == prefix)
        record("token_created_survives_restart", listed and listed[0]["created"] == created_body.get("created"))
        anon_b = httpx.Client(timeout=30)
        record("bearer_works_after_restart",
               anon_b.get(f"{base}/voices", headers={"Authorization": f"Bearer {token}"}).status_code)
        deleted = login.delete(f"{base}/tokens/verifytoken")
        record("token_delete_status", deleted.status_code)
        record("token_delete_body", deleted.json())
        record("bearer_revoked_401",
               anon_b.get(f"{base}/voices", headers={"Authorization": f"Bearer {token}"}).status_code)
        record("token_list_empty_after_delete", login.get(f"{base}/tokens").json() == {"tokens": []})
    finally:
        stop(proc)

    # ---- Refusal boots ---------------------------------------------------------------
    other_file = RUN / "other-password.txt"
    other_file.write_bytes(OTHER_PASSWORD.encode() + b"\n")
    code, text = wait_exit({"S2PRO_PASSWORD_FILE": str(other_file)}, "boot-wrong-password.log")
    record("wrong_password_exit_code", code)
    record("wrong_password_message",
           "the token store cannot be decrypted with the configured password" in text
           and str(RUN / "tokens.json") in text)
    other_file.unlink()

    code, text = wait_exit({"S2PRO_PASSWORD_FILE": None, "S2PRO_PASSWORD": None}, "boot-no-password.log")
    record("no_password_exit_code", code)
    record("no_password_message",
           "no password: set S2PRO_PASSWORD_FILE or S2PRO_PASSWORD" in text)

    code, text = wait_exit({"S2PRO_PASSWORD_FILE": None, "S2PRO_PASSWORD": ""}, "boot-empty-env.log")
    record("empty_env_exit_code", code)
    record("empty_env_message",
           "no password: set S2PRO_PASSWORD_FILE or S2PRO_PASSWORD" in text)

    empty_file = RUN / "empty-password.txt"
    empty_file.write_bytes(b"\n")
    code, text = wait_exit({"S2PRO_PASSWORD_FILE": str(empty_file)}, "boot-empty-file.log")
    record("empty_file_exit_code", code)
    record("empty_file_message",
           "no password: set S2PRO_PASSWORD_FILE or S2PRO_PASSWORD" in text)
    empty_file.unlink()

    # ---- Cleanup of secret material ---------------------------------------------------
    (RUN / "password.txt").unlink(missing_ok=True)
    report = {"measurements": M}
    (HERE / "report-http.json").write_text(json.dumps(report, indent=2) + "\n")
    print("wrote report-http.json", flush=True)


if __name__ == "__main__":
    main()
