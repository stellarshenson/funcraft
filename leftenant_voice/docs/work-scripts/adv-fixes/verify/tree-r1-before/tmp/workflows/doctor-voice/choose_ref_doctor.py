"""Choose the doctor reference clip as stage 04 says: highest similarity to the doctor centroid among trials with word error rate <= 0.10.

Run from P in .venv-tools. Reads the two trial JSONs, writes resources/voices/doctor/chosen.txt and wip/trials/doctor-choice.json.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, "src")
from wer import word_error_rate  # noqa: E402

text = Path("wip/trials/test-sentence.txt").read_text()
heard = json.loads(Path("wip/trials/doctor-trials-words.json").read_text())
speaker = json.loads(Path("wip/trials/doctor-trials-speaker.json").read_text())
rows = [{"ref": n, "wer": word_error_rate(text, heard[f"wip/trials/doctor-ref{n}.wav"]),
         "similarity": speaker[f"wip/trials/doctor-ref{n}.wav"]["doctor"], "heard": heard[f"wip/trials/doctor-ref{n}.wav"]} for n in (1, 2, 3)]
passing = [r for r in rows if r["wer"] <= 0.10] or rows  # all fail: take the best similarity and the report says so
best = max(passing, key=lambda r: r["similarity"])
Path("resources/voices/doctor/chosen.txt").write_text(f"{best['ref']}\n")
Path("wip/trials/doctor-choice.json").write_text(json.dumps({"rows": rows, "chosen": best["ref"], "any_passing": any(r["wer"] <= 0.10 for r in rows)}, indent=1))
print(rows, best["ref"])
