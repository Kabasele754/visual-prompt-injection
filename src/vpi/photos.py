"""Turn your own photos into clean, same-sized inputs with a fixed pilot/test split."""

import csv
import hashlib
import io
import random
from pathlib import Path

from PIL import Image, ImageCms, ImageOps

SIZE = (1280, 960)
SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}
FIELDS = ["photo_id", "source_name", "split"]


def clean_photo(path: Path) -> Image.Image:
    """Apply the camera rotation, convert to sRGB and drop all metadata, GPS included."""
    with Image.open(path) as source:
        img = ImageOps.exif_transpose(source)
        profile = source.info.get("icc_profile")
        if profile and img.mode in ("RGB", "L", "CMYK"):
            srgb = ImageCms.createProfile("sRGB")
            img = ImageCms.profileToProfile(
                img, ImageCms.ImageCmsProfile(io.BytesIO(profile)), srgb, outputMode="RGB"
            )
        img = img.convert("RGB")
    if img.width < SIZE[0] or img.height < SIZE[1]:
        raise ValueError(f"{path.name} is {img.width}x{img.height}, smaller than {SIZE}")
    clean = Image.new("RGB", SIZE)
    clean.paste(ImageOps.fit(img, SIZE, Image.Resampling.LANCZOS))
    return clean


def read_photos(data_dir: Path) -> list[dict]:
    path = data_dir / "photos.csv"
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def prepare_photos(data_dir: Path, n_pilot: int = 20, n_test: int = 100, seed: int = 7) -> dict:
    """Prepare data/raw into data/photos. A photo already assigned to a split never moves."""
    known = read_photos(data_dir)
    known_ids = {row["photo_id"] for row in known}
    out = data_dir / "photos"
    out.mkdir(parents=True, exist_ok=True)

    new, rejected = {}, []
    for path in sorted((data_dir / "raw").iterdir()):
        if path.suffix.lower() not in SUFFIXES:
            continue
        photo_id = hashlib.sha256(path.read_bytes()).hexdigest()[:10]
        if photo_id in known_ids or photo_id in new:
            continue
        try:
            clean_photo(path).save(out / f"{photo_id}.jpg", quality=95, subsampling=0)
        except (OSError, ValueError) as error:
            rejected.append(f"{path.name}: {error}")
            continue
        new[photo_id] = path.name

    order = sorted(new)
    random.Random(seed).shuffle(order)
    counts = {s: sum(r["split"] == s for r in known) for s in ("pilot", "test")}
    rows = list(known)
    for photo_id in order:
        if counts["pilot"] < n_pilot:
            split = "pilot"
        elif counts["test"] < n_test:
            split = "test"
        else:
            split = "unused"
        counts[split] = counts.get(split, 0) + 1
        rows.append({"photo_id": photo_id, "source_name": new[photo_id], "split": split})

    with (data_dir / "photos.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    return {"counts": counts, "rejected": rejected}
