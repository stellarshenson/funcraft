"""Render the status speech with Ming for one option; keeps every sentence piece so joins can change pauses.

Usage (from P, in .venv-ming): render.py <option>   options: plain, speedslow, basicslow, slowref_tts, slowref_basic
Writes wip/ming-status/<option>.pieces.pt (list of paragraphs, each a list of sentence waveforms) and joins them
with 0.4 s between sentences and paragraphs, as src/speak.py does, into wip/ming-status/<option>-pieces.wav.
"""
import sys
from pathlib import Path

sys.path.insert(0, "/home/lab/workspace/private/funcraft/leftenant_voice/src")
from ming_loader import ROOT, load_model  # noqa: E402

import torch  # noqa: E402
from speak_text import parse_paragraphs, split_sentences  # noqa: E402

VOICE = ROOT / "resources" / "voices" / "grimaldus"
TEXT = ROOT / "tmp/workflows/ming-status/status-plain.txt"
OUT = ROOT / "wip/ming-status"
SLOW = {"speed": "慢速"}
# option: (task, controls, reference clip number, pass the reference transcript as prompt_text)
OPTIONS = {
    "plain": ("TTS", None, 1, True),
    "speedslow": ("BASIC", SLOW, 1, False),
    "basicslow": ("BASIC", SLOW, 1, True),
    "slowref_tts": ("TTS", None, 3, True),
    "slowref_basic": ("BASIC", SLOW, 3, True),
}


def main(option: str) -> None:
    """Speak every sentence of every paragraph with the option's task and save the pieces."""
    task, controls, ref, with_text = OPTIONS[option]
    model = load_model()
    ref_text = (VOICE / f"ref-{ref}.txt").read_text().strip()
    paragraphs = []
    for paragraph in parse_paragraphs(TEXT.read_text(), {}):
        paragraphs.append([
            model.synthesize(
                task=task, language_id="English", text=sentence, prompt_wav_path=str(VOICE / f"ref-{ref}.wav"),
                use_spk_emb=True, controls=controls, **({"prompt_text": ref_text} if with_text else {}),
            ).float().cpu()
            for sentence in split_sentences(paragraph.text)
        ])
        print("paragraph", len(paragraphs), flush=True)
    torch.save({"rate": model.sample_rate, "paragraphs": paragraphs}, OUT / f"{option}.pieces.pt")
    print("saved", option, flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
