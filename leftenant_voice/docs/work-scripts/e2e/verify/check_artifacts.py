"""Independent checks of the e2e artifacts: MP3 duration, transcript WER, model numbers and states."""

import json
import sys
from pathlib import Path

LOGS = Path("/home/lab/workspace/private/funcraft/leftenant_voice/wip/e2e/logs")
E2E = Path("/home/lab/workspace/private/funcraft/leftenant_voice/wip/e2e")
SENTENCE = "The fleet moves at dawn and the forge burns all night."

MPEG1_LAYER3_KBPS = [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320]
SAMPLE_RATES = {0: 44100, 1: 48000, 2: 32000, 3: 0}


def walk_mp3(data: bytes) -> dict:
    """Walk MPEG1 Layer III frames and return frames, samples and duration."""
    pos = 0
    if data[:3] == b"ID3":
        tag_size = (data[6] << 21) | (data[7] << 14) | (data[8] << 7) | data[9]
        pos = 10 + tag_size
    frames = 0
    first = None
    last_error = ""
    while pos + 4 <= len(data):
        b1, b2, b3, b4 = data[pos:pos + 4]
        if b1 != 0xFF or (b2 & 0xE0) != 0xE0:
            last_error = f"no sync at {pos}"
            break
        version = (b2 >> 3) & 0x3
        layer = (b2 >> 1) & 0x3
        bitrate_index = (b3 >> 4) & 0xF
        rate_index = (b3 >> 2) & 0x3
        padding = (b3 >> 1) & 0x1
        if version != 3 or layer != 1 or bitrate_index in (0, 15) or rate_index == 3:
            last_error = f"bad header at {pos}: {b1:02x} {b2:02x} {b3:02x} {b4:02x}"
            break
        bitrate = MPEG1_LAYER3_KBPS[bitrate_index] * 1000
        rate = SAMPLE_RATES[rate_index]
        length = (144 * bitrate) // rate + padding
        if length < 4 or pos + length > len(data):
            last_error = f"frame overruns at {pos}"
            break
        if first is None:
            first = {"kbps": bitrate // 1000, "sample_rate": rate, "mono": (b4 >> 6) == 3}
        frames += 1
        pos += length
    return {"frames": frames, "samples": frames * 1152,
            "duration": frames * 1152 / 44100.0, "first": first,
            "end_offset": pos, "file_bytes": len(data), "stop": last_error}


def wer(reference: str, hypothesis: str) -> float:
    """Word error rate, case- and punctuation-insensitive."""
    norm = lambda text: text.lower().replace(".", "").replace(",", "").split()
    ref, hyp = norm(reference), norm(hypothesis)
    rows = list(range(len(hyp) + 1))
    for i, word in enumerate(ref, 1):
        previous, rows[0] = rows[0], i
        for j, other in enumerate(hyp, 1):
            previous, rows[j] = rows[j], min(rows[j] + 1, rows[j - 1] + 1,
                                            previous + (word != other))
    return rows[-1] / len(ref) if ref else 1.0


def main() -> int:
    result = {}
    data = (E2E / "speech.mp3").read_bytes()
    result["mp3"] = walk_mp3(data)
    ffprobe = json.loads((LOGS / "ffprobe-speech.json").read_text())
    result["ffprobe"] = {"size": int(ffprobe["format"]["size"]),
                         "duration": float(ffprobe["format"]["duration"]),
                         "format": ffprobe["format"]["format_name"],
                         "codec": ffprobe["streams"][0]["codec_name"]}
    result["mp3_matches_ffprobe"] = (
        result["ffprobe"]["size"] == result["mp3"]["file_bytes"]
        and abs(result["ffprobe"]["duration"] - result["mp3"]["duration"]) < 0.05
        and result["ffprobe"]["format"] == "mp3"
        and result["ffprobe"]["codec"] == "mp3")

    text = json.loads((E2E / "transcribe.json").read_text())
    transcript = text.get("text", "")
    result["transcript"] = {"text": transcript, "wer_recomputed": wer(SENTENCE, transcript),
                            "exact_lowercase_match": transcript.lower().strip(". ") == SENTENCE.lower().strip(". "),
                            "language": text.get("language"), "wording": text.get("wording")}
    result["wer_recorded"] = json.loads((LOGS / "wer.json").read_text())["wer"]

    before = {m["name"]: m for m in json.loads((LOGS / "models-before.json").read_text())["models"]}
    after = {m["name"]: m for m in json.loads((LOGS / "models-after.json").read_text())["models"]}
    deleted = json.loads((LOGS / "delete-nemotron.json").read_text())
    result["models"] = {
        "nemotron_before_bytes": before["nemotron"]["bytes"],
        "nemotron_before_loaded": before["nemotron"]["loaded"],
        "s2pro_before_bytes": before["s2pro"]["bytes"],
        "s2pro_after_bytes": after["s2pro"]["bytes"],
        "nemotron_after_bytes": after["nemotron"]["bytes"],
        "nemotron_after_cached": after["nemotron"]["cached"],
        "nemotron_after_loaded": after["nemotron"]["loaded"],
        "freed_bytes": deleted["freed_bytes"],
        "freed_equals_before": deleted["freed_bytes"] == before["nemotron"]["bytes"],
        "s2pro_unchanged": before["s2pro"]["bytes"] == after["s2pro"]["bytes"],
        "after_is_uncached": not after["nemotron"]["cached"] and after["nemotron"]["bytes"] == 0
                            and not after["nemotron"]["loaded"],
    }

    headers = (LOGS / "transcribe-503.headers").read_text().replace("\r", "")
    lines = [line.strip() for line in headers.splitlines() if line.strip()]
    retry = [line.split(":", 1)[1].strip() for line in lines if line.lower().startswith("retry-after:")]
    result["transcribe_503"] = {
        "status_line": lines[0] if lines else "",
        "retry_after": retry[0] if retry else None,
        "body": json.loads((LOGS / "transcribe-503.json").read_text()),
    }
    result["health_after_delete_asr"] = json.loads((LOGS / "health-after-delete.json").read_text())["asr"]
    result["health_after_503_asr"] = json.loads((LOGS / "health-after-503.json").read_text())["asr"]

    ready_lines = (LOGS / "ready.log").read_text().splitlines()
    samples = [line for line in ready_lines if "exit=" in line]
    result["readiness"] = {
        "samples": len(samples),
        "first": samples[0] if samples else "",
        "last": samples[-1] if samples else "",
        "final_line": ready_lines[-1] if ready_lines else "",
        "error_samples": sum(1 for line in samples if "ERROR state:" in line),
        "ready_samples": sum(1 for line in samples if '"state":"ready"' in line
                             and '"asr":{"available":true,"loaded":true,"state":"ready"' in line),
        "exit_code": (LOGS / "ready.exit").read_text().strip(),
    }
    result["phase_b_exit"] = (LOGS / "phase-b.exit").read_text().strip()
    result["volume"] = {
        "blob_store_after_delete": (LOGS / "volume-after-delete.txt").read_text().splitlines()[0],
        "nemotron_weight_blob_present": "PRESENT 67496013734" in (LOGS / "volume-after-delete.txt").read_text(),
    }
    result["after_check"] = json.loads((LOGS / "models-after-check.json").read_text())
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
