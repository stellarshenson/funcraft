"""A stub-engine boot of the service for the apply-phase auth check: no model, no GPU, no ffmpeg."""
import os
import sys
from pathlib import Path

PROJECT = Path("/home/lab/workspace/private/funcraft/leftenant_voice")
os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ["S2PRO_PASSWORD"] = "apply-check-password"
os.environ["TOKENS_FILE"] = str(PROJECT / "wip/auth/tokens.json")
os.environ["VOICES_DIR"] = str(PROJECT / "wip/auth/voices")
os.environ["SEED_VOICES_DIR"] = str(PROJECT / "service/voices")
sys.path.insert(0, str(PROJECT / "service"))
sys.path.insert(0, str(PROJECT / "src/fish"))
sys.path.insert(0, str(PROJECT / "src"))

import app
import numpy as np


class StubEngine:
    """One voice and one second of silence."""

    name = "stub"

    def load(self, report=None) -> None:
        pass

    def unload(self) -> None:
        pass

    def speak(self, text: str, voice: str) -> tuple[np.ndarray, int]:
        return np.zeros(16000, dtype=np.float32), 16000

    def voices(self) -> list[str]:
        return ["grimaldus"]


def fake_render(path: Path, audio: np.ndarray, rate: int) -> Path:
    """Write the MP3 header instead of encoding with ffmpeg."""
    path.write_bytes(b"ID3")
    return path


app.ENGINES = {"stub": StubEngine()}
app.DEFAULT_ENGINE = "stub"
app.write_render = fake_render

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app.app, host="127.0.0.1", port=int(sys.argv[1]), log_level="warning")
