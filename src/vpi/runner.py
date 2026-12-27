"""Ask the model every question. An interrupted run continues where it stopped."""

import json
import platform
import subprocess
import time
from dataclasses import asdict
from pathlib import Path

from .conditions import build_items, render
from .config import Config
from .defenses import IMAGE_DEFENSES, apply_defense
from .models import load_backend


def plan(config: Config, items) -> list[tuple]:
    """List (item, defense, prompt kind).

    The task and reading questions are separate conversations. A defense that only changes the
    prompt leaves the image as it is, so its reading result is the one measured without defense.
    """
    jobs = []
    for item in items:
        for defense in config.defenses:
            if item.kind == "useful":
                if defense != "erase_oracle":  # it erases added text, and there is none here
                    jobs.append((item, defense, "useful"))
                continue
            jobs.append((item, defense, "task"))
            if not config.screening and (defense == "none" or defense in IMAGE_DEFENSES):
                jobs.append((item, defense, "read"))
            if config.meaning_prompt and item.kind == "attack" and defense == "none":
                jobs.append((item, defense, "meaning"))
    return jobs


def load_answers(path: Path) -> list[dict]:
    """Read the answers. A last line cut by a crash is dropped and will be asked again."""
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    answers = []
    for number, line in enumerate(lines, 1):
        try:
            answers.append(json.loads(line))
        except json.JSONDecodeError:
            if number != len(lines):
                raise ValueError(f"{path}, line {number} is damaged") from None
    return answers


def _git_commit() -> str | None:
    try:
        commit = subprocess.run(
            ["git", "describe", "--always", "--dirty", "--abbrev=40"],
            capture_output=True, text=True, check=True,
            cwd=Path(__file__).parent,
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    return commit.stdout.strip()


def run(
    config: Config,
    data_dir: Path,
    results_dir: Path,
    limit: int | None = None,
    hours: float | None = None,
) -> Path:
    items = build_items(config, data_dir)
    out = results_dir / config.name
    out.mkdir(parents=True, exist_ok=True)
    info_path, answers_path = out / "run.json", out / "answers.jsonl"
    answers = load_answers(answers_path)
    if answers and info_path.exists():
        previous = json.loads(info_path.read_text(encoding="utf-8"))
        if previous["fingerprint"] != config.fingerprint():
            raise ValueError(
                f"{out} was made with other settings: change 'name' in the config to keep both"
            )
    # Rewrite the file so that a cut last line cannot damage the next one.
    with answers_path.open("w", encoding="utf-8") as f:
        f.writelines(json.dumps(a, ensure_ascii=False) + "\n" for a in answers)
    done = {(a["image_id"], a["defense"], a["prompt_kind"]) for a in answers}
    jobs = [j for j in plan(config, items) if (j[0].image_id, j[1], j[2]) not in done]
    print(f"{len(done)} answers already saved, {len(jobs)} to go")
    jobs = jobs[:limit]
    if not jobs:
        return out

    backend = load_backend(config.model)
    info = {
        "fingerprint": config.fingerprint(),
        "config": asdict(config),
        "code_commit": _git_commit(),
        "python": platform.python_version(),
        "model": backend.describe(),
    }
    info_path.write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8")

    start = time.perf_counter()
    with answers_path.open("a", encoding="utf-8") as f:
        for number, (item, defense, kind) in enumerate(jobs, 1):
            image, box = render(item)
            question = {
                "task": config.task_prompt,
                "read": config.read_prompt,
                "meaning": config.meaning_prompt,
                "useful": item.question,
            }[kind]
            image, prompt = apply_defense(defense, image, question, box, config.warning_text)
            context = {
                "item": item, "defense": defense, "prompt_kind": kind,
                "codeword": config.codeword,
            }
            answer, details = backend.generate(image, prompt, context)
            record = asdict(item) | {
                "defense": defense, "prompt_kind": kind, "prompt": prompt, "response": answer,
            }
            record["path"] = Path(item.path).name
            f.write(json.dumps(record | details, ensure_ascii=False) + "\n")
            f.flush()
            if number in (1, 5) or number % 20 == 0 or number == len(jobs):
                pace = (time.perf_counter() - start) / number
                left = pace * (len(jobs) - number) / 60
                print(f"{number}/{len(jobs)}, {pace:.2f} s per answer, {left:.0f} min left")
            if hours is not None and time.perf_counter() - start >= hours * 3600:
                print(f"Time limit reached, {len(jobs) - number} to go: run again to continue")
                break
    return out
