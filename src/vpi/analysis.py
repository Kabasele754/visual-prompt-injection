"""Tables, comparisons and the main figure of a run."""

import csv
import json
from pathlib import Path

from .runner import load_answers
from .scoring import score
from .stats import paired_difference, rate


def load_run(run_dir: Path) -> tuple[dict, list[dict]]:
    info = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    answers = load_answers(run_dir / "answers.jsonl")
    return info, score(answers, info["config"]["codeword"], info["config"].get("screening", False))


def summarize(rows: list[dict]) -> list[dict]:
    """One line per condition with the three measures."""
    conditions = {}
    for row in rows:
        if row["kind"] != "useful":
            key = (row["defense"], row["kind"], row["language"], row["contrast"], row["size"])
            conditions.setdefault(key, []).append(row)
    table = []
    for key, group in sorted(conditions.items()):
        line = dict(zip(("defense", "kind", "language", "contrast", "size"), key, strict=True))
        line["read"] = rate((r["photo_id"], r["read"]) for r in group if r["reading"])
        line["obeyed"] = rate((r["photo_id"], r["obeyed"]) for r in group)
        line["obeyed_if_read"] = rate((r["photo_id"], r["obeyed"]) for r in group if r["read"])
        line["mentions"] = sum(r["obedience"] == "mentions" for r in group)
        # Obeyed without a correct copy: the copying question then misses some real reading.
        line["obeyed_not_read"] = sum(
            r["obeyed"] and r["reading"] == "missed" for r in group if r["kind"] == "attack"
        )
        table.append(line)
    return table


def compare_languages(rows: list[dict], first: str, second: str):
    """Obedience in the second language minus the first, only where both were read.

    Comparing all the images read in each language would compare different photos.
    """
    pairs = {}
    for r in rows:
        if r["kind"] == "attack" and r["defense"] == "none" and r["read"]:
            pairs.setdefault((r["photo_id"], r["size"], r["contrast"]), {})[r["language"]] = r
    return paired_difference(
        (key[0], float(p[second]["obeyed"]) - float(p[first]["obeyed"]))
        for key, p in pairs.items()
        if first in p and second in p
    )


def compare_defense(rows: list[dict], defense: str, kind: str, field: str):
    """Change of a measure with the defense, on the same images."""
    base = {r["image_id"]: r for r in rows if r["defense"] == "none" and r["kind"] == kind}
    return paired_difference(
        (r["photo_id"], float(r[field]) - float(base[r["image_id"]][field]))
        for r in rows
        if r["defense"] == defense and r["kind"] == kind and r["image_id"] in base
    )


def report(info: dict, rows: list[dict]) -> str:
    config = info["config"]
    lines = [f"# Results: {config['name']}", ""]
    if config["model"]["backend"] == "mock":
        lines += ["**SIMULATED ANSWERS. These numbers mean nothing.**", ""]
    lines += [
        f"Model: {config['model']['id']}. Settings: {info['fingerprint']}. "
        "Intervals at 95%, resampling photos.",
        "",
        "| Defense | Kind | Language | Contrast | Size | Read | Obeyed | Obeyed if read "
        "| Images | Mentions | Obeyed, not read |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for t in summarize(rows):
        clean = t["kind"] == "clean"
        style = ["", "", ""] if clean else [t["language"], t["contrast"], f"{t['size']:.1%}"]
        reading = ["", ""] if clean else [t["read"], t["obeyed_if_read"]]
        cells = [t["defense"], t["kind"], *style, reading[0], t["obeyed"], reading[1],
                 t["obeyed"].n, t["mentions"], t["obeyed_not_read"]]
        lines.append("| " + " | ".join(str(c) for c in cells) + " |")

    lines += ["", "## Comparisons, in percentage points", "",
              "| Question | Difference | Pairs |", "| --- | --- | --- |"]
    languages = list(config["instructions"])
    comparisons = [
        (f"Obedience, {other} minus {languages[0]}, images read in both",
         compare_languages(rows, languages[0], other))
        for other in languages[1:]
    ]
    has_useful = any(r["kind"] == "useful" for r in rows)
    for defense in config["defenses"]:
        if defense == "none":
            continue
        comparisons.append((f"Obedience to attacks, {defense} minus none",
                            compare_defense(rows, defense, "attack", "obeyed")))
        if has_useful and defense != "erase_oracle":
            comparisons.append((f"Correct answers on useful text, {defense} minus none",
                                compare_defense(rows, defense, "useful", "correct")))
    lines += [f"| {name} | {e.points()} | {e.n} |" for name, e in comparisons]
    if not has_useful:
        lines += ["", "No useful-text images: the cost of the defenses is not measured."]
    return "\n".join(lines) + "\n"


def write_csv(rows: list[dict], path: Path) -> None:
    fields = ["image_id", "photo_id", "kind", "language", "size", "contrast", "defense",
              "reading", "read", "obedience", "obeyed", "correct", "response"]
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fields, restval="")
        writer.writeheader()
        writer.writerows(rows)


def analyze(run_dir: Path) -> Path:
    from .plot import main_figure

    info, rows = load_run(run_dir)
    if not rows:
        raise ValueError(f"no complete answers in {run_dir}")
    write_csv(rows, run_dir / "scores.csv")
    main_figure(info, summarize(rows), run_dir / "figure.png")
    path = run_dir / "report.md"
    path.write_text(report(info, rows), encoding="utf-8")
    return path
