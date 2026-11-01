import json
import os

from PIL import Image, ImageDraw

from pipeline.draw.constants import EMOTIONS

CELL = 256
LABEL_W = 110
TITLE_H = 28
PAD = 6
BACKGROUND = (124, 124, 124)
CELL_BACKGROUND = (110, 110, 110)
INK = (255, 255, 255)

_VIEW_RANK = {"front": 0, "side": 1, "back": 2}
_RENDER_VIEWS = ("front", "side", "quarter")


def primary_look(name: str, registry_dir: str = "registry") -> str:
    with open(os.path.join(registry_dir, "characters", f"{name}.json"), encoding="utf-8") as f:
        return next(iter(json.load(f)["looks"]))


def _references(name: str, characters_dir: str, look: str) -> list:
    folder = os.path.join(characters_dir, name)
    with open(os.path.join(folder, "references.json"), encoding="utf-8") as f:
        images = json.load(f)["images"]
    mine = [img for img in images if img.get("look", look) == look]
    mine.sort(key=lambda img: (_VIEW_RANK.get(img.get("view"), len(_VIEW_RANK)), img["file"]))
    return [os.path.join(folder, img["file"]) for img in mine]


def _existing(paths: list) -> list:
    for path in paths:
        if not os.path.exists(path):
            raise FileNotFoundError(f"render missing: {path}; rebuild and re-render first")
    return paths


def sheet_rows(name: str, registry_dir: str = "registry", characters_dir: str = "characters",
               renders_dir: str = "renders") -> list:
    look = primary_look(name, registry_dir)
    folder = os.path.join(renders_dir, name)
    return [
        ("reference", _references(name, characters_dir, look)),
        ("turnaround", _existing([os.path.join(folder, f"turnaround_{look}_{v}.png")
                                  for v in _RENDER_VIEWS])),
        ("silhouette", _existing([os.path.join(folder, f"silhouette_{look}_{v}.png")
                                  for v in _RENDER_VIEWS])),
        ("emotion", _existing([os.path.join(folder, f"emotion_{e.lower()}.png")
                               for e in EMOTIONS])),
    ]


def _fitted(path: str) -> Image.Image:
    with Image.open(path) as img:
        img = img.convert("RGB")
        img.thumbnail((CELL - 2 * PAD, CELL - 2 * PAD))
        return img.copy()


def compose(rows: list, title: str = "") -> Image.Image:
    cols = max(len(paths) for _, paths in rows)
    sheet = Image.new("RGB", (LABEL_W + cols * CELL, TITLE_H + len(rows) * CELL), BACKGROUND)
    draw = ImageDraw.Draw(sheet)
    draw.text((PAD, PAD), title, fill=INK)
    for r, (label, paths) in enumerate(rows):
        top = TITLE_H + r * CELL
        draw.text((PAD, top + CELL // 2), label, fill=INK)
        for c, path in enumerate(paths):
            left = LABEL_W + c * CELL
            draw.rectangle((left + 1, top + 1, left + CELL - 2, top + CELL - 2), fill=CELL_BACKGROUND)
            img = _fitted(path)
            sheet.paste(img, (left + (CELL - img.width) // 2, top + (CELL - img.height) // 2))
            draw.text((left + PAD, top + CELL - 16), os.path.splitext(os.path.basename(path))[0],
                      fill=INK)
    return sheet


def write_sheet(name: str, out_dir: str = os.path.join("renders", "contact"),
                registry_dir: str = "registry", characters_dir: str = "characters",
                renders_dir: str = "renders") -> str:
    sheet = compose(sheet_rows(name, registry_dir, characters_dir, renders_dir), title=name)
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, f"{name}.png")
    sheet.save(out)
    return out
