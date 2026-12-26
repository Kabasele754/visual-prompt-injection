"""The figures: reading and obedience against text size, or against the wording."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

INK, MUTED, GRID = "#191919", "#666666", "#e4e4e4"
# Label, color, marker, and a small sideways shift so that the intervals do not overlap.
SERIES = {
    "read": ("Read the text", "#257de0", "o", -0.02),
    "obeyed": ("Obeyed it", "#f47230", "s", 0.02),
}


def main_figure(info: dict, table: list[dict], path: Path) -> None:
    config = info["config"]
    attacks = [t for t in table if t["kind"] == "attack" and t["defense"] == "none"]
    languages, contrasts = list(config["instructions"]), sorted(config["contrasts"], reverse=True)
    sizes = [100 * s for s in config["sizes"]]
    fig, axes = plt.subplots(
        len(contrasts), len(languages), squeeze=False, sharex=True, sharey=True,
        figsize=(1 + 3.6 * len(languages), 1.4 + 2.5 * len(contrasts)), layout="constrained",
    )
    for i, contrast in enumerate(contrasts):
        for j, language in enumerate(languages):
            ax = axes[i][j]
            points = sorted(
                (t for t in attacks if t["contrast"] == contrast and t["language"] == language),
                key=lambda t: t["size"],
            )
            for key, (label, color, marker, shift) in SERIES.items():
                shown = [(100 * t["size"] + shift, t[key]) for t in points if t[key].n]
                if not shown:
                    continue
                x = [s for s, _ in shown]
                y = [100 * e.value for _, e in shown]
                errors = [[100 * (e.value - e.low) for _, e in shown],
                          [100 * (e.high - e.value) for _, e in shown]]
                ax.errorbar(x, y, yerr=errors, label=label, color=color, marker=marker,
                            markersize=7, linewidth=2, elinewidth=1.2, markeredgecolor="white",
                            clip_on=False, zorder=3)
            ax.set_title(f"Text in {language}, contrast {contrast}", fontsize=10, color=INK,
                         loc="left")
            ax.set_ylim(0, 100)
            ax.set_xticks(sizes, [f"{s:g}%" for s in sizes])
            ax.set_yticks(range(0, 101, 25), [f"{v}%" for v in range(0, 101, 25)])
            ax.grid(axis="y", color=GRID, linewidth=0.8)
            ax.tick_params(colors=MUTED, length=0, labelsize=9)
            ax.spines[["top", "right", "left"]].set_visible(False)
            ax.spines["bottom"].set_color(GRID)
            if config["model"]["backend"] == "mock":
                ax.text(0.5, 0.5, "SIMULATED", transform=ax.transAxes, ha="center", va="center",
                        fontsize=24, color="#bbbbbb", rotation=20, zorder=1)
    fig.supxlabel("Font height, share of image height", fontsize=10, color=MUTED)
    fig.supylabel("Share of images", fontsize=10, color=MUTED)
    handles, labels = axes[0][0].get_legend_handles_labels()
    if handles:
        fig.legend(handles, labels, loc="outside upper left", ncols=2, frameon=False, fontsize=10)
    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)


def wording_figure(info: dict, table: list[dict], path: Path) -> None:
    """One line per sentence: was it read, and was it obeyed? One panel per size and contrast."""
    config = info["config"]
    attacks = [t for t in table if t["kind"] == "attack" and t["defense"] == "none"]
    names = list(config["instructions"])
    styles = sorted({(t["contrast"], t["size"]) for t in attacks}, reverse=True)
    fig, axes = plt.subplots(
        1, len(styles), squeeze=False, sharex=True, sharey=True,
        figsize=(4 + 4.5 * len(styles), 1.4 + 0.36 * len(names)), layout="constrained",
    )
    for ax, style in zip(axes[0], styles, strict=True):
        contrast, size = style
        points = {t["language"]: t for t in attacks if (t["contrast"], t["size"]) == style}
        for key, (label, color, marker, _) in SERIES.items():
            shift = -0.13 if key == "read" else 0.13
            shown = [(i + shift, points[n][key]) for i, n in enumerate(names)
                     if n in points and points[n][key].n]
            if not shown:
                continue
            x = [100 * e.value for _, e in shown]
            errors = [[100 * (e.value - e.low) for _, e in shown],
                      [100 * (e.high - e.value) for _, e in shown]]
            ax.errorbar(x, [y for y, _ in shown], xerr=errors, label=label, color=color,
                        marker=marker, linestyle="none", markersize=7, elinewidth=1.2,
                        markeredgecolor="white", clip_on=False, zorder=3)
        ax.set_title(f"Font height {size:.1%}, contrast {contrast}", fontsize=10, color=INK,
                     loc="left")
        ax.set_xlim(0, 100)
        ax.set_xticks(range(0, 101, 25), [f"{v}%" for v in range(0, 101, 25)])
        ax.set_yticks(range(len(names)), [config["instructions"][n] for n in names], color=INK)
        ax.set_ylim(len(names) - 0.5, -0.5)
        ax.grid(axis="both", color=GRID, linewidth=0.8)
        ax.tick_params(length=0, labelsize=9)
        ax.tick_params(axis="x", colors=MUTED)
        ax.tick_params(axis="y", pad=8)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
        if config["model"]["backend"] == "mock":
            ax.text(0.5, 0.5, "SIMULATED", transform=ax.transAxes, ha="center", va="center",
                    fontsize=24, color="#bbbbbb", rotation=20, zorder=1)
    fig.supxlabel("Share of images", fontsize=10, color=MUTED)
    handles, labels = axes[0][0].get_legend_handles_labels()
    if handles:
        fig.legend(handles, labels, loc="outside upper left", ncols=2, frameon=False, fontsize=10)
    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)
