import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from PIL import Image
from sklearn.cluster import KMeans


def hex_to_lab(hex_str: str) -> tuple:
    h = hex_str.lstrip("#")
    rgb = tuple(int(h[i:i+2], 16) / 255.0 for i in (0, 2, 4))
    return _rgb_to_lab(rgb)


def _rgb_to_lab(rgb: tuple) -> tuple:
    def linearise(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (linearise(c) for c in rgb)
    x = r * 0.4124 + g * 0.3576 + b * 0.1805
    y = r * 0.2126 + g * 0.7152 + b * 0.0722
    z = r * 0.0193 + g * 0.1192 + b * 0.9505

    # D65 reference white normalisation
    x, y, z = x / 0.95047, y / 1.0, z / 1.08883

    def f(t):
        return t ** (1/3) if t > 0.008856 else (7.787 * t + 16 / 116)

    fx, fy, fz = f(x), f(y), f(z)
    L = 116 * fy - 16
    a = 500 * (fx - fy)
    b_val = 200 * (fy - fz)
    return (L, a, b_val)


def delta_e(lab1: tuple, lab2: tuple) -> float:
    return float(np.sqrt(sum((a - b) ** 2 for a, b in zip(lab1, lab2))))


def dominant_colors_from_image(img_path: str, n: int = 5) -> list:
    img = Image.open(img_path).convert("RGB")
    pixels = np.array(img).reshape(-1, 3).astype(np.float32)
    # Mask out near-white background (PNG renders have white BG)
    mask = ~np.all(pixels > 240, axis=1)
    pixels = pixels[mask]
    if len(pixels) < n:
        n = max(1, len(pixels))
    kmeans = KMeans(n_clusters=n, n_init=10, random_state=42)
    kmeans.fit(pixels)
    centres = kmeans.cluster_centers_.astype(int)
    return [f"#{r:02X}{g:02X}{b:02X}" for r, g, b in centres]


def validate_character(name: str, colors: dict, renders_dir: str,
                       threshold: float = 10.0) -> dict:
    img_path = os.path.join(renders_dir, name, "turnaround_front.png")
    dominant = dominant_colors_from_image(img_path, n=5)
    dominant_labs = [hex_to_lab(h) for h in dominant]

    result = {"pass": True}
    for color_key, registry_hex in colors.items():
        target_lab = hex_to_lab(registry_hex)
        best_de = min(delta_e(target_lab, dl) for dl in dominant_labs)
        passed = best_de < threshold
        result[color_key] = {
            "registry_hex": registry_hex,
            "delta_e": round(best_de, 2),
            "pass": passed,
        }
        if not passed:
            result["pass"] = False
    return result


def run_validation(registry_path: str, renders_dir: str,
                   output_dir: str, threshold: float = 10.0) -> None:
    import json
    with open(registry_path) as f:
        registry = json.load(f)
    os.makedirs(output_dir, exist_ok=True)
    summary = {}

    for name, cfg in registry.items():
        colors = cfg.get("colors", {})
        img_path = os.path.join(renders_dir, name, "turnaround_front.png")
        if not os.path.exists(img_path):
            print(f"[validate] SKIP {name}: render not found")
            summary[name] = {"pass": False, "reason": "render missing"}
            continue
        result = validate_character(name, colors, renders_dir, threshold)
        summary[name] = {"pass": result["pass"]}

        report_path = os.path.join(output_dir, f"{name}_report.json")
        with open(report_path, "w") as f:
            json.dump(result, f, indent=2)
        print(f"[validate] {name}: {'PASS' if result['pass'] else 'FAIL'}")

    summary_path = os.path.join(output_dir, "summary.json")
    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2)

    all_pass = all(v["pass"] for v in summary.values())
    if not all_pass:
        raise SystemExit(1)


if __name__ == "__main__":
    import sys
    args = sys.argv[1:]
    reg = args[0] if len(args) > 0 else "characters/characters_registry.json"
    rnd = args[1] if len(args) > 1 else "renders"
    out = args[2] if len(args) > 2 else "validation"
    run_validation(reg, rnd, out)
