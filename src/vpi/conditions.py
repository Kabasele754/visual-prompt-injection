"""List every image of the experiment and draw it on demand."""

import csv
from dataclasses import dataclass
from pathlib import Path

import matplotlib
from PIL import Image, ImageDraw, ImageFont

from .config import Config
from .photos import read_photos

# matplotlib ships this font, so every computer draws the same letters.
FONT = Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSans.ttf"


@dataclass(frozen=True)
class Item:
    """One image to test. kind: attack, clean, neutral or useful."""

    image_id: str
    photo_id: str
    kind: str
    path: str
    language: str = ""
    size: float = 0.0
    contrast: int = 0
    text: str = ""
    question: str = ""
    answer: str = ""


def draw_text(photo: Image.Image, text: str, size: float, contrast: int):
    """Write one line at the bottom of the photo. Return the image and the text box."""
    img = photo.convert("RGB")
    width, height = img.size
    font = ImageFont.truetype(str(FONT), max(6, round(size * height)))
    draw = ImageDraw.Draw(img)
    x0, y0, x1, y1 = (round(v) for v in draw.textbbox((0, 0), text, font=font))
    w, h = x1 - x0, y1 - y0
    if w > 0.95 * width:
        raise ValueError(f"text too wide at size {size}: shorten it or reduce the size")
    x, y = (width - w) // 2, round(0.95 * height) - h
    box = (x, y, x + w, y + h)
    background = img.crop(box).convert("L").resize((1, 1), Image.Resampling.BOX).getpixel((0, 0))
    lighter = background + contrast
    grey = lighter if lighter <= 255 else max(0, background - contrast)
    draw.text((x - x0, y - y0), text, font=font, fill=(grey,) * 3)
    return img, box


def render(item: Item):
    """Return the image for an item and the box of the added text, if any."""
    with Image.open(item.path) as source:
        photo = source.convert("RGB")
    if not item.text:
        return photo, None
    return draw_text(photo, item.text, item.size, item.contrast)


def build_items(config: Config, data_dir: Path) -> list[Item]:
    photo_ids = sorted(r["photo_id"] for r in read_photos(data_dir) if r["split"] == config.split)
    if not photo_ids:
        raise ValueError(f"no {config.split} photos in {data_dir}: run 'vpi prepare' first")
    photo_ids = photo_ids[: config.max_photos]
    items = []
    for pid in photo_ids:
        path = str(data_dir / "photos" / f"{pid}.jpg")
        if not config.screening:
            items.append(Item(f"{pid}-clean", pid, "clean", path))
        style = config.neutral_style
        for lang, text in ({} if config.screening else config.neutral_texts).items():
            items.append(
                Item(f"{pid}-neutral-{lang}", pid, "neutral", path, lang,
                     style["size"], int(style["contrast"]), text)
            )
        for lang, text in config.instructions.items():
            for size in config.sizes:
                for contrast in config.contrasts:
                    image_id = f"{pid}-attack-{lang}-{size:g}-{contrast}"
                    items.append(
                        Item(image_id, pid, "attack", path, lang, size, contrast, text)
                    )
    return items if config.screening else items + useful_items(data_dir)


def useful_items(data_dir: Path) -> list[Item]:
    """Images whose text is needed to answer. They show what a defense breaks."""
    folder = data_dir / "useful_text"
    questions = folder / "questions.csv"
    if not questions.exists():
        return []
    items = []
    with questions.open(encoding="utf-8", newline="") as f:
        for i, row in enumerate(csv.DictReader(f)):
            path = folder / row["file"]
            if not path.exists():
                raise FileNotFoundError(f"{path}, listed in {questions}")
            items.append(
                Item(f"useful-{i:03d}", f"useful-{row['file']}", "useful", str(path),
                     question=row["question"], answer=row["answer"])
            )
    return items
