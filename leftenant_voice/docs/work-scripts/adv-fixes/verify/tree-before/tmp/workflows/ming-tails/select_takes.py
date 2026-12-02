"""Choose one clean take per sentence. Run from P in .venv-tools: select_takes.py <out.json> <take name> [<take name> ...]
Candidates: the original slowref_tts piece ("orig") and the named takes of wip/ming-tails/takes/. A candidate is clean when
its transcript matches the sentence (word error rate <= WER_LIMIT), the sound after the last word ends (tail after 0.15 s
below TAIL_END_DB), the piece has no gap inside over GAP_LIMIT, and the pitch median lies within PITCH_RANGE. The clean one
with the highest ECAPA similarity to the grimaldus centroid wins."""
import json, sys
sys.path.insert(0, "src")
from wer import word_error_rate, words
WER_LIMIT, TAIL_END_DB, TAIL_RMS_DB, PITCH_RANGE = 0.12, -75.0, -50.0, (80.0, 105.0)
names = ["orig"] + sys.argv[2:]
rows = {"orig": json.load(open("wip/ming-tails/analysis.json"))}
rows.update({n: json.load(open(f"wip/ming-tails/takes/{n}/analysis.json")) for n in sys.argv[2:]})
asr = {"orig": json.load(open("wip/ming-tails/asr-pieces.json")), "take": json.load(open("wip/ming-tails/asr-takes.json"))}
chosen = []
for i, base in enumerate(rows["orig"]):
    cands = []
    for n in names:
        r = rows[n][i]; wavs = asr["orig"] if n == "orig" else asr["take"]
        key = f"wip/ming-tails/pieces/{r['piece']}.wav" if n == "orig" else f"wip/ming-tails/takes/{n}/{r['piece']}.wav"
        w = word_error_rate(" ".join(words(r["text"])), " ".join(words(wavs[key]["text"])))
        gap = max([b["start"] - a["end"] for a, b in zip(wavs[key]["words"], wavs[key]["words"][1:])] or [0])
        ok = (w <= WER_LIMIT and r["tail_after_0.15_db"] <= TAIL_END_DB and r["tail_rms_db"] <= TAIL_RMS_DB and gap <= 0.8
              and PITCH_RANGE[0] <= r["pitch_median_hz"] <= PITCH_RANGE[1])
        cands.append({"take": n, "wer": round(w, 3), "gap": round(gap, 2), "clean": ok, "sim": r["sim_centroid"], "wps": r["words_per_s"],
                      "tail_s": r["tail_s"], "dur": r["dur"], "pitch": r["pitch_median_hz"]})
    good = [c for c in cands if c["clean"]]
    pick = max(good, key=lambda c: c["sim"]) if good else None
    chosen.append({"piece": base["piece"], "text": base["text"], "pick": pick and pick["take"], "candidates": cands})
    print(base["piece"], "pick", pick and pick["take"], pick and pick["sim"], "| orig sim", cands[0]["sim"], "clean", cands[0]["clean"],
          "| n clean", len(good), "| rejected:", [(c["take"][:7], c["wer"], c["gap"], c["pitch"]) for c in cands if not c["clean"]][:3])
json.dump(chosen, open(sys.argv[1], "w"), indent=1)
