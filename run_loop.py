"""Run the 20 isolated Codex loops for one prompt version."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
import json
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from threading import Lock
from time import perf_counter

from judge_tools import embedding_model, measure
from noise import char_noise, word_noise
from codex_session import call_codex


ROOT = Path(__file__).resolve().parent
GRID = (("none", 0), ("char", .2), ("char", .4), ("word", .2), ("word", .4))
SEED = 42
METRIC_LOCK = Lock()
TOTALS = ("input_tokens", "output_tokens", "cached_input_tokens", "reasoning_output_tokens")
TRANSLATOR = "default"
JUDGE = "default"


def isolated(binary, model, prompt, text):
    with TemporaryDirectory(prefix="l09-codex-") as folder:
        return call_codex(binary, model, Path(folder),
                          f"{prompt}\nDo not use tools or read any files.\n\nINPUT:\n{text}")


def judge_pair(binary, prompt, original, final, metrics):
    payload = json.dumps({"original": original, "final": final, "metrics": metrics},
                         ensure_ascii=False)
    call = isolated(binary, JUDGE, prompt, payload)
    response = call["result"]
    if response.startswith("```") and response.endswith("```"):
        response = "\n".join(response.splitlines()[1:-1])
    judge = json.loads(response)
    checks = ("meaning_preserved", "names_ok", "numbers_ok", "negation_ok", "invented")
    if (any(type(judge.get(key)) is not bool for key in checks)
            or type(judge.get("score")) is not int or not 1 <= judge["score"] <= 5):
        raise ValueError("Judge response does not match the rubric")
    return call, judge


def run_case(binary, prompts, path, noise, level):
    start = perf_counter()
    original = path.read_text(encoding="utf-8").strip()
    method = {"char": char_noise, "word": word_noise}.get(noise)
    noisy = method(original, level, SEED) if method else original
    current = noisy
    calls = {}
    for stage in ("fr", "he", "en"):
        calls[stage] = isolated(binary, TRANSLATOR, prompts[stage], current)
        current = calls[stage]["result"]
    with METRIC_LOCK:
        metrics = measure(original, current)
    calls["judge"], judge = judge_pair(binary, prompts["judge"], original, current, metrics)
    condition = f"{noise}-{level:g}"
    row = {"id": f"{path.stem}-{condition}", "text": path.stem,
           "noise": noise, "level": level, **metrics, "judge_score": judge["score"],
           "meaning_preserved": judge["meaning_preserved"]}
    row.update({key: sum(call[key] for call in calls.values()) for key in TOTALS})
    row["cost_usd"] = ""
    row["seconds"] = perf_counter() - start
    record = {"id": row["id"], "seed": SEED, "original": original, "noisy": noisy,
              "french": calls["fr"]["result"], "hebrew": calls["he"]["result"],
              "final": current, "judge": judge, "calls": calls, "row": row}
    return row, record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", choices=("A", "B"), required=True)
    parser.add_argument("--workers", type=int, choices=range(1, 5), default=4)
    args = parser.parse_args()
    binary = os.environ.get("CODEX_BIN") or shutil.which("codex")
    if not binary:
        parser.error("Codex CLI is required on PATH or via CODEX_BIN")
    texts = sorted((ROOT / "texts").glob("t*.txt"))
    if [path.stem for path in texts] != ["t1", "t2", "t3", "t4"]:
        parser.error("expected exactly t1.txt through t4.txt")
    version = args.version
    prompt_dir = ROOT / "versions"
    prompts = {lang: (prompt_dir / version / f"translator-{lang}.md").read_text(
        encoding="utf-8").strip() for lang in ("fr", "he", "en")}
    prompts["judge"] = (prompt_dir / "judge.md").read_text(encoding="utf-8").strip()
    logs = ROOT / "runs"
    results = ROOT / "results"
    logs.mkdir(exist_ok=True)
    results.mkdir(exist_ok=True)
    log_path = logs / f"log-{version}.jsonl"
    output = results / f"{version}.csv"
    if output.exists():
        parser.error("completed results already exist for this version")
    embedding_model()
    cases = [(path, noise, level) for path in texts for noise, level in GRID]
    rows = {}
    if log_path.exists():
        with log_path.open(encoding="utf-8") as log:
            for line in log:
                record = json.loads(line)
                rows[record["id"]] = record["row"]
    wall_start = perf_counter()
    failures = []
    with log_path.open("a", encoding="utf-8") as log, ThreadPoolExecutor(args.workers) as pool:
        futures = [pool.submit(run_case, binary, prompts, path, noise, level)
                   for path, noise, level in cases if f"{path.stem}-{noise}-{level:g}" not in rows]
        for future in as_completed(futures):
            try:
                row, record = future.result()
            except (RuntimeError, ValueError, TimeoutError) as error:
                failures.append(str(error))
                continue
            log.write(json.dumps(record, ensure_ascii=False) + "\n")
            log.flush()
            rows[row["id"]] = row
            print(f"[{len(rows):2}/20] loop complete", flush=True)
    if failures:
        raise SystemExit(f"{len(failures)} cases failed. Completed cases remain in the log. "
                         f"First failure: {failures[0]}")
    with output.open("x", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(next(iter(rows.values()))))
        writer.writeheader()
        writer.writerows(rows[f"{path.stem}-{noise}-{level:g}"] for path, noise, level in cases)
    totals = {key: sum(row[key] for row in rows.values()) for key in TOTALS}
    print(f"80 calls · {totals['input_tokens']:,} in · {totals['output_tokens']:,} out · "
          f"USD cost unavailable · {perf_counter() - wall_start:.1f}s wall time")


if __name__ == "__main__":
    main()
