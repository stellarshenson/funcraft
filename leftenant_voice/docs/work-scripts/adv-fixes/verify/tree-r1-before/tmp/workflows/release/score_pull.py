"""Score the pull-back MP3: ffprobe, a full decode, and the Nemotron word error rate.

Run from P after the ASR job:
    .venv-tools/bin/python -I tmp/workflows/release/score_pull.py
Reads pull-check.json and pull-asr.json and writes pull-measure.json.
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


def main() -> None:
    """Compare the transcript with the posted text and record the measure."""
    check = json.loads((W / "pull-check.json").read_text())
    heard = json.loads((W / "pull-asr.json").read_text())
    mp3 = W / "pull-speak.mp3"
    reference = check["request"]["body"]["text"]
    transcript = next(iter(heard.values()))["text"]
    probe = subprocess.run(
        [str(FFPROBE), "-v", "error", "-show_entries", "format=format_name,duration",
         "-of", "json", str(mp3)], capture_output=True, text=True, timeout=60)
    decode = subprocess.run([str(FFMPEG), "-v", "error", "-nostdin", "-i", str(mp3), "-f", "null", "-"],
                            capture_output=True, text=True, timeout=300)
    result = {
        "reference": reference, "heard": transcript,
        "wer": round(word_error_rate(reference, transcript), 3),
        "format": json.loads(probe.stdout)["format"] if probe.returncode == 0 else probe.stderr,
        "decodes": decode.returncode == 0 and not decode.stderr.strip(),
        "decode_error": decode.stderr.strip(),
    }
    (W / "pull-measure.json").write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
