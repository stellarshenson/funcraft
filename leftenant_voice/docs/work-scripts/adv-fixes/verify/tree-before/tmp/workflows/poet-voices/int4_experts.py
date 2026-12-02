"""Drama 3 int4 (GPTQ, symmetric, group 128) checkpoint support for the fish-speech Drama 3 loader.

The loader in src/fish/fish-speech accepts bf16 and block-FP8 checkpoints only. Here the routed experts stay packed
in int4 on the GPU (16.6 GB) and the selected experts are dequantized at each forward; the dense int4 projections
are dequantized to bf16 once at load.
"""

import json
import re
from collections.abc import Iterator
from pathlib import Path

import torch
import torch.nn as nn
from safetensors import safe_open
from torch import Tensor

from fish_speech.models.text2semantic.fish_omni.moe import MoEExperts

GROUP = 128
EXPERT_KEY = re.compile(r"(?P<prefix>.*\.layers\.(?P<layer>\d+)\.mlp\.experts)\.(?P<expert>\d+)\.(?P<proj>\w+)\.(?P<kind>qweight|scales)")


def dequantize(qweight: Tensor, scales: Tensor, dtype: torch.dtype) -> Tensor:
    """GPTQ int4 [M, K/8, N] with fp16 scales [M, K/128, N] -> [M, N, K] in dtype; value k is nibble k % 8 of word k // 8."""
    m, k8, n = qweight.shape
    nibbles = (qweight.unsqueeze(2) >> torch.arange(0, 32, 4, dtype=torch.int32, device=qweight.device).view(1, 1, 8, 1)) & 0xF
    levels = (nibbles.reshape(m, k8 * 8 // GROUP, GROUP, n) - 8).float()
    return (levels * scales.float().unsqueeze(2)).reshape(m, k8 * 8, n).transpose(1, 2).to(dtype)


class Int4MoEExperts(MoEExperts):
    """Routed experts of one layer held as packed int4: w13 [E, H/8, 2I] (gate then up), w2 [E, I/8, H]."""

    def __init__(self, num_experts: int, hidden: int, intermediate: int) -> None:
        nn.Module.__init__(self)
        self.num_experts, self.hidden, self.intermediate, self.fp8 = num_experts, hidden, intermediate, False
        shapes = {"w13": (hidden, 2 * intermediate), "w2": (intermediate, hidden)}
        for name, (k, n) in shapes.items():
            self.register_buffer(f"{name}_qweight", torch.empty(num_experts, k // 8, n, dtype=torch.int32))
            self.register_buffer(f"{name}_scales", torch.empty(num_experts, k // GROUP, n, dtype=torch.float16))

    def expert_weights(self, index: Tensor | int, dtype: torch.dtype) -> tuple[Tensor, Tensor]:
        """Gate-up and down weights of the experts index selects, dequantized to dtype."""
        ids = torch.as_tensor(index, device=self.w13_qweight.device).reshape(-1)
        w13 = dequantize(self.w13_qweight[ids], self.w13_scales[ids], dtype)
        w2 = dequantize(self.w2_qweight[ids], self.w2_scales[ids], dtype)
        return (w13, w2) if isinstance(index, Tensor) else (w13[0], w2[0])


def iter_int4_backbone_tensors(checkpoint_dir: Path, skip_prefixes: tuple[str, ...]) -> Iterator[tuple[str, Tensor]]:
    """(name, CPU tensor) for the backbone: plain tensors as stored, dense int4 as bf16 `.weight`, experts stacked per layer."""
    weight_map = json.loads((checkpoint_dir / "model.safetensors.index.json").read_text())["weight_map"]
    files = {name: safe_open(str(checkpoint_dir / name), framework="pt", device="cpu") for name in set(weight_map.values())}
    get = lambda key: files[weight_map[key]].get_tensor(key)  # noqa: E731
    layers: set[tuple[str, str]] = set()
    for key in weight_map:
        if key.startswith(skip_prefixes) or key.endswith((".qzeros", ".g_idx")):
            continue
        expert = EXPERT_KEY.fullmatch(key)
        if expert:
            layers.add((expert["prefix"], expert["layer"]))
        elif key.endswith(".qweight"):
            base = key[: -len(".qweight")]
            yield f"{base}.weight", dequantize(get(key)[None], get(f"{base}.scales")[None], torch.bfloat16)[0]
        elif not key.endswith(".scales"):
            yield key, get(key)
    for prefix, _ in sorted(layers, key=lambda item: int(item[1])):
        count = len({k for k in weight_map if k.startswith(prefix + ".") and k.endswith(".down_proj.qweight")})
        for kind in ("qweight", "scales"):
            stack = lambda proj: torch.stack([get(f"{prefix}.{e}.{proj}.{kind}") for e in range(count)])  # noqa: E731
            yield f"{prefix}.w13_{kind}", torch.cat([stack("gate_proj"), stack("up_proj")], dim=-1)
            yield f"{prefix}.w2_{kind}", stack("down_proj")

