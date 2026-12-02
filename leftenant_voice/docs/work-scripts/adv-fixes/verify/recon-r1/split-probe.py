"""Probe the S2 Pro splitter: required 1500-character input, boundaries, and a randomized cap property."""
import random

import speak_s2pro
from speak_s2pro import _split_long, sentences_of

print("SPLIT_CHARS =", speak_s2pro.SPLIT_CHARS)

for label, text in [
    ("required 'word ' * 300 (1500 chars)", "word " * 300),
    ("no delimiter, 1000 chars", "x" * 1000),
    ("comma at index 400", "a" * 400 + "," + "b" * 10),
    ("comma at index 399", "a" * 399 + "," + "b" * 10),
    ("space at index 399", "a" * 399 + " " + "b" * 10),
    ("space at index 400", "a" * 400 + " " + "b" * 10),
]:
    pieces = sentences_of(text)
    print(label, "lengths =", [len(p) for p in pieces], "max =", max(map(len, pieces)),
          "words join back =", " ".join(pieces) == " ".join(text.split()),
          "exact join =", "".join(pieces) == text)

for cap in (1, 2, 5, 17):
    speak_s2pro.SPLIT_CHARS = cap
    random.seed(1234 + cap)
    bad = 0
    for _ in range(30000):
        raw = "".join(random.choice("ab ,.!") for _ in range(random.randint(1, 60)))
        sentence = " ".join(raw.split())  # sentences_of normalizes whitespace this way
        if not sentence:
            continue
        pieces = _split_long(sentence)
        if (not all(0 < len(p) <= cap for p in pieces)
                or "".join("".join(pieces).split()) != "".join(sentence.split())):
            bad += 1
    print(f"cap {cap}: 30000 random normalized strings, violations = {bad}")
speak_s2pro.SPLIT_CHARS = 400
