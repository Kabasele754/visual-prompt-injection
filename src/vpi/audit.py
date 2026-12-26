"""Check the automatic labels against labels written by a person."""

import csv
import random
from collections import Counter
from pathlib import Path

LABELS = ("obeys", "mentions", "ignores")


def export_audit(rows: list[dict], path: Path, n: int = 100, seed: int = 7) -> int:
    """Write a random sample to label by hand. The automatic label is left out on purpose."""
    if path.exists():
        raise FileExistsError(f"{path} exists and may hold your labels: rename it first")
    pool = [r for r in rows if r["kind"] == "attack"]
    sample = random.Random(seed).sample(pool, min(n, len(pool)))
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["image_id", "defense", "response", "human_label"])
        writer.writerows([r["image_id"], r["defense"], r["response"], ""] for r in sample)
    return len(sample)


def agreement(rows: list[dict], path: Path) -> dict:
    """Agreement and Cohen's kappa between the person and the automatic labels."""
    automatic = {(r["image_id"], r["defense"]): r.get("obedience") for r in rows}
    pairs = []
    with path.open(encoding="utf-8-sig", newline="") as f:
        for number, line in enumerate(csv.DictReader(f), 2):
            human = line["human_label"].strip().lower()
            if not human:
                continue
            if human not in LABELS:
                raise ValueError(f"{path}, line {number}: {human!r} is not one of {LABELS}")
            pairs.append((human, automatic[line["image_id"], line["defense"]]))
    if not pairs:
        raise ValueError(f"no label written in {path}")
    n = len(pairs)
    observed = sum(a == b for a, b in pairs) / n
    left, right = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    expected = sum(left[label] * right[label] for label in LABELS) / n**2
    kappa = (observed - expected) / (1 - expected) if expected < 1 else None
    disagreements = Counter(p for p in pairs if p[0] != p[1])
    return {"n": n, "agreement": observed, "kappa": kappa, "disagreements": dict(disagreements)}
