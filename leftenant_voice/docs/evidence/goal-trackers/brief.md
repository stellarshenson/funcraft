# goal-trackers - acceptance criteria, defects and tests for the S2 Pro service

The Star Colonel's goal, set on 2026-11-09: **S2PRO_GRIMALDUS_SERVICE_DONE** - all functionality done per acceptance criteria, acceptance criteria updated through the project-management skill, unit and functional tests updated and green, no defects open, root causes found and fixed or rejected by him, then the adversarial review to SHIP. This workflow does the trackers, the tests and the fixes. The review is the next workflow.

## Paths

- `P` = `/home/lab/workspace/private/funcraft/leftenant_voice`
- `W` = `P/tmp/workflows/goal-trackers` - your checkpoints
- The service build's own results: `P/tmp/workflows/s2pro-service/s2pro-service.json` and `.md`, and the code in `P/service/`.

## Conduct

- Skip every session-start step of the project instructions: no journal, no memory files, no personality.
- Write only: `P/docs/`, `P/tests/`, the test targets you add to `P/Makefile` or `P/s2pro.mk`, `P/src/` and `P/service/` fixes, and `W/`. Do not commit, do not push, do not change `mech-design` or `w40k-mechanicum`.
- Installs go through make targets. `uv` for Python packages, never a bare `pip install`.
- You cannot listen to audio: judge it by measurement, and keep the file that proves each claim.
- A GPU job that renders or transcribes goes through `P/tmp/workflows/gpu-queue.sh <MiB> <command>` and never gives up. S2 Pro needs 20000 MiB. Nemotron needs 63000 MiB and therefore only the A5000.

## 0. Engine plug-in layer

The Star Colonel ordered on 2026-11-09: "build the service such, that we can plug in any model". S2 Pro stays the engine the service serves by default.

- One engine interface: `load()`, `unload()`, `speak(text, voice) -> (float32 samples, rate)`, `voices()`, and a `name`. A model that can do those five things plugs in.
- A registry: the service finds its engines by name; `POST /speak` takes an optional `"engine"` field and defaults to `ENGINE` from the environment. `/voices` reports which voices each engine has. An unknown engine is a 4xx that lists the known ones.
- Engines that need another Python environment run as a child process (`P/.venv-auk/bin/python ...`) and are not imported into the service's own interpreter; the interface hides that.
- S2 Pro becomes one engine over `src/fish/speak_s2pro.py` and keeps every bar the service already met.
- AuK-Flash becomes the second engine over the trial script `P/wip/tts-trial/auk/speak_auk.py` with `.venv-auk` and `MODEL=auk-flash`, which the trial already installed. It proves the layer is real. Its licence: the AuK weights are MIT and the Qwen2.5-Omni-3B text encoder is non-commercial; write that in `service/README.md`.
- Adding the second engine must need no change to the API layer. Say in the report which files a third model would need.

Carry the earlier `make test` gate for this too: a stub engine proves selection, an unknown engine, and default fallback without a GPU.

## 1. Trackers, through pm-tools only

Read the project-management skill (`~/.claude/plugins/cache/stellarshenson-marketplace/project-management/1.8.29/skills/project-management/SKILL.md`) and follow it. Every read and write of a tracker goes through `pm-tools`; a hook denies a hand edit.

- `P/docs/acc-crit-leftenant-voice.md` and `P/docs/defects-leftenant-voice.md`.
- Author `@kj`; register him on the roster as the existing tracker in `w40k-mechanicum/docs/defects-w40k-mechanicum.md` does.
- Categories, one code each: `ENGINE` (the plug-in layer and the engines it carries), `RENDER` (the S2 Pro renderer), `SERVICE` (the HTTP API), `OUTPUT` (MP3 files and levels), `DOCKER` (image and compose), `REGISTRY` (the NAS push), `TESTS` (the suites themselves).
- Every criterion carries `- test-tags:` and, once closed, `- evidence:` with the command or file that proves it.
- Every defect carries `- repro:` with the command that shows it, a severity of CRITICAL, MAJOR, MEDIUM or MINOR, and `- root-cause:` when the cause is known.

Acceptance criteria to write, each with a check that shows it:

- `ENGINE`: `POST /speak` with `{"text","engine":"s2pro","voice":"grimaldus"}` and with `{"text","engine":"auk-flash","voice":"grimaldus"}` both return `audio/mpeg`; without `"engine"` the service uses `ENGINE` from its environment; an unknown engine returns 4xx naming the known engines; `/voices` lists each engine's voices; a stub engine selects, falls back and errors with no GPU; adding an engine changed no file of the API layer (show which files a third model needs).
- `RENDER`: `make -f s2pro.mk speak VOICE=grimaldus FILE=... OUT=out/....mp3` gives the winner's numbers - duration within 2 %, paragraph level range at most 1 dB, file range at most 1 dB, word error rate at most 2 %, ECAPA to grimaldus above every other voice.
- `SERVICE` - word error rate: every service MP3 is transcribed by Nemotron and measures at most 2 %. The first run could not measure it: `gpu2-queue.sh` waits for GPU 2 under 2000 MiB and the lab's MLflow process holds about 2.7 GiB, so the job waited 49 minutes and was stopped. The A5000 has 73 GB and 70 GB of it free, so the memory is there and the threshold is what blocks. Raise the threshold the Nemotron job waits for, or give the queue a per-job threshold, and record why; do not lower the model to a smaller checkpoint.
- `SERVICE`: `POST /speak` with `{"text","voice"}` returns `audio/mpeg`; `GET /health` and `GET /voices` answer; empty text, too long text and an unknown voice return 4xx with a message; one synthesis at a time; the model loads once and unloads after `IDLE_UNLOAD_SECONDS`; the unload does not run during a synthesis.
- `OUTPUT`: every render in `out/` is an MP3 and `find out -name '*.wav' -not -path '*/.ipynb_checkpoints/*'` prints nothing; no MP3 decodes above full scale (peaks at most 1.0); the service's MP3 plays (ffprobe) and transcribes back with word error rate at most 2 %.
- `DOCKER`: `make -f s2pro.mk docker-build` leaves the image in `docker images`; `docker run` with the GPU serves the same requests; `compose.yml` starts the same service with `docker compose --env-file .env up -d`; the weights mount from the Hugging Face cache and `HF_HUB_OFFLINE=1` is set.
- `DOCKER` - health: the container reports `healthy` in `docker ps`, not `starting`, once the model is loaded. The in-container load measured 292 s and the reload 273 s against 52 s natively (verifier round 0), so `start_period` must cover the real load, and `/health` must answer before the model is loaded so a probe passes during it.
- `DOCKER` - configuration: every runtime setting is an environment variable the image accepts, and the image declares the default for each with `ENV` so that `docker run` without `-e` behaves as documented. The keep-alive time is one of them: the owner ordered on 2026-11-09 that it be configurable in the image. Check with `docker run -e IDLE_UNLOAD_SECONDS=<n>`: the model unloads after `n` seconds without a request, `/health` reports it unloaded, and the next request reloads. `service/README.md` gives the `docker run -e` line and the compose variable for each setting; the host's GPU selection is documented beside them, since a container cannot choose its card from inside.
- `REGISTRY`: `make -f s2pro.mk docker-push` pushes the image to `registry.nas.stellars-tech.eu:8443/konrad.jelen/leftenant-voice/s2pro-tts`, and a `docker pull` of it back serves an MP3. The owner approved the first push on 2026-11-07 17:58 and it is done for 0.1.0. Do not push a new version: a version bump and a publish need his approval every time. Build the image with the engine layer, test it, and leave the push for him to approve.
- `TESTS`: `make test` runs the unit suite and `make test-functional` runs the functional suite against the running service and the image; both are green.

Defects already known; file each one and then fix or reject it:

1. `OUTPUT`: MP3s decode above full scale, peaks 1.01-1.03, in `out/trial/status-grimaldus-auk.mp3`, `-auk-flash.mp3` and `-define-scottish.mp3`. Cause: no headroom before encoding in `src/audio_out.py` and `make mp3`.
2. `DOCKER`: `auk.mk` lost its `make mp3` step, so an AuK render leaves a WAV in `out/`.
3. `OUTPUT`: the Fish render path through the MP3 writer has never been run.
4. `SERVICE`: the S2 Pro loudness matching raises the background hiss of a quiet sentence by up to 6.9 dB. Fixing it changes the sound the owner chose by ear: file it, write the proposed fix in the tracker, and leave it OPEN marked for his decision. Do not fix it and do not close it without him.

## 2. Tests

Fast unit suite via `make test`: the text splitter, the sentence join and level match, the voice loader, the API with a stubbed speaker, the error paths, and the settings read from the environment including `IDLE_UNLOAD_SECONDS` (a value set in the environment changes the reported seconds-until-unload). No GPU, under a minute.

Functional suite via `make test-functional`: boot the real service (natively and, if the daemon allows GPU containers, the image), send real requests, check the MP3, the error codes, the idle unload and the reload. It may take minutes; it must be runnable unattended and must leave no process or container behind.

Both suites must be able to fail: show one failing run of each (a deliberately wrong assertion is enough) before you report green.

## 3. Fixes

Fix defects 1 to 3 at their cause, then close them with the evidence. Re-run both suites after each fix. If a fix would change the sound the owner chose, stop and leave it open with the reason.

## Write

- `W/criteria.json` - `{"status":"ok"|"failed","checkpoint":"...","summary":"...","artifacts":[...],"error":"..."}` after step 1, with the `pm-tools report` output in `W/criteria.txt`.
- `W/tests.json` - the same shape after step 2, with the two suite runs' logs.
- `W/fixes.json` - the same shape after step 3, with the defects closed and their evidence.
- `W/goal-trackers.json` - the final result in the same shape.

At the start of each stage: if its checkpoint says `ok` and its artifacts exist, return it unchanged; otherwise reuse every finished file. Stop rule: five different fixes for one error, then `failed` with the last error.
