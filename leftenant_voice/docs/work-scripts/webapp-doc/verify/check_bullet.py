"""Check the README upload bullet against the running app: delete-then-reuse and both lone leftovers."""
import io
import wave

import numpy as np
from fastapi.testclient import TestClient

import app
from stubs import StubEngine


def wav_bytes(seconds: float = 4.0) -> bytes:
    """A 4 s mono PCM_16 WAV."""
    tone = (0.1 * np.sin(2 * np.pi * 220 * np.arange(int(seconds * 16000)) / 16000) * 32767).astype("<i2")
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(16000)
        file.writeframes(tone.tobytes())
    return buffer.getvalue()


def upload(client, name: str):
    """POST /voices with a 4 s reference."""
    return client.post("/voices", data={"name": name, "text": "A transcript."},
                       files={"file": ("reference.wav", wav_bytes(), "audio/wav")})


def main() -> None:
    """Run the checks against a throwaway voices folder, no seed, a stub engine."""
    from pathlib import Path
    import tempfile

    root = Path(tempfile.mkdtemp())
    app.VOICES_DIR = root / "voices"
    app.VOICES_DIR.mkdir()
    app.SEED_VOICES_DIR = None
    app.ENGINES = {"alpha": StubEngine("alpha")}
    client = TestClient(app.app)

    assert upload(client, "voice").status_code == 201
    assert upload(client, "voice").status_code == 409, "complete pair must be 409"
    assert client.delete("/voices/voice").status_code == 200
    assert upload(client, "voice").status_code == 201, "a deleted upload's name must be reusable"

    (app.VOICES_DIR / "half.wav").write_bytes(b"leftover")
    assert upload(client, "half").status_code == 201, "a lone .wav must be overwritten"
    (app.VOICES_DIR / "half.txt").write_text("leftover")
    (app.VOICES_DIR / "half.wav").unlink()
    assert upload(client, "half").status_code == 201, "a lone .txt must be overwritten"

    print("delete then reuse: ok")
    print("lone .wav overwritten: ok")
    print("lone .txt overwritten: ok")


if __name__ == "__main__":
    main()
