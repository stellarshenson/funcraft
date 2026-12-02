"""Verifier round 1 measure: reproduction against the winner, and the service MP3s (CPU only).

Run from P in .venv-tools after the ASR job:
    .venv-tools/bin/python -I wip/s2pro-service/verify/r1_measure.py [asr.json]
Reads verify/r1-asr.json (Nemotron word times), measures the winner and the fresh reproduction by the
brief's bars, scores the native and container service MP3s against their known texts, and checks which
files are byte-identical. Writes verify/r1-measure.json.
"""
import hashlib
import json
import os
import re
import sys
from pathlib import Path

os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
os.environ["CUDA_VISIBLE_DEVICES"] = ""
sys.path.insert(0, "src")
sys.path.insert(0, "src/fish")

import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
from measure_fish import map_words, speaker_similarity  # noqa: E402
from speak_text import split_sentences  # noqa: E402
from speaker_group import SPEAKER_MODEL  # noqa: E402
from speechbrain.inference.speaker import EncoderClassifier  # noqa: E402
from wer import word_error_rate, words  # noqa: E402

VERIFY = "wip/s2pro-service/verify"
WINNER = "out/trial/status-grimaldus-s2pro-fixed.mp3"
REPRO = f"{VERIFY}/r1-status-repro.mp3"
FLOOR_DB, FRAME_S = -50.0, 0.025
SENT = "The reactor hums beneath the deck and the servitors keep their vigil."
PARA = ("The reactor hums beneath the deck and the servitors keep their vigil. "
        "Count the shells before the gate opens.")
SERVICE = {
    f"{VERIFY}/r1-native-sentence.mp3": SENT,
    f"{VERIFY}/r1-native-paragraph.mp3": PARA,
    f"{VERIFY}/r1-native-repeat.mp3": SENT,
    f"{VERIFY}/r1-native-reload.mp3": SENT,
    f"{VERIFY}/r1-container-sentence.mp3": SENT,
    f"{VERIFY}/r1-container-paragraph.mp3": PARA,
    f"{VERIFY}/r1-container-repeat.mp3": SENT,
    f"{VERIFY}/r1-container-reload.mp3": SENT,
}


def voiced_db(audio: np.ndarray, rate: int) -> float:
    """Mean-power level in dBFS of the 25 ms frames above -50 dBFS."""
    size = int(FRAME_S * rate)
    power = np.mean(audio[: len(audio) // size * size].reshape(-1, size) ** 2, axis=1)
    return float(10 * np.log10(power[10 * np.log10(power + 1e-12) > FLOOR_DB].mean()))


def sha256(path: str) -> str:
    """Hex SHA-256 of a file."""
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def repro_measure(wav: str, heard: dict, classifier, centroids: dict, sentences: list) -> dict:
    """Duration, levels, WER, ECAPA and peak of a full status render."""
    audio, rate = sf.read(wav)
    all_words = [w for _, s in sentences for w in s]
    mapping = map_words(all_words, heard["words"])
    levels, index = [], 0
    for number, sentence in sentences:
        hit = [mapping[j] for j in range(index, index + len(sentence)) if j in mapping]
        index += len(sentence)
        if not hit:
            continue
        start, end = heard["words"][min(hit)]["start"], heard["words"][max(hit)]["end"]
        levels.append((number, voiced_db(audio[int(start * rate):int(end * rate)], rate)))
    per = {n: [v for k, v in levels if k == n] for n in sorted({k for k, _ in levels})}
    every = [v for _, v in levels]
    similarity = speaker_similarity(classifier, centroids, wav)
    return {
        "duration_s": round(len(audio) / rate, 2),
        "peak": round(float(np.abs(audio).max()), 4),
        "n_sentences": len(levels),
        "paragraph_range_db": {str(n): round(max(v) - min(v), 1) for n, v in per.items()},
        "file_range_db": round(max(every) - min(every), 1),
        "wer": round(word_error_rate(" ".join(all_words), heard["text"]), 3),
        "similarity": similarity,
        "own_highest": max(similarity, key=similarity.get) == "grimaldus",
    }


def main() -> None:
    """Measure everything present and write the JSON."""
    asr = json.loads(Path(sys.argv[1] if len(sys.argv) > 1 else f"{VERIFY}/r1-asr.json").read_text())
    text = open("tmp/workflows/ming-status/status-plain.txt").read()
    paragraphs = [" ".join(b.split()) for b in re.split(r"\n\s*\n", text) if b.strip()]
    sentences = [(n, words(s)) for n, p in enumerate(paragraphs, 1) for s in split_sentences(p)]
    classifier = EncoderClassifier.from_hparams(source=SPEAKER_MODEL, savedir="wip/speaker-model",
                                                run_opts={"device": "cpu"})
    centroids = {p.parent.name: np.load(p) for p in sorted(Path("wip/voices").glob("*/centroid.npy"))}
    result = {"reproduction": {}, "service": {}, "hashes": {}}
    for wav in (WINNER, REPRO):
        result["reproduction"][wav] = repro_measure(wav, asr[wav], classifier, centroids, sentences)
    by_hash = {}
    for wav in SERVICE:
        if Path(wav).exists() and wav in asr:
            by_hash[sha256(wav)] = wav
    for wav, reference in SERVICE.items():
        if not Path(wav).exists():
            continue
        heard = asr.get(wav, {}).get("text")
        if heard is None and sha256(wav) in by_hash:
            heard = asr[by_hash[sha256(wav)]]["text"]  # byte-identical file: same audio, same transcript
        similarity = speaker_similarity(classifier, centroids, wav)
        result["service"][wav] = {
            "reference": reference,
            "wer": None if heard is None else round(word_error_rate(reference, heard), 3),
            "heard": heard,
            "similarity": similarity,
            "own_highest": max(similarity, key=similarity.get) == "grimaldus",
        }
    for name in ("r1-native-sentence", "r1-native-paragraph", "r1-native-repeat", "r1-native-reload",
                 "r1-container-sentence", "r1-container-paragraph", "r1-container-repeat", "r1-container-reload"):
        path = Path(f"{VERIFY}/{name}.mp3")
        if path.exists():
            result["hashes"][name] = sha256(str(path))
    result["hashes"]["winner"] = sha256(WINNER)
    result["hashes"]["r1-status-repro"] = sha256(REPRO)
    native_sentence = result["hashes"].get("r1-native-sentence")
    container_sentence = result["hashes"].get("r1-container-sentence")
    result["checks"] = {
        "repeat_equals_sentence_within_load": native_sentence is not None
        and result["hashes"].get("r1-native-repeat") == native_sentence
        and container_sentence is not None
        and result["hashes"].get("r1-container-repeat") == container_sentence,
        "reload_differs_from_first": native_sentence is not None
        and result["hashes"].get("r1-native-reload") not in (None, native_sentence),
        "container_equals_native_sentence": container_sentence is not None and container_sentence == native_sentence,
        "container_equals_native_paragraph": result["hashes"].get("r1-container-paragraph") is not None
        and result["hashes"].get("r1-container-paragraph") == result["hashes"].get("r1-native-paragraph"),
        "container_equals_native_reload": result["hashes"].get("r1-container-reload") is not None
        and result["hashes"].get("r1-container-reload") == result["hashes"].get("r1-native-reload"),
    }
    json.dump(result, open(f"{VERIFY}/r1-measure.json", "w"), indent=1)
    print(json.dumps({key: value for key, value in result.items() if key != "service"}, indent=1))
    for wav, scored in result["service"].items():
        print(Path(wav).name, "wer", scored["wer"], "grimaldus", scored["similarity"]["grimaldus"],
              "own_highest", scored["own_highest"], flush=True)


if __name__ == "__main__":
    main()
