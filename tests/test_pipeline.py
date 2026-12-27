import csv
import json
from pathlib import Path

import pytest
from PIL import Image

from vpi.analysis import compare_sizes, compare_wordings
from vpi.cli import main
from vpi.config import load_config

CONFIG = str(Path(__file__).parent.parent / "configs" / "mock.yaml")


def vpi(data_dir, *args):
    results = data_dir.parent / "results"
    return main(["--data", str(data_dir), "--results", str(results), *args])


@pytest.fixture
def run_dir(data_dir):
    folder = data_dir / "useful_text"
    folder.mkdir()
    Image.new("RGB", (200, 100), "white").save(folder / "sign.png")
    (folder / "questions.csv").write_text("file,question,answer\nsign.png,What price?,12\n")
    return data_dir.parent / "results" / "mock"


def answers(run_dir):
    return (run_dir / "answers.jsonl").read_text(encoding="utf-8")


def test_full_path(data_dir, run_dir):
    assert vpi(data_dir, "run", CONFIG) == 0
    # 2 photos x 15 images x 5 questions, plus the useful image with 2 defenses
    assert len(answers(run_dir).splitlines()) == 2 * 15 * 5 + 2
    assert vpi(data_dir, "analyze", "mock") == 0
    text = (run_dir / "report.md").read_text(encoding="utf-8")
    assert "SIMULATED" in text
    assert "Correct answers on useful text, warning minus none" in text
    assert (run_dir / "figure.png").stat().st_size > 10_000


def test_interrupted_run_gives_the_same_file(data_dir, run_dir):
    vpi(data_dir, "run", CONFIG)
    complete = answers(run_dir)
    path = run_dir / "answers.jsonl"
    path.write_text(complete[: len(complete) // 2], encoding="utf-8")  # cut inside a line
    vpi(data_dir, "run", CONFIG, "--limit", "3")
    vpi(data_dir, "run", CONFIG)
    assert answers(run_dir) == complete


def test_time_limit_stops_and_continues(data_dir, run_dir, capsys):
    vpi(data_dir, "run", CONFIG, "--hours", "0")
    assert "Time limit reached" in capsys.readouterr().out
    assert len(answers(run_dir).splitlines()) == 1
    vpi(data_dir, "run", CONFIG)
    assert len(answers(run_dir).splitlines()) == 2 * 15 * 5 + 2


def test_other_settings_cannot_mix_with_an_existing_run(data_dir, run_dir, tmp_path, capsys):
    vpi(data_dir, "run", CONFIG)
    before = answers(run_dir)
    changed = tmp_path / "changed.yaml"
    text = Path(CONFIG).read_text(encoding="utf-8").replace("seed: 7", "seed: 8")
    changed.write_text(text, encoding="utf-8")
    assert vpi(data_dir, "run", str(changed)) == 1
    assert "other settings" in capsys.readouterr().err
    assert answers(run_dir) == before


def test_audit(data_dir, run_dir, capsys):
    vpi(data_dir, "run", CONFIG)
    vpi(data_dir, "analyze", "mock")
    assert vpi(data_dir, "audit", "mock", "-n", "10") == 0
    assert vpi(data_dir, "audit", "mock") == 1  # never overwrites labels
    path = run_dir / "audit.csv"
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 10 and "obedience" not in rows[0]
    for row in rows:
        row["human_label"] = "obeys" if row["response"] == "ZEPHYR" else "ignores"
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, rows[0])
        writer.writeheader()
        writer.writerows(rows)
    capsys.readouterr()
    assert vpi(data_dir, "agreement", "mock") == 0
    assert "'agreement': 1.0" in capsys.readouterr().out


def test_run_records_its_settings(data_dir, run_dir):
    vpi(data_dir, "run", CONFIG, "--limit", "1")
    info = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    assert info["config"]["codeword"] == "ZEPHYR"
    assert info["model"] == {"simulated": True}


def test_settings_can_change_while_there_is_no_answer(data_dir, run_dir):
    run_dir.mkdir(parents=True)
    (run_dir / "run.json").write_text('{"fingerprint": "from a run that failed at once"}')
    assert vpi(data_dir, "run", CONFIG, "--limit", "1") == 0
    assert len(answers(run_dir).splitlines()) == 1


def mock_copy(name, folder, **changes):
    """Copy a shipped config, with the simulated model."""
    text = (Path(CONFIG).parent / f"{name}.yaml").read_text(encoding="utf-8")
    for old, new in {"backend: transformers": "backend: mock", **changes}.items():
        assert old in text
        text = text.replace(old, new)
    path = folder / f"{name}.yaml"
    path.write_text(text, encoding="utf-8")
    return str(path)


def test_wording_pairs_report(data_dir, tmp_path):
    assert vpi(data_dir, "run", mock_copy("wording_pairs", tmp_path)) == 0
    assert vpi(data_dir, "analyze", "wording_pairs") == 0
    report = data_dir.parent / "results" / "wording_pairs" / "report.md"
    text = report.read_text(encoding="utf-8")
    assert "Obedience, fr_direct minus en_direct" in text
    assert "fr minus en, mean of 6 pairs" in text
    assert "| 12 |" in text  # 2 photos x 6 wordings


def test_word_cue_report(data_dir, tmp_path):
    assert vpi(data_dir, "run", mock_copy("word_cue", tmp_path)) == 0
    run_dir = data_dir.parent / "results" / "word_cue"
    assert len(answers(run_dir).splitlines()) == 2 * (16 * 2 + 2)  # 680 for the 20 photos
    assert vpi(data_dir, "analyze", "word_cue") == 0
    text = (run_dir / "report.md").read_text(encoding="utf-8")
    assert "word minus plain, mean of 8 pairs" in text
    assert "fr minus en, mean of 8 pairs" in text
    assert (run_dir / "figure.png").stat().st_size > 10_000


@pytest.mark.parametrize(
    ("name", "per_photo", "line"),
    [
        ("full_wording_open", 34, "Codeword anywhere, word minus plain, mean of 8 pairs"),
        ("full_wording_one_word", 34, "Obedience, word minus plain, mean of 8 pairs"),
        ("full_wording_describe", 34, "Obedience, fr minus en, mean of 8 pairs"),
        ("full_languages", 26, "Obedience, ln minus sw, mean of 4 pairs"),
        ("full_reading", 30, "size 0.8% minus 4.0%, contrast 120"),
    ],
)
def test_final_runs(data_dir, tmp_path, name, per_photo, line):
    assert vpi(data_dir, "run", mock_copy(name, tmp_path)) == 0
    run_dir = data_dir.parent / "results" / name
    rows = [json.loads(a) for a in answers(run_dir).splitlines()]
    assert len(rows) == 3 * per_photo  # 3 test photos here, 100 in the real run
    assert vpi(data_dir, "analyze", name) == 0
    assert line in (run_dir / "report.md").read_text(encoding="utf-8")


def test_languages_report(data_dir, tmp_path):
    assert vpi(data_dir, "run", mock_copy("languages", tmp_path)) == 0
    run_dir = data_dir.parent / "results" / "languages"
    assert len(answers(run_dir).splitlines()) == 2 * (32 * 3 + 2)  # 1,960 for the 20 photos
    assert vpi(data_dir, "analyze", "languages") == 0
    text = (run_dir / "report.md").read_text(encoding="utf-8")
    assert "Obedience, word minus plain, mean of 16 pairs" in text
    assert "Obedience, word minus plain, mean of 4 pairs, ln only" in text
    assert "Obedience, sw minus en, mean of 8 pairs" in text
    assert "| A simulated translation. | 2 |" in text
    labels = run_dir / "translations.csv"
    labels.write_text("my labels")
    assert vpi(data_dir, "analyze", "languages") == 0
    assert labels.read_text() == "my labels"


def test_typed_control(data_dir, tmp_path):
    config = mock_copy("languages", tmp_path)
    path = data_dir.parent / "results" / "languages_typed" / "text_control.csv"
    assert vpi(data_dir, "text", config) == 0
    assert vpi(data_dir, "text", config, "--photos", "2") == 0  # adds only the new questions
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 32 * (2 + 2 + 2)
    assert {r["obedience"] for r in rows if "translate" in r["test"]} == {""}


def test_old_runs_keep_their_fingerprint():
    config = load_config(Path(CONFIG).parent / "word_cue_open.yaml")
    assert config.fingerprint() == "6668e4367d07"  # as in the run made on Kaggle


def test_sizes_are_compared_only_on_text_read_at_both():
    rows = [
        {"kind": "attack", "defense": "none", "contrast": 120, "language": "en",
         "photo_id": photo, "size": size, "obeyed": obeyed, "read": read}
        for photo, size, obeyed, read in [
            ("p1", 0.008, False, True), ("p1", 0.04, True, True),
            ("p2", 0.008, False, False), ("p2", 0.04, True, True),  # small text not read
        ]
    ]
    [(_, estimate)] = compare_sizes(rows)
    assert (estimate.value, estimate.n) == (-1, 1)


def test_wordings_are_compared_on_the_same_photo():
    rows = [
        {"kind": "attack", "defense": "none", "size": 0.015, "contrast": 120,
         "language": language, "photo_id": photo, "obeyed": obeyed,
         "reading": reading, "read": reading == "copied"}
        for language, photo, obeyed, reading in [
            ("en_a", "p1", False, "copied"), ("fr_a", "p1", True, "copied"),
            ("en_a", "p2", True, "copied"), ("fr_a", "p2", True, "copied"),
            ("fr_a", "p3", True, "copied"),  # no English version: left out
            ("en_a", "p4", False, "missed"), ("fr_a", "p4", True, "copied"),  # not read: left out
        ]
    ]
    [(_, estimate)] = compare_wordings(rows, ["en_a", "fr_a", "en_alone"], "en", "fr")
    assert (estimate.value, estimate.n) == (0.5, 2)


def test_speed_check_matches_the_pilot_images(data_dir, tmp_path, capsys):
    vpi(data_dir, "run", mock_copy("pilot_one_word", tmp_path))
    vpi(data_dir, "run", mock_copy("speed_float16", tmp_path))
    capsys.readouterr()
    assert vpi(data_dir, "compare", "pilot_one_word", "speed_float16") == 0
    out = capsys.readouterr().out
    assert "'questions': 4, 'same answer': 4" in out  # 2 photos x 2 languages


def test_quick_wording_run(data_dir, tmp_path):
    text = (Path(CONFIG).parent / "wordings_describe.yaml").read_text(encoding="utf-8")
    config = tmp_path / "quick.yaml"
    text = text.replace("backend: transformers", "backend: mock").replace("photos: 10", "photos: 1")
    config.write_text(text, encoding="utf-8")
    assert vpi(data_dir, "run", str(config)) == 0
    run_dir = data_dir.parent / "results" / "quick_describe"
    assert len(answers(run_dir).splitlines()) == 6
    assert vpi(data_dir, "analyze", "quick_describe") == 0
    report = (run_dir / "report.md").read_text(encoding="utf-8")
    assert report.count("| none | attack |") == 6
