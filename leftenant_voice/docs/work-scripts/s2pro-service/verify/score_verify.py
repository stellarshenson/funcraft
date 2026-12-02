"""Word error rate and ECAPA similarity of the verifier's service MP3s (CPU).

Run from P in .venv-tools:
    python -I wip/s2pro-service/verify/score_verify.py wip/s2pro-service/verify/asr-fresh.json
With no ASR JSON the WER is null and the ECAPA numbers still stand. Writes verify/service_score.json.
"""
import json
import os
import sys
from pathlib import Path

os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
os.environ["CUDA_VISIBLE_DEVICES"] = ""
sys.path.insert(0, "src")
sys.path.insert(0, "src/fish")

import numpy as np  # noqa: E402
from measure_fish import speaker_similarity  # noqa: E402
from speaker_group import SPEAKER_MODEL  # noqa: E402
from speechbrain.inference.speaker import EncoderClassifier  # noqa: E402
from wer import word_error_rate  # noqa: E402

VERIFY = Path("wip/s2pro-service/verify")
SENT = "The gate is sealed and the watch does not sleep."
PARA = ("The gate is sealed and the watch does not sleep. "
        "Report to the armoury that the lamps are lit and the oil is counted.")
FILES = {"native-sentence.mp3": SENT, "native-paragraph.mp3": PARA, "native-repeat.mp3": SENT,
         "native-reload.mp3": SENT, "container-sentence.mp3": SENT, "container-paragraph.mp3": PARA,
         "container-reload.mp3": SENT}


def main() -> None:
    """Score every present file."""
    asr = json.loads(Path(sys.argv[1]).read_text()) if len(sys.argv) > 1 else {}
    classifier = EncoderClassifier.from_hparams(source=SPEAKER_MODEL, savedir="wip/speaker-model", run_opts={"device": "cpu"})
    centroids = {p.parent.name: np.load(p) for p in sorted(Path("wip/voices").glob("*/centroid.npy"))}
    result = {}
    for name, reference in sorted(FILES.items()):
        path = VERIFY / name
        if not path.exists():
            continue
        heard = asr.get(f"wip/s2pro-service/verify/{name}", {}).get("text")
        similarity = speaker_similarity(classifier, centroids, str(path))
        result[name] = {"reference": reference, "wer": None if heard is None else round(word_error_rate(reference, heard), 3),
                        "heard": heard, "similarity": similarity,
                        "own_highest": max(similarity, key=similarity.get) == "grimaldus"}
    json.dump(result, open(VERIFY / "service_score.json", "w"), indent=1)
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
