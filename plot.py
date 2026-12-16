"""Plot version A's observed mean scores by noise type and level."""

import csv
from pathlib import Path
from statistics import mean

from matplotlib import pyplot as plt


def main():
    with Path("results/A.csv").open(encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source))
    fig, axes = plt.subplots(1, 2, figsize=(9, 4), sharey=True, layout="constrained")
    for ax, kind in zip(axes, ("char", "word")):
        groups = [[row for row in rows if row["noise"] == noise and float(row["level"]) == level]
                  for noise, level in (("none", 0), (kind, .2), (kind, .4))]
        if any(len(group) != 4 for group in groups):
            raise ValueError(f"Expected four observed scores at each {kind} noise level")
        for key, label, scale in (("cosine_sim", "Cosine", 1),
                                  ("levenshtein_sim", "Levenshtein", 1),
                                  ("judge_score", "Judge / 5", 5)):
            values = [mean(float(row[key]) for row in group) / scale for group in groups]
            ax.plot([0, 20, 40], values, marker="o", label=label)
        ax.set(title=f"{kind.capitalize()} noise", xlabel="Noise level",
               xticks=[0, 20, 40], xticklabels=["0%", "20%", "40%"], ylim=(0, 1))
        ax.grid(alpha=.25)
        ax.legend()
    axes[0].set_ylabel("Mean score across four texts")
    fig.suptitle("Version A: translation quality versus input noise")
    fig.savefig("results/noise-A.png", dpi=180)


if __name__ == "__main__":
    main()
