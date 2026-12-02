"""Minimal PNG writer for spectrogram plus waveform pictures (no matplotlib or Pillow in the venvs)."""
import struct, zlib
import numpy as np

def write_png(path: str, rgb: np.ndarray) -> None:
    """Write an HxWx3 uint8 array as a PNG file."""
    raw = b"".join(b"\x00" + rgb[y].tobytes() for y in range(rgb.shape[0]))
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", rgb.shape[1], rgb.shape[0], 8, 2, 0, 0, 0))
                           + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))

def tail_picture(path: str, seg: np.ndarray, sr: int, mark_s: float) -> None:
    """Top: spectrogram (0-8 kHz, dB), bottom: waveform; red vertical line at mark_s seconds."""
    n, hop = 1024, 128
    S = np.abs(np.array([np.fft.rfft(np.hanning(n) * seg[i:i + n]) for i in range(0, len(seg) - n, hop)])).T[:int(8000 / (sr / n))][::-1]
    D = np.clip((20 * np.log10(S + 1e-9) + 100) / 80, 0, 1)
    W = D.shape[1]; spec = np.repeat(np.repeat((D * 255).astype(np.uint8)[:, :, None], 3, 2), 1, 1)
    wave = np.full((100, W, 3), 255, np.uint8); idx = np.linspace(0, len(seg) - 1, W).astype(int)
    for x, i in enumerate(idx):
        lo, hi = seg[i:i + max(1, len(seg) // W)].min(), seg[i:i + max(1, len(seg) // W)].max()
        wave[int(50 - 49 * min(1, hi * 2)):int(50 - 49 * max(-1, lo * 2)) + 1, x] = 0
    pic = np.concatenate([spec, wave]); x = int(mark_s / (len(seg) / sr) * (W - 1)); pic[:, min(max(x, 0), W - 1)] = (255, 0, 0)
    write_png(path, pic)
