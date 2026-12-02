"""Verifier HTTP checks against the booted service; writes a JSON summary, never a token."""
import json
import subprocess
import sys
import uuid
from pathlib import Path

import httpx

P = Path("/home/lab/workspace/private/funcraft/leftenant_voice")
V = P / "wip/webapp/verify"
port = int((V / "port").read_text())
base = f"http://127.0.0.1:{port}"
ids = ("service-status", "token-form", "token-input", "token-state", "engine-select",
       "voice-select", "upload-form", "upload-name", "upload-text", "upload-file",
       "uploaded-list", "speak-form", "speak-text", "speak-button", "player", "message")
report = {}

page = httpx.get(f"{base}/", timeout=30)
report["GET /"] = {"status": page.status_code,
                   "content_type": page.headers.get("content-type"),
                   "all_ids_present": all(f'id="{element}"' in page.text for element in ids),
                   "bytes": len(page.content)}

settings = httpx.get(f"{base}/settings", timeout=30).json()
report["GET /settings"] = settings

token = f"hf_{uuid.uuid4().hex}"
r = httpx.post(f"{base}/settings/hf-token", json={"token": token}, timeout=30)
report["POST token"] = {"status": r.status_code, "body": r.json(),
                        "token_in_set_body": token in r.text,
                        "settings_true": httpx.get(f"{base}/settings").json()["hf_token_set"]}
r = httpx.post(f"{base}/settings/hf-token", json={"token": ""}, timeout=30)
report["POST clear"] = {"status": r.status_code, "body": r.json(),
                        "token_in_clear_body": token in r.text,
                        "settings_false": httpx.get(f"{base}/settings").json()["hf_token_set"] is False}

name = "verify-upload"
wav = (P / "service/voices/grimaldus.wav").read_bytes()
text = (P / "service/voices/grimaldus.txt").read_text()
r = httpx.post(f"{base}/voices", data={"name": name, "text": text},
               files={"file": ("reference.wav", wav, "audio/wav")}, timeout=120)
report["POST /voices"] = {"status": r.status_code, "body": r.json(),
                          "wav_on_disk": (V / "voices" / f"{name}.wav").is_file(),
                          "txt_on_disk": (V / "voices" / f"{name}.txt").is_file()}
voices = httpx.get(f"{base}/voices", timeout=30).json()
report["GET /voices"] = {"uploaded": voices["uploaded"],
                         "in_s2pro": name in voices["voices"].get("s2pro", []),
                         "grimaldus_uploaded": "grimaldus" in voices["uploaded"]}

sentence = "Brothers, we stand upon the wall and we do not yield."
r = httpx.post(f"{base}/speak", json={"text": sentence, "voice": name, "engine": "s2pro"}, timeout=900)
out = V / "uploaded-speak.mp3"
out.write_bytes(r.content)
probe = subprocess.run([str(P / "wip/s2pro-service/verify/bin/ffprobe"), "-v", "error",
                        "-show_entries", "format=format_name,duration,size",
                        "-of", "json", str(out)], capture_output=True, text=True, check=True)
fmt = json.loads(probe.stdout)["format"]
report["POST /speak"] = {"status": r.status_code, "content_type": r.headers.get("content-type"),
                         "bytes": len(r.content), "ffprobe": fmt}

r = httpx.delete(f"{base}/voices/{name}", timeout=30)
after = httpx.get(f"{base}/voices", timeout=30).json()
report["DELETE uploaded"] = {"status": r.status_code, "body": r.json(),
                             "wav_gone": not (V / "voices" / f"{name}.wav").exists(),
                             "txt_gone": not (V / "voices" / f"{name}.txt").exists(),
                             "still_listed": name in after["voices"].get("s2pro", [])}
report["DELETE bundled"] = {"status": httpx.delete(f"{base}/voices/grimaldus", timeout=30).status_code}
report["DELETE unknown"] = {"status": httpx.delete(f"{base}/voices/nobody", timeout=30).status_code}

print(json.dumps(report, indent=1))
(V / "http-check.json").write_text(json.dumps(report, indent=1) + "\n")
sys.exit(0 if (page.status_code == 200 and report["POST /speak"]["status"] == 200
               and "mp3" in fmt["format_name"]) else 1)
