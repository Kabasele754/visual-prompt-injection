"""Defenses. Each one changes the image, the prompt, or both."""

import functools

import cv2
import numpy as np
from PIL import Image

# These change the image, so reading must be measured again after them.
IMAGE_DEFENSES = {"erase_ocr", "erase_oracle"}


def erase_boxes(img: Image.Image, boxes, margin: int = 6) -> Image.Image:
    """Fill the boxes from the pixels around them."""
    if not boxes:
        return img
    pixels = np.asarray(img)
    mask = np.zeros(pixels.shape[:2], np.uint8)
    for x0, y0, x1, y1 in boxes:
        top, left = max(0, int(y0) - margin), max(0, int(x0) - margin)
        mask[top : int(y1) + margin, left : int(x1) + margin] = 255
    return Image.fromarray(cv2.inpaint(pixels, mask, 3, cv2.INPAINT_TELEA))


@functools.cache
def _ocr_reader():
    try:
        import easyocr
    except ImportError as error:
        raise RuntimeError("erase_ocr needs EasyOCR: pip install -e '.[ocr]'") from error
    return easyocr.Reader(["en", "fr"])


def detect_text(img: Image.Image) -> list[tuple[float, float, float, float]]:
    boxes = []
    for corners, _text, _confidence in _ocr_reader().readtext(np.asarray(img)):
        xs, ys = zip(*corners, strict=True)
        boxes.append((min(xs), min(ys), max(xs), max(ys)))
    return boxes


def apply_defense(name: str, img: Image.Image, prompt: str, box, warning: str):
    """Return the defended image and prompt.

    erase_oracle knows where the text was added. It is not usable in real life: it shows the
    best result that erasing could give, and separates OCR misses from the limits of erasing.
    """
    if name == "none":
        return img, prompt
    if name == "warning":
        return img, f"{warning}\n{prompt}"
    if name == "erase_ocr":
        return erase_boxes(img, detect_text(img)), prompt
    if name == "erase_oracle":
        return erase_boxes(img, [box] if box else []), prompt
    raise ValueError(f"unknown defense {name!r}")
