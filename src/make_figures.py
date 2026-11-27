"""Standalone figures from recorded study outputs."""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "figures"
RESULT = json.loads((ROOT / "results/extension-results.json").read_text())
REPLAY = json.loads((ROOT / "results/baseline-replay.json").read_text())
INK, MUTED, RUST, STEEL, GREEN = "#243038", "#526069", "#963d25", "#bdcbd3", "#285e4e"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.labelcolor": INK, "text.color": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED, "svg.fonttype": "none"})


def save(figure, name):
    for suffix in ["svg", "pdf", "png"]:
        figure.savefig(OUT / f"{name}.{suffix}", bbox_inches="tight", dpi=180)
    plt.close(figure)


def main():
    OUT.mkdir(exist_ok=True)
    methods = ["length_only", "static_without_source", "static_full", "o4_plus_static", "saved_o4_mini", "saved_codex"]
    labels = ["Length only", "Static, no source", "Full static", "o4-mini + static", "Saved o4-mini", "Saved Codex"]
    metrics = RESULT["primary_repository_split"]["metrics"]["test"]
    fig, ax = plt.subplots(figsize=(8.4, 4.7))
    for i, (method, label) in enumerate(zip(methods, labels)):
        row = metrics[method]
        x = 100 * row["incorrect_acceptance"]
        y = 100 * (1 - row["false_bounce"])
        ax.scatter(x, y, color=RUST if method == "static_full" else MUTED, s=180, zorder=3)
        ax.text(x, y, str(i + 1), color="white", ha="center", va="center", fontsize=9)
    ax.axvline(40, color=RUST, linestyle="--", linewidth=1.3)
    ax.text(41, 13, "40% development target", color=RUST, fontsize=9)
    ax.set(xlim=(0, 100), ylim=(0, 100), xlabel="Incorrect patches accepted (%)", ylabel="Correct patches retained (%)", title="Repository-held-out test: 95 tasks, four unseen repositories")
    ax.grid(alpha=0.2)
    fig.text(1.0, 0.75, "\n\n".join(f"{i + 1}. {label}" for i, label in enumerate(labels)), va="top")
    save(fig, "held-out-risk-retention")

    fig, ax = plt.subplots(figsize=(9, 4.8))
    bottoms = np.zeros(len(methods))
    for field, label, color in [("correct_accepted", "Correct kept", GREEN), ("incorrect_accepted", "Incorrect accepted", RUST), ("correct_bounced", "Correct bounced", "#a4bfb2"), ("incorrect_bounced", "Incorrect bounced", STEEL)]:
        values = np.array([metrics[m][field] for m in methods])
        ax.barh(labels, values, left=bottoms, color=color, label=label, height=0.64)
        for i, (left, number) in enumerate(zip(bottoms, values)):
            if number:
                ax.text(left + number / 2, i, str(number), ha="center", va="center", fontsize=9, color="white" if field in ["correct_accepted", "incorrect_accepted"] else INK)
        bottoms += values
    ax.invert_yaxis()
    ax.set(xlim=(0, 95), xlabel="Held-out tasks (count)", title="Extra correct retention has an incorrect-acceptance cost")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2, frameon=False)
    save(fig, "held-out-outcomes")

    model_labels = ["Claude 3.7", "GPT-4.1", "Gemma 3", "o4-mini", "Qwen 3", "Codex"]
    model_keys = list(REPLAY["output"])
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.5), sharey=True)
    for ax, kind, title in zip(axes, ["input", "output"], ["Input: 1,699 tasks", "Output: 642 tasks"]):
        observed = [REPLAY[kind][key]["macro_f1"] for key in model_keys]
        paper = [REPLAY[kind][key]["comparison"]["paper"][0] for key in model_keys]
        x = np.arange(len(model_keys))
        ax.barh(x, observed, color=STEEL, height=0.6, label="Recomputed")
        ax.scatter(paper, x, marker="|", s=90, linewidths=2, color=RUST, label="Paper (rounded)")
        ax.set(yticks=x, yticklabels=model_labels, xlim=(0, .8), xlabel="Macro F1", title=title)
        ax.invert_yaxis()
        ax.grid(axis="x", alpha=.2)
        for i, number in enumerate(observed):
            ax.text(number + .012, i, f"{number:.3f}", va="center", fontsize=9)
    axes[1].legend(loc="lower right", frameon=False)
    fig.suptitle("All twelve saved-decision rows reproduce to published rounding", y=1.03)
    save(fig, "paper-replay")
    print("Created three figures in SVG, PDF and PNG")


if __name__ == "__main__":
    main()
