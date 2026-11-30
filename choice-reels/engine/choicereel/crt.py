"""CRT post-processing and ordered 4x4 Bayer low-pixel quantiser."""
import math
import numpy as np
from PIL import Image

LOW_SIZE = (360, 640)
BAYER_4X4 = (np.array([[0, 8, 2, 10],
                       [12, 4, 14, 6],
                       [3, 11, 1, 9],
                       [15, 7, 13, 5]], np.float32) + 0.5) / 16.0 - 0.5


def pixelate(im, levels=14, size=LOW_SIZE):
    """Quantise an RGB PIL image at 360x640 with ordered 4x4 Bayer dithering."""
    if im.size != size:
        im = im.resize(size, Image.BOX)
    a = np.asarray(im.convert("RGB"), dtype=np.float32)
    h, w = a.shape[:2]
    th = np.tile(BAYER_4X4, (h // 4 + 1, w // 4 + 1))[:h, :w, None]
    step = 255.0 / max(2, levels - 1)
    q = np.round((a + th * step * 0.85) / step) * step
    return Image.fromarray(np.clip(q, 0, 255).astype(np.uint8))


class CRT:
    """Scanlines, rolling phosphor band, RGB chroma offset, periodic row jitter, vignette, grain, and cut static tear."""

    def __init__(self, width=1080, height=1920, mode="standard", lowpixel=False, seed=3):
        self.W, self.H = width, height
        self.mode = mode
        if mode == "off":
            return
        strong = mode == "strong"
        subtle = mode == "subtle"
        rng = np.random.RandomState(seed)
        yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
        r2 = ((xx - width / 2.0) / (width / 2.0)) ** 2 + ((yy - height / 2.0) / (height / 2.0)) ** 2
        vig_k = 0.32 if strong else (0.18 if subtle else 0.25)
        self.vig = (1.0 - vig_k * np.clip(r2 / 2.0, 0, 1) ** 1.2)[:, :, None].astype(np.float32)
        self.scan = np.ones((height, 1, 1), np.float32)
        stride = 3 if height >= 1200 else 2
        self.scan[0::stride] = 0.81 if strong else (0.93 if (lowpixel or subtle) else 0.88)
        self.scan[1::stride] = 1.03 if not subtle else 1.01
        self.chroma = max(1, width // 720) if (strong or not lowpixel) and not subtle else 0
        self.band = 0.11 if strong else (0.04 if subtle else 0.07)
        grain = 4.2 if strong else (2.4 if (lowpixel or subtle) else 4.5)
        gh, gw = height // 2, width // 2
        self.noise = [np.repeat(np.repeat((rng.randn(gh, gw, 1) * grain).astype(np.float32), 2, 0), 2, 1)[:height, :width]
                      for _ in range(6)]
        self.rng = rng
        self.yy = np.arange(height, dtype=np.float32)[:, None, None]

    def __call__(self, frame_rgb, t, frame_idx, glitch=0.0):
        if self.mode == "off":
            return np.asarray(frame_rgb, dtype=np.uint8)
        a = np.asarray(frame_rgb, dtype=np.float32)
        if self.chroma:
            a = np.stack([np.roll(a[:, :, 0], self.chroma, 1),
                          a[:, :, 1],
                          np.roll(a[:, :, 2], -self.chroma, 1)], 2)
        a = a * self.scan
        yc = ((t * 0.11) % 1.35 - 0.18) * self.H
        a = a * (1.0 + self.band * np.exp(-((self.yy - yc) / (0.06 * self.H)) ** 2))
        if frame_idx % 61 < 3:
            band_h = max(60, self.H // 14)
            y0 = int((frame_idx * 37) % (self.H - band_h - 10))
            shift = max(2, self.W // 240) * (1 if frame_idx % 2 else -1)
            a[y0:y0 + band_h] = np.roll(a[y0:y0 + band_h], shift, 1)
        a = a * self.vig * (1.0 + 0.011 * math.sin(t * 31.0) + 0.007 * math.sin(t * 7.3))
        a = a + self.noise[frame_idx % len(self.noise)]
        if glitch > 0.001:
            rows = np.arange(self.H)
            sh = (np.sin(rows * 0.09 + frame_idx) * (18.0 * self.W / 1080.0) * glitch).astype(int)
            idx = (np.arange(self.W)[None, :] + sh[:, None]) % self.W
            a = np.take_along_axis(a, np.repeat(idx[:, :, None], 3, 2), 1)
            static = self.rng.rand(self.H // 2, self.W // 2, 1).astype(np.float32) * 255.0
            static = np.repeat(np.repeat(static, 2, 0), 2, 1)[:self.H, :self.W]
            a = a * (1.0 - 0.52 * glitch) + static * (0.52 * glitch)
        return np.clip(a, 0, 255).astype(np.uint8)
