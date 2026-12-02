"""HTTP API over the installed text-to-speech engines: POST /speak returns an MP3.

Run: `make -f s2pro.mk serve` (native) or the Docker image. Settings come from environment variables:
VOICES_DIR, ENGINE (default s2pro), MAX_TEXT_CHARS (default 3000), IDLE_UNLOAD_SECONDS (default 3600).

The default engine loads in the background at start, so `/health` answers while the model loads. One engine is
resident at a time: a request for another engine unloads the resident one first, because the models do not fit
one GPU together. After IDLE_UNLOAD_SECONDS without a request the resident engine is unloaded; the next request
loads it again. One lock covers load, unload and synthesis, so only one of them runs at a time.

`/health` reports the load as `state`: `downloading` while the weights come from Hugging Face, `loading` while
the model is built, `ready` when the last load succeeded, and `error` with the message in `error` when it failed.
"""
import os
import tempfile
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from starlette.background import BackgroundTask

from audio_out import write_render
from engine import Engine, EngineError
from registry import UnknownEngineError, available_engines, get_engine

VOICES_DIR = Path(os.environ.get("VOICES_DIR", Path(__file__).resolve().parent / "voices"))
DEFAULT_ENGINE = os.environ.get("ENGINE", "s2pro")
MAX_TEXT_CHARS = int(os.environ.get("MAX_TEXT_CHARS", "3000"))
IDLE_UNLOAD_SECONDS = float(os.environ.get("IDLE_UNLOAD_SECONDS", "3600"))
WATCH_SECONDS = 5.0

ENGINES = available_engines(VOICES_DIR)
lock = threading.Lock()
loaded_engine: str | None = None
state = "loading"
load_error: str | None = None
last_request = time.monotonic()
busy = False


class SpeakRequest(BaseModel):
    """Body of POST /speak; `engine` defaults to the service's ENGINE."""

    text: str
    voice: str = "grimaldus"
    engine: str | None = None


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
    """Start the default engine's load and the idle watcher; a bad ENGINE stops the service here."""
    default = get_engine(ENGINES, DEFAULT_ENGINE)
    threading.Thread(target=_load_default, args=(default,), daemon=True).start()
    threading.Thread(target=_unload_when_idle, daemon=True).start()
    yield


app = FastAPI(title="Text to MP3", lifespan=lifespan)


@app.get("/health")
def health() -> dict:
    """Always 200: whether an engine is loaded, the load state and error, and the seconds to its idle unload."""
    left = max(0.0, IDLE_UNLOAD_SECONDS - (time.monotonic() - last_request))
    return {"status": "ok", "loaded": loaded_engine is not None, "state": state, "error": load_error,
            "engine": loaded_engine, "busy": busy,
            "seconds_until_unload": round(left) if loaded_engine is not None else None}


@app.get("/voices")
def voices() -> dict:
    """Each installed engine and the voices it can speak."""
    return {"voices": {name: engine.voices() for name, engine in ENGINES.items()}}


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
            engine.unload()
            loaded_engine = None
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
