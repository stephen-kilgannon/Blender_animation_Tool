from __future__ import annotations

import numpy as np
from PIL import Image

PAPER = (255, 255, 255)


def luminance(image: Image.Image) -> np.ndarray:
    if "A" in image.getbands():
        flat = Image.new("RGB", image.size, PAPER)
        flat.paste(image.convert("RGBA"), mask=image.getchannel("A"))
        image = flat
    return np.asarray(image.convert("L"), dtype=np.float64)
