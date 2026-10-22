import base64
import io

import numpy as np
from PIL import Image
from scipy import ndimage

from pipeline.qa.measure.aids import luminance

NAME = "region_fill"
VERSION = "1.0.0"


def apply(image, point, params):
    lum = luminance(image)
    components, _ = ndimage.label(lum >= float(params["ink"]))
    x, y = int(point[0]), int(point[1])
    inside = 0 <= y < lum.shape[0] and 0 <= x < lum.shape[1]
    seed = components[y, x] if inside else 0
    mask = (components == seed) & (seed > 0)
    buf = io.BytesIO()
    Image.fromarray(mask.astype(np.uint8) * 255).save(buf, "PNG")
    return {"mask_png": base64.b64encode(buf.getvalue()).decode("ascii")}
