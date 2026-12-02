"""The stub service of tests/functional/stub_service.py plus three switches the browser run uses for its loading and
refused states; the switches exist only in this process:

- POST /stub/asr-unload: the transcription model leaves memory and its state is down; its cache stays
- POST /stub/speak-fail?on=1|0: every render fails as a CUDA out-of-memory load does (500 with the reason)
- POST /stub/unload-fail?on=1|0: unloading the s2pro engine fails, so its Delete is refused (500)

The transcription model load takes 5 s. Usage: serve_harness.py PORT FOLDER [CERTFILE KEYFILE]
"""
import sys
from pathlib import Path

P = Path("/home/lab/workspace/private/funcraft/leftenant_voice")
sys.path.insert(0, str(P / "tests/functional"))

import stub_service  # noqa: E402  (reads PORT and FOLDER from sys.argv and sets up the app)
import app  # noqa: E402
import uvicorn  # noqa: E402
from engine import EngineError  # noqa: E402

stub_service.transcriber.load_seconds = 5.0
engine_unload = stub_service.engine.unload


@app.app.post("/stub/asr-unload", include_in_schema=False)
def asr_unload() -> dict:
    stub_service.transcriber.loaded = False
    app.asr_state = "down"
    return {"asr_state": app.asr_state}


@app.app.post("/stub/speak-fail", include_in_schema=False)
def speak_fail(on: int) -> dict:
    for engine in app.ENGINES.values():
        engine.fail = EngineError("the s2pro engine failed to load: CUDA out of memory. Tried to allocate 2.00 GiB") if on else None
    return {"speak_fail": bool(on)}


def failing_unload() -> None:
    raise RuntimeError("CUDA error: device-side assert triggered")


@app.app.post("/stub/unload-fail", include_in_schema=False)
def unload_fail(on: int) -> dict:
    stub_service.engine.unload = failing_unload if on else engine_unload
    return {"unload_fail": bool(on)}


tls = {"ssl_certfile": sys.argv[3], "ssl_keyfile": sys.argv[4]} if len(sys.argv) > 4 else {}
uvicorn.run(app.app, host="127.0.0.1", port=int(sys.argv[1]), log_level="warning", **tls)
