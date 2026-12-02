"""HTTP API over the installed text-to-speech engines: POST /speak returns an MP3.

Run: `make -f s2pro.mk serve` (native) or the Docker image. Settings come from environment variables:
VOICES_DIR, ENGINE (default s2pro), MAX_TEXT_CHARS (default 3000), IDLE_UNLOAD_SECONDS (default 3600).

The default engine loads in the background at start, so `/health` answers while the model loads. One engine is
resident at a time: a request for another engine unloads the resident one first, because the models do not fit
one GPU together. After IDLE_UNLOAD_SECONDS without a request the resident engine is unloaded; the next request
loads it again. One lock covers load, unload and synthesis, so only one of them runs at a time.

`/health` reports the load as `state`: `downloading` while the weights come from Hugging Face, `loading` while
the model is built, `ready` when the last load succeeded, and `error` with the message in `error` when it failed.

`GET /` serves the page in `service/static`. The page sets the Hugging Face token with `POST /settings/hf-token`;
the token lives in this process's memory for the session and reaches the weight download. The page also uploads
reference recordings as new voices into the writable `VOICES_DIR`, which starts as a copy of `SEED_VOICES_DIR`.
"""
import io
import os
import re
import shutil
import tempfile
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path

import soundfile
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel
from starlette.background import BackgroundTask

from audio_out import write_render
from engine import Engine, EngineError, voice_names
from registry import UnknownEngineError, available_engines, get_engine

STATIC_DIR = Path(__file__).resolve().parent / "static"
VOICES_DIR = Path(os.environ.get("VOICES_DIR", Path(__file__).resolve().parent / "voices"))
SEED_VOICES_DIR = Path(os.environ["SEED_VOICES_DIR"]) if os.environ.get("SEED_VOICES_DIR") else None
DEFAULT_ENGINE = os.environ.get("ENGINE", "s2pro")
MAX_TEXT_CHARS = int(os.environ.get("MAX_TEXT_CHARS", "3000"))
IDLE_UNLOAD_SECONDS = float(os.environ.get("IDLE_UNLOAD_SECONDS", "3600"))
WATCH_SECONDS = 5.0
MAX_TRANSCRIPT_CHARS = 1000
MAX_UPLOAD_BYTES = 25 * 1024 * 1024
UPLOAD_MIN_SECONDS, UPLOAD_MAX_SECONDS = 3.0, 30.0
VOICE_NAME = re.compile(r"[a-z0-9][a-z0-9_-]{0,39}")

hf_token = os.environ.get("HF_TOKEN") or None


def _hf_token() -> str | None:
    """The Hugging Face token set through the page, read when an engine loads so a new token is used."""
    return hf_token


ENGINES = available_engines(VOICES_DIR, _hf_token)
lock = threading.Lock()
upload_lock = threading.Lock()
loaded_engine: str | None = None
state = "loading"
load_error: str | None = None
last_request = time.monotonic()
busy = False


def seed_voices() -> None:
    """Copy the bundled voices into the writable folder, overwriting bundled files and leaving uploads."""
    if SEED_VOICES_DIR is None or not SEED_VOICES_DIR.is_dir():
        return
    if SEED_VOICES_DIR.resolve() == Path(VOICES_DIR).resolve():
        return
    shutil.copytree(SEED_VOICES_DIR, VOICES_DIR, dirs_exist_ok=True)


def uploaded_voices() -> list[str]:
    """The voices in `VOICES_DIR` that the seed did not provide."""
    if SEED_VOICES_DIR is None:
        return voice_names(VOICES_DIR)
    return [name for name in voice_names(VOICES_DIR)
            if not (SEED_VOICES_DIR / f"{name}.wav").is_file()]


def is_bundled(name: str) -> bool:
    """Whether the voice came with the image, so it cannot be deleted or replaced."""
    return SEED_VOICES_DIR is not None and (SEED_VOICES_DIR / f"{name}.wav").is_file()


class SpeakRequest(BaseModel):
    """Body of POST /speak; `engine` defaults to the service's ENGINE."""

    text: str
    voice: str = "grimaldus"
    engine: str | None = None


class TokenRequest(BaseModel):
    """Body of POST /settings/hf-token; an empty token clears the stored one."""

    token: str


def _report_state(phase: str) -> None:
    """Record a load phase an engine reports; `/health` reads it."""
    global state
    state = phase


def _switch_to(engine: Engine) -> None:
    """Make `engine` the resident one, unloading the previous engine; the caller holds `lock`."""
    global loaded_engine, state, load_error, last_request
    if loaded_engine == engine.name:
        return
    start = time.time()
    if loaded_engine is not None:
        ENGINES[loaded_engine].unload()
        loaded_engine = None
    state, load_error = "loading", None
    try:
        engine.load(_report_state)
    except Exception as error:
        state, load_error = "error", f"the {engine.name} engine failed to load: {error}"
        raise
    loaded_engine = engine.name
    state = "ready"
    # The countdown starts when the model is ready: a cold start downloads for minutes before the load ends
    last_request = time.monotonic()
    print(f"engine {engine.name} loaded in {time.time() - start:.0f} s", flush=True)


def _load_default(engine: Engine) -> None:
    """Load the default engine outside the request path, so `/health` answers during the load."""
    with lock:
        try:
            _switch_to(engine)
        except Exception as error:  # recorded in state and load_error; the next request retries the load
            print(f"the default engine failed to load: {error}", flush=True)


def _unload_when_idle() -> None:
    """Watcher thread: free the resident engine after IDLE_UNLOAD_SECONDS idle; never during a synthesis."""
    global loaded_engine
    while True:
        time.sleep(WATCH_SECONDS)
        if loaded_engine is None or time.monotonic() - last_request < IDLE_UNLOAD_SECONDS:
            continue
        if not lock.acquire(blocking=False):  # a synthesis or a load holds it
            continue
        try:
            if loaded_engine is None or time.monotonic() - last_request < IDLE_UNLOAD_SECONDS:
                continue
            name = loaded_engine
            ENGINES[name].unload()
            loaded_engine = None
            print(f"engine {name} unloaded after idle time", flush=True)
        finally:
            lock.release()


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Seed the writable voice folder, then start the default engine's load and the idle watcher.

    A bad ENGINE stops the service here.
    """
    seed_voices()
    default = get_engine(ENGINES, DEFAULT_ENGINE)
    threading.Thread(target=_load_default, args=(default,), daemon=True).start()
    threading.Thread(target=_unload_when_idle, daemon=True).start()
    yield


app = FastAPI(title="Text to MP3", lifespan=lifespan)


@app.get("/")
def index() -> FileResponse:
    """The web page."""
    return FileResponse(STATIC_DIR / "index.html", media_type="text/html")


@app.get("/settings")
def settings() -> dict:
    """The page's settings: whether a token is set, the default engine and the text limit; never the token."""
    return {"hf_token_set": hf_token is not None, "default_engine": DEFAULT_ENGINE,
            "max_text_chars": MAX_TEXT_CHARS}


@app.post("/settings/hf-token")
def set_hf_token(request: TokenRequest) -> dict:
    """Set the Hugging Face token for this process's session; an empty token clears it. Never returns it."""
    global hf_token
    hf_token = request.token.strip() or None
    return {"hf_token_set": hf_token is not None}


@app.get("/health")
def health() -> dict:
    """Always 200: whether an engine is loaded, the load state and error, and the seconds to its idle unload."""
    left = max(0.0, IDLE_UNLOAD_SECONDS - (time.monotonic() - last_request))
    return {"status": "ok", "loaded": loaded_engine is not None, "state": state, "error": load_error,
            "engine": loaded_engine, "busy": busy,
            "seconds_until_unload": round(left) if loaded_engine is not None else None}


@app.get("/voices")
def voices() -> dict:
    """Each installed engine and the voices it can speak, and the uploaded voices."""
    return {"voices": {name: engine.voices() for name, engine in ENGINES.items()},
            "uploaded": uploaded_voices()}


@app.post("/voices", status_code=201)
def add_voice(name: str = Form(...), text: str = Form(...), file: UploadFile = File(...)) -> dict:
    """Clone a voice from a reference WAV and its transcript.

    Raises:
        HTTPException: 422 for a bad name, transcript, audio or duration; 409 when the name already exists;
        413 when the file is over `MAX_UPLOAD_BYTES`.
    """
    if not VOICE_NAME.fullmatch(name):
        raise HTTPException(422, "the voice name must match ^[a-z0-9][a-z0-9_-]{0,39}$")
    transcript = text.strip()
    if not 1 <= len(transcript) <= MAX_TRANSCRIPT_CHARS:
        raise HTTPException(422, f"the transcript has {len(transcript)} characters; "
                                 f"it must be 1 to {MAX_TRANSCRIPT_CHARS}")
    data = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, f"the reference is over {MAX_UPLOAD_BYTES} bytes")
    try:
        audio, rate = soundfile.read(io.BytesIO(data), dtype="float32", always_2d=True)
    except Exception as error:
        raise HTTPException(422, f"the reference is not a readable audio file: {error}") from error
    seconds = len(audio) / rate
    if not UPLOAD_MIN_SECONDS <= seconds <= UPLOAD_MAX_SECONDS:
        raise HTTPException(422, f"the reference is {seconds:.1f} s; "
                                 f"it must be {UPLOAD_MIN_SECONDS:.0f} to {UPLOAD_MAX_SECONDS:.0f} s")
    wav_path = Path(VOICES_DIR) / f"{name}.wav"
    txt_path = Path(VOICES_DIR) / f"{name}.txt"
    with upload_lock:
        if is_bundled(name) or (wav_path.exists() and txt_path.exists()):
            raise HTTPException(409, f"the voice {name!r} already exists; delete it before uploading it again")
        try:
            txt_path.write_text(transcript)
            soundfile.write(wav_path, audio.mean(axis=1), rate, subtype="PCM_16")
        except Exception as error:
            wav_path.unlink(missing_ok=True)
            txt_path.unlink(missing_ok=True)
            raise HTTPException(422, f"the voice could not be written: {error}") from error
    return {"name": name}


@app.delete("/voices/{name}")
def delete_voice(name: str) -> dict:
    """Delete an uploaded voice.

    Raises:
        HTTPException: 404 for an unknown name, 409 for a bundled voice.
    """
    if is_bundled(name):
        raise HTTPException(409, f"the voice {name!r} came with the image and cannot be deleted")
    if name not in voice_names(VOICES_DIR):
        raise HTTPException(404, f"unknown voice {name!r}")
    with upload_lock:
        (Path(VOICES_DIR) / f"{name}.wav").unlink(missing_ok=True)
        (Path(VOICES_DIR) / f"{name}.txt").unlink(missing_ok=True)
    return {"deleted": name}


@app.post("/speak")
def speak(request: SpeakRequest) -> FileResponse:
    """Speak the text with the named engine and voice and return the MP3 (`audio/mpeg`).

    Raises:
        HTTPException: 404 for an unknown engine or voice, 422 for empty or too long text, 500 when the
        engine cannot load or speak.
    """
    global loaded_engine, last_request, busy
    text = request.text.strip()
    if not text:
        raise HTTPException(422, "text is empty")
    if len(text) > MAX_TEXT_CHARS:
        raise HTTPException(422, f"text has {len(text)} characters; the limit is {MAX_TEXT_CHARS}")
    try:
        engine = get_engine(ENGINES, request.engine or DEFAULT_ENGINE)
    except UnknownEngineError as error:
        raise HTTPException(404, str(error)) from error
    if request.voice not in engine.voices():
        raise HTTPException(404, f"unknown voice {request.voice!r} for engine {engine.name}; "
                                 f"available: {engine.voices()}")
    with lock:
        busy = True
        try:
            _switch_to(engine)
            audio, rate = engine.speak(text, request.voice)
        except ValueError as error:
            raise HTTPException(422, str(error)) from error
        except Exception as error:
            # A failed synthesis may leave the engine unusable: free it, so the next request loads a fresh one
            loaded_engine = None
            engine.unload()
            if isinstance(error, EngineError):
                raise HTTPException(500, str(error)) from error
            raise
        finally:
            busy = False
            last_request = time.monotonic()
    folder = tempfile.mkdtemp()
    mp3 = write_render(Path(folder) / "speech.mp3", audio, rate)
    return FileResponse(mp3, media_type="audio/mpeg", filename="speech.mp3",
                        background=BackgroundTask(lambda: (mp3.unlink(), Path(folder).rmdir())))
