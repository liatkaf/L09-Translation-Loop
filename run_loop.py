"""Run the 20 isolated Claude Code loops for one prompt version."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import json
import os
from pathlib import Path
import shutil
import subprocess
from threading import Lock
from time import perf_counter

from judge_tools import embedding_model, measure
from noise import char_noise, word_noise


ROOT = Path(__file__).resolve().parent
GRID = (("none", 0), ("char", .2), ("char", .4), ("word", .2), ("word", .4))
SEED = 42
METRIC_LOCK = Lock()
TOTALS = ("input_tokens", "output_tokens", "cost_usd", "seconds")


def call_claude(binary, model, prompt, text):
    start = perf_counter()
    args = [binary, "-p", "--model", model, "--system-prompt", prompt,
            "--output-format", "json", "--tools", "", "--no-session-persistence"]
    completed = subprocess.run(args, input=text, encoding="utf-8", capture_output=True,
                               timeout=300, cwd=ROOT, check=False)
    if completed.returncode:
        raise RuntimeError(f"Claude Code {model} exited with code {completed.returncode}")
    response = json.loads(completed.stdout)
    if response.get("is_error") or not response.get("result", "").strip():
        raise RuntimeError(f"Claude Code {model} returned no usable result")
    usage = response["usage"]
    return {
        "result": response["result"].strip(),
        "models": sorted(response.get("modelUsage", {})),
        "input_tokens": sum(usage.get(key, 0) for key in
                            ("input_tokens", "cache_creation_input_tokens",
                             "cache_read_input_tokens")),
        "output_tokens": usage["output_tokens"],
        "cost_usd": response["total_cost_usd"],
        "seconds": perf_counter() - start,
    }


def run_case(binary, prompts, path, noise, level):
    start = perf_counter()
    original = path.read_text(encoding="utf-8").strip()
    method = {"char": char_noise, "word": word_noise}.get(noise)
    noisy = method(original, level, SEED) if method else original
    current = noisy
    calls = {}
    for stage in ("fr", "he", "en"):
        calls[stage] = call_claude(binary, "haiku", prompts[stage], current)
        current = calls[stage]["result"]
    with METRIC_LOCK:
        metrics = measure(original, current)
    payload = json.dumps({"original": original, "final": current, "metrics": metrics},
                         ensure_ascii=False)
    calls["judge"] = call_claude(binary, "sonnet", prompts["judge"], payload)
    judge = json.loads(calls["judge"]["result"])
    checks = ("meaning_preserved", "names_ok", "numbers_ok", "negation_ok", "invented")
    if (any(type(judge.get(key)) is not bool for key in checks)
            or type(judge.get("score")) is not int or not 1 <= judge["score"] <= 5):
        raise ValueError("Judge response does not match the rubric")
    condition = f"{noise}-{level:g}"
    row = {"id": f"{path.stem}-{condition}", "text": path.stem,
           "noise": noise, "level": level, **metrics, "judge_score": judge["score"],
           "meaning_preserved": judge["meaning_preserved"]}
    row.update({key: sum(call[key] for call in calls.values()) for key in TOTALS})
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
    binary = os.environ.get("CLAUDE_BIN") or shutil.which("claude")
    if not binary:
        parser.error("Claude Code is required on PATH or via CLAUDE_BIN")
    auth = subprocess.run([binary, "auth", "status"], capture_output=True, encoding="utf-8")
    if auth.returncode or not json.loads(auth.stdout).get("loggedIn"):
        parser.error("Claude Code is not authenticated")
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
    if log_path.exists() or output.exists():
        parser.error("results or log already exist for this version")
    embedding_model()
    cases = [(path, noise, level) for path in texts for noise, level in GRID]
    rows = []
    wall_start = perf_counter()
    with log_path.open("x", encoding="utf-8") as log, ThreadPoolExecutor(args.workers) as pool:
        futures = [pool.submit(run_case, binary, prompts, *case) for case in cases]
        for index, future in enumerate(futures, 1):
            row, record = future.result()
            log.write(json.dumps(record, ensure_ascii=False) + "\n")
            log.flush()
            rows.append(row)
            print(f"[{index:2}/20] {row['id']} cos {row['cosine_sim']:.3f} "
                  f"judge {row['judge_score']} meaning {row['meaning_preserved']}", flush=True)
    with output.open("x", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    totals = {key: sum(row[key] for row in rows) for key in TOTALS}
    print(f"80 calls · {totals['input_tokens']:,} in · {totals['output_tokens']:,} out · "
          f"${totals['cost_usd']:.4f} · {perf_counter() - wall_start:.1f}s wall time")


if __name__ == "__main__":
    main()
