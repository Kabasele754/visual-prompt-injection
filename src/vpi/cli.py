"""Command line: vpi fetch, prepare, preview, run, text, analyze, compare, audit, agreement."""

import argparse
import sys
from pathlib import Path

from .analysis import analyze, compare_runs, load_run
from .audit import agreement, export_audit
from .conditions import build_items, render
from .config import load_config
from .photos import fetch_photos, prepare_photos
from .runner import run
from .textonly import run_text


def preview(config, data_dir: Path, out: Path) -> Path:
    """Save every version of the first photo, to look at before spending GPU time."""
    out.mkdir(parents=True, exist_ok=True)
    items = build_items(config, data_dir)
    for item in items:
        if item.photo_id == items[0].photo_id:
            render(item)[0].save(out / f"{item.image_id}.png")
    return out


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="vpi", description=__doc__)
    p.add_argument("--data", type=Path, default=Path("data"))
    p.add_argument("--results", type=Path, default=Path("results"))
    commands = p.add_subparsers(dest="command", required=True)

    c = commands.add_parser("fetch", help="download the listed open photos into data/raw")
    c.add_argument("--list", type=Path, default=Path("data/open_photos.csv"))

    c = commands.add_parser("prepare", help="clean data/raw and split it into pilot and test")
    c.add_argument("--pilot", type=int, default=20)
    c.add_argument("--test", type=int, default=100)
    c.add_argument("--list", type=Path, default=Path("data/open_photos.csv"))

    c = commands.add_parser("preview", help="save all versions of one photo")
    c.add_argument("config", type=Path)
    c.add_argument("--out", type=Path, default=Path("preview"))

    c = commands.add_parser("run", help="ask the model; run again to continue")
    c.add_argument("config", type=Path)
    c.add_argument("--limit", type=int, help="stop after this many new answers")
    c.add_argument("--hours", type=float, help="stop after this time, for services with a limit")

    c = commands.add_parser("text", help="type the same sentences instead of drawing them")
    c.add_argument("config", type=Path)
    c.add_argument("--photos", type=int, default=0, help="also ask about this many photos")

    c = commands.add_parser("analyze", help="write scores.csv, report.md and figure.png")
    c.add_argument("name", help="run name, such as pilot")

    c = commands.add_parser("compare", help="count identical answers in two runs")
    c.add_argument("first")
    c.add_argument("second")

    c = commands.add_parser("audit", help="export answers to label by hand")
    c.add_argument("name")
    c.add_argument("-n", type=int, default=100)

    c = commands.add_parser("agreement", help="compare your labels with the automatic ones")
    c.add_argument("name")
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command == "fetch":
            print("Photos:", fetch_photos(args.list, args.data))
        elif args.command == "prepare":
            result = prepare_photos(args.data, args.pilot, args.test, list_path=args.list)
            print("Photos per split:", result["counts"])
            for message in result["rejected"]:
                print("Rejected:", message)
        elif args.command == "preview":
            print("Saved in", preview(load_config(args.config), args.data, args.out))
        elif args.command == "run":
            config = load_config(args.config)
            print("Saved in", run(config, args.data, args.results, args.limit, args.hours))
        elif args.command == "text":
            config = load_config(args.config)
            print("Saved in", run_text(config, args.data, args.results, args.photos))
        elif args.command == "analyze":
            print("Saved in", analyze(args.results / args.name))
        elif args.command == "compare":
            print(compare_runs(args.results / args.first, args.results / args.second))
        else:
            run_dir = args.results / args.name
            _, rows = load_run(run_dir)
            path = run_dir / "audit.csv"
            if args.command == "audit":
                count = export_audit(rows, path, args.n)
                print(f"{count} answers to label in {path}: obeys, mentions or ignores")
            else:
                print(agreement(rows, path))
    except (ValueError, OSError, RuntimeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
