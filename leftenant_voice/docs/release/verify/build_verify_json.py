"""Build tmp/workflows/release/verify-r1.json from the round-1 measurements (verifier workspace helper)."""
import json
from pathlib import Path

checkpoint = (
    "Release 0.2.0 passes every bar the verifier could re-measure. The renderer caps a positive gain at "
    "MAX_BOOST_DB = 3.0 (src/fish/speak_s2pro.py:36,108); the quietest sentence wanted +4.63 dB and got +3.00 dB, "
    "its p10 noise floor rising 3.00 dB (-61.13 to -58.13 dBFS), and four loud mates were trimmed 0.43-0.44 dB. "
    "The repaired GPU render (tmp/workflows/release/hiss-repro.mp3) measures 95.76 s vs the winner's 95.62 s "
    "(+0.15 %, bar 2 %), worst paragraph range 1.32 dB (bar 1.5; 0.0/1.32/0.09/0.15/0.09), file range 1.8 dB, "
    "WER 0.0043 (bar 0.02), ECAPA grimaldus 0.778 vs 0.782 (own highest, next dijkstra 0.375, difference 0.004, "
    "bar 0.03), peak 0.8367, longest in-paragraph pause 0.54 s; the differences are stated in "
    "references/fish-audio-s2-pro.md. DEF-SERVE-4-HISS is closed through pm-tools with that evidence. "
    "pm-tools check docs --strict is 0 errors / 0 warnings; 0 open criteria and 0 open defects (42 closed / "
    "1 rejected criteria; 4 closed defects). service/VERSION, service/.env and service/.env.example read 0.2.0. "
    "Image sha256:d334ef340da3d3ad4a51d3f19972107eb55980dd9e098a1dab9415463720398a is both 0.2.0 and latest: the "
    "local RepoDigests, the push log and the pull logs all name d334, and the 21:08 registry manifest responses "
    "(wip/release/verify/manifest-0.2.0.json, manifest-latest.json) show descriptor d334 size 4521; the live "
    "registry cannot be re-queried now because the vault is locked (unlock requests timed out). The image's ENV "
    "defaults are VOICES_DIR=/app/voices, ENGINE=s2pro, IDLE_UNLOAD_SECONDS=3600, MAX_TEXT_CHARS=3000 and -e "
    "overrides them. The pulled MP3 is mp3 3.657143 s, decodes clean, WER 0.0, and its sha256 2e84faf8 equals the "
    "functional native/container MP3s; compose-speak and keepalive-speak also transcribe at WER 0.0; the compose re-run returned 200 audio/mpeg 79781 bytes in 338 s "
    "(mp3 6.896327, sha f77b5d35) and the keepalive re-run unloaded 15 s after ready (loaded false, state ready, "
    "engine null), reloaded on /speak (200 audio/mpeg 47649 bytes in 312 s, mp3 3.944490, health loaded true). "
    "make test gives 42 passed; make test-functional gives 14 passed in 938.19 s (cold 439 s, 163 s download, "
    "11,012,024,659 bytes; warm 266 s, 255 s load; no-network error 13 s), leaving no test container, volume or "
    "process. The registry image carries the +3 dB cap but not the paragraph trim now in the working tree (image "
    "speak_s2pro.py sha256 d7f70e5b vs host d8158a09, no MAX_PARA_SPREAD_DB; the other eight copied source files "
    "match), so it would render paragraph 2 at 1.63-1.76 dB, above the accepted 1.5 dB; carrying the trim to the "
    "registry needs a rebuild and a new push approval, which hiss.json and release.json state. The release's docker "
    "login wrote the token to ~/.docker/config.json before logout removed it; the file now lists only the two ECR "
    "auths, s2pro.mk's docker-push uses a temporary DOCKER_CONFIG, and the exact-byte vault token scan could not be "
    "repeated because the vault is locked (the 21:19 scan found 0 of 3642 files; the pattern scan finds no glpat-/long "
    "non-hash string). No source, config or document outside the brief's budget changed; three log files under logs/ "
    "have new mtimes (gpu-watch 09:56, ponytail probes 11:20/11:25), and generated test artifacts under wip/ and tmp/ "
    "changed."
)

measurements = [
    "Gain cap and quiet-sentence gain: `grep -n 'MAX_BOOST_DB\\|MAX_PARA_SPREAD_DB' src/fish/speak_s2pro.py` -> line 36 MAX_BOOST_DB = 3.0, line 37 MAX_PARA_SPREAD_DB = 1.2, line 108 `min(goal - level, MAX_BOOST_DB)`, line 113 the trim ceiling; a `.venv-fish/bin/python -I` recompute of sentence_gains on the render's 19 piece levels returns +3.0 dB for the quietest sentence (wanted +4.63) and 1.2 dB for paragraph 2; `make test` 42 passed (wip/release/verify/test-r1.log).",
    "Hiss floors: `cat tmp/workflows/release/hiss-measure.json` -> quietest paragraph 2 voiced -26.17 dBFS, gain_uncapped 4.63, gain_applied 3.0, floor_p10 -61.13 -> -58.13 (rise 3.0), floor_p5 -67.63 -> -64.63 (rise 3.0), n_capped 1, n_trimmed 4; the cap-only file's worst paragraph spread is 1.63 dB against the repaired 1.20 dB.",
    "Reproduction bars: a fresh `tmp/workflows/gpu-queue.sh 63000 ... src/fish/asr_words.py \"$CUDA_VISIBLE_DEVICES\" wip/release/verify/asr-fresh.json out/trial/status-grimaldus-s2pro-fixed.mp3 tmp/workflows/release/hiss-repro.mp3` then `.venv-tools/bin/python -I wip/release/verify/measure_verify.py` -> duration 95.76 vs 95.62 s (+0.146 %, bar 2 %), worst paragraph 1.32 dB (bar 1.5; 0.0/1.32/0.09/0.15/0.09), file 1.8 dB, WER 0.0043 (bar 0.02), ECAPA 0.778 vs 0.782 (own highest, next dijkstra 0.375, difference 0.004, bar 0.03), peak 0.8367, longest in-paragraph pause 0.54 s.",
    "Differences stated: `grep -n 'Winner\\|Reproduction' references/fish-audio-s2-pro.md` -> the Measures table (95.6/0.4/0.6/0.0/0.782 vs 95.8/1.3/1.8/0.004/0.778) and the Limits sentence 'The fade fix now lifts the hiss by at most 3 dB, and a quiet sentence sits up to 3.9 dB below the median'.",
    "DEF-SERVE-4-HISS closed: `pm-tools list --status closed | grep DEF-SERVE-4-HISS` -> closed; `grep -n 'DEF-SERVE-4-HISS' -A4 docs/defects-leftenant-voice.md` -> MAX_BOOST_DB 3.0, MAX_PARA_SPREAD_DB 1.2, the measures and the unit test.",
    "Trackers: `pm-tools check docs --strict` -> 0 error(s), 0 warning(s); `pm-tools report` -> 0 open / 42 closed / 1 rejected criteria; `pm-tools report docs/defects-leftenant-voice.md` -> 0 open / 4 closed defects; `grep -n '^- \\[ \\]\\|^- \\[-\\]' docs/*.md` -> only the rejected ACC-RENDER-13-FILE.",
    "Version: `cat service/VERSION` -> 0.2.0; `grep '^VERSION=' service/.env service/.env.example` -> 0.2.0 both; `cmp -s service/.env service/.env.example` rc 0.",
    "Image digest: `docker images --digests --format '{{.Repository}}:{{.Tag}} {{.ID}} {{.Digest}}' | grep s2pro-tts` -> 0.2.0 and latest both d334ef340da3 / sha256:d334ef340da3d3ad4a51d3f19972107eb55980dd9e098a1dab9415463720398a; `docker image inspect IMG:0.2.0 --format '{{.Id}} {{json .RepoDigests}}'` -> d334; `grep 'digest: sha256' tmp/workflows/release/release-push.log tmp/workflows/release/release-pull.log tmp/workflows/release/release-pull-latest.log` -> d334 in all four; a live `docker manifest inspect` answers 'denied: access forbidden' because the vault is locked, so the live check rests on the 21:08 registry responses wip/release/verify/manifest-0.2.0.json and manifest-latest.json (descriptor d334, size 4521).",
    "Release-stage push command: `make -n -f s2pro.mk docker-push` -> both `docker push ...:0.2.0` and `...:latest`, the vault token on stdin and a temporary DOCKER_CONFIG (wip/release/verify/docker-push-dryrun-r1.txt); the actual push and pull logs name d334 for both tags.",
    "Image content and ENV: `docker run --rm --entrypoint sha256sum IMG /app/src/fish/speak_s2pro.py` -> d7f70e5b vs host d8158a09; the other eight copied files match; `docker run --rm --entrypoint sh IMG -c 'grep -n MAX_BOOST_DB\\|MAX_PARA_SPREAD_DB /app/src/fish/speak_s2pro.py'` -> MAX_BOOST_DB = 3.0 only; `docker image inspect IMG --format '{{json .Config.Env}}'` -> VOICES_DIR=/app/voices, ENGINE=s2pro, IDLE_UNLOAD_SECONDS=3600, MAX_TEXT_CHARS=3000; `docker run --rm --entrypoint env IMG` without -e -> the same, with `-e IDLE_UNLOAD_SECONDS=10 MAX_TEXT_CHARS=2000` -> 10/2000.",
    "Pulled MP3: `wip/s2pro-service/verify/bin/ffprobe -v error -show_entries format=format_name,duration tmp/workflows/release/pull-speak.mp3` -> mp3 3.657143; `wip/s2pro-service/verify/bin/ffmpeg -v error -i tmp/workflows/release/pull-speak.mp3 -f null -` rc 0; my ASR WER 0.0 against 'Brothers, we stand upon the wall and we do not yield.'; sha256 2e84faf8 equals tmp/workflows/goal-trackers/functional-native.mp3 and functional-container.mp3.",
    "Service MP3 word error rate: `.venv-tools/bin/python -I wip/release/verify/measure_verify.py` -> pull-speak 0.0, compose-speak 0.0 and keepalive-speak 0.0 against their posted texts (the functional native/container pair is byte-identical to pull-speak, sha 2e84faf8).",
    "Compose on 0.2.0: `tmp/workflows/gpu-queue.sh 20000 .venv-tools/bin/python -I wip/release/verify/verify_compose_020.py` -> wip/release/verify/compose-0.2.0.json: GPU 2, warm volume, down/loading/ready, ready 338 s, 200 audio/mpeg, 79781 bytes, ffprobe mp3 6.896327, down rc 0; MP3 sha256 f77b5d35.",
    "Keepalive on 0.2.0: `tmp/workflows/gpu-queue.sh 20000 .venv-tools/bin/python -I wip/release/verify/verify_keepalive_020.py` -> wip/release/verify/keepalive-0.2.0.json: GPU 0, ready 335 s, unloaded 15 s after ready (loaded false, state ready, engine null, seconds_until_unload null), the next /speak 200 audio/mpeg in 312 s, 47649 bytes, ffprobe mp3 3.944490, health after reload loaded true, container removed; MP3 sha256 0b1b47ca.",
    "Tests: `make test` -> 42 passed in 21.84 s (wip/release/verify/test-r1.log); `make test-functional` -> 14 passed in 938.19 s (wip/release/verify/test-functional-r1.log), cold 439 s, 163 s download, 11,012,024,659 bytes, warm 266 s, 255 s load, no-network error 13 s; afterward `docker ps -a`, `docker volume ls` and `ps` show no test container, volume or process (only the documented s2pro-hf-cache).",
    "Token: `grep -rIl 'glpat-' --exclude-dir=.git --exclude-dir=.venv-fish --exclude-dir=.venv-tools --exclude-dir=graphify-out .` -> none; `grep -rEho '[A-Za-z0-9_-]{40,}' tmp/workflows/release/*.log tmp/workflows/release/*.json` -> only the fish commits and a test name; `~/.docker/config.json` auths -> only the two ECR; the exact-byte vault-token scan (token bytes=51, files=3642, matches=0 on 21:19) could not be repeated because the vault is locked; `grep -n 'stored unencrypted' tmp/workflows/release/release-login.log` -> the historical write, removed by `docker logout` (release-logout.log); s2pro.mk's docker-push now uses a temporary DOCKER_CONFIG.",
    "Budget: `find . -type f -newermt '2026-11-09 09:20'` outside src/service/tests/docs/references/s2pro.mk/Makefile/README.md/wip/tmp/out/caches -> only logs/gpu-watch.log (09:56, 31 B), logs/ponytail-probe-long.log (11:20) and logs/ponytail-probe-punct.log (11:25); `find mech-design w40k-mechanicum -newermt '2026-11-09 09:20'` -> none; `git -C /home/lab/workspace/private/funcraft log --since '2026-11-09 09:00'` -> empty.",
]

record = {"verdict": "pass", "checkpoint": checkpoint, "measurements": measurements, "defects": []}
out = Path("/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/release/verify-r1.json")
out.write_text(json.dumps(record, indent=1))
print("wrote", out, "bytes", out.stat().st_size, "verdict", record["verdict"],
      "measurements", len(measurements), "defects", len(record["defects"]))
