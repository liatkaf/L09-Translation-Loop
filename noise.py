"""Inject reproducible character or word noise before translation."""

import argparse
from pathlib import Path
import random
import re


KEYBOARD = ("qwertyuiop", "asdfghjkl", "zxcvbnm")
WORDS = ("banana", "spaceship", "violin", "cactus", "volcano", "pancake", "lantern")
LETTERS = re.compile(r"[A-Za-z]")
WORD = re.compile(r"[A-Za-z]+(?:['’][A-Za-z]+)*")


def sample_positions(rng, count, level):
    if not 0 <= level <= 1:
        raise ValueError("level must be between 0 and 1")
    return rng.sample(range(count), round(count * level))


def preserve_case(source, replacement):
    if source.isupper():
        return replacement.upper()
    if source[0].isupper():
        return replacement.capitalize()
    return replacement


def char_noise(text, level, seed):
    rng = random.Random(seed)
    positions = [match.start() for match in LETTERS.finditer(text)]
    output = list(text)
    for index in sorted(sample_positions(rng, len(positions), level), reverse=True):
        pos = positions[index]
        letter = text[pos]
        row = next(row for row in KEYBOARD if letter.lower() in row)
        col = row.index(letter.lower())
        neighbors = row[max(col - 1, 0):col] + row[col + 1:col + 2]
        operations = ["replace", "delete"]
        if pos + 1 < len(text) and LETTERS.fullmatch(text[pos + 1]) and output[pos + 1]:
            operations.append("swap")
        operation = rng.choice(operations)
        if operation == "replace":
            output[pos] = preserve_case(letter, rng.choice(neighbors))
        elif operation == "delete":
            output[pos] = ""
        else:
            output[pos], output[pos + 1] = output[pos + 1], output[pos]
    return "".join(output)


def word_noise(text, level, seed):
    rng = random.Random(seed)
    matches = list(WORD.finditer(text))
    output = text
    for index in sorted(sample_positions(rng, len(matches), level), reverse=True):
        match = matches[index]
        word = match.group()
        alternatives = [entry for entry in WORDS if entry != word.lower()]
        replacement = preserve_case(word, rng.choice(alternatives))
        # Preserve internal apostrophes as well as punctuation between words.
        for apostrophe in reversed(list(re.finditer(r"['’]", word))):
            position = min(apostrophe.start(), len(replacement))
            replacement = replacement[:position] + apostrophe.group() + replacement[position:]
        output = output[:match.start()] + replacement + output[match.end():]
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--type", choices=("char", "word"), required=True)
    parser.add_argument("--level", type=float, default=0.2)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    method = {"char": char_noise, "word": word_noise}[args.type]
    print(method(args.file.read_text(encoding="utf-8"), args.level, args.seed))


if __name__ == "__main__":
    main()
