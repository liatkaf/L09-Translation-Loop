"""Check passage lengths and print the annotated text inventory."""

import re
from pathlib import Path


PASSAGES = {
    "t1.txt": ("Academic abstract", ()),
    "t2.txt": ("Short news item", ()),
    "t3.txt": (
        "Informal paragraph",
        (
            ("Idioms", ("on the fence", "a piece of cake", "threw me a curveball",
                        "called it a day")),
        ),
    ),
    "t4.txt": (
        "Factual paragraph",
        (
            ("Names", ("Mira Vennick", "Oren Talwick")),
            ("Numbers", ("24", "6")),
            ("Date", ("April 18, 2028",)),
            ("Negation", ("did not assign grades",)),
        ),
    ),
}
WORD = re.compile(r"\b[^\W_]+(?:[-'’][^\W_]+)*\b")


def main():
    text_dir = Path(__file__).resolve().parent / "texts"
    print("| Filename | Genre | Word count | Features |")
    print("| --- | --- | ---: | --- |")
    for filename, (genre, features) in PASSAGES.items():
        passage = (text_dir / filename).read_text(encoding="utf-8")
        count = len(WORD.findall(passage))
        if not 60 <= count <= 100:
            raise SystemExit(f"{filename}: {count} words, expected 60–100")
        for _, phrases in features:
            for phrase in phrases:
                if not re.search(rf"\b{re.escape(phrase)}\b", passage):
                    raise SystemExit(f"{filename}: missing {phrase!r}")
        summary = "<br>".join(
            f"{label}: {', '.join(phrases)}" for label, phrases in features
        )
        print(f"| {filename} | {genre} | {count} | {summary or '—'} |")


if __name__ == "__main__":
    main()
