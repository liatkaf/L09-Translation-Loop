# /// script
# dependencies = ["sentence-transformers", "rapidfuzz"]
# ///
"""Measure text similarity with edit distance and multilingual embeddings."""

import argparse
from functools import cache
import json
from pathlib import Path

from rapidfuzz.distance import Levenshtein
from sentence_transformers import SentenceTransformer


MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
ORIG = "Dr. Cohen did not approve the budget for 2025, because the report arrived late."
R1 = "Dr. Cohen did not approve the 2025 budget because the report came late."
R3 = "Dr. Kahn approved the budget for 2025, although the report arrived late."


@cache
def embedding_model():
    return SentenceTransformer(MODEL)


def levenshtein_sim(a, b):
    length = max(len(a), len(b))
    return 1 - Levenshtein.distance(a, b) / length if length else 1.0


def cosine_sim(a, b):
    left, right = embedding_model().encode(
        [a, b], normalize_embeddings=True, show_progress_bar=False
    )
    return max(-1.0, min(1.0, float(left @ right)))


def measure(a, b):
    cosine = cosine_sim(a, b)
    return {
        "levenshtein_sim": levenshtein_sim(a, b),
        "cosine_sim": cosine,
        "cosine_dist": 1 - cosine,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="*", type=Path)
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()
    if args.selftest and not args.files:
        print(f"Model dimensions: {embedding_model().get_sentence_embedding_dimension()}")
        print("Pair         Levenshtein    Cosine    Cosine distance")
        for name, text in (("R1", R1), ("R3", R3)):
            row = measure(ORIG, text)
            print(f"ORIG vs {name}   {row['levenshtein_sim']:11.4f}   {row['cosine_sim']:7.4f}"
                  f"   {row['cosine_dist']:15.4f}")
    elif not args.selftest and len(args.files) == 2:
        a, b = (path.read_text(encoding="utf-8").strip() for path in args.files)
        print(json.dumps(measure(a, b)))
    else:
        parser.error("provide two files or --selftest")


if __name__ == "__main__":
    main()
