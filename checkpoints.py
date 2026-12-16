"""Execute the context-leakage and independent-judge checks with Codex."""

import argparse
from difflib import SequenceMatcher
import json
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from codex_session import call_codex
from judge_tools import ORIG, R3, measure
from run_loop import TRANSLATOR, isolated, judge_pair


def edit_list(original, final):
    source, result = original.split(), final.split()
    matcher = SequenceMatcher(None, source, result, autojunk=False)
    return "\n".join(f"- {operation}: {' '.join(source[i:j]) or '∅'} → "
                     f"{' '.join(result[k:l]) or '∅'}"
                     for operation, i, j, k, l in matcher.get_opcodes() if operation != "equal")


def leakage(binary):
    original = Path("texts/t1.txt").read_text(encoding="utf-8").strip()
    passages = {"Original": original}
    calls = {}
    current = original
    for stage, heading in (("fr", "French"), ("he", "Hebrew"),
                           ("en", "Final English (blind)")):
        prompt = Path(f"versions/A/translator-{stage}.md").read_text(encoding="utf-8").strip()
        call = calls[stage] = isolated(binary, TRANSLATOR, prompt, current)
        current = passages[heading] = call["result"]
    with TemporaryDirectory(prefix="leak-") as folder:
        warm = calls["context"] = call_codex(
            binary, TRANSLATOR, Path(folder),
            f"Here is the English source of a translation experiment:\n{original}\n\n"
            "Keep it in this conversation for the next turn. Reply READY only. Do not use tools.",
            persist=True,
        )
        resumed = calls["resumed"] = call_codex(
            binary, TRANSLATOR, Path(folder),
            "Translate this Hebrew passage into English. Output only the translation. "
            f"Do not use tools.\n\n{passages['Hebrew']}", resume=warm["thread_id"]
        )
    if resumed["thread_id"] != warm["thread_id"]:
        raise RuntimeError("The same-session translation did not resume the seeded thread")
    passages["Final English (same session)"] = resumed["result"]
    lines = ["# t1 — isolated translation and context leakage", "",
             "The first three translation stages used three fresh Codex threads.",
             "The same-session comparison resumed a separate thread that had seen the original.",
             "", "| Call | Thread ID |", "| --- | --- |"]
    lines.extend(f"| {key} | `{call['thread_id']}` |" for key, call in calls.items())
    for title, text in passages.items():
        lines.extend(("", f"## {title}", "", text))
    for title in ("Final English (blind)", "Final English (same session)"):
        metrics = measure(original, passages[title])
        lines.extend(("", f"### Edits from original: {title}", "",
                      edit_list(original, passages[title]) or "Identical.",
                      "", f"Levenshtein: {metrics['levenshtein_sim']:.4f}. "
                      f"Cosine: {metrics['cosine_sim']:.4f}."))
    output = Path("runs/t1-loop.md")
    output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("check", choices=("leakage", "judge"))
    args = parser.parse_args()
    binary = os.environ.get("CODEX_BIN") or shutil.which("codex")
    if not binary:
        parser.error("Codex CLI is required on PATH or via CODEX_BIN")
    if args.check == "leakage":
        leakage(binary)
    else:
        prompt = Path("versions/judge.md").read_text(encoding="utf-8")
        metrics = measure(ORIG, R3)
        _, judge = judge_pair(binary, prompt, ORIG, R3, metrics)
        if judge["meaning_preserved"] or judge["negation_ok"]:
            raise RuntimeError("The judge missed the changed meaning or negation")
        output = json.dumps({"metrics": metrics, "judge": judge}, indent=2, ensure_ascii=False)
        Path("results/judge-selftest.json").write_text(output + "\n", encoding="utf-8")
        print(output)


if __name__ == "__main__":
    main()
