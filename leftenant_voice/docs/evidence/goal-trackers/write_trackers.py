"""Author the leftenant_voice acceptance criteria and defects through pm-tools.

Idempotent: an item whose category and code are already in the file is skipped, so a
rerun after a failure adds only what is missing. Every write goes through pm-tools.
"""
import json
import subprocess
import sys
from pathlib import Path

P = Path("/home/lab/workspace/private/funcraft/leftenant_voice")
ACC = P / "docs" / "acc-crit-leftenant-voice.md"
DEF = P / "docs" / "defects-leftenant-voice.md"
PM = "pm-tools"
AUTHOR = "@kj"


def run(*args, quiet=False):
    """Run pm-tools and return its stdout; stop on a non-zero exit."""
    result = subprocess.run([PM, *args], capture_output=True, text=True)
    if result.returncode != 0:
        print(result.stdout, result.stderr, sep="", file=sys.stderr)
        raise SystemExit(f"pm-tools failed: {' '.join(args[:2])} (exit {result.returncode})")
    if result.stdout.strip() and not quiet:
        print(result.stdout.strip())
    return result.stdout


def existing(path):
    """(category, code) pairs already in the tracker."""
    if not path.exists():
        return set()
    out = run("list", str(path), "--json", quiet=True)
    return {(item["category"], item["code"]) for item in json.loads(out)}


def add(path, item):
    """Add one item unless its category and code are already present; return its id."""
    have = existing(path)
    if (item["category"], item["code"]) in have:
        out = run("list", str(path), "--json", quiet=True)
        for entry in json.loads(out):
            if entry["category"] == item["category"] and entry["code"] == item["code"]:
                print(f"skip {entry['id']}")
                return entry["id"]
    args = ["add", str(path), "--category", item["category"], "--code", item["code"],
            "--title", item["title"], "--text", item["text"], "--author", AUTHOR]
    if "name" in item:
        args += ["--name", item["name"], "--description", item["description"]]
    if "importance" in item:
        args += ["--importance", item["importance"], "--test", item["test"]]
    if "severity" in item:
        args += ["--severity", item["severity"], "--repro", item["repro"]]
    if item.get("tags"):
        args += ["--test-tags", item["tags"]]
    if item.get("mechanism"):
        args += ["--mechanism", item["mechanism"]]
    if item.get("root_cause"):
        args += ["--root-cause", item["root_cause"]]
    out = run(*args)
    for line in out.splitlines():
        if " added" in line:
            return line.split()[0].rstrip(":")
    raise SystemExit(f"no id in pm-tools output for {item['category']}/{item['code']}: {out!r}")


CATEGORIES = {
    "ENGINE": ("Engine", "The plug-in layer and the models it serves: one interface, a registry by name, S2 Pro and AuK-Flash"),
    "RENDER": ("Renderer", "The S2 Pro renderer: make -f s2pro.mk speak and the numbers it must keep"),
    "SERVE": ("Service", "The HTTP API: POST /speak, GET /health, GET /voices, errors, one-synthesis lock and idle unload"),
    "OUTPUT": ("Output", "MP3 files and levels: every render an MP3, no decode above full scale, the service's MP3"),
    "DOCKER": ("Docker", "The image, its compose stack and the make targets that build, run and configure them"),
    "IMAGE": ("Registry", "The NAS GitLab registry: tag, push and pull-back of the service image"),
    "TESTS": ("Tests", "The unit and functional suites: how they run, what they cover and that they can fail"),
}

CRITERIA = [
    # ENGINE
    dict(category="ENGINE", code="PROTOCOL", title="Five-call engine interface", importance="HIGH",
         text="a model that implements load(), unload(), speak(text, voice) -> (float32 samples, rate), voices() and name plugs into the service; the registry finds engines by name",
         test="read service/engine.py; both engines implement the five calls; make test passes", tags="UNIT",
         mechanism="service/engine.py holds the Engine Protocol and EngineError; registry.py builds the engines by name; app.py calls only the interface",
         evidence="service/engine.py defines the Engine Protocol; S2ProEngine and AukEngine implement load, unload, speak, voices and name; make test 6 passed in 3.51 s (tmp/workflows/goal-trackers/unit.log)"),
    dict(category="ENGINE", code="S2PRO", title="S2 Pro by name", importance="HIGH",
         text="POST /speak with text, engine s2pro and voice grimaldus returns audio/mpeg",
         test="start the service on GPU 0, POST /speak with engine s2pro and voice grimaldus, assert 200 and audio/mpeg", tags="FUNCTIONAL",
         evidence="tmp/workflows/goal-trackers/engine-run/result.json: engine s2pro returned 200 audio/mpeg, 44413 bytes in 26.4 s"),
    dict(category="ENGINE", code="AUK", title="AuK-Flash by name", importance="HIGH",
         text="POST /speak with text, engine auk-flash and voice grimaldus returns audio/mpeg",
         test="start the service where .venv-auk exists, POST /speak with engine auk-flash, assert 200 and audio/mpeg", tags="FUNCTIONAL",
         evidence="tmp/workflows/goal-trackers/engine-run/result.json: engine auk-flash returned 200 audio/mpeg, 39717 bytes in 65.2 s; ffprobe MP3 24 kHz mono 4.488 s"),
    dict(category="ENGINE", code="DEFAULT", title="Default engine from ENGINE", importance="HIGH",
         text="POST /speak without an engine field uses ENGINE from the service environment; ENGINE=s2pro sends it to s2pro",
         test="start with ENGINE=s2pro, POST without engine and assert the s2pro engine spoke; unit-test the fallback with stubs", tags="FUNCTIONAL, UNIT",
         mechanism="app.py resolves request.engine or DEFAULT_ENGINE, read from ENGINE at import",
         evidence="tmp/workflows/goal-trackers/engine-run/result.json: a request without engine after auk-flash went to s2pro, 200 audio/mpeg 47804 bytes; test_absent_engine_uses_the_environment_default passes"),
    dict(category="ENGINE", code="UNKNOWN", title="Unknown engine names the known ones", importance="MEDIUM",
         text="an unknown engine returns 4xx with a message listing the installed engines",
         test="POST /speak with engine nope, assert 4xx and both known names in the body", tags="FUNCTIONAL, UNIT",
         evidence="tmp/workflows/goal-trackers/engine-run/result.json: engine nope returned 404 with available: ['auk-flash', 's2pro']; test_unknown_engine_is_4xx_and_lists_the_known_ones passes"),
    dict(category="ENGINE", code="VOICES", title="Voices per engine", importance="HIGH",
         text="GET /voices lists each installed engine and the voices it can speak",
         test="GET /voices, assert the map of engine to voice list", tags="FUNCTIONAL, UNIT",
         evidence="tmp/workflows/goal-trackers/engine-run/result.json: /voices returned the map s2pro to grimaldus and auk-flash to grimaldus; test_voices_lists_every_engine passes"),
    dict(category="ENGINE", code="CHILD", title="AuK-Flash runs as a child process", importance="HIGH",
         text="AuK-Flash runs as a child process of .venv-auk and is not imported into the service interpreter; the engine interface hides the process",
         test="ps during an auk-flash synthesis shows .venv-auk/bin/python service/auk_worker.py; grep the service modules for an AuK import", tags="INTEGRATION",
         mechanism="AukEngine spawns .venv-auk/bin/python service/auk_worker.py and speaks over JSON lines; the service interpreter never imports AuK",
         evidence="tmp/workflows/goal-trackers/engine-run/result.json: .venv-auk/bin/python service/auk_worker.py was resident while auk-flash spoke and gone after the switch and the stop; no AuK import in service modules"),
    dict(category="ENGINE", code="STUB", title="Stub engine gate without a GPU", importance="HIGH",
         text="stub engines select, fall back to ENGINE and return the unknown-engine error with no GPU and no model",
         test="make test with only stub engines, no GPU and no model", tags="UNIT",
         evidence="make test: 6 passed in 3.51 s with stub engines, no GPU and no model (tmp/workflows/goal-trackers/unit.log)"),
    dict(category="ENGINE", code="API-UNCHANGED", title="Third model needs no API change", importance="MEDIUM",
         text="adding AuK-Flash changed no file of the API layer; a third model needs service/engine_<name>.py, one line in service/registry.py and a worker script if it runs elsewhere",
         test="grep service/app.py for engine names; list the files engine_auk.py and auk_worker.py and the registry line", tags="MANUAL",
         evidence="service/README.md: a third model needs service/engine_<name>.py, one registry line and a worker script; service/app.py needs no change; engine_auk.py and auk_worker.py were added for auk-flash"),
    dict(category="ENGINE", code="LICENCE", title="AuK licence recorded", importance="MEDIUM",
         text="service/README.md states the AuK weights are MIT and the Qwen2.5-Omni-3B text encoder is non-commercial",
         test="grep -n 'Qwen2.5-Omni-3B' service/README.md", tags="MANUAL",
         evidence="service/README.md line 28: AuK weights are MIT; its text encoder, Qwen2.5-Omni-3B, is non-commercial"),
    # RENDER
    dict(category="RENDER", code="DURATION", title="Duration within 2 %", importance="HIGH",
         text="make -f s2pro.mk speak VOICE=grimaldus renders the status text within 2 % of the winner's 95.6 s",
         test="make -f s2pro.mk speak VOICE=grimaldus FILE=tmp/workflows/ming-status/status-plain.txt OUT=out/status-grimaldus.mp3; ffprobe the duration", tags="FUNCTIONAL",
         evidence="wip/s2pro-service/verify/r1-measure.json: fresh render 95.62 s against the winner's 95.62 s, within 2 %"),
    dict(category="RENDER", code="PARAGRAPH", title="Paragraph level range at most 1 dB", importance="HIGH",
         text="the worst paragraph level range of that render is at most 1 dB",
         test="measure each paragraph's level in the render and take the worst range", tags="FUNCTIONAL",
         evidence="wip/s2pro-service/verify/r1-measure.json: worst paragraph level range 0.4 dB against the 1 dB bar"),
    dict(category="RENDER", code="FILE", title="File level range at most 1 dB", importance="HIGH",
         text="the file level range of that render is at most 1 dB",
         test="measure the sentence levels over the file and take the range", tags="FUNCTIONAL",
         evidence="wip/s2pro-service/verify/r1-measure.json: file level range 0.6 dB against the 1 dB bar"),
    dict(category="RENDER", code="WER", title="Word error rate at most 2 %", importance="HIGH",
         text="the Nemotron word error rate of that render is at most 2 %",
         test="transcribe the render with Nemotron through tmp/workflows/gpu-queue.sh 63000 and score the words", tags="FUNCTIONAL",
         evidence="wip/s2pro-service/verify/r1-measure.json: Nemotron word error rate 0.0 against the 0.02 bar"),
    dict(category="RENDER", code="ECAPA", title="ECAPA to grimaldus is highest", importance="HIGH",
         text="the ECAPA similarity to grimaldus is above every other voice on that render",
         test="score the render with ECAPA against every voice centroid", tags="FUNCTIONAL",
         evidence="wip/s2pro-service/verify/r1-measure.json: ECAPA grimaldus 0.782, next dijkstra 0.356, own_highest true"),
    # SERVICE
    dict(category="SERVE", code="SPEAK", title="POST /speak returns an MP3", importance="CRITICAL",
         text="POST /speak with text and voice returns audio/mpeg",
         test="start the service, POST /speak with text and voice, assert 200 and audio/mpeg", tags="FUNCTIONAL",
         evidence="tmp/workflows/goal-trackers/engine-run/result.json: POST /speak with text and voice returned 200 audio/mpeg 44413 bytes; wip/s2pro-service/verify/r1-native_test.json 200 audio/mpeg"),
    dict(category="SERVE", code="HEALTH", title="GET /health answers", importance="HIGH",
         text="GET /health answers 200 with loaded, engine, busy and seconds_until_unload, also while unloaded and before the model loads",
         test="GET /health loaded, unloaded and during the startup load; assert 200 and the fields", tags="FUNCTIONAL, UNIT",
         evidence="test_health_answers_while_the_default_engine_loads passes; engine-run/result.json /health 200 loaded true busy false seconds_until_unload 557; r1-native_test.json loaded false and null after idle"),
    dict(category="SERVE", code="EMPTY", title="Empty text is 4xx with a message", importance="MEDIUM",
         text="empty text returns 4xx with a message",
         test="POST /speak with text of zero length, assert 4xx and a message", tags="FUNCTIONAL",
         evidence="wip/s2pro-service/verify/r1-native_test.json and r1-container_test.json: empty text returned 422 with detail 'text is empty'"),
    dict(category="SERVE", code="TOO-LONG", title="Too long text is 4xx with a message", importance="MEDIUM",
         text="text over MAX_TEXT_CHARS returns 4xx with a message naming the limit",
         test="POST /speak with 3001 characters, assert 4xx and the 3000 limit in the message", tags="FUNCTIONAL",
         evidence="wip/s2pro-service/verify/r1-native_test.json: 3999 characters returned 422 with detail 'text has 3999 characters; the limit is 3000'"),
    dict(category="SERVE", code="UNKNOWN-VOICE", title="Unknown voice is 4xx with a message", importance="MEDIUM",
         text="an unknown voice returns 4xx with a message naming the engine's voices",
         test="POST /speak with voice nobody, assert 4xx and grimaldus in the message", tags="FUNCTIONAL",
         evidence="wip/s2pro-service/verify/r1-native_test.json and r1-container_test.json: unknown voice 'nobody' returned 404 with available: ['grimaldus']"),
    dict(category="SERVE", code="SERIAL", title="One synthesis at a time", importance="HIGH",
         text="a second POST /speak waits for the running synthesis; no two syntheses run at once",
         test="send two /speak requests at once; the app log shows the second synthesis after the first ends", tags="FUNCTIONAL",
         mechanism="one threading lock covers load, engine switch, synthesis and unload; a second request waits on it"),
    dict(category="SERVE", code="LOAD-ONCE", title="Model loads once per residency", importance="HIGH",
         text="the model loads once per residency and serves every request until the idle unload",
         test="send two requests inside the idle window; the log shows one engine load per engine", tags="FUNCTIONAL",
         evidence="tmp/workflows/goal-trackers/engine-run/uvicorn.log: one s2pro load at 42 s and one auk-flash load at 47 s, one load per residency; test_switching_engines_unloads_the_previous_one passes"),
    dict(category="SERVE", code="IDLE", title="Unload after IDLE_UNLOAD_SECONDS", importance="HIGH",
         text="after IDLE_UNLOAD_SECONDS without a request the model unloads; /health reports loaded false and seconds_until_unload null and the next request reloads",
         test="start with IDLE_UNLOAD_SECONDS=5, wait, assert /health loaded false; send a request and assert a reload", tags="FUNCTIONAL, UNIT",
         mechanism="a watcher thread wakes every 5 s and unloads the resident engine once IDLE_UNLOAD_SECONDS have passed since the last request"),
    dict(category="SERVE", code="NO-UNLOAD", title="Unload never during a synthesis", importance="HIGH",
         text="the idle unload never runs during a synthesis; the idle timer restarts after it",
         test="start with IDLE_UNLOAD_SECONDS=1, make a long synthesis; /health stays loaded and busy, no unload line, then the model unloads after it", tags="FUNCTIONAL, UNIT",
         mechanism="the watcher takes the lock without blocking, skips its turn while a synthesis holds it, and rechecks the idle time"),
    dict(category="SERVE", code="WER", title="Service MP3 word error rate at most 2 %", importance="HIGH",
         text="every service MP3 is transcribed by Nemotron and measures at most 2 % word error rate",
         test="transcribe every service MP3 with Nemotron through tmp/workflows/gpu-queue.sh 63000 and score it", tags="FUNCTIONAL",
         mechanism="gpu-queue.sh takes the MiB per job, so the 63000 MiB Nemotron job waits only for the A5000; gpu2-queue.sh's fixed 2000 MiB on GPU 2 was blocked by MLflow's 2.7 GiB for 49 min; do not use a smaller checkpoint"),
    # OUTPUT
    dict(category="OUTPUT", code="MP3-ONLY", title="Every render in out/ is an MP3", importance="HIGH",
         text="find out -name '*.wav' -not -path '*/.ipynb_checkpoints/*' prints nothing",
         test="find out -name '*.wav' -not -path '*/.ipynb_checkpoints/*'", tags="FUNCTIONAL"),
    dict(category="OUTPUT", code="PEAK", title="No MP3 decodes above full scale", importance="HIGH",
         text="every MP3 in out/ decodes with a peak at most 1.0",
         test="decode every MP3 in out/ with ffmpeg and take the peak sample", tags="FUNCTIONAL"),
    dict(category="OUTPUT", code="SERVICE-FILE", title="Service MP3 plays and transcribes", importance="HIGH",
         text="the service's MP3 is an MP3 stream in ffprobe and transcribes back with at most 2 % word error rate",
         test="ffprobe the service MP3; transcribe it with Nemotron and score it", tags="FUNCTIONAL"),
    # DOCKER
    dict(category="DOCKER", code="BUILD", title="docker-build leaves the image", importance="HIGH",
         text="make -f s2pro.mk docker-build leaves IMAGE:VERSION in docker images",
         test="make -f s2pro.mk docker-build; docker images shows IMAGE:VERSION", tags="FUNCTIONAL",
         evidence="docker images: s2pro-tts:0.1.0 id 0fd810729ba9, 18.7 GB; tmp/workflows/goal-trackers/logs/goal-trackers-docker-build.log ends Successfully tagged"),
    dict(category="DOCKER", code="RUN", title="docker run serves the same requests", importance="HIGH",
         text="docker run with the GPU serves /health, /voices and an audio/mpeg /speak response",
         test="docker run --gpus device=0 and send /health, /voices and /speak; assert the MP3", tags="FUNCTIONAL",
         evidence="tmp/workflows/goal-trackers/engine-run/container_check.sh: the container returned 200 audio/mpeg 44413 bytes for engine s2pro, listed s2pro in /voices, answered 404 for auk-flash and /health 11 s after start"),
    dict(category="DOCKER", code="COMPOSE", title="compose starts the same service", importance="HIGH",
         text="docker compose --env-file .env up -d from service/ starts the same service",
         test="cd service; docker compose --env-file .env up -d; curl /health; curl /speak", tags="FUNCTIONAL"),
    dict(category="DOCKER", code="WEIGHTS", title="Weights from the HF cache, offline", importance="HIGH",
         text="the weights mount from the Hugging Face cache read-only and HF_HUB_OFFLINE=1 is set",
         test="docker inspect the image Env for HF_HUB_OFFLINE and the mount; run the container offline", tags="FUNCTIONAL",
         evidence="service/Dockerfile ENV HF_HUB_OFFLINE=1; service/compose.yml mounts ${HF_CACHE}:/root/.cache/huggingface:ro; wip/s2pro-service/verify/r1-container_test.json served from the mounted cache"),
    dict(category="DOCKER", code="HEALTHY", title="Healthy during and after the load", importance="HIGH",
         text="docker ps reports healthy, not starting, by the time the model has loaded; start_period covers the measured 292 s in-container load",
         test="docker run the image, watch docker ps; compare start_period with the measured load", tags="FUNCTIONAL",
         mechanism="the default engine loads in a background thread, so /health answers 200 during the load; start_period 300 s covers the measured 292 s container load",
         evidence="tmp/workflows/goal-trackers/engines.json: docker ps reported healthy during the load; service/Dockerfile HEALTHCHECK start-period 300 s against the 266 s in-container load in r1-container_test.json"),
    dict(category="DOCKER", code="EARLY-HEALTH", title="/health answers before the model loads", importance="HIGH",
         text="GET /health answers 200 before the model is loaded, so a probe passes during the load",
         test="docker run the image and GET /health during the load; assert 200 and loaded false", tags="FUNCTIONAL, UNIT",
         evidence="test_health_answers_while_the_default_engine_loads passes; engine-run/result.json /health 200 at 11 s with loaded false during the container load"),
    dict(category="DOCKER", code="CONFIG", title="Every runtime setting is an ENV default", importance="HIGH",
         text="the image accepts every runtime setting as an environment variable and declares each default with ENV; service/README.md gives the docker run -e line and the compose variable",
         test="docker inspect --format '{{json .Config.Env}}' IMAGE lists each setting; run with and without -e", tags="FUNCTIONAL, MANUAL",
         mechanism="app.py reads VOICES_DIR, ENGINE, MAX_TEXT_CHARS and IDLE_UNLOAD_SECONDS; the image must declare each with ENV so docker run without -e shows the documented value"),
    dict(category="DOCKER", code="KEEPALIVE", title="Keep-alive configurable in the image", importance="HIGH",
         text="docker run -e IDLE_UNLOAD_SECONDS=<n> unloads the model after n seconds without a request, /health reports it unloaded and the next request reloads",
         test="docker run -e IDLE_UNLOAD_SECONDS=10; wait 15 s; GET /health loaded false; POST /speak returns 200", tags="FUNCTIONAL"),
    # REGISTRY
    dict(category="IMAGE", code="PUSH", title="docker-push pushes both tags", importance="HIGH",
         text="make -f s2pro.mk docker-push pushes IMAGE:VERSION and IMAGE:latest to registry.nas.stellars-tech.eu:8443/konrad.jelen/leftenant-voice/s2pro-tts",
         test="make -n -f s2pro.mk docker-push shows both pushes; run it only with the owner's approval", tags="MANUAL"),
    dict(category="IMAGE", code="PULL", title="Pull-back serves an MP3", importance="HIGH",
         text="a docker pull of the pushed tag, run back, serves an MP3",
         test="docker pull IMAGE:VERSION; docker run --gpus device=0; POST /speak; assert audio/mpeg", tags="FUNCTIONAL"),
    dict(category="IMAGE", code="ENGINE-IMAGE", title="Engine-layer image awaits the owner's push", importance="HIGH",
         text="the image at :0.1.0 is built and tested locally with the engine layer; no push is made until the owner approves",
         test="docker images shows s2pro-tts:0.1.0 id 0fd810729ba9; the container check serves an MP3; do not run docker-push", tags="MANUAL"),
    # TESTS
    dict(category="TESTS", code="UNIT", title="make test runs the unit suite", importance="HIGH",
         text="make test runs the text splitter, sentence join and level match, voice loader, API with a stub speaker, error paths and settings including IDLE_UNLOAD_SECONDS; no GPU, under a minute",
         test="make test; set IDLE_UNLOAD_SECONDS and assert the reported seconds-until-unload changes", tags="UNIT"),
    dict(category="TESTS", code="FUNCTIONAL", title="make test-functional runs the functional suite", importance="HIGH",
         text="make test-functional boots the real service natively and the image where the daemon allows GPU containers, sends real requests and checks the MP3, error codes, idle unload and reload",
         test="make test-functional", tags="FUNCTIONAL"),
    dict(category="TESTS", code="CAN-FAIL", title="Both suites can fail", importance="HIGH",
         text="a deliberately wrong assertion makes each suite exit non-zero; one failing run of each is recorded before the green run",
         test="break one assertion in each suite, run it, record the non-zero exit, then restore", tags="UNIT, FUNCTIONAL"),
    dict(category="TESTS", code="LEFTOVER", title="Functional suite leaves nothing behind", importance="MEDIUM",
         text="after make test-functional no test uvicorn process and no s2pro-tts container remain",
         test="after make test-functional run pgrep -f uvicorn and docker ps; expect no test process or s2pro-tts container", tags="FUNCTIONAL"),
]

DEFECT_CATEGORIES = {
    "OUTPUT": ("Output", "MP3 files and levels: every render an MP3, no decode above full scale, the service's MP3"),
    "DOCKER": ("Docker", "The image, its compose stack and the make targets around them"),
    "SERVE": ("Service", "The HTTP API and the S2 Pro renderer that feeds it"),
}

DEFECTS = [
    dict(category="OUTPUT", code="PEAK", severity="MAJOR",
         title="MP3s decode above full scale",
         text="three delivered MP3s decode above full scale, peaks auk 1.0268, auk-flash 1.0103, define-scottish 1.0104, though their WAV peak was 0.98; cause: no headroom before MP3 encoding; fix: scale to -1 dBFS in src/audio_out.py and make mp3",
         repro="decode out/trial/status-grimaldus-auk.mp3, -auk-flash.mp3 and -define-scottish.mp3 and read the peak sample; recorded in tmp/workflows/tts-trial/verify.json",
         tags="FUNCTIONAL",
         root_cause="write_render and the make mp3 rule feed libmp3lame at the WAV peak of 0.98; MP3 decoding overshoots by up to 0.05, so the decoded peak passes 1.0"),
    dict(category="DOCKER", code="MP3-STEP", severity="MEDIUM",
         title="AuK render leaves a WAV in out/",
         text="an AuK render to out/ keeps its WAV because auk.mk has no make mp3 step; fix: run make mp3 at the end of the auk.mk speak target; `auk.mk`",
         repro="make -n -f auk.mk speak MODEL=auk OUT=out/trial/x.wav; the recipe ends at the python call and has no make mp3",
         tags="MANUAL",
         root_cause="auk.mk speak lost its $(MAKE) -f Makefile mp3 step; define.mk still carries the same step"),
    dict(category="OUTPUT", code="FISH-MP3", severity="MEDIUM",
         title="Fish render through the MP3 writer never run",
         text="the Fish render path through src/audio_out.py write_render has never been executed; the out/fish MP3s were made by make mp3 from WAVs; fix: run make -f fish.mk speak to an .mp3 and measure it",
         repro="compare the mtimes of out/fish/*.mp3 (14:44) with their .json sidecars (06:19-08:42): the MP3s were converted later by make mp3, not written by write_render",
         tags="FUNCTIONAL",
         root_cause="the mp3-out change tested write_render on src/speak.py and a scratch file, not on src/fish/speak_fish.py; the out/fish renders predate it and make mp3 converted them"),
    dict(category="SERVE", code="HISS", severity="MEDIUM",
         title="Loudness match raises background hiss",
         text="per-sentence gain to the text median raises the background hiss of a quiet sentence by up to 6.9 dB; proposed fix: cap the gain at +3 dB and A/B against the winner; the owner chose this sound by ear, decision pending; `src/fish/speak_s2pro.py` level_and_join",
         repro="grep -n '6.9 dB' references/fish-audio-s2-pro.md; the gain to the median was applied to the whole sentence, noise included",
         tags="MANUAL",
         root_cause="level_and_join applies one gain per sentence to reach the text median; a quiet sentence's noise is raised by the same amount"),
]


def main():
    """Author both trackers and close the criteria whose evidence already exists."""
    assert ACC.exists(), f"missing {ACC}"
    assert DEF.exists(), f"missing {DEF}"
    run("author", str(ACC), "--handle", AUTHOR, "--name", "Konrad Jelen")
    run("author", str(DEF), "--handle", AUTHOR, "--name", "Konrad Jelen")

    for item in CRITERIA:
        item = dict(item)
        name, description = CATEGORIES[item["category"]]
        ids = existing(ACC)
        if (item["category"], item["code"]) not in ids:
            item["name"], item["description"] = name, description
        add(ACC, item)

    for item in CRITERIA:
        if "evidence" not in item:
            continue
        entries = {entry["code"]: entry for entry in json.loads(run("list", str(ACC), "--json", quiet=True))
                   if entry["category"] == item["category"]}
        entry = entries[item["code"]]
        if entry["status"] == "closed":
            continue
        run("close", str(ACC), "--id", entry["id"], "--author", AUTHOR,
            "--event", "verified", "--evidence", item["evidence"])

    for item in DEFECTS:
        item = dict(item)
        name, description = DEFECT_CATEGORIES[item["category"]]
        ids = existing(DEF)
        if (item["category"], item["code"]) not in ids:
            item["name"], item["description"] = name, description
        add(DEF, item)

    print("done")


if __name__ == "__main__":
    main()
