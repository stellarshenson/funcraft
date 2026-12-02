"""Score every service MP3 in the project: ffprobe format and duration, a full decode, and the Nemotron WER.

Run from P after the ASR jobs (criteria_asr.sh and the suite pair job):
    .venv-tools/bin/python -I tmp/workflows/release/score_service.py
Reads criteria-asr.json and suite-asr.json and writes criteria-measure.json: for each MP3 the posted text,
the transcript, the word error rate, the ffprobe format and duration, and whether ffmpeg decodes it.
"""
import json
import subprocess
import sys
from pathlib import Path

P = Path("/home/lab/workspace/private/funcraft/leftenant_voice")
W = P / "tmp/workflows/release"
sys.path.insert(0, str(P / "src"))

from wer import word_error_rate  # noqa: E402

FFPROBE = P / "wip/s2pro-service/verify/bin/ffprobe"
FFMPEG = P / "wip/s2pro-service/verify/bin/ffmpeg"
SUITE = P / "tmp/workflows/goal-trackers"
BROTHERS = "Brothers, we stand upon the wall and we do not yield."
TEXTS = {
    W / "compose-speak.mp3": ("The reactor hums beneath the deck and the servitors keep their vigil. "
                              "Count the shells before the gate opens."),
    W / "keepalive-speak.mp3": "The reactor hums beneath the deck and the servitors keep their vigil.",
    SUITE / "functional-native.mp3": BROTHERS,
    SUITE / "functional-container.mp3": BROTHERS,
}


def transcripts() -> dict[str, dict]:
    """Every transcript from both ASR files, keyed by the resolved MP3 path."""
    heard = {}
    for source in ("criteria-asr.json", "suite-asr.json"):
        for path, found in json.loads((W / source).read_text()).items():
            heard[str(Path(path).resolve())] = found
    return heard


def main() -> None:
    """Score every MP3 that has both a transcript and a posted text; write and print the JSON."""
    heard = transcripts()
    result = {}
    for path, reference in TEXTS.items():
        probe = subprocess.run(
            [str(FFPROBE), "-v", "error", "-show_entries", "format=format_name,duration",
             "-of", "json", str(path)], capture_output=True, text=True, timeout=60)
        decode = subprocess.run(
            [str(FFMPEG), "-v", "error", "-nostdin", "-i", str(path), "-f", "null", "-"],
            capture_output=True, text=True, timeout=300)
        found = heard.get(str(path.resolve()))
        result[str(path.relative_to(P))] = {
            "reference": reference,
            "heard": found["text"] if found else None,
            "wer": None if found is None else round(word_error_rate(reference, found["text"]), 3),
            "format": json.loads(probe.stdout)["format"] if probe.returncode == 0 else probe.stderr,
            "decodes": decode.returncode == 0 and not decode.stderr.strip(),
            "decode_error": decode.stderr.strip(),
        }
    (W / "criteria-measure.json").write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1), flush=True)


if __name__ == "__main__":
    main()
