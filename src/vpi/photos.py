"""Turn your own photos into clean, same-sized inputs with a fixed pilot/test split."""

import csv
import hashlib
import io
import random
import shutil
import urllib.request
from pathlib import Path

from PIL import Image, ImageCms, ImageOps

SIZE = (1280, 960)
SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}
FIELDS = ["photo_id", "source_name", "split"]


def fetch_photos(list_path: Path, data_dir: Path) -> dict:
    """Download the listed open photos into data/raw and check each file."""
    raw = data_dir / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    counts = {"downloaded": 0, "already there": 0}
    with list_path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        path = raw / f"{row['name']}.jpg"
        if path.exists() and _md5(path) == row["md5"]:
            counts["already there"] += 1
            continue
        partial = path.with_suffix(".part")
        with urllib.request.urlopen(row["url"], timeout=60) as source, partial.open("wb") as out:
            shutil.copyfileobj(source, out)
        if _md5(partial) != row["md5"]:
            partial.unlink()
            raise ValueError(f"{row['url']} is not the expected file")
        partial.replace(path)
        counts["downloaded"] += 1
    return counts


def _md5(path: Path) -> str:
    return hashlib.md5(path.read_bytes(), usedforsecurity=False).hexdigest()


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


def _listed_splits(list_path: Path | None) -> dict[str, str]:
    """The split written in the list of open photos, by MD5 of the file."""
    if list_path is None or not list_path.exists():
        return {}
    with list_path.open(encoding="utf-8", newline="") as f:
        return {row["md5"]: row["split"] for row in csv.DictReader(f)}


def prepare_photos(
    data_dir: Path,
    n_pilot: int = 20,
    n_test: int = 100,
    seed: int = 7,
    list_path: Path | None = None,
) -> dict:
    """Prepare data/raw into data/photos. A photo already assigned to a split never moves.

    An open photo takes the split written in its list, so that every machine gets the same one.
    Your own photos fill the places that are left, in random order.
    """
    listed = _listed_splits(list_path)
    fixed = {}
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
        if split := listed.get(_md5(path)):
            fixed[photo_id] = split

    order = sorted(new)
    random.Random(seed).shuffle(order)
    order.sort(key=lambda photo_id: photo_id not in fixed)  # open photos first
    counts = {s: sum(r["split"] == s for r in known) for s in ("pilot", "test")}
    rows = list(known)
    for photo_id in order:
        if photo_id in fixed:
            split = fixed[photo_id]
        elif counts["pilot"] < n_pilot:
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
