"""Write tmp/workflows/release/verify-r0.json from the independent verification results."""
import json
from pathlib import Path

W = Path("/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/release")
CHECKPOINT = (
    "Release 0.2.0 fails on one brief bar: the capped reproduction's paragraph 2 level range is 1.76 dB "
    "from the MP3 (the stage reports 1.8) and 1.63 dB from the renderer's own piece levels, above the "
    "accepted 1.5 dB per paragraph; hiss.json returns ok with the breach stated. Every other measured bar "
    "passes: duration 95.76 s vs 95.62 s (+0.15 %), WER 0.0043, ECAPA 0.778 vs 0.782 (own highest, next "
    "dijkstra 0.376), hiss rise 3.00 dB where the earlier worst was 6.9 dB. service/VERSION is 0.2.0; the "
    "registry manifest digest for 0.2.0 and latest is sha256:d334ef340da3d3ad4a51d3f19972107eb55980dd9e098a1"
    "dab9415463720398a and matches the push, the pull and the pulled image; the pulled image served a playable "
    "mp3 (3.657 s) with WER 0.0, byte-identical to the fresh native and container MP3s. pm-tools check --strict "
    "is clean and all 43 criteria and 4 defects are closed, but ACC-RENDER-12/13 are closed on pre-cap evidence "
    "the capped renderer no longer meets, ACC-IMAGE-39's text and test are stale and its command fails, and the "
    "Docker 31/36 evidence names 0.1.0 although both pass on 0.2.0 in my re-runs. make test 40 passed and make "
    "test-functional 14 passed, leaving no test container, volume or process; the release window changed only "
    "docs/acc-crit through pm-tools and made no commit; a 3,642-file scan finds no token now, but docker login "
    "wrote it to ~/.docker/config.json during the release before logout removed it."
)

MEASUREMENTS = [
    "Gain cap: `grep -n 'MAX_BOOST_DB' src/fish/speak_s2pro.py` gives line 36 `MAX_BOOST_DB = 3.0` and line 89 "
    "`gain = min(goal - level, MAX_BOOST_DB)` (a negative gain passes unchanged); "
    "`PYTHONPATH=service:src/fish:src .venv-fish/bin/python -m pytest tests/unit/test_level_join.py -q` gives "
    "5 passed, including test_level_and_join_caps_a_positive_gain_but_not_an_attenuation.",
    "Reproduction vs winner from a fresh Nemotron and ECAPA run "
    "(`tmp/workflows/gpu-queue.sh 63000 bash -c 'cd /home/lab/workspace/private/funcraft/leftenant_voice && "
    ".venv-tools/bin/python -I src/fish/asr_words.py \"$CUDA_VISIBLE_DEVICES\" "
    "wip/release/verify/asr-fresh.json out/trial/status-grimaldus-s2pro-fixed.mp3 "
    "tmp/workflows/release/hiss-repro.mp3'`; then `.venv-tools/bin/python -I "
    "wip/release/verify/measure_verify.py`): duration 95.76 vs 95.62 s (+0.15 %, bar 2 %), WER 0.0043 (bar "
    "0.02), ECAPA 0.778 vs 0.782 (0.004 below, within 0.03; own highest, next dijkstra 0.376), peak 0.8367, "
    "longest in-paragraph pause 0.54 s, paragraph ranges 0.0/1.76/0.09/0.15/0.09 dB, file range 1.80 dB.",
    "Hiss: `.venv-tools/bin/python -I wip/release/verify/measure_verify.py` gives the quietest sentence "
    "(paragraph 2) at -23.20 dBFS against its four paragraph mates at -21.50/-21.44/-21.56/-21.54, so the "
    "uncapped gain was about 4.76 dB and the applied gain 3.00 dB; `cat tmp/workflows/release/hiss-measure.json` "
    "gives the renderer's own piece measure: wanted +4.63 dB, applied +3.00, 10th percentile -61.13 -> -58.13 "
    "dBFS (rise 3.00; 5th percentile also 3.00), earlier worst 6.9 dB.",
    "DEF-SERVE-4-HISS closed through pm-tools: `pm-tools list | grep DEF-SERVE-4-HISS` reports closed, and "
    "`grep -n 'DEF-SERVE-4-HISS' -A4 docs/defects-leftenant-voice.md` shows the cap, the re-render measures and "
    "the unit test as evidence.",
    "pm-tools: `pm-tools check docs --strict` gives 0 error(s), 0 warning(s); `pm-tools report` gives 0 open / "
    "43 closed criteria and `pm-tools report docs/defects-leftenant-voice.md` gives 0 open / 4 closed defects; "
    "`grep -c '^- \\[ \\]' docs/*.md` gives 0 and 0.",
    "Version: `cat service/VERSION` gives 0.2.0; `grep '^VERSION=' service/.env service/.env.example` gives "
    "0.2.0 both; `cmp -s service/.env service/.env.example` exits 0.",
    "Registry: `docker manifest inspect --insecure --verbose "
    "registry.nas.stellars-tech.eu:8443/konrad.jelen/leftenant-voice/s2pro-tts:0.2.0` and `:latest` both give "
    "Descriptor.digest sha256:d334ef340da3d3ad4a51d3f19972107eb55980dd9e098a1dab9415463720398a, size 4521; "
    "`cat tmp/workflows/release/release-digests.json` shows pushed=pulled=latest, match true; "
    "`docker pull ...:0.2.0` prints the same Digest.",
    "Pulled image serves a playable MP3: `wip/s2pro-service/verify/bin/ffprobe -v error -show_entries "
    "format=format_name,duration tmp/workflows/release/pull-speak.mp3` gives mp3 3.657143; "
    "`wip/s2pro-service/verify/bin/ffmpeg -v error -i tmp/workflows/release/pull-speak.mp3 -f null -` exits 0; "
    "the fresh Nemotron WER is 0.0 (`wip/release/verify/measure-verify.json`); its sha256 2e84faf8... equals "
    "the fresh functional-native and functional-container MP3s.",
    "Image content: `IMG=registry.nas.stellars-tech.eu:8443/konrad.jelen/leftenant-voice/s2pro-tts:0.2.0; "
    "docker run --rm --entrypoint sha256sum $IMG /app/src/audio_out.py /app/src/speak_text.py "
    "/app/src/fish/speak_s2pro.py /app/service/app.py /app/service/auk_worker.py /app/service/engine.py "
    "/app/service/engine_auk.py /app/service/engine_s2pro.py /app/service/registry.py` matches the host for all "
    "nine; `docker run --rm --entrypoint cat $IMG /app/src/fish/speak_s2pro.py | grep MAX_BOOST_DB` gives 3.0; "
    "`docker image inspect $IMG --format '{{json .Config.Env}}'` lists VOICES_DIR=/app/voices, ENGINE=s2pro, "
    "IDLE_UNLOAD_SECONDS=3600, MAX_TEXT_CHARS=3000; `docker run --rm $IMG` (no -e) prints them and "
    "`-e IDLE_UNLOAD_SECONDS=10 MAX_TEXT_CHARS=2000` overrides; the image was built 2026-11-09T12:00:41Z in "
    "107 s (`tmp/workflows/post-review/docker-build.log`).",
    "Suites: `make test` gives 40 passed in 20.40 s (`wip/release/verify/test-r0.log`); `make test-functional` "
    "gives 14 passed in 942.89 s (`wip/release/verify/test-functional-r0.log`); afterward `docker ps -a` has no "
    "test container, `docker volume ls` has no s2pro-hf-functional or -empty volume, and the native PID is gone.",
    "Compose on 0.2.0: `tmp/workflows/gpu-queue.sh 20000 .venv-tools/bin/python -I "
    "wip/release/verify/verify_compose_020.py` gives states down/loading/ready, ready 269 s, POST /speak 200 "
    "audio/mpeg, 79781 bytes, ffprobe mp3 6.896 s, down rc 0 (`wip/release/verify/compose-0.2.0.json`); the "
    "MP3 sha256 f77b5d35... equals the recorded compose-speak.mp3. The 0.2.0 fresh-volume start is the "
    "functional suite's cold record: `cat tmp/workflows/goal-trackers/logs/functional-container-cold.json` -> "
    "downloading/loading/ready, 443 s, 165 s download, 11012039247 bytes.",
    "Keepalive on 0.2.0: `tmp/workflows/gpu-queue.sh 20000 .venv-tools/bin/python -I "
    "wip/release/verify/verify_keepalive_020.py` gives ready 269 s, unloaded 9 s later (/health loaded false, "
    "seconds_until_unload null, engine null), the next /speak 200 audio/mpeg in 281 s, 47649 bytes, mp3 3.944 "
    "s, loaded true after (`wip/release/verify/keepalive-0.2.0.json`); the MP3 sha256 0b1b47ca... equals the "
    "recorded keepalive-speak.mp3.",
    "Budget: `find mech-design w40k-mechanicum -type f -newermt '2026-11-09 09:05' -not -path "
    "'*/graphify-out/*' -not -path '*/out/*'` prints nothing; `find . -newermt '2026-11-09 20:45'` prints only "
    "docs/acc-crit-leftenant-voice.md (written by pm-tools); `git -C /home/lab/workspace/private/funcraft log "
    "--since '2026-11-09 09:00'` is empty.",
    "Token: `jupyterlab-passkey vault get gitlab/api | .venv-tools/bin/python -I "
    "wip/release/verify/token_scan.py` reports token bytes=51 files scanned=3642 matches=0; "
    "`~/.docker/config.json` lists only the two ECR auths.",
]

DEFECTS = [
    "Brief bar fails: paragraph 2 of the capped reproduction spans 1.76 dB from the MP3 (the stage reports 1.8) "
    "and 1.63 dB from the renderer's own piece levels (-21.54 to -23.17), above the brief's accepted 1.5 dB per "
    "paragraph; hiss.json returns status ok with the breach stated. Commands: `.venv-tools/bin/python -I "
    "wip/release/verify/measure_verify.py`; `cat tmp/workflows/release/hiss-measure.json`.",
    "ACC-RENDER-12-PARAGRAPH (worst paragraph range at most 1 dB) and ACC-RENDER-13-FILE (file range at most 1 "
    "dB) are still closed on the pre-cap render (`wip/s2pro-service/verify/r1-measure.json`: 0.4 and 0.6 dB), "
    "while the capped renderer measures 1.76 and 1.80 dB; the hiss stage changed level_and_join and did not "
    "reopen or re-evidence them. The brief's 1.5 dB paragraph acceptance is looser than 12's 1 dB and sets no "
    "file-range bar to replace 13's. Commands: `grep -n 'ACC-RENDER-12-PARAGRAPH\\|ACC-RENDER-13-FILE' -A4 "
    "docs/acc-crit-leftenant-voice.md`; `.venv-tools/bin/python -I wip/release/verify/measure_verify.py`.",
    "ACC-IMAGE-39's criterion text and test are stale: they still say ':0.1.0 ... no push is made until the "
    "owner approves' and 'docker images shows s2pro-tts:0.1.0 id 99b7e0f0fd61 ... do not run docker-push'; the "
    "command fails (`docker images` has no 99b7e0f0fd61, and 0.1.0 is 363a81acbb6e). The same superseded id is "
    "in ACC-DOCKER-29's evidence at line 228. Commands: `sed -n '310,317p' docs/acc-crit-leftenant-voice.md`; "
    "`docker images --format '{{.Repository}}:{{.Tag}} {{.ID}}' | grep s2pro-tts`.",
    "ACC-DOCKER-31 and ACC-DOCKER-36 evidence is recorded on the superseded 0.1.0 image (`compose-check.json` "
    "and `keepalive-check.json` name ...:0.1.0), not the released 0.2.0. My re-runs on 0.2.0 pass "
    "(`wip/release/verify/compose-0.2.0.json`, `keepalive-0.2.0.json`), so the facts hold and the tracker "
    "evidence needs updating, not a code fix. Command: `grep -n '\"image\"' "
    "tmp/workflows/release/compose-check.json tmp/workflows/release/keepalive-check.json`.",
    "The release's `docker login` wrote the token to ~/.docker/config.json ('WARNING! Your credentials are "
    "stored unencrypted in /home/lab/.docker/config.json' in release-login.log), contrary to the brief's "
    "'Never write the token to a file'; docker logout removed it and the token scan finds 0 occurrences now, so "
    "this is a process defect for future pushes (use a temporary DOCKER_CONFIG or a credential helper). "
    "Commands: `grep -n 'stored unencrypted' tmp/workflows/release/release-login.log`; `jupyterlab-passkey "
    "vault get gitlab/api | .venv-tools/bin/python -I wip/release/verify/token_scan.py`.",
]

record = {"verdict": "fail", "checkpoint": CHECKPOINT, "measurements": MEASUREMENTS, "defects": DEFECTS}
(W / "verify-r0.json").write_text(json.dumps(record, indent=1))
print(f"wrote {W / 'verify-r0.json'}: {len(MEASUREMENTS)} measurements, {len(DEFECTS)} defects")
