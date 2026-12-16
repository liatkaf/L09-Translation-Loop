"""Compare A and B using one-sided paired random sign flips."""

import csv
from pathlib import Path
import random
from statistics import mean, stdev


def load(version):
    with Path(f"results/{version}.csv").open(encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source))
    pairs = {(row["text"], row["noise"], float(row["level"])): row for row in rows}
    if len(rows) != 20 or len(pairs) != 20:
        raise ValueError(f"Version {version} needs 20 unique observed cases")
    return pairs


def permutation(a, b):
    differences = [right - left for left, right in zip(a, b)]
    observed = sum(differences)
    rng = random.Random(0)
    extreme = sum(
        sum(delta if rng.getrandbits(1) else -delta for delta in differences)
        >= observed - 1e-12 for _ in range(10_000)
    )
    deviation = stdev(differences)
    return mean(differences), (extreme + 1) / 10_001, (
        mean(differences) / deviation if deviation else None
    )


def main():
    a, b = load("A"), load("B")
    if a.keys() != b.keys():
        raise ValueError("The two versions must have the same paired cases")
    keys = sorted(a)
    lines = ["# Paired A/B test", "", "H0: B is not better than A.",
             "20 pairs, 10,000 one-sided random sign flips, seed 0, add-one correction.",
             "", "| Metric | Mean A | Mean B | Mean B−A | p | Paired effect |",
             "| --- | ---: | ---: | ---: | ---: | ---: |"]
    findings = []
    for metric in ("judge_score", "cosine_sim"):
        left = [float(a[key][metric]) for key in keys]
        right = [float(b[key][metric]) for key in keys]
        delta, p, effect = permutation(left, right)
        effect_text = f"{effect:.4f}" if effect is not None else "Undefined"
        lines.append(f"| {metric} | {mean(left):.4f} | {mean(right):.4f} | {delta:+.4f} "
                     f"| {p:.4f} | {effect_text} |")
        findings.append(f"{metric}: " + ("reject H0" if p < .05 else "improvement not established"))
    lines.extend(("", "At α = 0.05, the results are " + ", and ".join(findings) + "."))
    Path("results/ab.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
