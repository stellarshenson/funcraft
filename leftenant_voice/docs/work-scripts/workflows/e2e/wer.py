"""Word-error rate and token overlap between the spoken sentence and the returned transcript."""

import json
import re
import sys


def tokens(text: str) -> list[str]:
    """Lowercase word tokens with punctuation removed."""
    return re.findall(r"[a-z0-9']+", text.lower())


def edit_distance(reference: list[str], hypothesis: list[str]) -> int:
    """Levenshtein distance over word tokens."""
    previous = list(range(len(hypothesis) + 1))
    for i, ref_word in enumerate(reference, start=1):
        current = [i]
        for j, hyp_word in enumerate(hypothesis, start=1):
            current.append(min(previous[j] + 1, current[j - 1] + 1,
                               previous[j - 1] + (ref_word != hyp_word)))
        previous = current
    return previous[-1]


def main() -> None:
    """Print the WER, token overlap and both token lists for one transcript JSON on argv[1]."""
    path, sentence = sys.argv[1], sys.argv[2]
    with open(path, encoding="utf-8") as handle:
        body = json.load(handle)
    reference, hypothesis = tokens(sentence), tokens(body.get("text", ""))
    distance = edit_distance(reference, hypothesis)
    wer = distance / len(reference) if reference else 0.0
    overlap = len(set(reference) & set(hypothesis)) / len(set(reference)) if reference else 0.0
    print(json.dumps({"sentence": sentence, "text": body.get("text"),
                      "reference_tokens": reference, "hypothesis_tokens": hypothesis,
                      "word_edits": distance, "wer": round(wer, 4),
                      "token_overlap": round(overlap, 4)}, indent=2))


if __name__ == "__main__":
    main()
