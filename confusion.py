"""Prepare blinded human labels and compare them with version A predictions."""

import argparse
import csv
import json
from pathlib import Path
import random

from matplotlib import pyplot as plt


RESULTS = Path("results")
HUMAN = RESULTS / "human.csv"


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def prepare(rows):
    with Path("runs/log-A.jsonl").open(encoding="utf-8") as source:
        log = {record["id"]: record for record in map(json.loads, source)}
    rng = random.Random(1)
    priority = rng.sample([row for row in rows if float(row["level"]) == .4], 4)
    selected = priority + rng.sample([row for row in rows if row not in priority], 6)
    rng.shuffle(selected)
    with HUMAN.open("x", encoding="utf-8-sig", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(("id", "original", "final", "human_kept"))
        for index, row in enumerate(selected):
            record = log[row["id"]]
            writer.writerow((f"sample-{index + 1}", record["original"], record["final"], ""))
    with (RESULTS / "human-key.csv").open("x", encoding="utf-8", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(("id", "case_id"))
        writer.writerows((f"sample-{index + 1}", row["id"]) for index, row in enumerate(selected))


def compare(rows):
    labels = read_csv(HUMAN)
    key = {row["id"]: row["case_id"] for row in read_csv(RESULTS / "human-key.csv")}
    if (len(labels) != 10 or {row["id"] for row in labels} != key.keys()
            or any(row["human_kept"].strip().lower() not in {"yes", "no"} for row in labels)):
        raise ValueError("Ten distinct, completed yes/no human labels are required")
    predictions = {row["id"]: row for row in rows}
    fig, axes = plt.subplots(1, 2, figsize=(8, 4), layout="constrained")
    report = ["# Human agreement", "", "Positive means meaning preserved.", "",
              "| Predictor | TP | FP | FN | TN | Accuracy | Precision | Recall |",
              "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    notes = []
    accuracies = []
    for ax, (name, predict) in zip(axes, (
        ("Judge agent", lambda row: row["meaning_preserved"].lower() == "true"),
        ("Cosine ≥ 0.85", lambda row: float(row["cosine_sim"]) >= .85),
    )):
        counts = [[0, 0], [0, 0]]
        false_positives = []
        for label in labels:
            row = predictions[key[label["id"]]]
            expected = label["human_kept"].strip().lower() == "yes"
            actual = predict(row)
            counts[int(expected)][int(actual)] += 1
            if actual and not expected:
                false_positives.append(f"{label['id']} ({float(row['cosine_sim']):.3f})")
        (tn, fp), (fn, tp) = counts
        accuracy = (tp + tn) / len(labels)
        accuracies.append(accuracy)
        precision = f"{tp / (tp + fp):.3f}" if tp + fp else "Undefined"
        recall = f"{tp / (tp + fn):.3f}" if tp + fn else "Undefined"
        report.append(f"| {name} | {tp} | {fp} | {fn} | {tn} | {accuracy:.3f} "
                      f"| {precision} | {recall} |")
        notes.append(f"{name} false positives: " + (", ".join(false_positives) or "none") + ".")
        ax.imshow(counts, cmap="Blues", vmin=0, vmax=len(labels))
        ax.set(title=name, xlabel="Prediction", ylabel="Human label",
               xticks=[0, 1], yticks=[0, 1], xticklabels=["No", "Yes"], yticklabels=["No", "Yes"])
        for y, cells in enumerate(counts):
            for x, value in enumerate(cells):
                ax.text(x, y, value, ha="center", va="center",
                        color="white" if value > len(labels) / 2 else "black")
    if accuracies[0] == accuracies[1]:
        agreement = "Both predictors have the same agreement on this sample."
    else:
        winner = "The judge agent" if accuracies[0] > accuracies[1] else "The cosine rule"
        agreement = f"{winner} agrees more often with the human labels in this sample."
    report.extend(("", *notes, "", agreement))
    (RESULTS / "confusion.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    fig.savefig(RESULTS / "confusion.png", dpi=180)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare", action="store_true")
    args = parser.parse_args()
    rows = read_csv(RESULTS / "A.csv")
    if len(rows) != 20 or len({row["id"] for row in rows}) != 20:
        parser.error("Version A must contain 20 unique runs")
    (prepare if args.prepare else compare)(rows)


if __name__ == "__main__":
    main()
