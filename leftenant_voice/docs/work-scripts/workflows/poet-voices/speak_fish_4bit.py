"""Speak a text with the int4 Drama 3 checkpoint (fishaudio/drama-3-int4): speak_fish.py with that model.

Same arguments, text handling, seed, sampling and outputs as src/fish/speak_fish.py, which this imports and runs.
Set POET_ROOT to use another project root for the refs, paragraph files and text (the smoke test does).

Usage: python tmp/workflows/poet-voices/speak_fish_4bit.py --voice sheen --file texts/fish/inspiring-speech-fish.txt --out out/fish/x-int4.wav
"""

import json
import os
import sys
from collections.abc import Sequence
from pathlib import Path

import torch
from huggingface_hub import snapshot_download
from torch.types import Device

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[3] / "src/fish")]

import speak_fish  # noqa: E402
from int4_experts import Int4MoEExperts, iter_int4_backbone_tensors  # noqa: E402
from tokenizers import Tokenizer  # noqa: E402

from fish_speech.models.text2semantic.fish_omni.backbone import (  # noqa: E402
    CHECKPOINT_BACKBONE_PREFIX,
    CHECKPOINT_LM_HEAD_KEY,
    FishOmniBackbone,
    load_backbone_weights,
)
from fish_speech.models.text2semantic.fish_omni.config import FishOmniConfig  # noqa: E402
from fish_speech.models.text2semantic.fish_omni.model import (  # noqa: E402
    AUDIO_DECODER_PREFIXES,
    FishOmniModel,
    iter_checkpoint_tensors,
)
from fish_speech.models.text2semantic.fish_omni.tower import FishOmniAudioDecoder, load_audio_decoder_weights  # noqa: E402

REPO = "fishaudio/drama-3-int4"
REVISION = "a6f588691a13b6607cb09f9800556487ab7aa0fe"


def from_pretrained_int4(
    cls: type[FishOmniModel], checkpoint_dir: str | Path, *, devices: Sequence[Device], tower_device: Device, dtype: torch.dtype
) -> FishOmniModel:
    """FishOmniModel.from_pretrained for the int4 checkpoint: packed experts, bf16 dense layers and tower."""
    checkpoint_dir = Path(checkpoint_dir)
    data = json.loads((checkpoint_dir / "config.json").read_text())
    del data["quantization_config"]  # the stock config check accepts block-FP8 only; the experts are handled below
    config = FishOmniConfig.from_dict(data)
    with torch.device("meta"):
        backbone = FishOmniBackbone(config.text, dtype=dtype)
        audio_decoder = FishOmniAudioDecoder(config, dtype=dtype)
        for layer in backbone.model.layers:
            layer.mlp.experts = Int4MoEExperts(config.text.num_experts, config.text.hidden_size, config.text.moe_intermediate_size)
    backbone.materialize(devices)
    load_backbone_weights(backbone, iter_int4_backbone_tensors(checkpoint_dir, AUDIO_DECODER_PREFIXES))
    audio_decoder.to_empty(device=tower_device)
    load_audio_decoder_weights(
        audio_decoder,
        iter_checkpoint_tensors(checkpoint_dir, skip_prefixes=(CHECKPOINT_BACKBONE_PREFIX, CHECKPOINT_LM_HEAD_KEY)),
    )
    tokenizer = Tokenizer.from_file(str(checkpoint_dir / "tokenizer.json"))
    return cls(config, backbone, audio_decoder, tokenizer).eval()


if __name__ == "__main__":
    FishOmniModel.from_pretrained = classmethod(from_pretrained_int4)
    speak_fish.snapshot_download = lambda *args, **kwargs: snapshot_download(REPO, revision=REVISION, local_files_only=True)
    if "POET_ROOT" in os.environ:
        speak_fish.ROOT = Path(os.environ["POET_ROOT"])
    speak_fish.main()
